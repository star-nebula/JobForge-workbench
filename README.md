> 在线演示：https://star-nebula.github.io/JobForge-workbench/

# JobForge Workbench

**Language / 语言 / 言語 / Idioma / 언어 / Langues / Sprachen:** [English](README.md) | [简体中文](readme/README_zh-CN.md) | [日本語](readme/README_ja.md) | [한국어](readme/README_ko.md) | [Français](readme/README_fr.md) | [Deutsch](readme/README_de.md) | [Español](readme/README_es.md)

A local job-hunting workbench: resume → keywords → job scraping (BOSS Zhipin) → match ranking, all in one single-machine pipeline.

> **Platform: Windows 10/11 only.** The native scraping channel drives desktop Chrome through Windows UI Automation (pywinauto / UIA TextPattern) plus keyboard-and-mouse automation (pyautogui / pygetwindow), and the server imports these Windows-only libraries at startup — on macOS/Linux it will not even boot. Desktop Chrome and Python 3.10+ are also required.

![Dashboard](docs/screenshots/dashboard.png)

## Features

- **Profile**: resume upload & parsing, field-level comparison and adoption, local rule-based scoring with optimization suggestions, resume preview, PDF export
- **Smart scraping**: scrape BOSS jobs from resume keywords (native browser channel), with scrape history and per-job de-duplication
- **Job market**: jobs persisted to DB, JD detail fetching with body cleaning, sorting by AI match score, JD fetch stats (fetched / not fetched / suspected incomplete — click the pills to filter; suspected-incomplete ones can be manually confirmed or re-fetched in the detail modal). Matching is single-track: one **AI analysis** score (an LLM reads the JD plus hard info — title / salary / city / job tags) produced in the detail modal or by one-click batch analysis; each card shows that one number, and a not-yet-analyzed job is labeled "to analyze" instead of wearing a proxy score. The former tag pre-screening (local 4-dimension rules: skills / intent / salary / city, computed at scrape time) was retired as a whole family on 2026-10-13 — the function, both DB columns and every UI surface were deleted with it
- **AI-driven pipeline promotion**: after AI analysis, a `discovered` job with score ≥ 70 automatically moves to `reviewing`. Jobs already analyzed are skipped, while older jobs missing a JD are backfilled before analysis instead of burning tokens on the whole list again
- **AI capabilities** (multi-model config, OpenAI-compatible protocol, keys stored only in local SQLite): BOSS greeting-message generation, AI match analysis (auto-runs in the detail modal + one-click batch in the job market), resume polishing (diff comparison before adoption)
- **Application pipeline**: kanban with drag-and-drop across 6 statuses (discovered / reviewing / applied / interviewing / rejected / offered)
- **Interview schedule**: arrange interview times and notes from the "interviewing" column
- **Message center**: read-only sync of BOSS Zhipin conversations (CDP response interception)
- **Floating progress window**: stays on top during scraping with pause / resume / stop buttons. The window never steals focus and lets mouse clicks pass through, so it **will not interrupt an ongoing keyboard-and-mouse scraping session**; drag the ⠿ handle to move it

## Quick Demo

Three commands. The first one installs dependencies (that step needs network);
everything after it runs with no API key, no network and no scraping. The demo
seeds 10 sample jobs (covering all 6 pipeline statuses) plus one profile, starts
the server and walks the HTTP API end to end.

```
setup.bat                                   :: venv + pip install -r requirements.txt
demo.cmd                                    :: seed if empty, start server, print DEMO READY
venv\Scripts\python.exe scripts\demo_walkthrough.py
```

`demo.cmd` prints `DEMO READY http://127.0.0.1:8080` once the server answers,
then keeps running — open that URL for the 6-view UI, and run the walkthrough in
a second window. Expected walkthrough output, verbatim:

```
1/5 health/live ok version=1.1.0
2/5 PUT /api/profile ok name=演示用户 skills=8
3/5 profile/score score=100 level=优秀
4/5 jobs=10 statuses=applied,discovered,interviewing,offered,rejected,reviewing
5/5 greeting source=template chars=126
DEMO OK jobs=10 score=100 greeting=模板
```

