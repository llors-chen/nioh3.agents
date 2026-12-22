# 当前文件手册

[装备来源与适用范围](SOURCES.md)

| 文件 | 职责 | 历史 |
| --- | --- | --- |
| [game-root/AGENTS.md](latest/game-root/AGENTS.md.md) | 维护游戏根目录唯一的规则文件，限定项目写入边界和两层日志要求。明确密钥不得进入对话、日志、文档或交付包，约束外部资料传输 | [变更](changes/game-root/AGENTS.md.md) |
| [AGENTS.md](latest/AGENTS.md.md) | 明确装备优先级、静态来源边界、长期记忆和推理隐私规则 | [变更](changes/AGENTS.md.md) |
| [.gitignore](latest/.gitignore.md) | 排除安装资源、缓存、凭据与本地快照。排除真实模型配置、密钥及备份，只允许跟踪公开模板 | [变更](changes/.gitignore.md) |
| [pyproject.toml](latest/pyproject.toml.md) | 将项目版本更新为 0.3.0 | [变更](changes/pyproject.toml.md) |
| [uv.lock](latest/uv.lock.md) | 锁定项目版本 0.3.0，保持运行依赖不变 | [变更](changes/uv.lock.md) |
| [nioh/__init__.py](latest/nioh/__init__.py.md) | 在模块加载前关闭 LangChain 和 LangSmith 的环境追踪开关 | [变更](changes/nioh/__init__.py.md) |
| [nioh/knowledge/collect.py](latest/nioh/knowledge/collect.py.md) | 合并 Wiki、静态装备与词条资料、十槽规则及目录元数据 | [变更](changes/nioh/knowledge/collect.py.md) |
| [nioh/knowledge/store.py](latest/nioh/knowledge/store.py.md) | 校验相对路径，拒绝越界与链接，使用同目录临时文件替换快照 | [变更](changes/nioh/knowledge/store.py.md) |
| [nioh/knowledge/graph.py](latest/nioh/knowledge/graph.py.md) | 按起点、关系和终点去重，保留第一个出处并查询邻接关系。支持按属性关系名查找并优先显示对应装备主体 | [变更](changes/nioh/knowledge/graph.py.md) |
| [nioh/retrieval/skiplist.py](latest/nioh/retrieval/skiplist.py.md) | 以递增编号构造跳表，按最短列表发起多路跳跃求交 | [变更](changes/nioh/retrieval/skiplist.py.md) |
| [nioh/retrieval/search.py](latest/nioh/retrieval/search.py.md) | 通过跳表定位单件、套装和词条，按风格与部位排序 | [变更](changes/nioh/retrieval/search.py.md) |
| [nioh/retrieval/chain.py](latest/nioh/retrieval/chain.py.md) | 按装备、部位和件数生成摘答，返回可核查依据，去除内部推理 | [变更](changes/nioh/retrieval/chain.py.md) |
| [nioh/web/server.py](latest/nioh/web/server.py.md) | 提供本机对话、历史查询与删除、配装计算和词条查询接口 | [变更](changes/nioh/web/server.py.md) |
| [nioh/web/index.html](latest/nioh/web/index.html.md) | 提供十槽配装、套装图鉴、词条筛选、历史管理和回答区域 | [变更](changes/nioh/web/index.html.md) |
| [nioh/web/app.js](latest/nioh/web/app.js.md) | 实现历史恢复与删除、证据展示、来源链接和配装页导航 | [变更](changes/nioh/web/app.js.md) |
| [nioh/web/style.css](latest/nioh/web/style.css.md) | 布局十槽卡片、词条列表、会话控件及回答依据，适配移动端 | [变更](changes/nioh/web/style.css.md) |
| [nioh/web/hills.svg](latest/nioh/web/hills.svg.md) | 绘制页面下方的山景、松树与鸟居 | [变更](changes/nioh/web/hills.svg.md) |
| [scripts/dev/run.ps1](latest/scripts/dev/run.ps1.md) | 统一创建开发环境、运行采集、服务、分模块测试、检查和打包 | [变更](changes/scripts/dev/run.ps1.md) |
| [scripts/ci/docs.py](latest/scripts/ci/docs.py.md) | 核对分级路径、文档字段与项目及文件日志；CI 比较基准提交。检查私有模型文件、疑似凭据和模型模板文档，错误信息不显示密钥 | [变更](changes/scripts/ci/docs.py.md) |
| [scripts/ci/package.py](latest/scripts/ci/package.py.md) | 按目录和扩展名选择源码、测试、配置与文档形成交付包。模型目录仅打包公开模板，排除本机密钥和私有配置 | [变更](changes/scripts/ci/package.py.md) |
| [tests/knowledge/test_sources.py](latest/tests/knowledge/test_sources.py.md) | 验证路径边界、硬链接、目录扫描、解析、图谱及失败时保留快照 | [变更](changes/tests/knowledge/test_sources.py.md) |
| [tests/retrieval/test_chain.py](latest/tests/retrieval/test_chain.py.md) | 对照集合验证跳表求交，检查筛选、无结果、模拟生成与失败回退 | [变更](changes/tests/retrieval/test_chain.py.md) |
| [tests/web/test_app.py](latest/tests/web/test_app.py.md) | 覆盖浏览器刷新恢复、删除会话、十槽界面和风格切换 | [变更](changes/tests/web/test_app.py.md) |
| [.github/workflows/ci.yml](latest/.github/workflows/ci.yml.md) | 在推送、PR 和手动运行时执行双版本检查，主分支推送成功后上传源码包 | [变更](changes/.github/workflows/ci.yml.md) |
| [config/models/model.example.toml](latest/config/models/model.example.toml.md) | 启用高强度思考，默认输出预算调整为 4096 tokens | [变更](changes/config/models/model.example.toml.md) |
| [nioh/knowledge/equipment.py](latest/nioh/knowledge/equipment.py.md) | 规范套装名，去除用于说明人物的尾注以关联武器和防具 | [变更](changes/nioh/knowledge/equipment.py.md) |
| [nioh/models/deepseek.py](latest/nioh/models/deepseek.py.md) | 固定官方端点，默认 high 思考，只使用最终回答，忽略推理字段 | [变更](changes/nioh/models/deepseek.py.md) |
| [nioh/retrieval/dialogue.py](latest/nioh/retrieval/dialogue.py.md) | 用 SQLite 持久化本机问答，恢复限长上下文并按同主题召回旧轮次 | [变更](changes/nioh/retrieval/dialogue.py.md) |
| [tests/knowledge/test_equipment.py](latest/tests/knowledge/test_equipment.py.md) | 验证同名装备、属性查找、套装和恩宠阈值、守护灵跨行技能 | [变更](changes/tests/knowledge/test_equipment.py.md) |
| [tests/retrieval/test_models.py](latest/tests/retrieval/test_models.py.md) | 模拟高强度请求，验证跨进程重开数据库、删除与推理内容隔离 | [变更](changes/tests/retrieval/test_models.py.md) |
| [nioh/knowledge/catalog.py](latest/nioh/knowledge/catalog.py.md) | 按固定修订读取静态词条与装备目录，按风格匹配 Wiki，拆分五个防具位置、套装成员和适用标签 | [变更](changes/nioh/knowledge/catalog.py.md) |
| [nioh/knowledge/loadout.py](latest/nioh/knowledge/loadout.py.md) | 按十个位置校验装备，区分主副武器并试算恩宠与套装件数，按武器种类和部位筛选词条 | [变更](changes/nioh/knowledge/loadout.py.md) |
| [nioh/web/gear.js](latest/nioh/web/gear.js.md) | 提供分风格配装、套装图鉴和按位置查词条的交互 | [变更](changes/nioh/web/gear.js.md) |
| [tests/knowledge/test_loadout.py](latest/tests/knowledge/test_loadout.py.md) | 验证部件拆分、十槽约束、主副区别、套装阈值和适用标签 | [变更](changes/tests/knowledge/test_loadout.py.md) |
