# `nioh/retrieval/dialogue.py`

- **职责**　持久化最终问答、话题和引用，按会话隔离最近 60 轮内存诊断，删除会话时清除对应诊断；read_context 按最近窗口读取历史并说明窗口上限、同主题预留槽位、是否命中更早同主题及替换的轮次
- **调用**　Sessions.read_context、read、append、clear 和 resolve
- **输入**　随机会话标识、提问、最终回答与引用
- **输出**　长期记录、默认最多 6 轮的活动上下文，以及供调试页核对的历史检索说明（已存轮数、载入轮数、同主题召回原因/话题/保留最近轮数）
- **权限**　仅写 data/conversations.sqlite，诊断与检索说明仅驻留内存，不持久化诊断和推理内容
- **验证**　scripts/dev/run.ps1 test retrieval
