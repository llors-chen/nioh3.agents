# `nioh/models/deepseek.py` 变更记录

## 版本 0.7.1 · 2026-12-22

抽出 system_prompt(docs)，generate 与实际发送的系统提示词共用同一文本；自由生成措辞改为“本轮无资料时…”，供调试页核对且避免与回退提示混淆。行为与隐私约束不变。

验证方式为 `scripts/dev/run.ps1 test retrieval` 与真实 DeepSeek 调用（HTTP 200）。

## 版本 0.6.0 · 2026-12-22

显式区分有引文与自由生成，限制公开历史，只从服务响应提取最终正文、HTTP 状态和用量，拦截截断或异常结果。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.5.0 · 2026-12-22

引导模型先给结论，再按需分段、列要点或对比，保留来源编号、默认 high 和推理隔离。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.3.0 · 2026-12-22

固定官方端点，默认 high 思考，只使用最终回答，忽略推理字段。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.2.0 · 2026-12-22

加载模型选项，向官方 HTTPS 端点发起仅含允许内容的对话请求，屏蔽敏感结果。

验证方式为 scripts/dev/run.ps1 test retrieval。
