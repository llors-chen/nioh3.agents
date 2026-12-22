# `nioh/knowledge/catalog.py`

- **职责**　在十槽目录中按风格、部位和名称关联固定效果，补充饰品、头盔、武器异名与防具逐件映射，生成图谱边与出处
- **调用**　fetch_catalog() 与 build_catalog(tables, wiki)
- **输入**　署名为神烦～的 v2.21 六个 JSON 表及 Wiki 记录
- **输出**　单件、套装和词条的图谱记录，未核实名称不补值
- **权限**　只访问固定 GitHub 公开 JSON，缓存限 data 目录，禁止加载外部脚本
- **验证**　scripts/dev/run.ps1 test knowledge
