# 仁王 3 · 问道

浏览器访问 [本机对话页](http://127.0.0.1:8733/)，其他 Agent 可调用同一服务。默认离线摘答，支持结合近期问题连续追问。服务端只在内存中保留最近 6 轮，最多 100 个会话。闲置 30 分钟后失效。点“新对话”清除本轮上下文，刷新页面开启新会话。

## 运行

需要 Python 3.11–3.13、uv、Git 和 PowerShell。浏览器自动化测试还需要本机 Chrome。仓库应放在游戏目录的直属子目录 `_agents` 中，采集命令会检查目录名。在仓库顶层运行以下命令。

```powershell
.\scripts\dev\run.ps1 setup
.\scripts\dev\run.ps1 sync
.\scripts\dev\run.ps1 serve
```

已有快照时可直接运行最后一条命令。按 Ctrl+C 停止前台服务。更新资料时重新运行 sync，再重启服务。首次采集需要联网访问 [仁王中文 Wiki](https://www.niohwiki.com/mediawiki/)。脚本逐页读取 12 个页面，每页间隔 1.2 秒。同步失败时保留旧快照。

首次升级需执行一次 sync 生成属性图谱。页面可选来源、按空格输入多个必含词，按 Enter 发送，Shift+Enter 换行。试问“大天狗正家的崩解和接招？”，再追问“它属于哪个套装？”和“四件效果呢？”。图谱页按装备、属性或套装名查询，点击节点继续查看相邻关系。武器按类别、防具和守护灵按风格区分同名记录。未列出的数据不做推测。

## 模型与资料边界

### DeepSeek V4.1 Flash

1. 本机配置为 `config/models/model.toml`。新克隆可将 [模板](config/models/model.example.toml) 复制为该文件。缺少本机配置时自动采用模板。默认模型为 [DeepSeek 官方文档](https://api-docs.deepseek.com/) 列出的 `deepseek-flash`。
2. 在同目录新建或打开 `deepseek.key`，只填一行密钥原文，无引号、变量名或前缀说明。也可使用进程环境变量 `DEEPSEEK_API_KEY`，它的优先级更高。不要在对话框、模板、文档、提交或命令行中填写密钥。
3. 保存后刷新页面查看模型名。服务检查配置变更并重置上下文。显示模型名仅表示已配置，真实请求成功时回答会标注 DeepSeek。错误会回退到本地摘答。若误贴过真实密钥，请立即在服务商处更换。
4. `mode = "auto"` 且存在密钥时，符合条件的问题、近期非本地问答及必要的 Wiki 片段会发给 DeepSeek，可能产生费用。命中本地文件资料的查询留在本机。请勿在问题中输入隐私信息。设置 `mode = "offline"` 可禁用外部调用。模型配置和密钥仅保存在本地，交付包只包含非敏感模板。

可选用本机 Ollama，将环境变量 `NIOH_OLLAMA_MODEL` 设为已安装的模型名后启动服务。未启用 DeepSeek 的问题可使用本机 11434 端口。两个模型均未配置时使用离线摘答。

`data/knowledge.json` 保存 Wiki 分段、修订链接、关系和本地目录元数据。仅统计文件名、类型、大小和归属，不读取游戏二进制或日志正文。没有解包、存档分析或实时游戏状态。快照只供本机使用，避免对外分发。代码仓库不包括父目录的 AGENTS.md，部署规则见[根目录规则说明](docs/latest/game-root/AGENTS.md.md)。

## Agent 接口

基址为 `http://127.0.0.1:8733`。POST 请求使用 `application/json`，最多 8192 字节，问题长度 1 到 500 字符。来源可选 `all`、`wiki`、`local`。必含词最多 8 个，每个不超过 60 字符。

| 路由 | 用途 |
| --- | --- |
| GET /api/status | 查询快照时间、规模和模型名 |
| GET /api/graph?q=转心 | 查询相关节点与出处，最多 30 条 |
| POST /api/search | 返回最多 4 段资料，含章节、正文、来源和边 |
| POST /api/ask | 返回 answer、mode、sources 和 session。后续请求在 JSON 中回传 session 可继续追问 |
| POST /api/reset | 提交包含 session 的 JSON 清空上下文 |

```powershell
$body = @{question="转心如何发动？"; source="wiki"; required=@("大招")} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8733/api/ask -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

## 开发与交付

```powershell
.\scripts\dev\run.ps1 test knowledge
.\scripts\dev\run.ps1 test retrieval
.\scripts\dev\run.ps1 test web
.\scripts\dev\run.ps1 check
.\scripts\dev\run.ps1 package
```

完整检查从 Git 工作区执行。测试使用合成数据和回环端口，不依赖 Wiki、游戏安装或真实模型。打包会先执行检查，输出 `dist/nioh3-agents.zip`。GitHub Actions 对 Python 3.11 和 3.13 执行检查，主分支通过后上传源码包。

[权限规则](AGENTS.md) · [分级文件手册](docs/README.md) · [进度与验收](PLAN.md) · [项目变更日志](CHANGELOG.md)
