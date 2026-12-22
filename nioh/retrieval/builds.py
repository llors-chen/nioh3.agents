"""Score only retrieved effects. Validate the chosen slots and every active threshold."""

import re
from decimal import Decimal
from itertools import combinations

from ..knowledge.bonuses import GOALS, POWER, percent, tier_values
from ..knowledge.catalog import SLOTS
from ..knowledge.rolls import canonical, fixed_rows
from .evidence import NEGATE, Citations, references, tiers

SLOT_BITS = {s: 1 << i for i, s in enumerate(SLOTS)}
OVERVIEW = (
    "增伤|加成|来源|效果|有哪些|相关效果|推荐|提高|提升|增加|增强|强化|怎么提升|怎么提高|怎么增加|怎么加|怎么堆|"
    "如何提升|如何提高|如何增加|如何加|哪里来|哪里获得|哪里获取|从哪来|从哪获得|从哪获取|"
    "怎么获得|如何获得|怎么获取|如何获取|怎么来的|堆什么|堆哪些|带什么|带哪些|选什么|选哪些"
)
BUILD = (
    "配装|搭配|配一套|给我一套|怎么配|最大化|堆满|堆高|怎么堆|出装|推荐一套|推荐装备|装备推荐|"
    "推荐什么装备|推荐什么配装|推荐个配装|推荐哪套|配什么|怎么搭|"
    "伤害最高|伤害最大|伤害最强|威力最高|威力最大|输出最高|输出最大"
)


def wants_overview(question):
    q = canonical(question)
    return bool(re.search(OVERVIEW, q) and not re.search(BUILD, q))


def build_intent(question):
    """A request for a concrete build, even when its damage goal is not recognized yet."""
    q = canonical(question)
    return bool(re.search(BUILD, q)) and not wants_overview(question)


def objective(question):
    q = (
        canonical(question)
        .replace("忍术输出", "忍术伤害")
        .replace("忍术增伤", "忍术伤害")
        .replace("幻术输出", "幻术伤害")
        .replace("幻术增伤", "幻术伤害")
        .replace("忍具术增伤", "忍具术伤害")
        .replace("忍具增伤", "忍具术伤害")
        .replace("忍具输出", "忍具术伤害")
        .replace("近战伤害", "近距离攻击伤害")
        .replace("追击与近身刺击伤害", "追击和近身刺击伤害")
    )
    if "追击和近身刺击伤害" not in q:
        q = q.replace("近身刺击伤害", "追击和近身刺击伤害").replace(
            "追击伤害", "追击和近身刺击伤害"
        )
    goal = next((g for g in GOALS if g in q.replace("忍术伤害吸取体力", "")), None)
    if not goal and POWER in q and not re.search("忍术伤害|忍具术伤害|幻术伤害", q):
        goal = POWER
    if (
        not goal
        and "忍术" in q
        and re.search("伤害|增伤|输出|威力|配装", q)
        and not re.search("吸取体力|精力伤害", q)
    ):
        goal = "忍术伤害"
    if not goal or (
        not wants_overview(question)
        and not re.search(
            BUILD + "|增伤效果|增伤来源|增伤词条|有哪些加成",
            q,
        )
    ):
        return None
    styles = re.findall("武士|忍者", q)
    style = (
        styles[-1] if styles else ("忍者" if goal.startswith(("忍术", "忍具", "幻术")) else "武士")
    )
    amulet = not re.search(
        r"(?:" + NEGATE + r").{0,8}勾玉|勾玉.{0,4}(?:" + NEGATE + r")|无.{0,4}勾玉", q
    )
    return goal, style, amulet


def variants(gear, ev, goal, reduction):
    for d in ev.fixed:
        amount = sum(
            Decimal(f["value"].rstrip("%"))
            for f in fixed_rows(d)
            if f["name"] == goal and f["unit"] == "%"
        )
        if amount > 0 and "套装" not in d["attrs"]:
            yield [(SLOT_BITS[s], amount, {s: d}) for s in d["slots"] if s != "副武器"]
    for d in ev.sets:
        bonuses = {n: percent(v, goal) for n, v in tiers(d).items() if percent(v, goal)}
        available = {}
        for uid in sorted(d["members"]):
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
                if len(pick) == count:
                    amount = sum(v for m, v in bonuses.items() if m <= count + reduction)
                    rows.append((sum(SLOT_BITS[s] for s in slots), amount, pick))
        yield rows


