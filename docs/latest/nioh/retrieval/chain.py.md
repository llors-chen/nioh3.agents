# `nioh/retrieval/chain.py`

- **职责**　用标题、属性列表及来源编号组织装备与词条回答，保留套装及单件属性的不确定性
- **调用**　Assistant(data).chain.invoke(params)
- **输入**　快照、问题、会话历史、可选本地模型及外部模型配置
- **输出**　回答、来源、模式和即时可核查依据
- **权限**　按配置访问本机 Ollama 或官方 DeepSeek，仅向后者提交问题、可用历史与必要 Wiki 证据
- **验证**　scripts/dev/run.ps1 test retrieval
