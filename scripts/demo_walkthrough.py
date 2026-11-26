# -*- coding: utf-8 -*-
"""Walk the demo over real HTTP (stdlib urllib only, no new dependencies).

Every assertion reads the HTTP response body, never a local print:
  GET  /health/live         -> status == "ok"  (public probe; no /api prefix)
  PUT  /api/profile         -> 2xx, and reading it back returns the seeded data
  GET  /api/profile/score   -> 2xx, integer score > 0
  GET  /api/jobs?all_cities -> 2xx, row count equals the seed file row count
  POST /api/greeting        -> 2xx, source == "template" (no LLM config)

It deliberately never calls /api/match-analysis, /api/polish or /api/llm/test:
those need an API key and would hit the network. --offline sends every request
through a dead proxy so an accidental outbound call fails loudly.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_DIR = ROOT / "demo" / "seed"
DEAD_PROXY = "http://127.0.0.1:9"


class DemoFailure(Exception):
    pass


def _opener(offline):
    if not offline:
        return urllib.request.build_opener()
    return urllib.request.build_opener(urllib.request.ProxyHandler(
        {"http": DEAD_PROXY, "https": DEAD_PROXY}))


def call(opener, base, method, path, body=None):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with opener.open(req, timeout=30) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        raise DemoFailure("%s %s -> HTTP %d %s" % (
            method, path, exc.code, exc.read()[:200].decode("utf-8", "replace")))
    except urllib.error.URLError as exc:
        raise DemoFailure("%s %s -> cannot connect: %s" % (method, path, exc.reason))
    if status // 100 != 2:
        raise DemoFailure("%s %s -> HTTP %d" % (method, path, status))
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        raise DemoFailure("%s %s -> response is not JSON" % (method, path))


def load_seed():
    with open(SEED_DIR / "jobs.json", encoding="utf-8") as f:
        jobs = json.load(f)
    with open(SEED_DIR / "profile.json", encoding="utf-8") as f:
        profile = json.load(f)
    return jobs, profile


def run(base, offline=False):
    jobs, profile = load_seed()
    opener = _opener(offline)

    live = call(opener, base, "GET", "/health/live")
    if live.get("status") != "ok":
        raise DemoFailure("/health/live status=%r" % (live.get("status"),))
    print("1/5 health/live ok version=%s" % live.get("version"))

    call(opener, base, "PUT", "/api/profile", {"data": profile})
    saved = (call(opener, base, "GET", "/api/profile") or {}).get("profile") or {}
    saved_data = saved.get("data") or {}
    if saved_data.get("name") != profile["name"]:
        raise DemoFailure("PUT /api/profile not persisted: name=%r"
                          % (saved_data.get("name"),))
    if len(saved_data.get("skills") or []) != len(profile["skills"]):
        raise DemoFailure("PUT /api/profile skills=%d expected %d"
                          % (len(saved_data.get("skills") or []), len(profile["skills"])))
    print("2/5 PUT /api/profile ok name=%s skills=%d"
          % (saved_data.get("name"), len(saved_data.get("skills") or [])))

    score = call(opener, base, "GET", "/api/profile/score")
    if not isinstance(score.get("score"), int) or score["score"] <= 0:
        raise DemoFailure("/api/profile/score returned %r" % (score.get("score"),))
    print("3/5 profile/score score=%d level=%s" % (score["score"], score.get("level")))

    market = call(opener, base, "GET", "/api/jobs?all_cities=true")
    got = market.get("jobs") or []
    if len(got) != len(jobs):
        raise DemoFailure("/api/jobs returned %d rows, seed has %d" % (len(got), len(jobs)))
    statuses = sorted({job.get("status") for job in got})
    print("4/5 jobs=%d statuses=%s" % (len(got), ",".join(statuses)))

    target = max(got, key=lambda job: job.get("last_seen_at") or 0)
    greeting = call(opener, base, "POST", "/api/greeting",
                    {"platform": target["platform"], "job_id": target["job_id"]})
    if greeting.get("ok") is not True:
        raise DemoFailure("/api/greeting ok=%r" % (greeting.get("ok"),))
    if greeting.get("source") != "template":
        raise DemoFailure("/api/greeting source=%r, expected 'template' without an "
                          "LLM config (is a key configured in app_settings?)"
                          % (greeting.get("source"),))
    text = greeting.get("greeting") or ""
    if not text:
        raise DemoFailure("/api/greeting returned an empty greeting")
    print("5/5 greeting source=template chars=%d" % len(text))

    print("DEMO OK jobs=%d score=%d greeting=%s"
          % (len(got), score["score"], "模板"))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Walk the JobForge demo over HTTP.")
    parser.add_argument("--base-url", default=None,
                        help="default http://127.0.0.1:$JOBFORGE_PORT (else 8080)")
    parser.add_argument("--offline", action="store_true",
                        help="route requests through a dead proxy to prove no outbound call")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    base = args.base_url or "http://127.0.0.1:%s" % (os.environ.get("JOBFORGE_PORT") or 8080)
    try:
        return run(base.rstrip("/"), offline=args.offline)
    except DemoFailure as exc:
        print("DEMO FAIL %s" % exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
