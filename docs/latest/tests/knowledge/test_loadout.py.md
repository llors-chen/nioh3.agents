# `tests/knowledge/test_loadout.py`

- **职责**　验证部件拆分、十槽约束、主副区别、套装阈值和适用标签
- **调用**　scripts/dev/run.ps1 test knowledge
- **输入**　合成 Wiki 及静态目录
- **输出**　部位、词条和计数的断言结果
- **权限**　纯内存测试，不读取真实目录
- **验证**　3 个配装测试通过
