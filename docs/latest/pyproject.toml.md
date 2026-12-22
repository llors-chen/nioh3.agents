# `pyproject.toml`

- **职责**　声明项目 0.8.0，保留检索、图像、开发与测试依赖，并新增官方 `mcp` SDK（含 Starlette/Uvicorn 等 Streamable HTTP 传递依赖）
- **调用**　uv sync --locked
- **输入**　Python 3.11 至 3.13 与锁文件
- **输出**　项目虚拟环境
- **权限**　安装时只写项目缓存和 .venv
- **验证**　scripts/dev/run.ps1 setup；uv lock --check --offline
