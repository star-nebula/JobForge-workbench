# Offline demo: which endpoints need an API key

`demo.cmd` + `scripts/demo_walkthrough.py` are designed to run with **no LLM
config** (`app_settings` empty) and **no network**. This page lists every
endpoint the demo does *not* touch, and why.

## Endpoints the demo calls (no key, no network)

| Endpoint | What it does offline |
| --- | --- |
| `GET /health/live` | Liveness probe; returns `{"status": "ok", ...}`. |
| `PUT /api/profile` | Writes the seeded profile into local SQLite. |
| `GET /api/profile` | Reads it back (the walkthrough asserts on this body). |
| `GET /api/profile/score` | Pure local rule scoring (`src/jobforge/profile_score.py`); never calls out. |
| `GET /api/jobs?all_cities=true` | Reads seeded rows from local SQLite. `all_cities=true` skips the profile-city filter. |
| `POST /api/greeting` | `llm.greeting()` returns `{"source": "template"}` when no LLM config exists — a local string template, no network. |
| `GET /` | Serves `web/job-workbench.html` (the 6-view single page). |

## Endpoints that need an API key (the demo must not call them)

| Endpoint | Behaviour without a key | Behaviour with a key |
| --- | --- | --- |
| `POST /api/greeting` | Falls back to the local template (`source=template`). | Calls the configured model (`source=llm`). |
| `POST /api/polish` | Returns `{"ok": false, "error": "尚未配置 AI 模型..."}`; no network. | Sends the resume text to the model, returns a diff. |
| `POST /api/match-analysis` | Returns `{"ok": false, "error": "尚未配置 AI 模型..."}`; no network. | LLM scores the JD against the profile. |
| `POST /api/analyze-batch` | Returns `{"ok": false, ...}`; no network. | Background batch of JD fetch + LLM analysis. |
| `POST /api/llm/test` | `400` (needs `id`/`config`), or fails at the outbound call. | Sends a ping prompt to the model. |
| `PUT /api/llm/configs` | Writes the config into local SQLite (no network by itself). | — |
| `POST /api/pipeline` | Returns `{"ok": false, ...}`: needs `resume_text` + a config + native channel. | One-click scrape → analyze → greeting. |
| `POST /api/crawl`, `POST /api/resume/extract` | Drive desktop Chrome / parse a local file; not part of the offline demo. | — |

Config lives in the local SQLite `app_settings` table (id=1) under the `llm`
key; keys are stored only on this machine. `demo/seed/` deliberately contains
no `app_settings` row, so a freshly seeded demo DB is always in "no key" mode.
