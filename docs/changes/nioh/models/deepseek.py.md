# `nioh/models/deepseek.py` 变更记录

## 版本 0.3.0 · 2026-12-22

固定官方端点，默认 high 思考，只使用最终回答，忽略推理字段。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.2.0 · 2026-12-22

加载模型选项，向官方 HTTPS 端点发起仅含允许内容的对话请求，屏蔽敏感结果。

验证方式为 scripts/dev/run.ps1 test retrieval。
