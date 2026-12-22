# 仁王 3 · 问道

浏览器访问 [本机对话页](http://127.0.0.1:8733/)，其他 Agent 可调用同一服务。对话长期保存在本机 `data/conversations.sqlite`，包含问题、最终回答和引用，未加密。请妥善保管本机数据。浏览器本地存储只保存会话标识，清理浏览器站点数据后会失去当前浏览器的历史入口。刷新页面会恢复当前会话。点“新对话”保留旧会话，点“删除本次对话”确认后删除。升级前仅存在内存的问答无法自动迁移。

默认用最近 6 轮理解追问，命中较早的同一主题时从中预留一轮。仅把符合外发条件的问题与最终回答用于外部模型历史。回答优先展示结论和要点，支持标题、列表及对比表。展开“回答依据”可查看本次匹配主题与规则，不保存或回传模型内部推理。DeepSeek [思考模式](https://api-docs.deepseek.com/guides/thinking_mode/)默认启用，`reasoning_effort = "high"`。

## 运行

需要 Python 3.11–3.13、uv、Git 和 PowerShell。浏览器自动化测试还需要本机 Chrome。仓库应放在游戏目录的直属子目录 `_agents` 中，采集命令会检查目录名。在仓库顶层运行以下命令。

```powershell
.\scripts\dev\run.ps1 setup
.\scripts\dev\run.ps1 sync
.\scripts\dev\run.ps1 serve
```

已有快照时可直接运行最后一条命令。按 Ctrl+C 停止前台服务。更新资料时重新运行 sync，再重启服务。首次采集需要联网访问 [仁王中文 Wiki](https://www.niohwiki.com/mediawiki/)。脚本逐页读取 12 个页面，每页间隔 1.2 秒。同步失败时保留旧快照。

升级后执行一次 sync 生成属性图谱。首次同时下载 [v2.21 静态词条表](docs/SOURCES.md)，缓存在 data 下。对话可用空格组合必含词，按 Enter 发送，Shift+Enter 换行。试问“赖光四天王之首由哪些部件组成？”或“武士道服身体重量多少？”。图谱按装备、属性和套装名查询。

## 配装与词条

从旧版本升级依次运行 `setup`、`sync` 和 `serve`。旧配装中同名、同单位、适用部位一致的兼容记录可转换为固定值校正。若旧记录冲突，请在对应位置编辑并确认。

1. 打开“配装”，选武士或忍者。主副近战、两件饰品、远程以及头身臂腿足分别维护词条。点击“编辑词条”手动添加或从截图匹配。装备名未知时可选择“未指定名称”，远程需选择弓、火枪或大炮。
2. 选择、拖入或粘贴单件装备截图。优先裁出名称与词条面板，保留符号和百分号。也可直接粘贴文本，每行一条。识别原文可以改，修改后点“匹配词条”。图片限 10 MiB、1600 万像素以内的静态 PNG、JPEG 或 WebP。截图由本机进程处理，不写盘、不发给模型。
3. 核对名称、位置、候选和实际数值，勾选后确认。OCR 分数表示文字识别置信度，名称相似度表示与目录文本的接近程度，均不代表游戏实际生效概率。匹配没有候选时可手动修正。对话页支持“词条匹配 武技伤害 +10.2%”。
4. 通过校验的配装按风格保存在本浏览器，刷新可恢复。只记装备、恩宠、词条标识和确认数值，不保存截图和原文。更换装备会清除该位置原来的词条。清除站点数据会失去本机配置。

选择装备会带入固定词条，名称锁定。默认按参考值计算，手填或勾选截图校正后仅计校正值，点“还原”恢复参考。校正会检查格式、正负号和单位，实际可获得范围需自行核实。资料未知与明确无固定词条分开显示。同一件装备仅允许一次同名效果，附加数值需在目录范围内。副武器、非数值和等级不参与合计。套装单独按件数试算，副武器计件。八尺琼勾玉或已核对的需求减免词条至多减一。未模拟角色属性门槛、词条互斥、随机洗炼、跨风格传递或游戏叠加公式。每件最多录入 24 条为接口保护限制。[识别方案与存档可行性](docs/IMPORT.md)

## 模型与资料边界

### DeepSeek V4.1 Flash

1. 本机配置为 `config/models/model.toml`。新克隆可将 [模板](config/models/model.example.toml) 复制为该文件。缺少本机配置时自动采用模板。默认模型为 [DeepSeek 官方文档](https://api-docs.deepseek.com/) 列出的 `deepseek-flash`。
2. 在同目录新建或打开 `deepseek.key`，只填一行密钥原文，无引号、变量名或前缀说明。也可使用进程环境变量 `DEEPSEEK_API_KEY`，它的优先级更高。不要在对话框、模板、文档、提交或命令行中填写密钥。
3. 保存后刷新页面查看模型名。服务会重新读取配置并保留历史。显示模型名仅表示已配置，真实请求成功时回答会标注 DeepSeek。错误会回退到本地摘答。若误贴过真实密钥，请立即在服务商处更换。
4. `mode = "auto"` 且存在密钥时，符合条件的问题、近期非本地问答及必要的 Wiki 片段会发给 DeepSeek，可能产生费用。命中本地文件资料的查询留在本机。请勿在问题中输入隐私信息。设置 `mode = "offline"` 可禁用外部调用。模型配置和密钥仅保存在本地，交付包只包含非敏感模板。

可选用本机 Ollama，将环境变量 `NIOH_OLLAMA_MODEL` 设为已安装的模型名后启动服务。未启用 DeepSeek 的问题可使用本机 11434 端口。两个模型均未配置时使用离线摘答。

`data/knowledge.json` 保存 Wiki 分段、修订链接、关系和本地目录元数据。仅统计文件名、类型、大小和归属，不读取游戏二进制或日志正文。没有解包、存档分析或实时游戏状态。快照只供本机使用，避免对外分发。代码仓库不包括父目录的 AGENTS.md，部署规则见[根目录规则说明](docs/latest/game-root/AGENTS.md.md)。

## Agent 接口

基址为 `http://127.0.0.1:8733`。POST 默认使用 `application/json`，最多 8192 字节。配装与匹配最多 64 KiB，截图使用图片二进制。问题长度 1 到 500 字符。来源可选 `all`、`wiki`、`catalog`、`local`。必含词最多 8 个，每个不超过 60 字符。

| 路由 | 用途 |
| --- | --- |
| GET /api/status | 查询快照时间、规模和模型名 |
| GET /api/graph?q=转心 | 查询相关节点与出处，最多 30 条 |
| POST /api/search | 返回最多 4 段资料，含章节、正文、来源和边 |
| POST /api/ask | 返回 answer、mode、sources 和 session。后续请求在 JSON 中回传 session 可继续追问 |
| POST /api/history | 提交 session 获取历史，preview 为 true 时只返回首轮 |
| POST /api/reset | 提交 session 永久删除该会话 |
| GET /api/equipment | 位置、风格、装备、套装及恩宠目录 |
| POST /api/affixes | 按 tag 部位和 query 关键词查词条 |
| POST /api/loadout | 提交 style 和 choices，每个位置含 id、可选 grace 和 rolls。每条记录包含 key、value。匹配返回的 fixed 行可使用对应 key 提交数值校正。返回 entries[].fixed、fixedState（known、none、unknown）、套装及合计 |
| POST /api/match | 提交 style、slot、id、lines，每行最多 128 字、最多 60 行。返回名称候选、词条选择和按行匹配结果 |
| POST /api/ocr | 请求体为图片原始字节，Content-Type 与图片类型一致。返回识别文字行和置信度 |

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
