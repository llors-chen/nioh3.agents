# `tests/mcp/test_service.py`

- **职责**　验证 MCP 本地能力层：状态/检索/图谱、装备/词条/套装/恩宠查询、十槽复核、完整问答（本地意图、资料摘答）、目标配装的问题构造与参数校验、截图 OCR 的 base64 校验与匹配（OCR 以 monkeypatch 模拟，不加载真实 OCR 引擎）
- **调用**　`scripts/dev/run.ps1 test mcp`
- **输入**　合成文档与离线模型对象
- **输出**　pytest 报告
- **权限**　仅内存；模拟 OCR；不联网、不使用真实密钥、不读取真实快照
- **验证**　`tests/mcp/test_service.py`（5 项通过）
