# `nioh/mcp/__init__.py`

- **职责**　导出 MCP 服务入口 `create_server` 与本地能力层 `KnowledgeService`
- **调用**　`from nioh.mcp import create_server, KnowledgeService`
- **输入**　无
- **输出**　可复用的服务与知识服务类
- **权限**　仅导入本地模块
- **验证**　`scripts/dev/run.ps1 test mcp`
