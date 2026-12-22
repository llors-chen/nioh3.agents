# `tests/retrieval/test_chain.py`

- **职责**　对照集合验证跳表求交，检查筛选、无结果、模拟生成与失败回退
- **调用**　scripts/dev/run.ps1 test retrieval
- **输入**　随机编号集合与模拟文档
- **输出**　pytest 用例报告
- **权限**　内存运行，模型接口替身不联网
- **验证**　2 个用例通过
