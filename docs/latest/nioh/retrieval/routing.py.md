# `nioh/retrieval/routing.py`

- **职责**　定义模型意图路由使用的固定工具定义（build_loadout、evidence_overview、free_answer）与路由系统提示词；解析并校验模型返回的 JSON 计划（目标必须属于 17 类直接目标或忍术威力、流派仅限武士/忍者/空），无效时返回 None 交给规则解析兜底
- **调用**　router_system_prompt、router_tool_lines、parse_plan，由 Assistant.retrieve 与测试调用
- **输入**　当前支持目标列表；DeepSeek.route 的原始返回文本
- **输出**　路由系统提示词、可发送给模型的工具说明行、结构化计划（tool、goal、style、reason）或 None
- **权限**　只构造问题与固定工具说明；不读取、不携带任何本机目录、词条表、历史正文或密钥
- **验证**　scripts/dev/run.ps1 test retrieval；真实 DeepSeek 意图路由调用（HTTP 200）
