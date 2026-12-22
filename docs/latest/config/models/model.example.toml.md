# `config/models/model.example.toml`

- **职责**　启用高强度思考，默认输出预算调整为 4096 tokens
- **调用**　缺少 model.toml 时由后端读取，可复制到同目录 model.toml
- **输入**　mode、model、history_turns、timeout_seconds、max_tokens 和 reasoning_effort（low、high、max）
- **输出**　控制服务端请求与会话上限，修改后刷新页面
- **权限**　禁止填写任何密钥。私有文件 deepseek.key 和 model.toml 不入库
- **验证**　scripts/dev/run.ps1 test retrieval
