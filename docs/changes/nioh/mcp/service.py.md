# `nioh/mcp/service.py` 变更记录

## 版本 0.8.0 · 2026-12-23

首次加入：将本地问答链、知识检索、装备/词条/套装/恩宠查询、配装试算、十槽复核、OCR/匹配与图谱封装成只读 `KnowledgeService`；校验参数与 base64 图片，联网默认关闭，`--offline` 可禁用模型。

验证方式为 `tests/mcp/test_service.py` 5 项；真实快照的配装/检索与真实 OCR 冒烟。
