# `nioh/knowledge/rolls.py`

- **职责**　解析目录标记、数值区间、百分比和等级，做简繁与近似匹配并校验部位
- **调用**　RollBook.match、checked 和 summarize
- **输入**　来源记录、槽位、OCR 文字及用户确认值
- **输出**　最多五条候选、数值校验与同名同单位合计
- **权限**　内存运行，不访问存档或外部接口
- **验证**　scripts/dev/run.ps1 test knowledge
