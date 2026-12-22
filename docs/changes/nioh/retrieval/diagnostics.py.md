# `nioh/retrieval/diagnostics.py` 变更记录

## 版本 0.9.0 · 2026-12-23

`Run` 新增 `profile` 字段，保存长期记忆“已套用”项与偏好，供上下文装配与回答依据使用；不落库、不外发。

验证方式为 `test_profile.py` 断言 `长期记忆` 步骤与上下文，及全量测试。

## 版本 0.7.4 · 2026-12-22

`Run` 新增 `web` 字段保存联网检索信息，供上下文装配与回答依据使用；不改变诊断截断与敏感信息过滤。

验证方式为 `test_web_intent_answer_integration` 与上下文装配浏览器断言。

## 版本 0.7.2 · 2026-12-22

Run 增加 planning 意图路由记录；limits 增加“意图路由每轮至多一次，只发送问题与固定工具定义，不发送本机资料；无有效计划时沿用规则解析”。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.7.1 · 2026-12-22

新增固定编排的工具定义目录 TOOL_DEFINITIONS；Run 增加 context、memory 字段并在 finish 中输出经 clean 截断的上下文装配和更新后的 limits。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.6.0 · 2026-12-22

记录单轮执行顺序、受限上下文、调用结果、耗时、修正次数及回退原因，屏蔽推理字段与敏感文本。

验证方式为 `scripts/dev/run.ps1 test retrieval`。
