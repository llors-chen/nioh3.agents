# `nioh/mcp/server.py`

- **职责**　用官方 `mcp` SDK 的 FastMCP 暴露 10 个工具（`search_knowledge`、`ask_nioh`、`recommend_build`、`find_affixes`、`lookup_equipment`、`lookup_set_or_grace`、`evaluate_loadout`、`match_affix_lines`、`recognize_screenshot`、`search_graph`）、6 个固定资源（status/guide/sources/sets/graces/rules）、1 个模板资源（`nioh://equipment/{style}/{slot}`）与 3 个提示词（`answer_with_nioh`、`build_with_nioh`、`review_screenshot`）；声明服务端 instructions 与只读/本地优先边界；工具返回 JSON 文本与 structuredContent
- **调用**　`create_server(service=None, host="127.0.0.1", port=8740)`，由 `nioh.mcp.__main__` 或测试调用；`server.run(transport="stdio"|"streamable-http")`
- **输入**　MCP initialize/list/call/read/get 请求；工具参数；本地 `KnowledgeService`
- **输出**　MCP 工具结果、资源文本、提示词消息、协议初始化信息
- **权限**　只读；HTTP 只绑定回环；图片仅接受 base64；不输出密钥或本机私有历史；联网仅在 `ask_nioh(online=True)` 时启用
- **验证**　`tests/mcp/test_server.py`（内存协议、真实 stdio 与 Streamable HTTP 客户端）；官方 MCP SDK 客户端初始化、工具/资源/提示词冒烟
