# `nioh/retrieval/dialogue.py`

- **职责**　维护限时内存上下文，结合上一主体处理追问，标记本机内容
- **调用**　Sessions.read、append、clear 和 resolve
- **输入**　随机会话标识、历史与当前问题
- **输出**　最多 100 个会话，闲置 30 分钟失效，默认保留 6 轮
- **权限**　进程内读写，不落盘
- **验证**　scripts/dev/run.ps1 test retrieval
