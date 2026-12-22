"""Gather goal evidence independently of the phrasing and of first-page relevance ranks."""

import re
from dataclasses import dataclass, field

from ..knowledge.bonuses import GUIDE, POWER, discrepancy, percent
from ..knowledge.rolls import fixed_rows

# Shared negation wording for requested graces, charms and "不要恩宠".
NEGATE = (
    r"(?:(?<!要)不要|不带|不想要|不想带|不想用|不用|不装|别带|别要|别用|别装|"
    r"没有|禁用|排除|不考虑|去掉|去除|拿掉|舍弃|放弃|拒绝)"
)
EXCLUDE = r"(?:" + NEGATE + r"|无)"


def tiers(doc):
    return {int(k[0]): v for k, v in doc["attrs"].items() if re.fullmatch("[2-9]件效果", k)}


def named_graces(question, graces):
    """Return every requested grace in question order, ignoring negated names."""
    hits = [
        (question.index(name), name)
        for name in graces
        if name in question and not re.search(EXCLUDE + re.escape(name), question)
    ]
    return [name for _, name in sorted(hits)]


@dataclass
class Evidence:
    fixed: list = field(default_factory=list)
    sets: list = field(default_factory=list)
    graces: list = field(default_factory=list)
    related: list = field(default_factory=list)
    amulet: dict | None = None
    requested: list = field(default_factory=list)
    allow_grace: bool = True


def retrieve_effects(index, question, target, source, run, required=()):
    goal, style, allow = target
    phrases = [goal]
    if goal == "忍术伤害":
        # 忍具术与幻术是忍术的分支；它们和属性攻击、威力点数一样只作参考，不并入直接百分比。
        phrases.extend(
            [
                POWER,
                "忍具术伤害",
                "幻术伤害",
                "属性攻击伤害",
                "忍术增伤",
                "忍术造成的伤害",
                "忍术的伤害",
            ]
        )
    elif goal == POWER:
        phrases.extend([goal, "对防御力的反映（忍术威力）"])
    if allow:
        phrases.append("八尺琼勾玉")
    allow_grace = source != "catalog" and not re.search(EXCLUDE + r"恩[宠寵]|[一1]周目", question)
    # Only the named grace may be imposed by an explicit request.
    hits = index.effects(phrases, source, required)
    ev = Evidence()
    ev.allow_grace = allow_grace
    seen = set()
    for d in hits:
        if d.get("style") not in (None, style, "通用"):
            continue
        if "uid" in d:
            if d["item"] == "八尺琼勾玉" and allow:
                ev.amulet = d
            if any(r["name"] == goal and r["unit"] == "%" for r in fixed_rows(d)):
                ev.fixed.append(d)
        elif "members" in d:
            if any(percent(v, goal) for v in tiers(d).values()):
                ev.sets.append(d)
        elif d.get("group", "").startswith("恩宠"):
            if not allow_grace or (
                re.search("[二2]周目|将军的旅途", question) and "顿悟" in d["group"]
            ):
                continue
            if re.search(EXCLUDE + re.escape(d["item"]), question):
                continue
            ev.graces.append(d)
        elif d.get("section") == "武家加成":
            pattern = re.compile(
                r"^\d+\s+(\S+)\s+.*?" + re.escape(goal) + r"\s+([\d.]+%)\s+([\d.]+%)"
            )
            for line in d["body"].splitlines():
                effect = pattern.search(line)
                if effect:
                    ev.related.append(
                        (
                            "武家（装备外）",
                            f"{effect[1]} · {goal}基础 {effect[2]}，最高 {effect[3]}",
                            d,
                        )
                    )
            continue
        else:
            continue
        for level, value in tiers(d).items():
            kind = ""
            if goal == "忍术伤害" and value.startswith("忍具术伤害"):
                kind = "仅限忍具术"
            elif goal == "忍术伤害" and value.startswith("幻术伤害"):
                kind = "仅限幻术"
            elif goal == "忍术伤害" and value.startswith("属性攻击伤害"):
                kind = "仅限属性攻击"
            elif goal == "刺击伤害" and value.startswith("追击和近身刺击伤害"):
                kind = "追击/近身刺击（独立词条）"
            elif re.match(r"忍术威力\s*\+\d+", value):
                kind = "威力点数"
            elif (
                goal in value
                and not percent(value, goal)
                and not re.search("吸取体力|精力伤害|反映", value)
            ):
                kind = "条件或其他效果"
            if kind and (d["item"], level) not in seen:
                seen.add((d["item"], level))
                ev.related.append((kind, f"{d['item']} {level}件 · {value}", d))
    run.add(
        "知识检索",
        "Index.effects",
        {
            "查询词": phrases,
            "来源": source,
            "必含词": required,
            "风格": style,
            "允许恩宠": allow_grace,
            "指定恩宠": ev.requested,
        },
        {
            "原始命中": len(hits),
            "命中概览": [d["section"] or d["title"] for d in hits[:16]],
            "证据来源": [
                {"名称": d["section"], "出处": d.get("wiki_url") or d.get("url", "")}
                for d in ev.sets + ev.graces + ev.fixed
            ],
            "固定属性": len(ev.fixed),
            "固定套装": len(ev.sets),
            "恩宠": len(ev.graces),
            "可计入": [f"{d['item']} · {d['attrs']['固有词条']}" for d in ev.fixed]
            + [
                f"{d['item']} {n}件 · {v}"
                for d in ev.sets + ev.graces
                for n, v in tiers(d).items()
                if percent(v, goal)
            ],
            "分列参考": [t for _, t, _ in ev.related],
            "减免": ev.amulet["item"] if ev.amulet else "不使用",
            "排除规则": "不重复计词条目录、武器与套装来源。吸取体力、精力伤害、条件加成、限忍具术、限幻术、属性攻击与威力点数不并入直接百分比。",
        },
        "完成" if hits else "未命中",
    )
    return ev


class Citations:
    def __init__(self):
        self.docs = []

    def __call__(self, d):
        if d not in self.docs:
            self.docs.append(d)
        return f"[{self.docs.index(d) + 1}]"


def references(ev, cite):
    lines = []
    for kind, text, doc in ev.related:
        lines.append(f"- **{kind}**　{text} {cite(doc)}")
        if discrepancy(doc):
            ref = {
                "title": "GameWith",
                "section": "大黑天恩宠",
                "url": GUIDE,
                "source": "guide",
                "body": discrepancy(doc),
            }
            lines[-1] += f"。{discrepancy(doc)} {cite(ref)}"
    return ["### 相关效果 · 不并入百分比", *lines] if lines else []


def overview(ev, goal):
    cite = Citations()
    lines = []
    for d in ev.fixed:
        lines.append(f"- {d['item']} · {d['attrs']['固有词条']} {cite(d)}")
    for d in ev.sets + ev.graces:
        for n, v in tiers(d).items():
            if percent(v, goal):
                category = "恩宠" if d in ev.graces else "套装"
                lines.append(f"- {category} · {d['item']} {n}件 · {v} {cite(d)}")
    extra = references(ev, cite)
    if goal == POWER:
        # 忍术威力只有点数，不伪造“直接百分比”小节。
        return ("\n".join(extra), cite.docs) if extra else ("", [])
    if not lines and not extra:
        return "", []
    return "\n".join(
        [f"### {goal} · 直接加成", *(lines or ["当前范围未检出直接百分比。"]), *extra]
    ), cite.docs