Seeding runs in an **isolated data directory**: `demo.cmd` sets
`JOBFORGE_DATA_DIR` to `data-demo/` (gitignored), so the demo never reads or
writes your real `data/jobs.db`. That makes the demo reproducible on any machine,
even one where you already have your own jobs and an API key — the row-count and
`source=template` assertions always hold. Delete `data-demo/` to reset the demo
to a fresh seeded state. `scripts\demo_walkthrough.py --offline` sends every
request through a dead proxy (`http://127.0.0.1:9`) to prove nothing goes out; it
exits 0 with the same output. A port already in use prints `DEMO PORT BUSY ...`
and exits 1 instead of killing the other process — start a second one with
`demo.cmd --port 8090` and point the walkthrough at it with
`--base-url http://127.0.0.1:8090`.

**No network, no key.** The demo never calls `/api/polish`,
`/api/match-analysis`, `/api/analyze-batch`, `/api/llm/test` or `/api/pipeline`:
those need an API key and would hit the internet. `/api/greeting` is the one AI
surface that degrades locally — without a key it returns
`source=template`, a string built from your profile and the job title. The full
list, with what each endpoint does with and without a key, is in
[`docs/offline-demo.md`](docs/offline-demo.md).

**With a key**, the same UI additionally gets LLM match analysis (a score per
job in the detail modal, plus one-click batch analysis), resume polishing with
diff-before-adopt, and greetings written by the model (`source=llm`). Add the
key under 设置 → AI 模型; it is stored in the local SQLite only. Everything in
the offline walkthrough keeps working unchanged.

## Quick Start: 本机一键演示 / 容器

### 1) Windows 本机（一条命令）

```powershell
setup.bat        :: 首次：建 venv + 装依赖（需联网）
demo.cmd         :: 之后每次：独立 data-demo/ 灌 10 条种子 → 起服务 → 打印 DEMO READY
```

浏览器打开 `http://127.0.0.1:8080` 即为 6 视图 UI（数据看板 / 个人资料 / 岗位市场 / 投递流水线 / 面试日程 / 消息中心）。

![数据看板](demo/media/01-dashboard.png)
![岗位市场](demo/media/02-job-market.png)
![投递流水线](demo/media/03-pipeline.png)
![个人资料](demo/media/04-profile.png)

完整巡览录屏（2 分 48 秒）：[`demo/media/JobForge-demo.mp4`](demo/media/JobForge-demo.mp4)

### 2) 容器（本地起得来 + 健康检查通过）

```powershell
docker compose up --build           # 镜像内跑 API，数据落命名卷，不碰本机 data/
curl.exe http://127.0.0.1:8080/health/ready
docker compose down
```

> 国内拉不到 `docker.io` 时给构建换镜像站基底：
> `docker build --build-arg BASE_IMAGE=docker.1ms.run/library/python:3.11-slim -t jobforge-demo .`

容器是 **API/控制面演示**：它不驱动 Windows Chrome，也不跑原生键鼠抓取通道（该通道仅 Windows 本机可用）。

### 3) 公网发布（≤10 行，**未自动执行**）

```text
1. 服务器装 docker + docker compose 插件
2. 拉本仓，cp .env.example .env（API 演示无需 key；需要鉴权再设 JOBFORGE_API_KEY）
3. docker compose up -d --build
4. 前面挂 Caddy 反代 127.0.0.1:8080，域名自动 HTTPS：
5.   example.com { reverse_proxy 127.0.0.1:8080 }
6. caddy reload；curl https://example.com/health/ready 应为 200
7. 只读演示即可对外；真要接 BOSS 抓取必须回到 Windows 本机，公网容器做不到
```

## Project Layout

