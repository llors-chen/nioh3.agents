"""MCP server exposing Nioh 3 knowledge, tools, builds and screenshot OCR over stdio or Streamable HTTP."""

import json
from typing import Any
from urllib.parse import unquote

from mcp.server.fastmcp import FastMCP

from ..knowledge import store
from ..knowledge.catalog import SLOTS
from ..knowledge.loadout import STYLES
from .service import GOALS_INPUT, KnowledgeService

INSTRUCTIONS = """仁王3本地知识与配装 MCP 服务（只读，默认本地优先）。
- 数据来自本机快照：Wiki、装备、词条、固定套装、恩宠与配装规则；不读取游戏进程或存档，不写入配装。
- 工具选择：先 search_knowledge / lookup_equipment / lookup_set_or_grace / find_affixes 查资料；完整问答用 ask_nioh；按目标求配装用 recommend_build；核对十槽用 evaluate_loadout；图片先 recognize_screenshot，再按需 match_affix_lines。
- 本地工具（search_knowledge / find_affixes / lookup_* / evaluate_loadout / match_affix_lines / recognize_screenshot / search_graph）不调用远程模型。ask_nioh / recommend_build 在已配置 DeepSeek 时可能用其做意图路由或自由回答：只发送问题和固定工具定义，不发送本机目录、词条表或私有历史。
- 联网默认关闭：ask_nioh 只有 online=true 才用关键词联网补充（只发送“仁王3 + 关键词”），优先采用本地资料。
- 数值口径：配装只汇总已收录的固定词条、固定套装与恩宠门槛；随机词条、角色能力、武家和实战乘区未计入，不能当作最终伤害。
- 引用：ask_nioh 返回 answer、sources 与 basis（结构化回答依据、引用编号、限制）。回答时保留引用编号，不要编造数值或来源。
- 图片：recognize_screenshot 只接收 base64 编码的 PNG/JPEG/WEBP（不接受本地路径或 URL）；OCR 结果须由用户核对。"""

GUIDE = """# 仁王3知识助手 MCP

本地只读 MCP 服务：把本项目的知识检索、装备/词条/套装/恩宠查询、配装试算、十槽复核、知识图谱、截图 OCR 暴露给个人 Agent。

## 加载方式

- **stdio（最通用）**：在工作目录 `_agents` 下用项目虚拟环境运行 `.venv\\\\Scripts\\\\python.exe -m nioh.mcp`（macOS/Linux 为 `.venv/bin/python -m nioh.mcp`）。个人 Agent 配置里把 command 指向该 Python、args 为 `["-m", "nioh.mcp"]`、cwd 指向 `_agents`。
- **Streamable HTTP**：`.venv\\\\Scripts\\\\python.exe -m nioh.mcp --http --port 8740`，个人 Agent 连接 `http://127.0.0.1:8740/mcp`。只绑定回环地址。
- 加 `--offline` 可强制不加载 DeepSeek：`ask_nioh` / `recommend_build` 仍按本机规则与证据工作，但不会调用模型。

## 工具地图

| 工具 | 用途 |
|---|---|
| `search_knowledge` | 按关键词/必含词检索本机资料（Wiki、装备、词条、套装、恩宠） |
| `lookup_equipment` | 按风格、槽位、关键词查装备目录 |
| `lookup_set_or_grace` | 查固定套装或恩宠的件数门槛与效果 |
| `find_affixes` | 按部位标签与关键词查词条表候选 |
| `evaluate_loadout` | 对十槽选择做固定词条/套装/恩宠门槛复核 |
| `match_affix_lines` | 把截图 OCR 文本匹配到装备、固定词条与词条候选 |
| `recognize_screenshot` | OCR 用户提供的 base64 截图；可顺带匹配装备槽位 |
| `search_graph` | 查询知识图谱关系 |
| `ask_nioh` | 完整问答：模型意图路由、证据检索、配装试算、本地/联网意图推断；可选 `online=true` |
| `recommend_build` | 按目标、风格、勾玉与恩宠直接求配装，返回结论、十槽表与依据 |

资源：`nioh://status`、`nioh://guide`、`nioh://sources`、`nioh://sets`、`nioh://graces`、`nioh://rules`、`nioh://equipment/{style}/{slot}`。

提示词：`answer_with_nioh`、`build_with_nioh`、`review_screenshot`。

## 推荐用法

1. 普通资料问题：先 `search_knowledge`；或直接 `ask_nioh(question, source="wiki" | "catalog" | "all")`。
2. 配装问题：`recommend_build(goal="忍术伤害", style="忍者", allow_amulet=true, graces=[])`，或 `ask_nioh("给我一套...配装")`。返回 `basis.证据` 可逐条核对。
3. 图片问题：调用方把用户截图转为 base64 传入 `recognize_screenshot(image_base64, style="武士", slot="主武器")`；OCR 文本需用户核对，不自动保存。
4. 追问：MCP 调用本身无会话记忆；由个人 Agent 维护对话上下文，并把必要上下文写进 `question`。

## 边界

- 默认本地优先；联网仅 `online=true` 时启用，只发送关键词。
- 不读取游戏进程、存档或任意本地文件路径；截图只接受 base64 字节。
- 配装结果是已收录固定来源的确定性合计，不含随机词条、角色属性、武家与实战乘区，也不是最终伤害预测。
- 不写入配装、校正、存档或词条表；所有工具只读。
"""


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=2)


