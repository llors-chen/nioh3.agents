# `nioh/retrieval/diagnostics.py`

- **职责**　记录单轮执行顺序、受限上下文、调用结果、耗时、修正次数及回退原因，屏蔽推理字段与敏感文本；维护固定编排的工具定义目录（名称、用途、输入、输出、约束）与 planning 意图路由记录，并承载本轮“意图路由/最终回答两段系统提示词、模型路由工具与本机执行工具定义、历史检索、预留缓冲”的上下文装配结果
- **调用**　Run.add、Run.finish、public_text、previews；TOOL_DEFINITIONS 供 chain 统计本轮本机工具调用
- **输入**　单轮调用结果、公开回答、上下文装配信息与单调时钟
- **输出**　脱敏后的步骤、分段毫秒数、context（系统提示词、工具定义、历史检索、预留缓冲，以及适用时的联网检索、长期记忆）、web（关键词、关联词、检索词、联网结果）、profile（长期记忆已套用项与偏好）与 limits；limits 明确意图路由只发送问题与固定工具说明、不发送本机资料
- **权限**　仅内存，不采集请求头和原始响应；context 经 clean 截断，不落库、不进入下一轮
- **验证**　scripts/dev/run.ps1 test retrieval；scripts/dev/run.ps1 test web；`test_web_intent_answer_integration` 断言 context 联网检索字段；`test_profile.py` 断言 `长期记忆` 步骤与上下文
