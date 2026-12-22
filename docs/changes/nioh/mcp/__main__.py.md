# `nioh/mcp/__main__.py` 变更记录

## 版本 0.8.0 · 2026-12-23

首次加入：`python -m nioh.mcp` 默认 stdio；支持 `--http`（127.0.0.1:8740）、`--offline`、`--data` 本地快照。

验证方式为 `tests/mcp/test_server.py` 的 stdio 与 Streamable HTTP 子进程用例。
