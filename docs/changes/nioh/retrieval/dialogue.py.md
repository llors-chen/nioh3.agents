# `nioh/retrieval/dialogue.py` 变更记录

## 版本 0.3.0 · 2026-12-22

用 SQLite 持久化本机问答，恢复限长上下文并按同主题召回旧轮次。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.2.0 · 2026-12-22

维护限时内存上下文，结合上一主体处理追问，标记本机内容。

验证方式为 scripts/dev/run.ps1 test retrieval。
