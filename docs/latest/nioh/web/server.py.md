# `nioh/web/server.py`

- **职责**　提供本机对话、历史查询与删除、配装计算和词条查询接口
- **调用**　scripts/dev/run.ps1 serve
- **输入**　固定资源、知识快照和 HTTP 参数
- **输出**　本机 8733 端口的静态资源及 JSON
- **权限**　绑定回环地址，只读配置和静态文件，仅写本地会话库
- **验证**　scripts/dev/run.ps1 test web
