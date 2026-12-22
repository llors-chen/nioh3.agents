# `tests/retrieval/test_models.py`

- **职责**　模拟高强度请求，验证跨进程重开数据库、删除与推理内容隔离
- **调用**　scripts/dev/run.ps1 test retrieval
- **输入**　临时配置、伪造响应与时钟
- **输出**　pytest 测试结果
- **权限**　不访问外部服务，不读取用户密钥
- **验证**　5 个模型与会话测试通过
