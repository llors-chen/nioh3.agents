# `tests/mcp/support.py`

- **职责**　为 MCP 测试构造合成知识快照（Wiki、装备、固定套装、恩宠、九十九词条），保证测试不依赖真实快照、模型或外网；`make_service()` 返回离线 `KnowledgeService`
- **调用**　被 `tests/mcp/test_service.py` 与 `tests/mcp/test_server.py` 导入；`sample_docs`、`make_service`
- **输入**　无
- **输出**　合成文档列表与离线 `KnowledgeService`
- **权限**　仅在内存中构造；不读取真实 `data/knowledge.json`、密钥或游戏文件
- **验证**　`scripts/dev/run.ps1 test mcp`
