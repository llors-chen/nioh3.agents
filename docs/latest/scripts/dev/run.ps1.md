# `scripts/dev/run.ps1`

- **职责**　统一创建开发环境、运行采集、web 服务、MCP 服务（stdio / 本地 HTTP）、分模块测试、检查和打包
- **调用**　./scripts/dev/run.ps1 <动作> [模块]
- **输入**　setup、sync、serve、mcp、mcp-http、test、check 或 package；test 模块为 knowledge、retrieval、web、mcp 或 all
- **输出**　检查状态、服务或交付包
- **权限**　设置项目临时目录，拒绝主要输出目录的重解析点
- **验证**　分别执行 setup、test knowledge、check 与 package
