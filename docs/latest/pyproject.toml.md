# `pyproject.toml`

- **职责**　声明 0.4.0 及本机识别、图片处理、简繁转换和近似匹配依赖
- **调用**　uv sync --locked
- **输入**　Python 3.11 至 3.13 与锁文件
- **输出**　项目虚拟环境
- **权限**　安装时只写项目缓存和 .venv
- **验证**　scripts/dev/run.ps1 setup
