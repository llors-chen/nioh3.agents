# `tests/retrieval/test_models.py`

- **职责**　验证模拟认证请求、敏感信息过滤、网络异常、模板回退和会话过期
- **调用**　scripts/dev/run.ps1 test retrieval
- **输入**　临时配置、伪造响应与时钟
- **输出**　pytest 测试结果
- **权限**　不访问外部服务，不读取用户密钥
- **验证**　5 个模型与会话测试通过
