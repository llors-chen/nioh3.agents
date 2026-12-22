# `nioh/models/deepseek.py`

- **职责**　加载模型选项，向官方 HTTPS 端点发起仅含允许内容的对话请求，屏蔽敏感结果
- **调用**　DeepSeek.load() 和 generate(question, docs, history)
- **输入**　本机配置、环境或专用密钥文件、问题、非本地历史和 Wiki 证据
- **输出**　模型正文或空字符串以触发本机回退
- **权限**　后端只读，固定 api.deepseek.com，不跟随重定向，密钥仅用于认证头
- **验证**　scripts/dev/run.ps1 test retrieval
