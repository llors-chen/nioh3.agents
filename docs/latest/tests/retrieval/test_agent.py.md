# `tests/retrieval/test_agent.py`

- **职责**　验证配装目标、过滤边界、自由生成、超时与异常引用回退、截断响应和诊断隔离
- **调用**　scripts/dev/run.ps1 test retrieval
- **输入**　合成目录、模拟模型和临时数据库
- **输出**　pytest 报告
- **权限**　不使用真实密钥和外网，仅在项目测试临时目录写入
- **验证**　scripts/dev/run.ps1 test retrieval
