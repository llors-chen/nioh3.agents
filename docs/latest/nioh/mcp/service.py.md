# `nioh/mcp/service.py`

- **职责**　为 MCP 工具提供只读本地能力：知识检索、完整问答（同 `/api/ask`）、目标配装、装备/词条/套装/恩宠查询、十槽复核、OCR 文本匹配、截图 OCR、知识图谱、目录与规则；`ask`/`recommend_build` 复用现有 Assistant 链，其余工具只读本机 Index/Loadout/Graph；校验参数与输入边界
- **调用**　`KnowledgeService(data, remote)` 及各 `search_knowledge`、`ask`、`recommend_build`、`find_affixes`、`lookup_equipment`、`lookup_set_or_grace`、`evaluate_loadout`、`match_affix_lines`、`recognize_screenshot`、`search_graph`、`catalog_sets`、`catalog_graces`、`rules`、`status`
- **输入**　问题、来源、必含词、目标/风格/勾玉/恩宠、装备选择、OCR 文本或 base64 图片、图谱关键词；本机快照与可选模型配置
- **输出**　JSON 可序列化的检索命中、完整回答与 `basis`、配装结果、匹配候选、OCR 文本与置信度、源/规则/状态
- **权限**　只读，不写配装/校正/存档；不读取本地图片路径或 URL；联网仅在 `ask(..., online=True)` 时用关键词；`--offline`/无配置时不调用模型
- **验证**　`tests/mcp/test_service.py`（4 个用例，模拟 OCR 与联网关闭）；真实 8733/快照下 `recommend_build`、`search_knowledge` 与真实 OCR 冒烟
