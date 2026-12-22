# `nioh/knowledge/loadout.py`

- **职责**　为十槽配装提供锁定行、校正候选与三种资料状态；校验固定套装与恩宠不能同时落在同一件装备，按组统计实穿件数、位置、类型、已激活门槛与缺件数，单独计算八尺琼勾玉减免并输出单件合计和含已激活直接加成的合并合计
- **调用**　Loadout.suggest、find、evaluate、options
- **输入**　当前风格、位置选择（含可选 grace）、属性目录与快照文档
- **输出**　名称与词条候选、固定行、参考或校正后的属性合计、恩宠图鉴信息、分组门槛与合计
- **权限**　仅处理内存数据
- **验证**　scripts/dev/run.ps1 test knowledge；scripts/dev/run.ps1 test retrieval
