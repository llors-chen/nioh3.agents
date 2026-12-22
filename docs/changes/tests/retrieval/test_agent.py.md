# `tests/retrieval/test_agent.py` 变更记录

## 版本 0.7.5 · 2026-12-22

新增 `test_intent_local_only_does_not_touch_network`（本地推断不调用联网）与 `test_local_intent_answer_without_network`（默认链路得到本地意图回答、联网步骤跳过）；联网集成用例显式传 `online: True`，旧未识别用例的模拟 `infer_intent` 接受 `online` 参数并返回离线状态。补充合成词条 `group` 字段以构造真实 `Assistant`。

验证方式为 `tests/retrieval` 47 项通过。

## 版本 0.7.4 · 2026-12-22

新增 `test_intent_topic_and_web_inference`（关键词提取、联网结果模拟、关联词、本地证据回答）与 `test_web_intent_answer_integration`（未知配装目标走联网意图而非模型、步骤、trace、basis、context）；未识别配装目标旧用例模拟联网未命中，保留自由推理断言。

验证方式为 `scripts/dev/run.ps1 test retrieval`（45 项通过）。

## 版本 0.7.3 · 2026-12-22

为配装回复格式增加定向断言：固定五列表头、十个部位齐全、恩宠需求、主武器词条/加成、套装/恩宠/其他加成分节；恩宠用例断言恩宠需求在分部位表之前。仅更新既有用例，不新增测试文件。

验证方式为定向 `scripts/dev/run.ps1 test retrieval`（43 项通过）。

## 版本 0.7.2 · 2026-12-22

新增意图路由用例：模型选择配装工具时不调用 generate、模型改选概览工具时按增伤依据输出、无效 JSON 回退规则解析、路由 JSON 解析与目标/流派校验；更新未识别目标用例验证意图路由选择 free_answer 后再自由推理，并校验两段系统提示词、发送给模型的工具定义与本机工具定义的区分。

验证方式为 `scripts/dev/run.ps1 test retrieval`（43 项通过）。

## 版本 0.7.1 · 2026-12-22

新增刺击/追击目标识别与合成试算、未识别配装目标交由模型自由推理、历史窗口与同主题预留（read_context）用例；覆盖目标问法直接以 Index.effects 作知识检索、无改写复查、上下文装配字段与模型不接收本机资料。

验证方式为 `scripts/dev/run.ps1 test retrieval`（40 项通过）。

## 版本 0.7.0 · 2026-12-22

新增恩宠检索、计件与联合占槽、固定套装与恩宠分组合计、多恩宠顺序与否定说法、幻术与忍术威力目标、忍具术/幻术/属性攻击等关联证据分列、输入顺序稳定性和无证据不试算用例。

验证方式为 `scripts/dev/run.ps1 test retrieval`（37 项通过）。

## 版本 0.6.0 · 2026-12-22

验证配装目标、过滤边界、自由生成、超时与异常引用回退、截断响应和诊断隔离。

验证方式为 `scripts/dev/run.ps1 test retrieval`。
