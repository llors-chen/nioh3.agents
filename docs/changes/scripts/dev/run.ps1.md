# `scripts/dev/run.ps1` 变更记录

## 版本 0.8.0 · 2026-12-23

新增 `mcp`（stdio）与 `mcp-http`（127.0.0.1:8740，Streamable HTTP）动作，`test` 增加 `mcp` 模块。`run.ps1 mcp` 可用于个人 Agent 的 stdio 启动。

验证方式为 `scripts/dev/run.ps1 test mcp`（8 项通过）与 `run.ps1 mcp` / `mcp-http` 实际启动。

## 版本 0.1.0 · 2026-12-22

首次纳入项目。统一创建开发环境、运行采集、服务、分模块测试、检查和打包。

验证方式为 分别执行 setup、test knowledge、check 与 package。
