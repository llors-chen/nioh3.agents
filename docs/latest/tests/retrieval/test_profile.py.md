# `tests/retrieval/test_profile.py`

- **职责**　验证长期记忆存储与偏好（命令解析、设置/清除、字段校验）、自然语言命令的显式意图判定、偏好套用与“老样子”问题构造、chain 套用偏好/复用上次配装/显式写法优先、习惯与路由提取、反馈汇总与建议、无上次配装时的记忆提示
- **调用**　`scripts/dev/run.ps1 test retrieval`
- **输入**　内存 `ProfileStore`、合成快照与离线模型对象
- **输出**　pytest 报告
- **权限**　仅内存；不联网、不使用真实密钥、不读取真实快照
- **验证**　`tests/retrieval/test_profile.py`（6 项通过）