```
JobForge-workbench/
├─ src/jobforge/                 # Code: Python package
│  ├─ server.py                  # FastAPI entry point
│  ├─ paths.py                   # Single source of project paths (code and data locations decoupled)
│  ├─ spider.py  fetch_jd.py  fetch_jd_native.py  fetch_gate.py
│  ├─ db.py  llm.py  profile_score.py
│  └─ tools/                     # Subprocess scripts, launched by the server as `python -m jobforge.tools.*`
│     └─ hud.py  messages.py  grab_cookies.py
├─ web/job-workbench.html        # Frontend single page (6 views)
├─ data/                         # Runtime data (not committed): jobs.db, cookies.json, messages.json, gate/throttle files, chrome-profile/
├─ demo/seed/                    # Committed demo dataset (10 jobs + 1 profile, no LLM config) loaded by demo.cmd
├─ tests/                        # pytest regression suite (`pip install -r requirements-dev.txt` first, then `venv\Scripts\python.exe -m pytest tests/`; test counts are not documented here — run them to see)
├─ scripts/verify.py  verify.cmd # One-command verification: dependency preflight + pytest + a real-process HTTP smoke test (see "Verification" below); not imported by product code
├─ scripts/demo_walkthrough.py   # Quick Demo: 5 HTTP steps, stdlib urllib only, exits 1 on any failed assertion
├─ scripts/demo_seed.py  demo_serve.py  # Seed loader + demo entry point behind demo.cmd
├─ docs/                         # architecture.md (information-architecture maps, written in Chinese) + screenshots/
├─ run.bat  demo.cmd  setup.bat  requirements.txt  README.md
```

All data file paths come from `paths.py`; no module derives them from its own `__file__` — moving the code never drags the data along.
The user-data-dir of the CDP-debugged Chrome (holding the BOSS login state) also lives under the data directory: `data/chrome-profile/`.

There is a single vocabulary for application statuses: the frontend `STATUS_META` (kanban columns, the status selector in the detail modal, and the dashboard pipeline all derive from it) and the backend `db.VALID_STATUSES`. The two sets are identical and every status has a reachable write path, pinned by `tests/test_frontend_status_contract.py` — there was once a bug where 6 statuses were declared but the kanban rendered only 4 columns, so `rejected`/`offered` had no way to be set in the UI and 114 jobs in the DB were left with only two values.

Note: `.bat` files must keep CRLF line endings (`.gitattributes` declares `*.bat text eol=crlf`) — under "code-page switch via `chcp` + Chinese comments + bare LF", cmd.exe misparses by byte offset and silently eats the start of the `set "PYTHONPATH=..."` line, showing up as `ModuleNotFoundError: No module named 'jobforge'` at startup.

Manual startup (IDE / command line) requires `src` on `PYTHONPATH`, otherwise `import jobforge` fails:

```
set PYTHONPATH=%CD%\src
venv\Scripts\python.exe -m jobforge.server
```

## Architecture

This table says *what each file does*. For *why they are wired this way* — where information is produced, stored, and read back — see [`docs/architecture.md`](docs/architecture.md) (Chinese; Mermaid diagrams with ASCII fallbacks): process topology, data model, the one-click scraping pipeline, and the frontend information architecture. Its §7 lists the doc-vs-code drift points found while drawing it.

| File | Role |
|---|---|
| `src/jobforge/server.py` | FastAPI entry point, `127.0.0.1:8080` (`--port` can override, useful for debugging a second instance) |
| `src/jobforge/paths.py` | Single source of project paths: `PROJECT_ROOT` / `DATA_DIR` / `WEB_DIR` |
| `src/jobforge/spider.py` / `fetch_jd_native.py` | Job-list and JD-detail scraping (native keyboard/mouse + UIA TextPattern channel) |
| `src/jobforge/fetch_jd.py` | JD fetching entry point (native first, CDP fallback) + JD body cleaning |
| `src/jobforge/tools/hud.py` | Floating progress window (separate process; the three window constraints — topmost + no focus stealing + click-through — are documented in the file-header comment) |
| `src/jobforge/fetch_gate.py` | Cross-process pause/stop gate: state lands in `data/fetch_gate.json`, shared by the server thread and scraping subprocesses |
| `src/jobforge/tools/messages.py` | BOSS message sync (Playwright CDP connects to the 9222 browser and intercepts page responses) |
| `src/jobforge/db.py` | SQLite (WAL): jobs / messages / profile / scrape history |
| `src/jobforge/profile_score.py` | Local rule-based profile scoring engine (13 checks) |
| `src/jobforge/llm.py` | LLM capability layer (OpenAI-compatible chat client + three feature functions: greeting / match analysis / resume polishing) |
| `web/job-workbench.html` | Frontend single page (6 views) |
| `src/jobforge/tools/grab_cookies.py` | Grabs browser login cookies and writes `data/cookies.json` |

## Usage

