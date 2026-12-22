# `nioh/knowledge/bonuses.py`

- **职责**　从固定词条合计与已激活的套装、恩宠门槛效果中只提取明确列名的正向数值，覆盖含幻术、刺击与追击/近身刺击在内的十七类直接百分比目标并区分忍术威力等点数，合并同名同单位合计并标注大黑天七件数值的来源差异
- **调用**　combined、tier_values、percent、discrepancy，由 Loadout、builds 与 evidence 调用
- **输入**　固定词条合计行、已激活的套装或恩宠门槛文本、恩宠原文
- **输出**　含来源位置的同名合计行、点名属性与十进制数值、来源差异说明
- **权限**　仅处理内存数据，不读写文件
- **验证**　scripts/dev/run.ps1 test knowledge；scripts/dev/run.ps1 test retrieval
