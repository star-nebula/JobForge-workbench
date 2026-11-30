# -*- coding: utf-8 -*-
"""Launcher behind demo.cmd: seed if needed, start jobforge.server, print DEMO READY.

Stdlib only. Readiness is decided by polling the real /health/live endpoint, not
by scraping stdout, so demo.cmd never has to guess with a fixed sleep.

Port conflicts are not re-implemented here: jobforge.server owns that logic
(same as run.bat), probes the port at startup, prints its own message and exits
non-zero. We only refuse to claim readiness for an instance we did not start.
"""

import importlib.util
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READY_TIMEOUT = 60.0


def _load_seeder():
    path = Path(__file__).resolve().parent / "demo_seed.py"
    spec = importlib.util.spec_from_file_location("demo_seed", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _probe(port):
    url = "http://127.0.0.1:%d/health/live" % port
    try:
        with urllib.request.urlopen(url, timeout=1.0) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False


def _port_from_args(argv):
    port = int(os.environ.get("JOBFORGE_PORT") or 8080)
    for i, arg in enumerate(argv):
        if arg == "--port" and i + 1 < len(argv):
            port = int(argv[i + 1])
        elif arg.startswith("--port="):
            port = int(arg.split("=", 1)[1])
    return port


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # 演示必须跑在独立数据目录：否则 demo_seed 会写进真实 data/jobs.db，
    # walkthrough 的「行数等于种子行数」断言必然失败，真实数据也有被污染的风险。
    demo_data_dir = os.path.abspath(os.environ.get("JOBFORGE_DATA_DIR")
                                    or str(ROOT / "data-demo"))
    os.environ["JOBFORGE_DATA_DIR"] = demo_data_dir
    print("DEMO DATA %s" % demo_data_dir, flush=True)
    seeded, count = _load_seeder().seed()
    print("DEMO SEED %s jobs=%d" % ("written" if seeded else "kept", count), flush=True)

    port = _port_from_args(argv)
    if _probe(port):
        print("DEMO PORT BUSY http://127.0.0.1:%d (already serving; "
              "use --port <n> for a second demo)" % port, flush=True)
        return 1

    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    child = subprocess.Popen([sys.executable, "-m", "jobforge.server"] + list(argv),
                             cwd=str(ROOT), env=env)

    deadline = time.time() + READY_TIMEOUT
    while time.time() < deadline:
        code = child.poll()
        if code is not None:
            return code or 1
        if _probe(port):
            print("DEMO READY http://127.0.0.1:%d" % port, flush=True)
            break
        time.sleep(0.25)
    else:
        print("DEMO NOT READY no answer on http://127.0.0.1:%d within %.0fs"
              % (port, READY_TIMEOUT), flush=True)
        child.terminate()
        return 1

    try:
        return child.wait()
    except KeyboardInterrupt:
        child.terminate()
        return child.wait()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
