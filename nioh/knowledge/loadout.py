"""Evaluate a single style's ten slots. Innate effects and set counts are independent."""

from collections import Counter, defaultdict

from .bonuses import GUIDE, combined, discrepancy
from .catalog import PARTS, RANGED, SLOTS
from .rolls import (
    REDUCTION,
    RollBook,
    allowed,
    canonical,
    fixed_rows,
    item_tag,
    similarity,
    summarize,
)

STYLES = ("武士", "忍者")


class Loadout:
    def __init__(self, docs):
        self.items = {d["uid"]: d for d in docs if "uid" in d}
        self.unnamed = {}
        for tag in ("近战", "饰品", *RANGED, *PARTS):
            slots = {"近战": SLOTS[:2], "饰品": SLOTS[2:4]}.get(
                tag, ("远程武器",) if tag in RANGED else (tag,)
            )
            uid = "manual-" + tag
            self.unnamed[uid] = {
                "uid": uid,
                "style": "通用",
                "group": tag,
                "slots": slots,
                "item": "未指定名称",
                "attrs": {},
                "url": "",
                "wiki_url": "",
            }
        self.sets = [
            {k: d[k] for k in ("item", "style", "members", "attrs", "url", "wiki_url")}
            for d in docs
            if "members" in d
        ]
        self.bonuses = defaultdict(dict)
        self.affixes = [d for d in docs if "affix" in d]
        self.rolls = RollBook(self.affixes)
        self.graces = []
        self.grace_docs = {}
        for d in docs:
            if "item" not in d or d["source"] != "wiki":
                continue
            name = d["attrs"].get("套装")
            if d["group"].startswith("恩宠"):
                name = d["item"]
                self.graces.append(name)
                self.grace_docs[name] = d
            if name:
                for key, value in d["attrs"].items():
                    if key.endswith("件效果"):
                        self.bonuses[name].setdefault(int(key[0]), value)

    def options(self):
        return {
            "sets": self.sets,
            "legacy": self.rolls.legacy_keys(self.items.values()),
            "slots": SLOTS,
            "unnamed": list(self.unnamed.values()),
            "graces": sorted(self.grace_docs),
            "graceInfo": {
                n: {
                    "group": d["group"],
                    "tiers": self.bonuses[n],
                    "url": d["url"],
                    "note": discrepancy(d),
                    "guide": GUIDE if discrepancy(d) else "",
                }
                for n, d in self.grace_docs.items()
            },
            "items": [
                {
                    k: d[k]
                    for k in ("uid", "item", "style", "group", "slots", "attrs", "url", "wiki_url")
                }
                for d in self.items.values()
            ],
        }

    def find(self, tag, query):
        rows = [
            d
            for d in self.affixes
            if allowed(tag, d) and all(canonical(t) in canonical(d["body"]) for t in query.split())
        ]
        if not rows and query.strip():
            return [
                {**self.rolls.records[r["key"]][0], "similarity": r["score"]}
                for r in self.rolls.match(query, tag)["candidates"]
            ]
        return sorted(rows, key=lambda d: (d["group"], d["affix"]))

    def suggest(self, style, slot, uid, lines):
        if (
            style not in STYLES
            or slot not in SLOTS
            or not isinstance(lines, list)
            or len(lines) > 60
        ):
            raise ValueError
        if any(not isinstance(s, str) or len(s) > 128 for s in lines):
            raise ValueError
        options = [
            d for d in self.items.values() if slot in d["slots"] and d["style"] in (style, "通用")
        ]
        item = self.items.get(str(uid)) or self.unnamed.get(str(uid))
        if uid and (not item or slot not in item["slots"] or item["style"] not in (style, "通用")):
            raise ValueError
        names = []
        for d in options:
            name = canonical(d["item"])
            score = max((similarity(name, canonical(line)) for line in lines), default=0)
            if score >= 60:
                names.append({"id": d["uid"], "item": d["item"], "score": score})
        names.sort(key=lambda r: (-r["score"], -len(r["item"])))
        tag = item_tag(item) if item else None
        fixed = fixed_rows(item) if item else []
        return {
            "fixed": fixed,
            "items": names[:5],
            "options": self.rolls.choices(tag, fixed) if item else [],
            "lines": [self.rolls.match(line, tag, fixed) for line in lines] if item else [],
        }

    def evaluate(self, style, choices):
        if style not in STYLES or not isinstance(choices, dict) or not choices.keys() <= set(SLOTS):
            raise ValueError
        counts = Counter()
        reduction = 0
        entries = []
        for slot, choice in choices.items():
            if not isinstance(choice, dict):
                raise TypeError
            uid = str(choice.get("id"))
            d = self.items.get(uid) or self.unnamed.get(uid)
            grace = choice.get("grace", "")
            if not d or slot not in d["slots"] or d["style"] not in (style, "通用"):
                raise ValueError
            attrs = d["attrs"]
            rolls, fixed = self.rolls.checked(d, choice.get("rolls", []))
            if slot != "副武器" and any(
                r["verified"] and r["name"] == REDUCTION and r["value"] == "-1"
                for r in rolls + fixed
            ):
                reduction = 1
            if not isinstance(grace, str) or (
                grace and ("套装" in attrs or grace not in self.graces)
            ):
                raise ValueError
            name = attrs.get("套装") or grace
            if name:
                counts[name] += 1
            entries.append(
                {
                    "slot": slot,
                    "item": d["item"],
                    "set": name,
                    "grace": grace,
                    "active": slot != "副武器",
                    "rolls": rolls,
                    "fixed": fixed,
                    "fixedState": "known"
                    if fixed
                    else "none"
                    if attrs.get("固有词条") == "无"
                    else "unknown",
                    "effect": "、".join((r["name"] + " " + r["value"]).strip() for r in fixed)
                    or attrs.get("固有词条", "未标注")
                    if slot != "副武器"
                    else "不计武器词条",
                }
            )
        sets = []
        for name, n in counts.items():
            levels = self.bonuses[name]
            sets.append(
                {
                    "name": name,
                    "count": n,
                    "slots": [e["slot"] for e in entries if e["set"] == name],
                    "kind": "恩宠" if name in self.grace_docs else "固定套装",
                    "tiers": [
                        {
                            "pieces": m,
                            "effect": levels[m],
                            "active": n + reduction >= m,
                            "missing": max(0, m - n - reduction),
                        }
                        for m in sorted(levels)
                    ],
                }
            )
        totals = summarize(entries)
        return {
            "entries": entries,
            "sets": sets,
            "reduction": reduction,
            "totals": totals,
            "combined": combined(totals, sets),
        }


def slot_rules():
    for slot in SLOTS:
        effect = {
            "主武器": "第一把近战武器，武器词条生效。",
            "副武器": "第二把近战武器，武器词条不生效，仍计入所穿套装件数。",
            "远程武器": "弓、火枪、大炮共用一个远程位置。",
        }.get(
            slot,
            "防具按头部、身体、手臂、腿部、足部分开计算。"
            if slot in PARTS
            else "两件饰品分别占用一个位置。",
        )
        yield {
            "source": "rules",
            "title": "本项目配装规则",
            "section": slot,
            "url": "",
            "body": effect + "每种风格各有十个槽位，套装按实际件数核对门槛。",
            "edges": [[s, "装备位置", slot] for s in STYLES] + [[slot, "规则", effect]],
        }
