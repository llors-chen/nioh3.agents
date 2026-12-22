# 仁王 3 · 问道

本地中文问答与知识图谱。浏览器访问 [本机对话页](http://127.0.0.1:8733/)，其他 Agent 可调用同一服务的检索接口。默认从本机快照摘取带编号的证据，不需要模型密钥。每次提问独立检索，对话记录仅保留在当前页面。

## 运行

需要 Python 3.11–3.13、uv、Git 和 PowerShell。浏览器自动化测试还需要本机 Chrome。仓库应放在游戏目录的直属子目录 `_agents` 中，采集命令会检查目录名。在仓库顶层运行以下命令。

```powershell
.\scripts\dev\run.ps1 setup
.\scripts\dev\run.ps1 sync
.\scripts\dev\run.ps1 serve
```

已有快照时可直接运行最后一条命令。按 Ctrl+C 停止前台服务。更新资料时重新运行 sync，再重启服务。首次采集需要联网访问 [仁王中文 Wiki](https://www.niohwiki.com/mediawiki/)。脚本逐页读取 12 个页面，每页间隔 1.2 秒。同步失败时保留旧快照。

页面可选择来源、按空格输入多个必含词，按 Enter 发送，Shift+Enter 换行。可试问“琢技如何充能？”或“武士和忍者有什么区别？”。图谱页按节点名展示入边和出边，点击节点继续查询。图谱表达页面章节、引用和文件归属，不推断未记载的游戏效果。

## 模型与资料边界

可选用已在本机运行的 Ollama。将环境变量 `NIOH_OLLAMA_MODEL` 设为已安装的本地模型名，再启动服务。仅向本机 11434 端口发送问题与命中的片段。未配置或模型离线时用资料摘答。默认模式不会加载大模型，模型输出可按编号核查。

`data/knowledge.json` 保存 Wiki 分段、修订链接、关系和本地目录元数据。仅统计文件名、类型、大小和归属，不读取游戏二进制或日志正文。没有解包、存档分析或实时游戏状态。快照只供本机使用，避免对外分发。代码仓库不包括父目录的 AGENTS.md，部署规则见[根目录规则说明](docs/latest/game-root/AGENTS.md.md)。

## Agent 接口

基址为 `http://127.0.0.1:8733`。POST 请求使用 `application/json`，最多 8192 字节，问题长度 1 到 500 字符。来源可选 `all`、`wiki`、`local`。必含词最多 8 个，每个不超过 60 字符。

| 路由 | 用途 |
| --- | --- |
| GET /api/status | 查询快照时间、规模和模型名 |
| GET /api/graph?q=转心 | 查询相关节点与出处，最多 30 条 |
| POST /api/search | 返回最多 4 段资料，含章节、正文、来源和边 |
| POST /api/ask | 返回 answer、mode 和 sources |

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
