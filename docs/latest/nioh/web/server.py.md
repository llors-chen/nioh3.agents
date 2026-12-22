# `nioh/web/server.py`

- **职责**　提供截图识别、文本候选、问答和配装接口，分别限制图片与 JSON 请求大小
- **调用**　scripts/dev/run.ps1 serve
- **输入**　同源请求、图片字节、配装、对话和配置
- **输出**　本机 8733 端口的静态资源及 JSON
- **权限**　绑定回环地址，只读配置和静态文件，仅写本地会话库
- **验证**　scripts/dev/run.ps1 test web
