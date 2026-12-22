# `nioh/retrieval/diagnostics.py`

- **职责**　记录单轮执行顺序、受限上下文、调用结果、耗时、修正次数及回退原因，屏蔽推理字段与敏感文本；维护固定编排的工具定义目录（名称、用途、输入、输出、约束），并承载本轮“系统提示词 / 工具定义 / 历史检索 / 预留缓冲”的上下文装配结果
- **调用**　Run.add、Run.finish、public_text、previews；TOOL_DEFINITIONS 供 chain 统计本轮工具调用
- **输入**　单轮调用结果、公开回答、上下文装配信息与单调时钟
- **输出**　脱敏后的步骤、分段毫秒数、context（系统提示词、工具定义、历史检索、预留缓冲）与 limits
- **权限**　仅内存，不采集请求头和原始响应；context 经 clean 截断，不落库、不进入下一轮
- **验证**　scripts/dev/run.ps1 test retrieval；scripts/dev/run.ps1 test web
