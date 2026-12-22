# `nioh/retrieval/profile.py` 变更记录

## 版本 0.9.0 · 2026-12-23

首次加入：本机 `ProfileStore`、偏好/上次配装、命令解析与“老样子”复用、习惯与路由统计、反馈汇总、本机建议；`apply_preferences`/`build_recall_question` 供 chain 使用；仅本机持久化，不发送外部。

验证方式为 `tests/retrieval/test_profile.py` 6 项与真实页面冒烟。
