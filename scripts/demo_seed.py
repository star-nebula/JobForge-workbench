# -*- coding: utf-8 -*-
"""灌入演示数据（stdlib only）：把 demo/seed/*.json 写进 data/jobs.db。

数据来源与生成方式：
  demo/seed/jobs.json 的 10 条岗位记录，字段名、字段类型、取值格式全部照抄本仓
  真实库 data/jobs.db 的 seen_jobs 表结构（platform / job_id / title / company /
  salary / city / experience / education / tags / url / status / notes /
  first_seen_at / last_seen_at / interview_at / interview_note / jd_text /
  llm_analysis / jd_confirmed / triage_keep / triage_reason / triage_at）；
  公司名与岗位正文为脱敏重写，不含任何真实个人信息。时间戳为固定值（2026-11 月），
  便于每次演示得到同样的看板。profile 取自 demo/seed/profile.json，字段与真实
  profile JSON 一致，可算出 100 分。app_settings 刻意不写，保证「未配置 LLM」。

用法：
  python scripts/demo_seed.py            # 仅在库不存在或 seen_jobs 为空时灌入
  python scripts/demo_seed.py --force    # 清空 seen_jobs 后重灌（只动演示表）
"""

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from jobforge import db  # noqa: E402  (product code owns the schema)

SEED_DIR = ROOT / "demo" / "seed"

COLUMNS = [
    "platform", "job_id", "title", "company", "salary", "city", "experience",
    "education", "tags", "url", "status", "notes", "first_seen_at", "last_seen_at",
    "interview_at", "interview_note", "jd_text", "llm_analysis", "jd_confirmed",
    "triage_keep", "triage_reason", "triage_at",
]


def load_seed():
    with open(SEED_DIR / "jobs.json", encoding="utf-8") as f:
        jobs = json.load(f)
    with open(SEED_DIR / "profile.json", encoding="utf-8") as f:
        profile = json.load(f)
    return jobs, profile


def _job_count(conn):
    try:
        return conn.execute("SELECT COUNT(*) FROM seen_jobs").fetchone()[0]
    except sqlite3.OperationalError:
        return 0


def seed(force=False):
    """Returns (seeded: bool, jobs: int). Raises on I/O or schema errors."""
    jobs, profile = load_seed()
    db.init_db()
    conn = sqlite3.connect(db.DB_FILE)
    try:
        existing = _job_count(conn)
        if existing and not force:
            return False, existing
        if force:
            conn.execute("DELETE FROM seen_jobs")
        conn.executemany(
            "INSERT OR REPLACE INTO seen_jobs (%s) VALUES (%s)"
            % (", ".join(COLUMNS), ", ".join("?" * len(COLUMNS))),
            [tuple(_encode(job[c]) for c in COLUMNS) for job in jobs],
        )
        conn.commit()
    finally:
        conn.close()
    db.save_profile(profile)
    return True, len(jobs)


def _encode(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description="Seed the JobForge demo database.")
    parser.add_argument("--force", action="store_true",
                        help="delete existing seen_jobs rows before seeding")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    seeded, count = seed(force=args.force)
    print("DEMO SEED %s jobs=%d db=%s" % ("written" if seeded else "skipped", count, db.DB_FILE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
