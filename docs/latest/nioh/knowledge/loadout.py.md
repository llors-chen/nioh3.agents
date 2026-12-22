# `nioh/knowledge/loadout.py`

- **职责**　按十个位置校验装备，区分主副武器并试算恩宠与套装件数，按武器种类和部位筛选词条
- **调用**　Loadout(docs).evaluate(style, choices) 与 find(tag, query)
- **输入**　当前风格、位置选择、属性目录
- **输出**　部件生效状态、件数、需求减免和阈值效果
- **权限**　仅处理内存数据
- **验证**　scripts/dev/run.ps1 test knowledge
