# `nioh/retrieval/chain.py`

- **职责**　协调历史、检索与单次修正、配装试算及模型路由。校验引文，保留本机回退文本并逐步记录耗时
- **调用**　Assistant(data).chain.invoke(params)
- **输入**　快照、问题、会话历史、可选本地模型及外部模型配置
- **输出**　回答、来源、模式、可核查依据和受限诊断
- **权限**　按配置访问本机 Ollama 或官方 DeepSeek，仅向后者提交问题、可用历史与必要 Wiki 证据
- **验证**　scripts/dev/run.ps1 test retrieval
