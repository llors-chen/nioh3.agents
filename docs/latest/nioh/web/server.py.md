# `nioh/web/server.py`

- **职责**　为问答提供自由模式、记忆读取计时和诊断资源，保持纯检索接口的筛选语义及本机隔离；调用 Sessions.read_context 读取历史并读取其检索说明，随请求传给 chain 以展示上下文装配
- **调用**　scripts/dev/run.ps1 serve
- **输入**　同源请求、图片字节、配装、对话和配置
- **输出**　本机 8733 端口的静态资源及 JSON
- **权限**　绑定回环地址，只读配置和静态文件，仅写本地会话库
- **验证**　scripts/dev/run.ps1 test web
