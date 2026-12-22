# `nioh/retrieval/chain.py`

- **职责**　串联 LangChain 检索与回答，有证据时默认摘答，设置模型名后启用本机生成。结合近期主体检索，按字段摘答或调用 DeepSeek，过滤疑似敏感回答
- **调用**　Assistant(data).chain.invoke(params)
- **输入**　快照、问题、会话历史、可选本地模型及外部模型配置
- **输出**　回答、模式和带编号的证据
- **权限**　按配置访问本机 Ollama 或官方 DeepSeek，仅向后者提交问题、可用历史与必要 Wiki 证据
- **验证**　scripts/dev/run.ps1 test retrieval
