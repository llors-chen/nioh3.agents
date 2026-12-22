# `nioh/retrieval/chain.py`

- **职责**　协调历史检索、模型意图路由、知识检索、证据归类、配装试算与模型路由；对默认来源的配装/增伤问法先以 DeepSeek.plan 在“问题 + 固定工具说明”上选择工具与目标（不发送本机资料），失败或返回无效计划时沿用规则解析；目标问法直接以 Index.effects 作为“知识检索”并保留全量命中；未识别的配装目标不再由“改写复查”拼词条表当答案，无筛选条件时交给生成模型基于问题推理；装配并记录意图路由/最终回答两段系统提示词、实际发送与未发送的工具定义、历史检索与预留缓冲，校验引文并保留本机回退文本与逐步耗时；以 `### 分部位配装` 判定“配装试算”模式
- **调用**　Assistant(data).chain.invoke(params)；params 可带 history、memory（Sessions.read_context 的检索说明）、started、read_ms
- **输入**　快照、问题、会话历史、来源、必含词、可选本地模型及外部模型配置
- **输出**　回答、来源、模式（配装试算、增伤依据、资料摘答、模型回答）、trace（含意图路由选择）和受限诊断（含 context 上下文装配、planning 意图路由记录、memory 历史信息）
- **权限**　按配置访问本机 Ollama 或官方 DeepSeek，仅向后者提交问题、可用公开历史和必要 Wiki 证据；本机目录、词条表与私有历史不外发
- **验证**　scripts/dev/run.ps1 test retrieval；真实 DeepSeek 自由推理调用（HTTP 200）