def grace_plans(ev, goal, reduction):
    # Every grace consumes a disjoint number of non-set slots, including any fixed-affix pieces.
    plans = [(0, Decimal(0), 0, [])]
    for d in ev.graces:
        steps = []
        score = Decimal(0)
        power = 0
        for level, effect in sorted(tiers(d).items()):
            direct = percent(effect, goal)
            points = dict(tier_values(effect)).get(POWER, 0) if goal in ("忍术伤害", POWER) else 0
            if not direct and not points:
                continue
            score += direct
            power += points
            steps.append((max(1, level - reduction), score, power, d))
        if not steps and d["item"] in ev.requested:
            # A requested grace without damage evidence may still be worn for its other tiers.
            steps = [(1, Decimal(0), 0, d)]
        plans += [
            (count + n, v + bonus, p + pts, groups + [(grace, n)])
            for count, v, p, groups in plans
            for n, bonus, pts, grace in steps
            if count + n <= len(SLOTS)
        ]
    return plans


def rank(gear, ev, goal):
    winners = {}
    visited = 0
    for reduction in range(2 if ev.amulet else 1):
        initial = {"饰品一": ev.amulet} if reduction else {}
        # Dominance depends on BOTH occupied slots and how many can host a grace.
        states = {(SLOT_BITS["饰品一"] if reduction else 0, 0): (Decimal(0), initial)}
        for group in variants(gear, ev, goal, reduction):
            pending = states.copy()
            for (mask, locked), (score, pick) in states.items():
                for other, value, additions in group:
                    if mask & other:
                        continue
                    visited += 1
                    k = (
                        mask | other,
                        locked + sum("套装" in p["attrs"] for p in additions.values()),
                    )
                    if score + value > pending.get(k, (0,))[0]:
                        pending[k] = (score + value, {**pick, **additions})
            states = pending
        plans = grace_plans(ev, goal, reduction)
        for (_, locked), (score, pick) in states.items():
            for count, value, power, groups in plans:
                if count + locked > len(SLOTS):
                    continue
                if ev.requested and not all(
                    any(d["item"] == name for d, _ in groups) for name in ev.requested
                ):
                    continue
                if not score + value and not power:
                    continue
                signature = tuple(sorted((s, p["uid"]) for s, p in pick.items())) + tuple(
                    (f"grace:{d['item']}", n) for d, n in groups
                )
                key = (
                    score + value,
                    power,
                    -max(len(pick), count + locked),
                    -len(pick),
                    signature,
                )
                if power not in winners or key > winners[power][0]:
                    winners[power] = (key, pick, groups)
    return sorted(winners.values(), key=lambda x: x[0], reverse=True), visited


def assign(gear, style, picks, groups):
    choices = {s: {"id": picks[s]["uid"]} for s in SLOTS if s in picks}
    hosts = [s for s in choices if "套装" not in picks[s]["attrs"]] + [
        s for s in SLOTS if s not in choices
    ]
    for doc, count in groups:
        for _ in range(count):
            slot = hosts.pop(0)
            if slot not in choices:
                # Do not imply that any arbitrary named item actually dropped with this grace.
                placeholder = next(d for d in gear.unnamed.values() if slot in d["slots"])
                choices[slot] = {"id": placeholder["uid"]}
            choices[slot]["grace"] = doc["item"]
    return {s: choices[s] for s in SLOTS if s in choices}


