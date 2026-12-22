"""Turn catalog labels and OCR lines into reviewable, slot-specific effects."""

import re
from decimal import Decimal
from functools import lru_cache
from unicodedata import normalize

from opencc import OpenCC
from rapidfuzz import fuzz

from .catalog import RANGED

CONVERTER = OpenCC("t2s")
NUMBER = r"[+-]?(?:\d{1,6}(?:\.\d{1,3})?|\.\d{1,3})%?"
GRADE = r"(?:AA|[ABCDE])[+-]?"
VALUE = re.compile(rf"({NUMBER}|{GRADE})(?:~({NUMBER}|{GRADE}))?\)?$")
PREFIX = re.compile(r"^\((?:同名固定|地狱武器|星)\)")


@lru_cache(8192)
def canonical(text):
    compact = re.sub(r"\s+", "", normalize("NFKC", text)).replace("−", "-").replace("～", "~")
    return CONVERTER.convert(compact).replace("★", "").replace("☆", "").strip("·:，。")


def fields(label):
    key = PREFIX.sub("", canonical(label))
    match = VALUE.search(key)
    if not match:
        return key, "", ""
    return key[: match.start()].rstrip("(:："), match[1], match[2] or ""


def unit(number):
    if not number:
        return ""
    if re.fullmatch(GRADE, number):
        return "等级"
    return "%" if number.endswith("%") else "数值"


def in_range(value, low, high):
    if not value or not low or unit(value) != unit(low):
        return value == low
    if unit(low) == "等级":
        return value in (low, high)
    a, b, v = [Decimal(n.rstrip("%")) for n in (low, high or low, value)]
    return min(a, b) <= v <= max(a, b)


def item_tag(item):
    if "主武器" in item["slots"]:
        return "近战"
    return item["group"]


def allowed(tag, doc):
    return not tag or tag in doc["tags"] or (tag in RANGED and "远程" in doc["tags"])


def key_for(doc):
    return doc["group"] + "-" + doc["section"].rsplit("·", 1)[-1].rstrip("）")


def similarity(query, target):
    if not query or not target:
        return 0
    if query == target:
        return 100
    if query in target:
        return 86 if len(query) >= 2 else 62
    return round(fuzz.ratio(query, target))


REDUCTION = "组合效果的所需装备数"


def identity(name):
    return (
        canonical(name)
        .replace("▲", "")
        .replace("▼", "")
        .replace("架势", "架式")
        .replace("架式的攻击", "架式攻击的")
        .replace("状态累计", "状态累积")
    )


def reserved(doc):
    return canonical(doc["affix"]).startswith("(同名固定)")


def fixed_rows(item):
    text = item["attrs"].get("固有词条", "")
    if text in ("", "无", "未标注", "待核实"):
        return []
    result = {}
    for label in re.split(r"[;；]|(?<=%)\s+(?=[^\d+\-])", text):
        name, value, _ = fields(label)
        if not name:
            continue
        name = identity(name)
        result.setdefault(
            name,
            {
                "key": f"fixed:{item['uid']}:{name}",
                "name": name,
                "label": label.strip(),
                "value": value,
                "unit": unit(value),
                "source": "reference",
                "editable": bool(value) and name != REDUCTION,
                "verified": True,
            },
        )
    return list(result.values())


def correct(row, value):
    value = canonical(value).upper()
    if (
        not row["editable"]
        or not re.fullmatch(rf"{NUMBER}|{GRADE}", value)
        or unit(value) != row["unit"]
    ):
        raise ValueError("固定词条单位不符或不可校正")
    if unit(value) != "等级":
        number = Decimal(value.rstrip("%"))
        if not number or (number < 0) != row["value"].startswith("-"):
            raise ValueError("请核对固定词条正负号")
    return {**row, "value": value, "source": "confirmed"}


