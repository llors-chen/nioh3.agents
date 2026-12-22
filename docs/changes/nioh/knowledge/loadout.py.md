# `nioh/knowledge/loadout.py` 变更记录

## 版本 0.7.0 · 2026-12-22

完善恩宠与固定套装试算：同一件装备不能同时计固定套装和恩宠；分组输出实穿位置、类型（恩宠或固定套装）、缺件数；新增含已激活直接加成的 `combined` 合计与恩宠图鉴 `graceInfo`；返回逐槽 `grace` 标记。

验证方式为 `scripts/dev/run.ps1 test knowledge`、`scripts/dev/run.ps1 test retrieval`。

## 版本 0.5.0 · 2026-12-22

为十槽配装提供锁定行、校正候选与三种资料状态，汇总有效属性并独立计算套装减免。

验证方式为 `scripts/dev/run.ps1 test knowledge`。

## 版本 0.4.0 · 2026-12-22

按位置筛选候选和验证实测词条，支持未命名装备、套装减免和同名数值合计。

验证方式为 scripts/dev/run.ps1 test knowledge。

## 版本 0.3.0 · 2026-12-22

按十个位置校验装备，区分主副武器并试算恩宠与套装件数，按武器种类和部位筛选词条。

验证方式为 scripts/dev/run.ps1 test knowledge。
