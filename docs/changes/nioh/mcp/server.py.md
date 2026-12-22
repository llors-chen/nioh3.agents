# `nioh/mcp/server.py` 变更记录

## 版本 0.8.0 · 2026-12-23

首次加入：FastMCP 服务，10 个工具（含结构化返回）、6 个固定资源、1 个模板资源与 3 个提示词；instructions 说明本地优先、只读与隐私边界；资源模板对 URL 编码的中文参数解码。

验证方式为 `tests/mcp/test_server.py` 3 项（内存协议、stdio 子进程、Streamable HTTP 子进程）与官方 MCP 客户端冒烟。
