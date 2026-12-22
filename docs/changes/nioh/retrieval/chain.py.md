# `nioh/retrieval/chain.py` 变更记录

## 版本 0.6.0 · 2026-12-22

协调历史、检索与单次修正、配装试算及模型路由。校验引文，保留本机回退文本并逐步记录耗时。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.5.0 · 2026-12-22

用标题、属性列表及来源编号组织装备与词条回答，保留套装及单件属性的不确定性。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.4.0 · 2026-12-22

识别显式词条匹配问题，展示相似度、部位与数值范围提示。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.3.0 · 2026-12-22

按装备、部位和件数生成摘答，返回可核查依据，去除内部推理。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.2.0 · 2026-12-22

结合近期主体检索，按字段摘答或调用 DeepSeek，过滤疑似敏感回答。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.1.0 · 2026-12-22

首次纳入项目。串联 LangChain 检索与回答，有证据时默认摘答，设置模型名后启用本机生成。

验证方式为 scripts/dev/run.ps1 test retrieval。
