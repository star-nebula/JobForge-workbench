# AGENTS.md — JobForge Workbench 项目指引

本地单机求职工作台：简历 → 关键词 → BOSS 直聘抓岗 → AI 匹配分析 → 投递看板。
状态权威是仓库本身（`git log`、`verify.cmd`、`docs/`）；本文件只写「进来先看什么、怎么跑、哪里会踩坑」。
项目台账与决策背景在作者本机的知识库中维护，不在本仓库内；仓库内的决策正本是 `docs/decisions.md`。

## 平台约束

- **Windows 10/11 only**。抓岗走 Windows UI Automation（pywinauto / UIA TextPattern）+ 键鼠自动化（pyautogui / pygetwindow），macOS/Linux 跑不了抓岗。
- Python 3.10+，桌面版 Chrome。
- 服务本身能起：`src/jobforge/spider.py:31` 用 `_LazyNativeModule()` 懒加载原生通道，真正 `import pyautogui / pygetwindow / pywinauto` 在 `src/jobforge/fetch_jd_native.py:42-45`，只有走到抓岗才触发。

## 三条命令跑通演示

```
setup.bat                                        :: venv + pip install -r requirements.txt（这一步需联网）
demo.cmd                                         :: 库空则灌 seed，起服务，打印 DEMO READY
venv\Scripts\python.exe scripts\demo_walkthrough.py
```

预期输出逐字见 `README.md` 的 `## Quick Demo`；每个端点在有/无 Key 下的行为见 `docs/offline-demo.md`。
要点：演示不碰需要 Key 的端点；`/api/greeting` 无 Key 降级为 `source=template`；`scripts\demo_walkthrough.py --offline` 走死代理（`127.0.0.1:9`）证明全程不出网。

## 验证

```
verify.cmd            :: 依赖预检 + pytest + 真进程 HTTP 冒烟
verify.cmd --fast     :: 只跑 HTTP 冒烟
verify.cmd -v         :: 展开输出
```

退出码 0 = 全绿；失败项会点名检查名与原始报错。

## 实现约定

改代码前先读本节；违反任一条必须在 PR/任务单里写明理由并等 owner 拍板，不许自行破例。

**技术栈与版本**
- Python 3.10+（容器基底 `python:3.11-slim`），Windows 10/11 本机；Web 用 FastAPI + uvicorn，DB 是 stdlib `sqlite3`（WAL）。
- 运行时依赖只写在 `requirements.txt`（`>=` 下限）；容器固定版本在 `requirements-api.txt`（`==` 钉死）。开发依赖 `requirements-dev.txt`，以 `-r requirements.txt` 起头。
- **新增第三方依赖必须先报 owner 批**，并同步更新 `requirements*.txt` 与 `scripts/verify.py` 的 `REQUIRED_MODULES` 预检（若属启动必需）。能用标准库就不引包。

**目录与命名**
- 代码只在 `src/jobforge/`（包内），脚本类子进程放 `src/jobforge/tools/`，以 `python -m jobforge.tools.*` 启动。
- **数据文件路径一律从 `paths.py` 取**（`PROJECT_ROOT` / `DATA_DIR` / `WEB_DIR` / `paths.data(...)`），任何模块不得用 `__file__` 自己往上推算路径。`server.py:58` 的 `sys.path.insert` 是唯一的例外（启动引导）。
- 模块/函数 `snake_case`，类 `PascalCase`，常量 `UPPER_SNAKE`。公开函数写 docstring（中文，说明「做什么 + 为什么这样」）；模块头用 docstring 交代该文件职责。
- 状态枚举只有一个真源：`src/jobforge/db.py` 的 `VALID_STATUSES`，前端 `web/job-workbench.html` 的 `STATUS_META` 必须同步，由 `tests/test_frontend_status_contract.py` 钉住。

**错误处理与日志**
- 路由错误用 `HTTPException(status_code=..., detail=中文说明)`；4xx/404 语义明确，不吞异常。降级型接口（如无 Key 的 AI 端点）返回 `{"ok": false, "error": "..."}` 结构化体，不抛裸异常给前端。
- 日志走 `logging.getLogger("jobforge.*")`，由 `observability.py` 统一配置（支持 json / 文本两种格式）。**禁止记录请求体、API Key、Cookie、密码等敏感内容**。
- 外部调用（子进程、CDP、LLM）必须有超时；子进程输出统一 `encoding="utf-8", errors="replace"`（Windows 默认 gbk 会让中文日志中途炸掉）。

**测试写法**
- pytest；`tests/conftest.py` 的 `isolated_db` / `isolated_gate` 是 autouse fixture，每个测试独享 tmp 库与 tmp 闸门文件——**任何测试不得读写真实 `data/jobs.db` 或 `data/fetch_gate.json`**。
- 新增行为要有对应用例；修 bug 优先补一条能复现的回归用例。测试通过 `tests/conftest.py` 的 `sys.path.insert` 直接 `import jobforge`，不依赖先设 `PYTHONPATH`。
- 验证入口唯一：`verify.cmd`（→ `scripts/verify.py`）。`pytest tests/` 多数直接调路由函数并 mock DB，锁逻辑分支但不覆盖真实 HTTP；真实 HTTP 只由 `scripts/verify_checks/http_smoke.py` 覆盖一条写路径/子系统。别把 pytest 绿当成 HTTP 也绿。
- **验收前工作树必须干净**：交给验收官跑 L2 真机验收前，先自查 `git status --porcelain` 为空；不为空就提交或 `git stash` 后再验。工作树不干净的验收无效——未提交改动会让验收的到底是哪个版本变得不可判定。