1. Double-click `setup.bat` to create the venv and install dependencies
2. Double-click `run.bat` to start, then open <http://127.0.0.1:8080> in a browser
3. Open desktop Chrome, log in to zhipin.com, and scraping becomes available (scraping takes over keyboard & mouse for ~8–15 s; message refresh requires the browser opened with the 9222 debug port)
4. Configure an AI model via the ⚙ at the top right to unlock greeting generation / match analysis / resume polishing (works with DeepSeek, Qwen, Zhipu, Ollama, or any OpenAI-compatible service)
5. Prerequisite for batch AI analysis: desktop Chrome is open and logged in to zhipin.com (window not minimized); analysis takes over keyboard & mouse, and 3 consecutive failures trip an automatic circuit breaker. The server has a single-instance guard — a second launch is rejected
6. Scrape progress shows in the floating window (open manually via "🪟 Progress Window" in the top bar; it also auto-opens when a scrape starts):
   - **Pause** only holds at safe points (job boundaries, throttle waits) and never splits a single keyboard/mouse action in half; paused time does not count against throttling, so no re-wait after resume
   - **Stop** takes effect within seconds (it also kills the running scrape subprocess); jobs already scraped and AI analyses already finished are kept
   - The window defaults to the bottom-right corner; drag ⠿ to move it. After a task ends it stays a few seconds to show results and then closes automatically; ✕ closes it immediately

## Service Operations

The desktop app remains the primary Windows workflow. The API can also run as a
single-user demo/control-plane service with structured JSON logs, request IDs,
health probes, optional API-key authentication, and one error envelope:

```powershell
# Public probes
curl.exe http://127.0.0.1:8080/health/live
curl.exe http://127.0.0.1:8080/health/ready

# Optional authentication for /api/*
$env:JOBFORGE_API_KEY = "<set-a-local-secret>"
curl.exe -H "X-API-Key: <set-a-local-secret>" http://127.0.0.1:8080/api/platforms
```

`JOBFORGE_API_KEY` is disabled by default. The current browser UI and floating
HUD do not attach that header, so keep it unset for the normal desktop workflow;
use it for API clients or a future authenticated frontend.

For an isolated API demo, Docker Compose uses a named volume rather than the real
`data/` directory:

```powershell
docker compose up --build
curl.exe http://127.0.0.1:8080/health/ready
docker compose down
```

The container is an API/control-plane demo only. It cannot drive Windows Chrome
or the native keyboard/mouse scraping channel. See
[`docs/engineering-hardening.md`](docs/engineering-hardening.md) for the verified
runtime contract, configuration, tradeoffs, and known limitations.

## Verification

One command runs everything:

```powershell
verify.cmd             # or: venv\Scripts\python.exe scripts\verify.py
verify.cmd --fast      # only the real-process HTTP smoke test (~4s)
verify.cmd --only http # only checks whose name contains "http"
verify.cmd -v          # expand each check's full output
```

What it runs: dependency preflight → `pytest tests/` → a **real-process** HTTP smoke
test that boots `jobforge.server` under uvicorn on a free port and talks to it over
sockets. The smoke test hits `/health/live` and `/health/ready`, then sends real write
requests (`PUT /api/profile`, `POST /api/profile/versions`, `PATCH /api/jobs/...`)
and asserts persisted rows by opening the temporary SQLite file separately — it never
trusts the HTTP response body to prove a write happened. It also checks the index page
body and the 422/404 error envelopes.

Scope, stated plainly: `pytest tests/` mostly calls route functions directly with the
DB mocked, so it locks logic branches but does **not** cover real HTTP. The HTTP smoke
test covers one write path per subsystem, not every endpoint — scraping, LLM calls and
the native Windows channel are out of its reach by design.

Exit codes: `0` all passed, `1` something failed (the failing check is named with the
original error), `2` inconclusive — missing dependencies or the server could not boot,
so nothing was proven (never reported as a pass). The smoke test always points the DB
at a temp file; it never touches `data/jobs.db`.

## Privacy

`data/` (`jobs.db`, `messages.json`, `cookies.json`, `fetch_gate.json`, `hud_pos.json`, etc.) and the browser profile (`chrome-profile/`, canonical location `data/chrome-profile`) are excluded via `.gitignore` and never committed.
