# `tests/web/test_app.py`

- **职责**　验证问答、图谱、自由问答筛选、调试页切换与返回、历史恢复和清除、双宽度布局；“联网补充”复选框默认未勾选；非布尔 `online` 返回 400；断言调试页上下文装配；“回答依据”为 JSON 且刷新后恢复；`test_profile_feedback_api` 覆盖 memory 命令、`/api/profile`、`/api/feedback`、偏好与清除；`test_memory_panel` 覆盖记忆页控件、刷新持久化、反馈与清除
- **调用**　scripts/dev/run.ps1 test web
- **输入**　本机 Chrome 和临时服务合成数据
- **输出**　接口及浏览器用例报告
- **权限**　只用随机回环端口和临时浏览器配置
- **验证**　scripts/dev/run.ps1 test web（10 项通过；test_app 6 项）
