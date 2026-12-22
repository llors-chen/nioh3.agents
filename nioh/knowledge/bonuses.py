"""Count only explicitly named, positive bonuses. Never convert power into percentages."""

import re
from decimal import Decimal

GOALS = (
    "忍术伤害",
    "幻术伤害",
    "武技伤害",
    "近距离攻击伤害",
    "强攻击伤害",
    "弓伤害",
    "追击和近身刺击伤害",
    "刺击伤害",
    "忍术槽增加量",
    "装备品掉落率",
    "道具掉落率",
    "精力恢复速度",
    "火属性伤害",
    "水属性伤害",
    "雷属性伤害",
    "风属性伤害",
    "忍具术伤害",
)
POWER = "忍术威力"
POINTS = (POWER, "体力", "精力", "幸运", "崩解", "防御力", "琢技威力", "阴阳术术力", "效果持续力")
GUIDE = "https://gamewith.jp/nioh3/544574"


def discrepancy(doc):
    if (
        doc.get("item") == "大黑天"
        and doc["attrs"].get("7件效果", "").replace(" ", "") == "忍术威力+83"
    ):
        return "七件忍术威力在中文 Wiki 为 +83，GameWith 为 +98。数值以游戏面板为准。"
    return ""


def tier_values(text):
    # Require a full attribute name at a field boundary. Conditional prefixes and suffixes are excluded.
    for name in (*GOALS, *POINTS):
        suffix = r"(?![%％\d.])" if name in POINTS else r"[%％](?!\s*[（(])"
        match = re.search(
            r"(?:^|[;；、\n]|(?<=%)\s+)\s*"
            + re.escape(name)
            + r"\s*\+([0-9]+(?:\.[0-9]+)?)"
            + suffix,
            text,
        )
        if match:
            yield name, Decimal(match[1])


def percent(effect, goal):
    return dict(tier_values(effect)).get(goal, Decimal(0)) if goal in GOALS else Decimal(0)


def combined(totals, groups):
    sums = {}
    for row in totals:
        key = (row["name"], row["sum"].endswith("%"))
        sums[key] = (Decimal(row["sum"].rstrip("%")), row["slots"].copy())
    for group in groups:
        for tier in group["tiers"]:
            if not tier["active"]:
                continue
            for name, value in tier_values(tier["effect"]):
                key = (name, name in GOALS)
                total, parts = sums.get(key, (Decimal(0), []))
                sums[key] = (total + value, parts + [f"{group['name']} {tier['pieces']}件"])
    return [
        {"name": name, "sum": str(n) + ("%" if pct else ""), "slots": parts}
        for (name, pct), (n, parts) in sums.items()
    ]
