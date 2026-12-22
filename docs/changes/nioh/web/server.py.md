# `nioh/web/server.py` 变更记录

## 版本 0.9.0 · 2026-12-23

新增 `ProfileStore`（`data/profile.sqlite`）；GET `/api/profile`、POST `/api/profile`（set/clear）、POST `/api/feedback`；`/api/ask` 接受 `user`，先处理长记忆命令/无上次配装提示，向 chain 传偏好，完成后提取习惯、路由统计并保存；静态资源新增 `/profile.js`；启动时检查 `profile.sqlite` 及 journal 路径。

验证方式为 `test_profile_feedback_api`、`test_memory_panel` 与全量测试。

## 版本 0.7.5 · 2026-12-22

`/api/ask` 接受 `online`（默认 false）并校验必须为布尔值；仅在 `/api/ask` 传入 chain，`/api/search` 等其他接口不受影响。

验证方式为 `test_turns` 的非布尔 `online` 返回 400 断言。

## 版本 0.7.1 · 2026-12-22

问答改用 Sessions.read_context 取得历史与检索说明，并将 memory 随请求传给 chain 以展示实际历史窗口、同主题预留与召回结果。

验证方式为 `scripts/dev/run.ps1 test web`。

## 版本 0.6.0 · 2026-12-22

为问答提供自由模式、记忆读取计时和诊断资源，保持纯检索接口的筛选语义及本机隔离。

验证方式为 `scripts/dev/run.ps1 test web`。

## 版本 0.4.0 · 2026-12-22

提供截图识别、文本候选、问答和配装接口，分别限制图片与 JSON 请求大小。

验证方式为 scripts/dev/run.ps1 test web。

## 版本 0.3.0 · 2026-12-22

提供本机对话、历史查询与删除、配装计算和词条查询接口。

验证方式为 scripts/dev/run.ps1 test web。

## 版本 0.2.0 · 2026-12-22

加入会话重置、输入输出敏感信息拦截和服务端配置热加载。

验证方式为 scripts/dev/run.ps1 test web。

## 版本 0.1.0 · 2026-12-22

首次纳入项目。提供同源页面、问答、检索、状态和图谱路由，限制请求大小。

验证方式为 scripts/dev/run.ps1 test web。
