# `tests/mcp/test_server.py`

- **职责**　用官方 MCP Python SDK 客户端验证协议：initialize 指令、10 个工具与 schema、工具调用/结构化返回/错误、6 个资源与 1 个模板资源、3 个提示词；通过子进程验证 stdio 与 Streamable HTTP 两种传输，并验证 `--offline --data` 启动方式
- **调用**　`scripts/dev/run.ps1 test mcp`
- **输入**　合成快照临时文件、`sys.executable`、回环端口与官方 MCP 客户端
- **输出**　pytest 报告
- **权限**　只启停本测试子进程、只用回环端口与临时目录；子进程 `--offline`；不访问外网或真实密钥
- **验证**　`tests/mcp/test_server.py`（3 项通过，含 stdio/HTTP 子进程）
