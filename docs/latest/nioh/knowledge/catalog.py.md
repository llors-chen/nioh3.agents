# `nioh/knowledge/catalog.py`

- **职责**　按固定修订读取静态词条与装备目录，按风格匹配 Wiki，拆分五个防具位置、套装成员和适用标签
- **调用**　fetch_catalog() 与 build_catalog(tables, wiki)
- **输入**　署名为神烦～的 v2.21 六个 JSON 表及 Wiki 记录
- **输出**　单件、套装和词条的图谱记录，未核实名称不补值
- **权限**　只访问固定 GitHub 公开 JSON，缓存限 data 目录，禁止加载外部脚本
- **验证**　scripts/dev/run.ps1 test knowledge
