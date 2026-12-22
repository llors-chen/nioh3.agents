# `nioh/retrieval/chain.py` 变更记录

## 版本 0.2.0 · 2026-12-22

结合近期主体检索，按字段摘答或调用 DeepSeek，过滤疑似敏感回答。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.1.0 · 2026-12-22

首次纳入项目。串联 LangChain 检索与回答，有证据时默认摘答，设置模型名后启用本机生成。

验证方式为 scripts/dev/run.ps1 test retrieval。