def create_server(service=None, *, host="127.0.0.1", port=8740):
    """Create a FastMCP server; call .run(transport="stdio"|"streamable-http")."""
    service = service or KnowledgeService()
    mcp = FastMCP(
        "nioh3-agents",
        instructions=INSTRUCTIONS,
        host=host,
        port=port,
        json_response=True,
        stateless_http=True,
        max_request_body_size=16 * 1024 * 1024,
    )

    def tool(**kwargs):
        return mcp.tool(structured_output=True, **kwargs)

    @tool(description="按关键词检索本机仁王3资料（Wiki、装备、词条、套装、恩宠）。只读，不联网。")
    def search_knowledge(
        question: str, source: str = "all", required: list[str] | None = None, limit: int = 5
    ) -> dict[str, Any]:
        return service.search_knowledge(question, source, required, limit)

    @tool(
        description=(
            "运行完整仁王3问答链（同网页 /api/ask）：本地检索、目标配装/增伤依据、意图路由、"
            "可选联网补充。默认本地优先，online 默认 false。返回 answer、mode、sources、basis。"
        )
    )
    def ask_nioh(
        question: str,
        source: str = "all",
        online: bool = False,
        required: list[str] | None = None,
    ) -> dict[str, Any]:
        return service.ask(question, source, online, required)

    @tool(
        description=(
            "按目标求配装（确定性试算，返回十槽表与依据）。goal 支持："
            + "、".join(GOALS_INPUT)
            + "；style 可为空、武士、忍者；graces 为已收录恩宠名列表。"
        )
    )
    def recommend_build(
        goal: str,
        style: str = "",
        allow_amulet: bool = True,
        graces: list[str] | None = None,
    ) -> dict[str, Any]:
        return service.recommend_build(goal, style, allow_amulet, graces)

    @tool(description="按部位标签（tag）与关键词查词条表候选；空关键词可列出该部位候选。只读。")
    def find_affixes(query: str, tag: str = "", limit: int = 20) -> dict[str, Any]:
        return service.find_affixes(query, tag, limit)

    @tool(description="按风格、槽位与关键词查询装备目录；style/slot 为空表示不限。只读。")
    def lookup_equipment(
        style: str = "", slot: str = "", query: str = "", limit: int = 50
    ) -> dict[str, Any]:
        return service.lookup_equipment(style, slot, query, limit)

    @tool(description="按名称或子串查询固定套装、恩宠的件数门槛与效果。只读。")
    def lookup_set_or_grace(name: str) -> dict[str, Any]:
        return service.lookup_set_or_grace(name)

    @tool(
        description=(
            "用 Loadout.evaluate 复核十槽选择：choices 为 {槽位: {id, grace?, rolls?}}，"
            "返回每槽生效项、套装/恩宠门槛、合计。只读，不保存。"
        )
    )
    def evaluate_loadout(style: str, choices: dict) -> dict[str, Any]:
        return service.evaluate_loadout(style, choices)

    @tool(
        description=(
            "把 OCR 文本行匹配到当前槽位的装备、固定词条与词条候选。"
            "需提供 style（武士/忍者）、slot（十槽之一）与可选 item_id。只读。"
        )
    )
    def match_affix_lines(
        lines: list[str], style: str, slot: str, item_id: str = ""
    ) -> dict[str, Any]:
        return service.match_affix_lines(lines, style, slot, item_id)

    @tool(
        description=(
            "识别用户提供的装备截图（base64 的 PNG/JPEG/WEBP，不接受路径/URL；上限 10MB）。"
            "可同时给 style 与 slot 返回装备/词条匹配候选。只读，不保存图片或校正。"
        )
    )
    def recognize_screenshot(
        image_base64: str, style: str = "", slot: str = "", item_id: str = ""
    ) -> dict[str, Any]:
        return service.recognize_screenshot(image_base64, style, slot, item_id)

    @tool(description="按左值/关系/右值文本查询知识图谱关系。只读。")
    def search_graph(query: str, limit: int = 30) -> dict[str, Any]:
        return service.search_graph(query, limit)

    @mcp.resource(
        "nioh://status", mime_type="application/json", description="快照统计、版本与模型配置状态"
    )
    def status_resource() -> str:
        return _json(service.status())

    @mcp.resource(
        "nioh://guide", mime_type="text/markdown", description="MCP 加载方式、工具地图、用法与边界"
    )
    def guide_resource() -> str:
        return GUIDE

    @mcp.resource(
        "nioh://sources", mime_type="text/markdown", description="数据来源、校对范围与使用限制"
    )
    def sources_resource() -> str:
        return store.checked("docs/SOURCES.md").read_text(encoding="utf8")

    @mcp.resource("nioh://sets", mime_type="application/json", description="全部固定套装及件数效果")
    def sets_resource() -> str:
        return _json(service.catalog_sets())

    @mcp.resource(
        "nioh://graces", mime_type="application/json", description="全部恩宠、旅途分组与件数效果"
    )
    def graces_resource() -> str:
        return _json(service.catalog_graces())

    @mcp.resource("nioh://rules", mime_type="application/json", description="十槽位置与配装规则")
    def rules_resource() -> str:
        return _json(service.rules())

    @mcp.resource(
        "nioh://equipment/{style}/{slot}",
        mime_type="application/json",
        description="按风格（武士/忍者）和槽位列出的装备目录",
    )
    def equipment_resource(style: str, slot: str) -> str:
        style = unquote(style)
        slot = unquote(slot)
        if style not in STYLES or slot not in SLOTS:
            raise ValueError("style 仅支持武士、忍者；slot 需为十槽之一")
        return _json(
            {
                "style": style,
                "slot": slot,
                "items": service.lookup_equipment(style, slot, limit=100)["items"],
            }
        )

    @mcp.prompt(
        title="Nioh 3 问答（本地证据优先）",
        description="让个人 Agent 按本地证据回答仁王3问题并保留引用",
    )
    def answer_with_nioh(question: str) -> str:
        return (
            "你正在使用本机仁王3知识助手。请先调用 `ask_nioh` 回答下面的问题；"
            "如答案提到证据不足或随机词条，请明确说明边界。保留回答中的引用编号与来源，"
            "不要编造资料以外的数值。默认本地优先，除非我明确要求，否则不要启用联网补充。\n\n"
            f"问题：{question}"
        )

    @mcp.prompt(
        title="Nioh 3 配装（固定来源十槽）",
        description="让个人 Agent 用 recommend_build 生成并解释配装表",
    )
    def build_with_nioh(goal: str, style: str = "") -> str:
        return (
            "请调用 `recommend_build` 为下面的目标生成配装（必要时检查返回的 `basis` 与 `sources`）。"
            "向用户按“恩宠需求 → 分部位配装（部位/装备/词条/恩宠/加成）→ 套装效果 → 恩宠效果 → 其他加成”"
            "展示，并注明未计入随机词条、角色属性、武家与实战乘区。"
            f"\n\n目标：{goal}；风格：{style or '按目标自动'}。"
        )

    @mcp.prompt(
        title="Nioh 3 截图识别",
        description="指导个人 Agent 安全地识别装备截图并核对候选",
    )
    def review_screenshot(style: str = "武士", slot: str = "主武器") -> str:
        return (
            "请让用户提供装备截图；把 PNG/JPEG/WEBP 转为 base64 后调用 "
            f'`recognize_screenshot(image_base64, style="{style}", slot="{slot}")`。'
            "OCR 文本与匹配候选只是建议，必须让用户确认装备名、固定词条和实际词条后再使用；"
            "不要保存图片、不要修改配装或词条表。"
        )

    return mcp
