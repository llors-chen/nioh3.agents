# `pyproject.toml`

- **职责**　声明运行依赖、开发工具与测试入口。项目版本更新为 0.2.0
- **调用**　uv sync --locked
- **输入**　Python 3.11 至 3.13 与锁文件
- **输出**　项目虚拟环境
- **权限**　安装时只写项目缓存和 .venv
- **验证**　scripts/dev/run.ps1 setup
