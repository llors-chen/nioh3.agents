"""Evaluate a single style's ten slots. Innate effects and set counts are independent."""

from collections import Counter, defaultdict

from .catalog import PARTS, RANGED, SLOTS

STYLES = ("武士", "忍者")


class Loadout:
    def __init__(self, docs):
        self.items = {d["uid"]: d for d in docs if "uid" in d}
        self.sets = [
            {k: d[k] for k in ("item", "style", "members", "attrs", "url", "wiki_url")}
            for d in docs
            if "members" in d
        ]
        self.bonuses = defaultdict(dict)
        self.affixes = [d for d in docs if "affix" in d]
        self.graces = []
        for d in docs:
            if "item" not in d or d["source"] != "wiki":
                continue
            name = d["attrs"].get("套装")
            if d["group"].startswith("恩宠"):
                name = d["item"]
                self.graces.append(name)
            if name:
                for key, value in d["attrs"].items():
                    if key.endswith("件效果"):
                        self.bonuses[name].setdefault(int(key[0]), value)

    def options(self):
        return {
            "sets": self.sets,
            "slots": SLOTS,
            "graces": sorted(set(self.graces)),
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
            if (not tag or tag in d["tags"] or (tag in RANGED and "远程" in d["tags"]))
            and all(t in d["body"] for t in query.split())
        ]
        return sorted(rows, key=lambda d: (d["group"], d["affix"]))

    def evaluate(self, style, choices):
        if style not in STYLES or not isinstance(choices, dict) or not choices.keys() <= set(SLOTS):
            raise ValueError
        counts = Counter()
        reduction = 0
        entries = []
        for slot, choice in choices.items():
            if not isinstance(choice, dict):
                raise TypeError
            d = self.items.get(str(choice.get("id")))
            grace = choice.get("grace", "")
            if not d or slot not in d["slots"] or d["style"] not in (style, "通用"):
                raise ValueError
            attrs = d["attrs"]
            if d["item"] == "八尺琼勾玉":
                reduction = 1
            if grace and ("套装" in attrs or grace not in self.graces):
                raise ValueError
            name = attrs.get("套装") or grace
            if name:
                counts[name] += 1
            entries.append(
                {
                    "slot": slot,
                    "item": d["item"],
                    "set": name,
                    "active": slot != "副武器",
                    "effect": attrs.get("固有词条", "未标注")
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
                    "tiers": [
                        {"pieces": m, "effect": levels[m], "active": n + reduction >= m}
                        for m in sorted(levels)
                    ],
                }
            )
        return {"entries": entries, "sets": sets, "reduction": reduction}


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
