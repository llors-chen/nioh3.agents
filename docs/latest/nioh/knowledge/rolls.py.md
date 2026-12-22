# `nioh/knowledge/rolls.py`

- **职责**　解析固定词条并绑定装备编号，按名称、部位、符号和单位校验修正值，过滤同名重复，生成旧记录转换表
- **调用**　RollBook.match、checked 和 summarize
- **输入**　来源记录、槽位、OCR 文字及用户确认值
- **输出**　最多五条候选、固定行与附加行、数值校验和按单位合计
- **权限**　内存运行，不访问存档或外部接口
- **验证**　scripts/dev/run.ps1 test knowledge
