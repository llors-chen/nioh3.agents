# `nioh/retrieval/chain.py`

- **职责**　按装备、部位和件数生成摘答，返回可核查依据，去除内部推理
- **调用**　Assistant(data).chain.invoke(params)
- **输入**　快照、问题、会话历史、可选本地模型及外部模型配置
- **输出**　回答、来源、模式和即时可核查依据
- **权限**　按配置访问本机 Ollama 或官方 DeepSeek，仅向后者提交问题、可用历史与必要 Wiki 证据
- **验证**　scripts/dev/run.ps1 test retrieval
