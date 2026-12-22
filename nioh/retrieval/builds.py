"""Rank compatible, documented percentage bonuses and verify the winner as a loadout."""

import re
from decimal import Decimal
from itertools import combinations

from ..knowledge.catalog import SLOTS
from ..knowledge.rolls import canonical, fixed_rows

GOALS = (
    "忍术伤害",
    "武技伤害",
    "近距离攻击伤害",
    "强攻击伤害",
    "弓伤害",
    "忍术槽增加量",
    "装备品掉落率",
    "道具掉落率",
    "精力恢复速度",
    "火属性伤害",
    "水属性伤害",
    "雷属性伤害",
)
SLOT_BITS = {slot: 1 << i for i, slot in enumerate(SLOTS)}


def objective(question):
    q = (
        canonical(question)
        .replace("忍术输出", "忍术伤害")
        .replace("忍术增伤", "忍术伤害")
        .replace("近战伤害", "近距离攻击伤害")
    )
    goal = next((g for g in GOALS if g in q.replace("忍术伤害吸取体力", "")), None)
    if not goal or not re.search(
        "配装|搭配|配一套|给我一套|怎么配|最大化|堆满|堆高|怎么堆|出装", q
    ):
        return None
    styles = re.findall("武士|忍者", q)
    style = styles[-1] if styles else ("忍者" if goal.startswith("忍术") else "武士")
    amulet = not re.search(
        r"(?:不|没|无|禁|去掉|排除|缺|拿掉).{0,8}勾玉|勾玉.{0,3}(?:没有|不用)", q
    )
    return goal, style, amulet


def percent(effect, goal):
    match = re.search(r"(?:^|[\s;；、])" + re.escape(goal) + r"\s*\+([0-9]+(?:\.[0-9]+)?)%", effect)
    return Decimal(match[1]) if match else Decimal(0)


def recommend(gear, sets, target, run=None):
    goal, style, allow_amulet = target
    pieces = [d for d in gear.items.values() if d["style"] in (style, "通用")]
    amulet = next((d for d in pieces if d["item"] == "八尺琼勾玉"), None)
    # Each group is either one physical item or one set. Keep the best score per occupied slot mask.
    groups = []
    for d in pieces:
        amount = sum(
            Decimal(f["value"].rstrip("%"))
            for f in fixed_rows(d)
            if f["name"] == goal and f["unit"] == "%"
        )
        if amount > 0 and "套装" not in d["attrs"]:
            groups.append([(SLOT_BITS[s], amount, {s: d}) for s in d["slots"] if s != "副武器"])
    best = (Decimal(0), {})
    visited = 0
    for reduction in range(2 if allow_amulet and amulet else 1):
        variants = []
        for d in sets:
            if d["style"] != style:
                continue
            name = d["item"]
            bonuses = {
                n: percent(v, goal) for n, v in gear.bonuses[name].items() if percent(v, goal)
            }
            if not bonuses:
                continue
            available = {}
            for uid in d["members"]:
                p = gear.items[uid]
                for slot in p["slots"]:
                    available.setdefault(slot, []).append(p)
            rows = []
            for n in bonuses:
                count = max(1, n - reduction)
                for slots in combinations(available, count):
                    pick = {}
                    used = set()
                    for s in slots:
                        p = next((d for d in available[s] if d["uid"] not in used), None)
                        if p:
                            pick[s] = p
                            used.add(p["uid"])
                    if len(pick) != count:
                        continue
                    amount = sum(v for m, v in bonuses.items() if m <= count + reduction)
                    rows.append((sum(SLOT_BITS[s] for s in slots), amount, pick))
            variants.append(rows)
        initial = {"饰品一": amulet} if reduction else {}
        states = {SLOT_BITS["饰品一"] if reduction else 0: (Decimal(0), initial)}
        for group in groups + variants:
            pending = states.copy()
            for mask, (score, pick) in states.items():
                for other, value, additions in group:
                    if mask & other:
                        continue
                    visited += 1
                    if score + value > pending.get(mask | other, (0,))[0]:
                        pending[mask | other] = (score + value, {**pick, **additions})
            states = pending
        best = max([best, *states.values()], key=lambda x: (x[0], -len(x[1]), "饰品一" not in x[1]))
    score, picks = best
    if not picks:
        return None
    choices = {s: {"id": picks[s]["uid"]} for s in SLOTS if s in picks}
    if run:
        run.add(
            "候选排序",
            "recommend",
            {"目标": goal, "风格": style, "允许勾玉": allow_amulet},
            {"比较组合数": visited, "候选分值": f"{score}%", "建议位置": choices},
        )
    result = gear.evaluate(style, choices)
    docs = []

    def cite(d):
        if d not in docs:
            docs.append(d)
        return f"[{docs.index(d) + 1}]"

    checked = Decimal(0)
    rows = []
    notes = []
    for entry in result["entries"]:
        p = picks[entry["slot"]]
        if entry["set"]:
            ref = next(d for d in sets if d["style"] == style and d["item"] == entry["set"])
            effect = entry["set"] + " " + cite(ref)
        else:
            effect = entry["effect"] + " " + cite(p)
        rows.append(f"| {entry['slot']} | {p['item']} | {effect} |")
    for row in result["totals"]:
        if row["name"] == goal and row["sum"].endswith("%"):
            checked += Decimal(row["sum"][:-1])
            notes.append(f"- 固定词条 **+{row['sum']}**")
    for group in result["sets"]:
        for tier in group["tiers"]:
            v = percent(tier["effect"], goal)
            if v and tier["active"]:
                checked += v
                notes.append(
                    f"- {group['name']}实穿 {group['count']} 件，触发 {tier['pieces']} 件效果 **+{v}%**"
                )
    if checked != score:
        raise ValueError("套装复核不一致")
    if result["reduction"]:
        notes.append("- 八尺琼勾玉使套装门槛各降低 1 件")
    lines = [
        f"按**{style}**风格试算，已核对的{goal}加成合计 **+{checked}%**。",
        "### 核心装备",
        "| 位置 | 装备 | 固定词条或套装 |",
        "|---|---|---|",
        *rows,
        "### 加成明细",
        *notes,
        "未列位置可自由补齐。仅比较目录中可核实的同名固定百分比与套装门槛，未模拟随机词条、角色需求或实战乘区，无法保证全局最优。",
    ]
    return (
        "\n".join(lines),
        docs,
        {
            "风格": style,
            "目标": goal,
            "复核输入": choices,
            "装备": [
                {"位置": e["slot"], "名称": e["item"], "套装": e["set"], "词条生效": e["active"]}
                for e in result["entries"]
            ],
            "减免": result["reduction"],
            "固定合计": result["totals"],
            "门槛": result["sets"],
            "同名加总": f"{checked}%",
        },
    )
