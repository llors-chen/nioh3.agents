# `scripts/ci/docs.py`

- **职责**　核对分级路径、文档字段与项目及文件日志；CI 比较基准提交。检查私有模型文件、疑似凭据和模型模板文档，错误信息不显示密钥
- **调用**　python scripts/ci/docs.py
- **输入**　Git 文件列表、可选 DOCS_BASE
- **输出**　缺失清单或通过信息
- **权限**　只读仓库与文档
- **验证**　scripts/dev/run.ps1 check
