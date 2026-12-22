# 当前文件手册

| 文件 | 职责 | 历史 |
| --- | --- | --- |
| [game-root/AGENTS.md](latest/game-root/AGENTS.md.md) | 维护游戏根目录唯一的规则文件，限定项目写入边界和两层日志要求 | [变更](changes/game-root/AGENTS.md.md) |
| [AGENTS.md](latest/AGENTS.md.md) | 约束开发代理的权限、目录、文档与交付流程 | [变更](changes/AGENTS.md.md) |
| [.gitignore](latest/.gitignore.md) | 排除安装资源、缓存、凭据与本地快照 | [变更](changes/.gitignore.md) |
| [pyproject.toml](latest/pyproject.toml.md) | 声明运行依赖、开发工具与测试入口 | [变更](changes/pyproject.toml.md) |
| [uv.lock](latest/uv.lock.md) | 固定不同平台和解释器下的依赖版本与来源 | [变更](changes/uv.lock.md) |
| [nioh/__init__.py](latest/nioh/__init__.py.md) | 在模块加载前关闭 LangChain 和 LangSmith 的环境追踪开关 | [变更](changes/nioh/__init__.py.md) |
| [nioh/knowledge/collect.py](latest/nioh/knowledge/collect.py.md) | 读取固定 Wiki 页面，按标题和正文分段，统计游戏目录及文件大小 | [变更](changes/nioh/knowledge/collect.py.md) |
| [nioh/knowledge/store.py](latest/nioh/knowledge/store.py.md) | 校验相对路径，拒绝越界与链接，使用同目录临时文件替换快照 | [变更](changes/nioh/knowledge/store.py.md) |
| [nioh/knowledge/graph.py](latest/nioh/knowledge/graph.py.md) | 按起点、关系和终点去重，保留第一个出处并查询邻接关系 | [变更](changes/nioh/knowledge/graph.py.md) |
| [nioh/retrieval/skiplist.py](latest/nioh/retrieval/skiplist.py.md) | 以递增编号构造跳表，按最短列表发起多路跳跃求交 | [变更](changes/nioh/retrieval/skiplist.py.md) |
| [nioh/retrieval/search.py](latest/nioh/retrieval/search.py.md) | 建立中英文倒排表，按来源与必含词求交，按词频权重和标题相关性排序 | [变更](changes/nioh/retrieval/search.py.md) |
| [nioh/retrieval/chain.py](latest/nioh/retrieval/chain.py.md) | 串联 LangChain 检索与回答，有证据时默认摘答，设置模型名后启用本机生成 | [变更](changes/nioh/retrieval/chain.py.md) |
| [nioh/web/server.py](latest/nioh/web/server.py.md) | 提供同源页面、问答、检索、状态和图谱路由，限制请求大小 | [变更](changes/nioh/web/server.py.md) |
| [nioh/web/index.html](latest/nioh/web/index.html.md) | 组织对话、来源选择、必含词、问题样例及图谱导航 | [变更](changes/nioh/web/index.html.md) |
| [nioh/web/app.js](latest/nioh/web/app.js.md) | 发送查询、绘制来源与可点击的图谱关系，清除当前视图 | [变更](changes/nioh/web/app.js.md) |
| [nioh/web/style.css](latest/nioh/web/style.css.md) | 设定问答与关系视图的排版及小屏断点 | [变更](changes/nioh/web/style.css.md) |
| [nioh/web/hills.svg](latest/nioh/web/hills.svg.md) | 绘制页面下方的山景、松树与鸟居 | [变更](changes/nioh/web/hills.svg.md) |
| [scripts/dev/run.ps1](latest/scripts/dev/run.ps1.md) | 统一创建开发环境、运行采集、服务、分模块测试、检查和打包 | [变更](changes/scripts/dev/run.ps1.md) |
| [scripts/ci/docs.py](latest/scripts/ci/docs.py.md) | 核对分级路径、文档字段与项目及文件日志；CI 比较基准提交 | [变更](changes/scripts/ci/docs.py.md) |
| [scripts/ci/package.py](latest/scripts/ci/package.py.md) | 按目录和扩展名选择源码、测试、配置与文档形成交付包 | [变更](changes/scripts/ci/package.py.md) |
| [tests/knowledge/test_sources.py](latest/tests/knowledge/test_sources.py.md) | 验证路径边界、硬链接、目录扫描、解析、图谱及失败时保留快照 | [变更](changes/tests/knowledge/test_sources.py.md) |
| [tests/retrieval/test_chain.py](latest/tests/retrieval/test_chain.py.md) | 对照集合验证跳表求交，检查筛选、无结果、模拟生成与失败回退 | [变更](changes/tests/retrieval/test_chain.py.md) |
| [tests/web/test_app.py](latest/tests/web/test_app.py.md) | 验证 HTTP 路由、跨来源拒绝、窄屏和桌面问答、图谱与来源切换 | [变更](changes/tests/web/test_app.py.md) |
| [.github/workflows/ci.yml](latest/.github/workflows/ci.yml.md) | 在推送、PR 和手动运行时执行双版本检查，主分支推送成功后上传源码包 | [变更](changes/.github/workflows/ci.yml.md) |
