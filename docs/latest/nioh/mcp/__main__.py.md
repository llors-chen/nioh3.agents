# `nioh/mcp/__main__.py`

- **职责**　提供 `python -m nioh.mcp` 启动入口：默认 stdio；`--http` 时用 Streamable HTTP 绑定 127.0.0.1（默认端口 8740）；`--offline` 不加载 DeepSeek；`--data` 可指定本地知识快照（测试或自定义快照）；加载快照并创建 MCP 服务器
- **调用**　`.venv\Scripts\python.exe -m nioh.mcp`、`python -m nioh.mcp --http --port 8740 --offline`、`scripts/dev/run.ps1 mcp`、`scripts/dev/run.ps1 mcp-http`
- **输入**　命令行参数、本地知识快照；stdio 为 MCP JSON-RPC；HTTP 为回环端口请求
- **输出**　MCP 协议消息（stdio 到 stdout，日志到 stderr）或本地 HTTP 服务
- **权限**　只读知识快照；stdio 不监听网络；HTTP 只绑定 127.0.0.1；不写配装、存档或词条表
- **验证**　`tests/mcp/test_server.py` 的 stdio 与 Streamable HTTP 子进程用例
