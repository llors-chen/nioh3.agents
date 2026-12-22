# `nioh/web/profile.js`

- **职责**　实现“记忆”页：生成本机稳定用户标识；读取并展示偏好、上次配装、习惯、路由分析、反馈统计与本机建议；设置默认风格/默认不带勾玉、清除长期记忆；每条回答下方“有帮助/没帮助”反馈按钮
- **调用**　由首页延迟加载；`openProfile`、`loadProfile`、`setProfile`、`addFeedback`、`getUser`
- **输入**　`/api/profile`、`/api/feedback` 返回；用户控件操作
- **输出**　记忆页 DOM、反馈请求与状态、用户标识
- **权限**　仅与本机同源接口通信；用户标识存 `localStorage`；无外链、无外部脚本
- **验证**　`tests/web/test_app.py` 的 `test_memory_panel`（记忆页、默认风格保存与刷新、记忆命令、反馈、清除）
