# `nioh/retrieval/dialogue.py`

- **职责**　用 SQLite 持久化本机问答，恢复限长上下文并按同主题召回旧轮次
- **调用**　Sessions.read、append、clear 和 resolve
- **输入**　随机会话标识、提问、最终回答与引用
- **输出**　长期记录与默认最多 6 轮的活动上下文，可单独删除会话
- **权限**　仅写 data/conversations.sqlite，不保存推理或界面解释
- **验证**　scripts/dev/run.ps1 test retrieval
