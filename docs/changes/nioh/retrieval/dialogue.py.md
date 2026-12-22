# `nioh/retrieval/dialogue.py` 变更记录

## 版本 0.7.4 · 2026-12-22

长期记录新增结构化 `basis`（回答依据）与来源 `source` 字段，用于刷新后展示 JSON 回答依据和联网网页外链；仍不保存诊断、trace 或模型推理内容。

验证方式为 `test_chat` 刷新后 `.trace` 显示 `basis` JSON，以及既有历史/删除测试。

## 版本 0.7.1 · 2026-12-22

新增 read_context 返回历史检索说明：已存轮数、窗口上限、同主题预留槽位、初始/最终载入轮数、同主题召回是否命中及原因、话题、替换的最早轮与保留最近轮数；read 保持原二元组兼容。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.6.0 · 2026-12-22

持久化最终问答、话题和引用，按会话隔离最近 60 轮内存诊断，删除会话时清除对应诊断。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.3.0 · 2026-12-22

用 SQLite 持久化本机问答，恢复限长上下文并按同主题召回旧轮次。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.2.0 · 2026-12-22

维护限时内存上下文，结合上一主体处理追问，标记本机内容。

验证方式为 scripts/dev/run.ps1 test retrieval。
