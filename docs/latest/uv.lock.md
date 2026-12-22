# `uv.lock`

- **职责**　固定不同平台和解释器下的依赖版本与来源
- **调用**　由 uv sync --locked 读取
- **输入**　pyproject.toml 约束
- **输出**　固定的依赖解析结果
- **权限**　仅在更新依赖时由 uv 改写
- **验证**　uv lock --check
