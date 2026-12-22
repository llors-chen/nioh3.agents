# `nioh/retrieval/routing.py` 变更记录

## 版本 0.7.2 · 2026-12-22

新增模型意图路由模块：三个固定工具（配装试算、增伤依据、自由回答）、随系统提示词发送的工具说明、严格的目标/流派/工具校验；解析失败返回 None，由现有规则解析继续，避免模型异常影响可用性。

验证方式为 `scripts/dev/run.ps1 test retrieval` 与真实 DeepSeek 路由调用（HTTP 200）。
