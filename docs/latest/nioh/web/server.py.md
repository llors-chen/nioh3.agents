# `nioh/web/server.py`

- **职责**　提供同源页面、问答、检索、状态和图谱路由，限制请求大小
- **调用**　scripts/dev/run.ps1 serve
- **输入**　固定资源、知识快照和 HTTP 参数
- **输出**　本机 8733 端口的静态资源及 JSON
- **权限**　只读项目文件，绑定 127.0.0.1，不记录请求正文
- **验证**　scripts/dev/run.ps1 test web
