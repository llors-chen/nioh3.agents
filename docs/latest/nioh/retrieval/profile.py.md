# `nioh/retrieval/profile.py`

- **职责**　本机长期记忆与习惯/路由分析：按用户保存跨对话偏好（默认风格、勾玉、常用恩宠）与上次配装；解析“记住…/以后默认…/清除长期记忆”等自然语言命令与“老样子/照旧/按我习惯”复用；每轮提取目标、风格、恩宠、主题、模式、配装次数及路由去向（模型工具/未启用/未采用/未调用、回退、本地意图接手、联网补充）；汇总反馈（有帮助/没帮助、按模式与路由）并生成本机建议；提供 `view`、`set_preferences`、`clear`、`intercept`、`observe`、`feedback`
- **调用**　`ProfileStore(path)`；`profile.intercept`、`observe`、`feedback`、`view` 由 `nioh/web/server.py` 调用；`recall_requested`、`build_recall_question`、`apply_preferences` 由 `chain.retrieve` 调用
- **输入**　本机用户标识、问题、回答/诊断结果、已知恩宠名；偏好/反馈请求
- **输出**　偏好与上次配装、习惯计数、路由统计与最近记录、反馈汇总、本机建议；记忆命令结果或 `None`
- **权限**　仅写本机 `data/profile.sqlite`（测试用内存库）；不保存原始问题或回答文本，只存提取后的主题/目标/风格/恩宠/模式/计数；不发送给外部模型或联网；`clear` 只删本用户档案与反馈，不影响对话记录
- **验证**　`tests/retrieval/test_profile.py` 6 项；真实记忆页/命令/反馈冒烟
