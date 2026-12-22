# `nioh/knowledge/graph.py`

- **职责**　按起点、关系和终点去重，保留第一个出处并查询邻接关系。支持按属性关系名查找并优先显示对应装备主体
- **调用**　Graph(docs).lookup(query)
- **输入**　资料列表、节点关键词
- **输出**　按精确匹配优先的最多 30 条关系
- **权限**　只读内存
- **验证**　scripts/dev/run.ps1 test knowledge
