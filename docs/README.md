# 当前文件手册

[装备来源与适用范围](SOURCES.md) · [截图与存档可行性](IMPORT.md)

| 文件 | 职责 | 历史 |
| --- | --- | --- |
| [game-root/AGENTS.md](latest/game-root/AGENTS.md.md) | 维护游戏根目录唯一的规则文件，限定项目写入边界和两层日志要求。明确密钥不得进入对话、日志、文档或交付包，约束外部资料传输 | [变更](changes/game-root/AGENTS.md.md) |
| [AGENTS.md](latest/AGENTS.md.md) | 明确装备优先级、静态来源边界、长期记忆、推理隐私规则，以及新功能走 PR、缺陷修复直接提交 main 并以定向回归验收的流程 | [变更](changes/AGENTS.md.md) |
| [.gitignore](latest/.gitignore.md) | 排除截图、存档、私有配置、缓存与运行数据 | [变更](changes/.gitignore.md) |
| [pyproject.toml](latest/pyproject.toml.md) | 声明 0.9.0 及本机识别、图片处理、简繁转换、检索、近似匹配与官方 MCP SDK 依赖 | [变更](changes/pyproject.toml.md) |
| [uv.lock](latest/uv.lock.md) | 锁定 0.9.0 的 OCR、图像、LangChain、模糊检索与 MCP/Streamable HTTP 依赖 | [变更](changes/uv.lock.md) |
| [nioh/__init__.py](latest/nioh/__init__.py.md) | 在模块加载前关闭 LangChain 和 LangSmith 的环境追踪开关 | [变更](changes/nioh/__init__.py.md) |
| [nioh/knowledge/collect.py](latest/nioh/knowledge/collect.py.md) | 合并 Wiki、静态装备与词条资料、十槽规则及目录元数据 | [变更](changes/nioh/knowledge/collect.py.md) |
| [nioh/knowledge/store.py](latest/nioh/knowledge/store.py.md) | 校验相对路径，拒绝越界与链接，使用同目录临时文件替换快照 | [变更](changes/nioh/knowledge/store.py.md) |
| [nioh/knowledge/graph.py](latest/nioh/knowledge/graph.py.md) | 按起点、关系和终点去重，保留第一个出处并查询邻接关系。支持按属性关系名查找并优先显示对应装备主体 | [变更](changes/nioh/knowledge/graph.py.md) |
| [nioh/retrieval/skiplist.py](latest/nioh/retrieval/skiplist.py.md) | 以递增编号构造跳表，按最短列表发起多路跳跃求交 | [变更](changes/nioh/retrieval/skiplist.py.md) |
| [nioh/retrieval/search.py](latest/nioh/retrieval/search.py.md) | 通过跳表定位单件、套装和词条，按风格与部位排序；effects 全量召回目标短语证据，不做前四名截断 | [变更](changes/nioh/retrieval/search.py.md) |
| [nioh/retrieval/evidence.py](latest/nioh/retrieval/evidence.py.md) | 按目标全量收集直接百分比与忍具术、幻术、属性攻击、威力、武家和条件等参考证据，解析多个指定恩宠与否定说法，生成带出处的增伤或威力依据 | [变更](changes/nioh/retrieval/evidence.py.md) |
| [nioh/retrieval/routing.py](latest/nioh/retrieval/routing.py.md) | 定义模型意图路由的固定工具、系统提示词与计划校验；只发送问题与工具说明，无效计划回退规则解析 | [变更](changes/nioh/retrieval/routing.py.md) |
| [nioh/retrieval/intent.py](latest/nioh/retrieval/intent.py.md) | 未识别配装目标时默认本地推断关联词并用本地词条表、套装、恩宠与 Wiki 整理“本地意图 · 相关证据”；仅 `online=True`（用户勾选）才补充联网，且只发送关键词 | [变更](changes/nioh/retrieval/intent.py.md) |
| [nioh/retrieval/profile.py](latest/nioh/retrieval/profile.py.md) | 本机长期记忆与习惯/路由分析：偏好、上次配装、命令解析、“老样子”复用、习惯提取、反馈汇总与本机建议；不发送外部 | [变更](changes/nioh/retrieval/profile.py.md) |
| [nioh/retrieval/builds.py](latest/nioh/retrieval/builds.py.md) | 识别十七类直接百分比目标与忍术威力目标，只用检索证据联合试算并由配装器复核；按“恩宠需求→十部位配装（部位/装备/词条/恩宠/加成）→套装效果→恩宠效果→其他加成”固定格式输出 | [变更](changes/nioh/retrieval/builds.py.md) |
| [nioh/retrieval/chain.py](latest/nioh/retrieval/chain.py.md) | 协调长期记忆偏好、“老样子”复用、模型意图路由与规则兜底、证据检索、配装试算、意图推断与模型推理、上下文装配、结构化 `basis` 与引用校验 | [变更](changes/nioh/retrieval/chain.py.md) |
| [nioh/retrieval/diagnostics.py](latest/nioh/retrieval/diagnostics.py.md) | 记录逐轮分层步骤、耗时、回退、意图路由与自修正边界，维护工具定义目录并输出上下文装配，过滤敏感信息和模型推理 | [变更](changes/nioh/retrieval/diagnostics.py.md) |
| [nioh/mcp/__init__.py](latest/nioh/mcp/__init__.py.md) | 导出 MCP 服务入口与本地能力层 | [变更](changes/nioh/mcp/__init__.py.md) |
| [nioh/mcp/__main__.py](latest/nioh/mcp/__main__.py.md) | `python -m nioh.mcp` 启动入口：默认 stdio，`--http` 本地 Streamable HTTP，`--offline`/`--data` 可选 | [变更](changes/nioh/mcp/__main__.py.md) |
| [nioh/mcp/service.py](latest/nioh/mcp/service.py.md) | 只读能力层：检索、完整问答、配装、目录/套装/恩宠/词条、十槽复核、OCR 匹配与图谱 | [变更](changes/nioh/mcp/service.py.md) |
| [nioh/mcp/server.py](latest/nioh/mcp/server.py.md) | FastMCP 服务：10 工具、6 固定资源、1 模板资源、3 提示词与 instructions；返回 structuredContent | [变更](changes/nioh/mcp/server.py.md) |
| [nioh/web/server.py](latest/nioh/web/server.py.md) | 提供截图识别、文本候选、问答、配装、profile/feedback 接口；处理长期记忆命令与偏好传递、习惯/路由提取，限制请求大小 | [变更](changes/nioh/web/server.py.md) |
| [nioh/web/index.html](latest/nioh/web/index.html.md) | 提供对话、配装、知识图谱、记忆、调试页签与固定套装/恩宠图鉴、十槽录入、截图导入界面 | [变更](changes/nioh/web/index.html.md) |
| [nioh/web/app.js](latest/nioh/web/app.js.md) | 实现历史恢复与删除、JSON 回答依据与证据展示、模型状态、调试入口、来源链接、用户标识、反馈入口与记忆页签切换 | [变更](changes/nioh/web/app.js.md) |
| [nioh/web/profile.js](latest/nioh/web/profile.js.md) | 实现“记忆”页：长期偏好与上次配装、习惯、路由分析、反馈统计、本机建议、清除记忆与回答反馈按钮 | [变更](changes/nioh/web/profile.js.md) |
| [nioh/web/debug.js](latest/nioh/web/debug.js.md) | 展示逐轮诊断的层级、耗时、工具输入输出、上下文装配（系统提示词/工具定义/历史检索/预留缓冲）、回退和自修正边界 | [变更](changes/nioh/web/debug.js.md) |
| [nioh/web/style.css](latest/nioh/web/style.css.md) | 适配桌面和手机的对话、调试双栏、恩宠图鉴、词条录入弹窗与数值编辑 | [变更](changes/nioh/web/style.css.md) |
| [nioh/web/hills.svg](latest/nioh/web/hills.svg.md) | 绘制页面下方的山景、松树与鸟居 | [变更](changes/nioh/web/hills.svg.md) |
| [scripts/dev/run.ps1](latest/scripts/dev/run.ps1.md) | 统一创建开发环境、运行采集、web/MCP 服务、分模块测试、检查和打包 | [变更](changes/scripts/dev/run.ps1.md) |
| [scripts/ci/docs.py](latest/scripts/ci/docs.py.md) | 核对分级路径、文档字段与项目及文件日志；CI 比较基准提交。检查私有模型文件、疑似凭据和模型模板文档，错误信息不显示密钥 | [变更](changes/scripts/ci/docs.py.md) |
| [scripts/ci/package.py](latest/scripts/ci/package.py.md) | 按目录和扩展名选择源码、测试、配置与文档形成交付包。模型目录仅打包公开模板，排除本机密钥和私有配置 | [变更](changes/scripts/ci/package.py.md) |
| [tests/knowledge/test_sources.py](latest/tests/knowledge/test_sources.py.md) | 验证路径边界、硬链接、目录扫描、解析、图谱及失败时保留快照 | [变更](changes/tests/knowledge/test_sources.py.md) |
| [tests/knowledge/test_fixed.py](latest/tests/knowledge/test_fixed.py.md) | 验证固定词条锁定、校正替换、旧记录转换和非法校正拦截 | [变更](changes/tests/knowledge/test_fixed.py.md) |
| [tests/retrieval/test_agent.py](latest/tests/retrieval/test_agent.py.md) | 验证配装证据、恩宠计件与联合占槽、刺击/追击目标、默认本地意图推断、可选联网意图推断、未识别目标模型推理、历史预留信息、过滤边界、模型回退、结构化回答依据与诊断隔离 | [变更](changes/tests/retrieval/test_agent.py.md) |
| [tests/retrieval/test_profile.py](latest/tests/retrieval/test_profile.py.md) | 验证长期记忆偏好/命令/清除、显式意图判定、偏好套用与“老样子”复用、习惯/路由/反馈提取与建议、无记录提示 | [变更](changes/tests/retrieval/test_profile.py.md) |
| [tests/retrieval/test_chain.py](latest/tests/retrieval/test_chain.py.md) | 对照集合验证跳表求交，检查筛选、无结果、模拟生成与失败回退 | [变更](changes/tests/retrieval/test_chain.py.md) |
| [tests/mcp/support.py](latest/tests/mcp/support.py.md) | 构造 MCP 测试用合成快照与离线服务，不依赖真实数据或外网 | [变更](changes/tests/mcp/support.py.md) |
| [tests/mcp/test_service.py](latest/tests/mcp/test_service.py.md) | 验证 MCP 本地能力层：检索、目录/套装/恩宠查询、十槽复核、本地问答、配装请求构造、OCR 校验与匹配 | [变更](changes/tests/mcp/test_service.py.md) |
| [tests/mcp/test_server.py](latest/tests/mcp/test_server.py.md) | 用官方 MCP 客户端验证协议、工具/资源/提示词与 structuredContent，并验证 stdio 与 Streamable HTTP 传输 | [变更](changes/tests/mcp/test_server.py.md) |
| [tests/web/test_app.py](latest/tests/web/test_app.py.md) | 覆盖浏览器刷新恢复、JSON 回答依据、删除会话、十槽界面、风格切换、调试页上下文装配、profile/feedback API 与记忆页 | [变更](changes/tests/web/test_app.py.md) |
| [.github/workflows/ci.yml](latest/.github/workflows/ci.yml.md) | PR 与手动运行执行 Python 3.11 全量检查；主分支推送只打包上传源码包，不强制全量测试 | [变更](changes/.github/workflows/ci.yml.md) |
| [config/models/model.example.toml](latest/config/models/model.example.toml.md) | 启用高强度思考，默认输出预算调整为 4096 tokens | [变更](changes/config/models/model.example.toml.md) |
| [nioh/knowledge/equipment.py](latest/nioh/knowledge/equipment.py.md) | 规范套装名，去除用于说明人物的尾注以关联武器和防具 | [变更](changes/nioh/knowledge/equipment.py.md) |
| [nioh/models/deepseek.py](latest/nioh/models/deepseek.py.md) | 固定官方端点，默认 high 思考，只使用最终回答，忽略推理字段；提供实际系统提示词与仅问题+工具说明的 JSON 意图路由调用 | [变更](changes/nioh/models/deepseek.py.md) |
| [nioh/retrieval/dialogue.py](latest/nioh/retrieval/dialogue.py.md) | 用 SQLite 持久化本机问答，恢复限长上下文并按同主题召回旧轮次；read_context 输出窗口、预留与召回说明 | [变更](changes/nioh/retrieval/dialogue.py.md) |
| [tests/knowledge/test_equipment.py](latest/tests/knowledge/test_equipment.py.md) | 验证同名装备、属性查找、套装和恩宠阈值、守护灵跨行技能 | [变更](changes/tests/knowledge/test_equipment.py.md) |
| [tests/retrieval/test_models.py](latest/tests/retrieval/test_models.py.md) | 模拟高强度请求，验证跨进程重开数据库、删除与推理内容隔离 | [变更](changes/tests/retrieval/test_models.py.md) |
| [nioh/knowledge/catalog.py](latest/nioh/knowledge/catalog.py.md) | 按固定修订读取静态词条与装备目录，按风格匹配 Wiki，拆分五个防具位置、套装成员和适用标签 | [变更](changes/nioh/knowledge/catalog.py.md) |
| [nioh/knowledge/bonuses.py](latest/nioh/knowledge/bonuses.py.md) | 只提取明确列名的正向数值，覆盖十七类直接百分比目标并分开百分比与威力点数，合并套装与恩宠合计并标注来源差异 | [变更](changes/nioh/knowledge/bonuses.py.md) |
| [nioh/knowledge/innate.py](latest/nioh/knowledge/innate.py.md) | 绑定并校验装备单件固定效果，保留未知、无固定与已核对状态 | [变更](changes/nioh/knowledge/innate.py.md) |
| [nioh/knowledge/loadout.py](latest/nioh/knowledge/loadout.py.md) | 按位置筛选与校验实测词条，按组核对固定套装和恩宠的实穿位置、门槛、缺件与减免，并合计已激活直接加成 | [变更](changes/nioh/knowledge/loadout.py.md) |
| [nioh/web/gear.js](latest/nioh/web/gear.js.md) | 在十槽视图展示实测词条、套装与恩宠图鉴、缺件数、合并合计，并按风格在浏览器保存配装 | [变更](changes/nioh/web/gear.js.md) |
| [tests/knowledge/test_loadout.py](latest/tests/knowledge/test_loadout.py.md) | 验证部件拆分、十槽约束、主副区别、套装阈值和适用标签 | [变更](changes/tests/knowledge/test_loadout.py.md) |
| [nioh/knowledge/rolls.py](latest/nioh/knowledge/rolls.py.md) | 解析目录标记、数值区间、百分比和等级，做简繁与近似匹配并校验部位 | [变更](changes/nioh/knowledge/rolls.py.md) |
| [nioh/recognition/screenshot.py](latest/nioh/recognition/screenshot.py.md) | 限定图片类型、尺寸与像素数，使用本地 OCR 合并名称和数值框 | [变更](changes/nioh/recognition/screenshot.py.md) |
| [nioh/web/editor.js](latest/nioh/web/editor.js.md) | 管理未提交的截图、候选、勾选、手工录入、数值更改和明确确认 | [变更](changes/nioh/web/editor.js.md) |
| [tests/knowledge/test_rolls.py](latest/tests/knowledge/test_rolls.py.md) | 验证区间、繁简与全角、评级、同名范围、错字匹配、错位拒绝和数值汇总 | [变更](changes/tests/knowledge/test_rolls.py.md) |
| [tests/web/test_screenshot.py](latest/tests/web/test_screenshot.py.md) | 检查本地 OCR、文本框合并、手工确认、双宽度下的配装保存与重新编辑，以及恩宠图鉴与逐槽指定 | [变更](changes/tests/web/test_screenshot.py.md) |
