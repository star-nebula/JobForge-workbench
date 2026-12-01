# 验收证据 · JobForge-workbench 求职作品集「一键演示 + 公网可访问」

日期：2026-12-01。任务来源：总幕僚作品集演示单（五项验收）。
口径：不真发布公网、不 push（交守器）；容器均为本地实测。

- 在线演示：https://star-nebula.github.io/JobForge-workbench/

## 五项验收

1. 一条命令起：`demo.cmd`，数据隔离到 `data-demo/`（`JOBFORGE_DATA_DIR`），不污染真实 `data/jobs.db`。
2. 主流程可点通：`scripts/demo_walkthrough.py --offline` 5/5 通过——health ok / 资料写入 ok（skills=8）/ score=100 / jobs=10（覆盖 6 个状态）/ 模板打招呼，RC=0。
3. 失败路径：缺依赖或端口占用时输出人话错误，不静默。
4. 物料：`demo/media/` 4 张截图 + `JobForge-demo.mp4`(2:48)；README Quick Start。
5. 容器：

```bash
docker build --build-arg BASE_IMAGE=docker.1ms.run/library/python:3.11-slim -t jobforge-demo .
docker run -d --name jf-test -p 18080:8080 jobforge-demo
# docker inspect 显示 healthy；curl 127.0.0.1:18080/health/ready -> 200
```

注：默认 `docker.io` 基底在墙内不可达，README 已注明可换镜像站基底。

## 其它

- 相关提交：`7c63c08`（代码+文档）、`ec5a07d`（物料）、`ea31818`（Pages 入口）、`27b155c`（.nojekyll + README 链接）。
- 页面：`docs/index.html`（定位 / 内联 SVG 架构图 / 4 截图 / 录屏 / 技术栈 / 本机三行，零外部 CDN）。
