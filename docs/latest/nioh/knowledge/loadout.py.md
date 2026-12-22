# `nioh/knowledge/loadout.py`

- **职责**　为十槽配装提供锁定行、校正候选与三种资料状态，汇总有效属性并独立计算套装减免
- **调用**　Loadout.suggest、find、evaluate
- **输入**　当前风格、位置选择、属性目录
- **输出**　名称与词条候选、固定行、参考或校正后的属性合计、套装与减免状态
- **权限**　仅处理内存数据
- **验证**　scripts/dev/run.ps1 test knowledge
