# `uv.lock`

- **职责**　锁定项目版本 0.3.0，保持运行依赖不变
- **调用**　由 uv sync --locked 读取
- **输入**　pyproject.toml 约束
- **输出**　固定的依赖解析结果
- **权限**　仅在更新依赖时由 uv 改写
- **验证**　uv lock --check
