# `nioh/knowledge/loadout.py`

- **职责**　按位置筛选候选和验证实测词条，支持未命名装备、套装减免和同名数值合计
- **调用**　Loadout.suggest、find、evaluate
- **输入**　当前风格、位置选择、属性目录
- **输出**　名称与词条候选、部位验证、实测合计、套装与减免状态
- **权限**　仅处理内存数据
- **验证**　scripts/dev/run.ps1 test knowledge
