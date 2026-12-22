# `nioh/retrieval/chain.py`

- **职责**　串联 LangChain 检索与回答，有证据时默认摘答，设置模型名后启用本机生成
- **调用**　Assistant(data).chain.invoke(params)
- **输入**　知识快照、查询条件、可选 NIOH_OLLAMA_MODEL
- **输出**　回答、模式和带编号的证据
- **权限**　仅可选访问本机 11434 端口，无外部模型请求
- **验证**　scripts/dev/run.ps1 test retrieval
