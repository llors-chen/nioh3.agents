# `uv.lock`

- **职责**　更新项目锁定版本至 0.8.0，加入 `mcp` 1.30.0 及其传递依赖（httpx、Starlette、Uvicorn、sse-starlette 等），保持既有依赖解析不变
- **调用**　由 uv sync --locked 读取
- **输入**　pyproject.toml 约束
- **输出**　固定的依赖解析结果
- **权限**　仅在更新依赖时由 uv 改写
- **验证**　uv lock --check --offline
