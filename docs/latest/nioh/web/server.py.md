# `nioh/web/server.py`

- **职责**　为问答提供自由模式、记忆读取计时和诊断资源，保持纯检索接口的筛选语义及本机隔离；校验并传递 `online`（默认 false，仅 `/api/ask` 生效；默认本地优先）与 `user`；处理 `/api/profile`（GET 查看、POST set/clear）、`/api/feedback`（记录反馈）；在 `/api/ask` 中先处理长期记忆命令/无记录提示，把用户偏好传给 chain，完成后提取习惯与路由统计并保存；持久化 `data/profile.sqlite`
- **调用**　scripts/dev/run.ps1 serve
- **输入**　同源请求、图片字节、配装、对话和配置
- **输出**　本机 8733 端口的静态资源（含 `/profile.js`）及 JSON：问答、profile、feedback 等
- **权限**　绑定回环地址，只读配置和静态文件，仅写本地会话库与 `data/profile.sqlite`；档案不含原始问答文本；不把偏好/习惯发给外部模型；`/api/profile`、`/api/feedback` 与问答同为同源校验
- **验证**　scripts/dev/run.ps1 test web；`test_turns` 断言非布尔 `online` 返回 400；`test_profile_feedback_api` 验证 profile/feedback/记忆命令/越界；`test_memory_panel` 验证记忆页
