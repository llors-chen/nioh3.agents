# `uv.lock`

- **职责**　固定 0.4.0 的 OCR、图像及模糊检索依赖
- **调用**　由 uv sync --locked 读取
- **输入**　pyproject.toml 约束
- **输出**　固定的依赖解析结果
- **权限**　仅在更新依赖时由 uv 改写
- **验证**　uv lock --check