def verify(gear, ev, goal, style, winner, cite):
    (score, power, *_), picks, groups = winner
    choices = assign(gear, style, picks, groups)
    result = gear.evaluate(style, choices)
    checked = sum(
        (
            Decimal(r["sum"][:-1])
            for r in result["combined"]
            if r["name"] == goal and r["sum"].endswith("%")
        ),
        Decimal(0),
    )
    points = sum(
        Decimal(r["sum"])
        for r in result["combined"]
        if r["name"] == POWER and not r["sum"].endswith("%")
    )
    if checked != score or (goal in ("忍术伤害", POWER) and points != power):
        raise ValueError("复核不一致")
    rows = []
    notes = []
    for entry in result["entries"]:
        s = entry["slot"]
        effects = []
        if s in picks and "套装" not in picks[s]["attrs"]:
            effects.append(entry["effect"] + " " + cite(picks[s]))
        if entry["set"]:
            doc = next(d for d in ev.graces + ev.sets if d["item"] == entry["set"])
            effects.append(("恩宠 · " if entry["grace"] else "") + entry["set"] + " " + cite(doc))
        item = entry["item"] if s in picks else "任意合规散件"
        rows.append(f"| {s} | {item} | {' / '.join(effects)} |")
    for row in result["totals"]:
        if row["name"] == goal and row["sum"].endswith("%"):
            notes.append(f"- 固定词条 **+{row['sum']}**")
    for group in result["sets"]:
        if (
            group["kind"] == "恩宠"
            and group["name"] in ev.requested
            and not any(t["active"] for t in group["tiers"])
        ):
            notes.append(
                f"- {group['name']}恩宠实穿 {group['count']} 件，仅为满足指定恩宠，未触发门槛效果"
            )
        if group["kind"] == "恩宠" and power:
            for t in group["tiers"]:
                if t["active"] and POWER in dict(tier_values(t["effect"])):
                    notes.append(
                        f"- {group['name']}恩宠实穿 {group['count']} 件，触发 {t['pieces']} 件威力效果"
                    )
        for tier in group["tiers"]:
            v = percent(tier["effect"], goal)
            if v and tier["active"]:
                notes.append(
                    f"- {group['name']}实穿 {group['count']} 件，触发 {tier['pieces']} 件效果 **+{v}%**"
                )
    if result["reduction"]:
        notes.append("- 八尺琼勾玉使各组门槛降低 1 件，减免不叠加")
    info = {
        "复核输入": choices,
        "门槛": result["sets"],
        "固定合计": result["totals"],
        "减免": result["reduction"],
        "同名加总": f"{checked}%",
        "忍术威力点数": str(power),
    }
    return rows, notes, info


def recommend(gear, ev, target, run=None):
    goal, style, allow = target
    winners, visited = rank(gear, ev, goal)
    if not winners:
        return None
    best = winners[0]
    if run:
        run.add(
            "候选排序",
            "recommend",
            {"目标": goal, "风格": style, "允许勾玉": allow, "指定恩宠": ev.requested or "不限"},
            {
                "比较组合数": visited,
                "百分比与点数": [[str(k[0]), str(k[1])] for k, _, _ in winners],
            },
        )
    cite = Citations()
    rows, notes, info = verify(gear, ev, goal, style, best, cite)
    power = best[0][1]
    if goal == POWER:
        lines = [f"按**{style}**风格试算，忍术威力 **+{power} 点**，按中文 Wiki 参考值单列。"]
    else:
        lines = [f"按**{style}**风格试算，{goal}直接加成 **+{best[0][0]}%**。"]
        if power:
            lines.append(f"另有忍术威力 **+{power} 点**，按中文 Wiki 参考值单列。")
    head = ["| 位置 | 装备 | 固定词条、套装或恩宠 |", "|---|---|---|"]
    lines += ["### 核心装备", *head, *rows, "### 加成明细", *notes]
    alt = max(winners, key=lambda x: x[0][1])
    if alt[0][1] > power:
        other, other_notes, extra = verify(gear, ev, goal, style, alt, cite)
        info["恩宠备选"] = extra
        lines += [
            "### 恩宠备选 · 威力另计",
            f"直接加成 **+{alt[0][0]}%**，另有忍术威力 **+{alt[0][1]} 点**。没有换算依据，无法判断两套实战高低。",
            *head,
            *other,
            *other_notes,
        ]
    if best[2] or alt[2]:
        lines.append("恩宠需在无固定套装的合规装备上实际获得，每件只计一个恩宠。表中为目标搭配。")
    lines += references(ev, cite)
    if goal == POWER:
        lines.append(
            "仅对比已收录的忍术威力点数与已达门槛，未把点数换算成伤害百分比。未模拟随机词条、角色需求或实战乘区。"
        )
    else:
        lines.append("仅对比已收录的同名固定百分比和已达门槛。未模拟随机词条、角色需求或实战乘区。")
    return "\n".join(lines), cite.docs, info
