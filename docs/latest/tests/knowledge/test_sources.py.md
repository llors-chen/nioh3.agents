# `tests/knowledge/test_sources.py`

- **职责**　验证路径边界、硬链接、目录扫描、解析、图谱及失败时保留快照
- **调用**　scripts/dev/run.ps1 test knowledge
- **输入**　合成的目录和 HTML
- **输出**　pytest 用例报告
- **权限**　只写项目临时夹具，不访问真实游戏或 Wiki
- **验证**　8 个用例通过
