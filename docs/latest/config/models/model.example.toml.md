# `config/models/model.example.toml`

- **职责**　提供 DeepSeek V4.1 Flash 非敏感默认配置
- **调用**　缺少 model.toml 时由后端读取，可复制到同目录 model.toml
- **输入**　mode 取 auto 或 offline，model 默认 deepseek-flash，历史 1–12 轮，超时 1–120 秒，输出上限 1–8192 tokens
- **输出**　控制服务端请求与会话上限，修改后刷新页面
- **权限**　禁止填写任何密钥。私有文件 deepseek.key 和 model.toml 不入库
- **验证**　scripts/dev/run.ps1 test retrieval
