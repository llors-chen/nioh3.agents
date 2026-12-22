# `nioh/knowledge/bonuses.py` 变更记录

## 版本 0.7.1 · 2026-12-22

新增“追击和近身刺击伤害”“刺击伤害”两个直接百分比目标（共十七类）；追击与近身刺击不再被“刺击伤害”子串误当作条件效果。

验证方式为 `scripts/dev/run.ps1 test knowledge`、`scripts/dev/run.ps1 test retrieval` 与本机 102 组试算核对。

## 版本 0.7.0 · 2026-12-22

新增套装与恩宠效果解析：只统计完整属性名后的正向数值，排除条件括号、吸取体力、精力伤害和评级；直接百分比（含幻术伤害等十五类目标）与威力等点数分开，合并同名同单位合计，并标注大黑天七件忍术威力在中文 Wiki 与 GameWith 的差异。

验证方式为 `scripts/dev/run.ps1 test knowledge`、`scripts/dev/run.ps1 test retrieval` 与本机目录核对。
