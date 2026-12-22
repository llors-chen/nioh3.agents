# `nioh/retrieval/dialogue.py`

- **职责**　持久化最终问答、话题和引用，按会话隔离最近 60 轮内存诊断，删除会话时清除对应诊断
- **调用**　Sessions.read、append、clear 和 resolve
- **输入**　随机会话标识、提问、最终回答与引用
- **输出**　长期记录与默认最多 6 轮的活动上下文，可单独删除会话
- **权限**　仅写 data/conversations.sqlite，诊断仅驻留内存，不持久化诊断和推理内容
- **验证**　scripts/dev/run.ps1 test retrieval