**禁用手法**
- 不跳过/删除/放宽测试来让 `verify.cmd` 变绿（`pytest.skip`、`-k` 排除、改断言）；不许 `--no-test` 之类绕过 gate。
- 不擅自改 gate 阈值、不改 `scripts/verify.py` 的判据来迁就改动。
- `.bat` / `.cmd` 必须 CRLF（`.gitattributes` 已声明 `*.bat text eol=crlf` / `*.cmd text eol=crlf`），别用编辑器改成 LF。
- 不提交 `data/`、`data-demo/`、`cookies.json`、`_server.log`、`_smoke_server.log`、`venv/`、`.env*`。
- 不在仓根或 `E:\Projects` 根放散落脚本；一次性探针写 `%TEMP%`，用完即删。

## 目录

| 路径 | 说明 |
| --- | --- |
| `src/jobforge/server.py` | FastAPI 入口，默认 `127.0.0.1:8080`（`--port` 可改） |
| `src/jobforge/paths.py` | 路径唯一来源：`PROJECT_ROOT` / `DATA_DIR` / `WEB_DIR` |
| `src/jobforge/spider.py` `fetch_jd.py` `fetch_jd_native.py` | 岗位列表与 JD 详情抓取（原生通道优先，CDP 兜底） |
| `src/jobforge/db.py` | SQLite 访问；`VALID_STATUSES` 在此定义 |
| `src/jobforge/llm.py` `profile_score.py` | LLM 调用与本地规则评分 |
| `web/job-workbench.html` | 前端单页（6 个视图），状态枚举 `STATUS_META` |
| `demo/seed/` | 入库的演示数据（10 条岗位覆盖 6 状态 + 1 份 profile） |
| `data/` | 运行时数据，**整目录被忽略**，不入库 |
| `scripts/verify.py` `scripts/demo_walkthrough.py` | 验证入口与演示脚本，均不进产品路径 |
| `docs/architecture.md` `docs/decisions.md` | 架构与决策正本（中文） |

## 硬坑（都实测过）

1. `.bat` 必须 CRLF（`.gitattributes` 已声明 `*.bat text eol=crlf`）。用 LF 时 cmd.exe 在「`chcp` + 中文注释」下按字节错位，会吞掉 `set "PYTHONPATH=..."` 行首，报 `ModuleNotFoundError: No module named 'jobforge'`。
2. 手工启动必须先 `set PYTHONPATH=%CD%\src`，否则 `import jobforge` 失败。
3. `data/` 整个目录被 ignore，干净 clone 的界面是空壳。演示数据放在 `demo/seed/`（入库），由 `demo.cmd` 灌入。
4. `demo.cmd` 幂等：`data/jobs.db` 非空就不覆盖。所以 walkthrough 的行数与 `source=template` 断言只对全新库成立；拿自己的真实库跑会按设计失败（`DEMO FAIL /api/jobs returned N rows, seed has 10`）——这同时证明它读的是真库，不是常量回显。
5. 端口被占时打印 `DEMO PORT BUSY ...` 并 exit 1，不会杀别的进程；换 `demo.cmd --port 8090` + `--base-url http://127.0.0.1:8090`。
6. API Key 只存本地 SQLite（设置页录入），`.env` 被忽略，不入库。

## 改前端状态枚举时

`web/job-workbench.html` 的 `STATUS_META` 与 `src/jobforge/db.py:24` 的 `VALID_STATUSES` 必须同时改；`tests/test_frontend_status_contract.py` 会钉住两边一致（历史上出过 6 个状态只渲染 4 列的问题）。

## 当前状态（截至 2026-12-02）

- 本地 HEAD `80f2648`（`docs(agents): 补「实现约定」一节`），父 `6ee8a6b`；**已推送到 `origin/main`**（远端同为 `80f2648`）。
- 验证：`verify.cmd` 4 项全绿 / 223 passed / 约 29s / EXIT=0（依赖预检 + pytest + 真进程 HTTP 冒烟）。
- L2 真机验收（2026-12-02）通过：`demo.cmd --port 8094` 出 DEMO READY、`/health/ready` 200、`/api/jobs` 10 岗、看板累计 10 / 已投 1 / 面试 1、`/api/nope` 404、polish 无 Key 返 `{"ok":false,...}` 而非报错、坏 JSON 422。
- 此前记录的已知未做（2026-11-26 记录，2026-12-02 未逐条复核）：JD 失败台账（`jd_attempts` / `last_jd_error`，当前 `src/` 中未检索到实现）；「缺 JD」按期望城市内/异地拆两支队列；原生通道偶发 `about:blank`（代码已能检测并抛 `NativeError`，根因未复现）。

## 边界

- 不提交 `data/`、`cookies.json`、`_server.log`、`venv/`。
- 抓岗依赖本机 BOSS 登录态（`data/chrome-profile/`），是不可移植能力，别当演示卖点。
- 文档与代码冲突时以代码和 `verify.cmd` 输出为准，并顺手修文档。
