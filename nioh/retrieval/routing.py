"""Model-assisted intent routing. Only the user question and fixed tool schema are sent."""

import json
import re

from ..knowledge.bonuses import GOALS, POWER

GOAL_OPTIONS = (*GOALS, POWER)

ROUTER_TOOLS = (
    {
        "名称": "build_loadout",
        "用途": "用户要一套按某目标最大化的配装",
        "参数": "goal 必填（支持目标之一）、style 可选（武士/忍者/空）",
    },
    {
        "名称": "evidence_overview",
        "用途": "用户询问某目标的增伤、加成效果、来源或怎么提升，而不是直接要方案",
        "参数": "goal 必填（支持目标之一）、style 可选（武士/忍者/空）",
    },
    {
        "名称": "free_answer",
        "用途": "目标不在支持列表、问题与配装或增伤无关、或需要澄清",
        "参数": "无需参数",
    },
)


def router_tool_lines():
    return [f"{t['名称']} ｜ {t['用途']} ｜ 参数：{t['参数']}" for t in ROUTER_TOOLS]


def router_system_prompt():
    return "\n".join(
        [
            "你是仁王3助手的意图路由器。你只能看到用户问题和工具定义，看不到任何本机装备数据；不得编造游戏数值或引用。",
            "只输出一个 JSON 对象，不要输出解释、Markdown 或代码块。",
            "可用工具：",
            *[f"{i}. {line}" for i, line in enumerate(router_tool_lines(), 1)],
            "支持的 goal 列表：" + "、".join(GOAL_OPTIONS) + "。",
            (
                "决策规则：用户要配装、搭配、给我一套、最高、怎么配或推荐装备等方案时选择 "
                "build_loadout；询问效果有哪些、怎么提升、怎么增加、来源或哪里来时选择 "
                "evidence_overview；目标不在列表、与配装或增伤无关或需要澄清时选择 free_answer。"
            ),
            "未指定流派时 style 留空，不要臆断流派；goal 必须逐字取自支持列表。",
            'JSON 格式：{"tool":"build_loadout|evidence_overview|free_answer","goal":"...","style":"武士|忍者|","reason":"不超过30字"}',
        ]
    )


def parse_plan(content):
    """Validate the model's routing JSON; return None so the caller can fall back to rules."""
    if not isinstance(content, str):
        return None
    match = re.search(r"\{.*\}", content.strip(), re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    tool = data.get("tool")
    if tool not in {t["名称"] for t in ROUTER_TOOLS}:
        return None
    goal = data.get("goal", "") or ""
    style = data.get("style", "") or ""
    if not isinstance(goal, str) or not isinstance(style, str):
        return None
    if tool in ("build_loadout", "evidence_overview"):
        if goal not in GOAL_OPTIONS:
            return None
    else:
        goal = ""
    if style not in ("", "武士", "忍者"):
        style = ""
    return {
        "tool": tool,
        "goal": goal,
        "style": style,
        "reason": str(data.get("reason", ""))[:80],
    }
