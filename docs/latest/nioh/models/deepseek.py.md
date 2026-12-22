# `nioh/models/deepseek.py`

- **职责**　显式区分有引文与自由生成，限制公开历史，只从服务响应提取最终正文、HTTP 状态和用量，拦截截断或异常结果；system_prompt(docs) 返回并复用实际发送的系统提示词；route(question, system) 以 JSON 模式、关闭思考执行一次仅含问题与固定工具说明的意图路由
- **调用**　DeepSeek.load()、system_prompt(docs)、route(question, system) 和 generate(question, docs, history)
- **输入**　本机配置、环境或专用密钥文件、问题、路由系统提示词、非本地历史和 Wiki 证据
- **输出**　最终正文或空字符串、路由原始 JSON 文本或空字符串、不含原始响应的可选状态报告；系统提示词文本
- **权限**　后端只读，固定 api.deepseek.com，不跟随重定向，密钥仅用于认证头
- **验证**　scripts/dev/run.ps1 test retrieval；真实 DeepSeek 调用（HTTP 200）