class RollBook:
    def __init__(self, docs):
        self.records = {}
        for d in docs:
            name, low, high = fields(d["affix"])
            self.records[key_for(d)] = (d, name, low, high)

    def legacy_keys(self, items):
        """Only offer one-way upgrades for a matching effect, slot, and unit."""
        lookup = {}
        for key, (d, name, low, _) in self.records.items():
            if not reserved(d) and PREFIX.match(canonical(d["affix"])):
                continue
            lookup.setdefault((identity(name), unit(low)), []).append((key, d, low))
        result = {}
        for item in items:
            keys = {}
            for row in fixed_rows(item):
                for key, doc, low in lookup.get((row["name"], row["unit"]), []):
                    if allowed(item_tag(item), doc) and (row["editable"] or low == row["value"]):
                        keys[key] = row["key"] if row["editable"] else ""
            if keys:
                result[item["uid"]] = keys
        return result

    def choices(self, tag, fixed=()):
        locked = {row["name"] for row in fixed}
        return [
            {
                "key": key,
                "label": d["affix"],
                "unit": unit(low),
                "low": low,
                "high": high,
                "category": d["attrs"]["类型"],
            }
            for key, (d, name, low, high) in self.records.items()
            if allowed(tag, d) and not reserved(d) and identity(name) not in locked
        ]

    def match(self, line, tag, fixed=None):
        name, value, _ = fields(line)
        ranking = []
        locked = {row["name"] for row in fixed or ()}
        for row in fixed or ():
            score = similarity(identity(name), row["name"])
            if score >= 65 and row["editable"]:
                ranking.append(
                    {
                        "key": row["key"],
                        "score": score,
                        "fixed": True,
                        "fit": unit(value) == row["unit"],
                        "label": "校正固定 · " + row["label"],
                    }
                )
        for key, (doc, target, low, high) in self.records.items():
            if fixed is not None and (reserved(doc) or identity(target) in locked):
                continue
            if not allowed(tag, doc):
                continue
            score = similarity(name, target)
            if score < 55:
                continue
            fits = in_range(value, low, high)
            ranking.append({"key": key, "score": score, "fit": fits, "label": doc["affix"]})
        ranking.sort(key=lambda r: (-r["score"], not r.get("fixed"), not r["fit"], r["label"]))
        return {"raw": line, "value": value, "candidates": ranking[:5]}

    def checked(self, item, rows):
        if not isinstance(rows, list) or len(rows) > 24:
            raise ValueError("词条数量过多")
        selected = []
        fixed = {r["key"]: r for r in fixed_rows(item)}
        seen = set()
        names = {r["name"] for r in fixed.values()}
        for row in rows:
            if not isinstance(row, dict):
                raise TypeError
            key = row.get("key")
            value = row.get("value", "")
            if (
                not isinstance(key, str)
                or (key not in self.records and key not in fixed)
                or key in seen
                or not isinstance(value, str)
            ):
                raise ValueError("词条无效或重复")
            seen.add(key)
            if key in fixed:
                fixed[key] = correct(fixed[key], value)
                continue
            d, name, low, high = self.records[key]
            name = identity(name)
            if reserved(d) or name in names:
                raise ValueError("固定词条不可另选或同名词条重复")
            names.add(name)
            if not allowed(item_tag(item), d):
                raise ValueError("部位不匹配")
            value = canonical(value).upper()
            if (
                low and (not re.fullmatch(rf"{NUMBER}|{GRADE}", value) or unit(value) != unit(low))
            ) or (not low and value):
                raise ValueError("请检查词条数值及单位")
            selected.append(
                {
                    "key": key,
                    "name": name,
                    "value": value,
                    "label": d["affix"],
                    "verified": in_range(value, low, high),
                    "unit": unit(value),
                }
            )
        return selected, list(fixed.values())


def summarize(entries):
    totals = {}
    for entry in entries:
        if not entry["active"]:
            continue
        for row in entry.get("fixed", []) + entry["rolls"]:
            if row["name"] == REDUCTION:
                continue
            if not row["verified"] or row["unit"] not in ("%", "数值"):
                continue
            key = (row["name"], row["unit"])
            total, slots = totals.get(key, (Decimal(0), []))
            totals[key] = (total + Decimal(row["value"].rstrip("%")), slots + [entry["slot"]])
    return [
        {"name": k, "sum": str(v) + ("%" if u == "%" else ""), "slots": slots}
        for (k, u), (v, slots) in totals.items()
    ]
