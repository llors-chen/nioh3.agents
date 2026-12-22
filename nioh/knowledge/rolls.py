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


class RollBook:
    def __init__(self, docs):
        self.records = {}
        for d in docs:
            name, low, high = fields(d["affix"])
            self.records[key_for(d)] = (d, name, low, high)

    def choices(self, tag):
        return [
            {
                "key": key,
                "label": d["affix"],
                "unit": unit(low),
                "low": low,
                "high": high,
                "category": d["attrs"]["类型"],
            }
            for key, (d, _, low, high) in self.records.items()
            if allowed(tag, d)
        ]

    def match(self, line, tag):
        name, value, _ = fields(line)
        ranking = []
        for key, (doc, target, low, high) in self.records.items():
            if not allowed(tag, doc):
                continue
            score = similarity(name, target)
            if score < 55:
                continue
            fits = in_range(value, low, high)
            ranking.append({"key": key, "score": score, "fit": fits, "label": doc["affix"]})
        ranking.sort(key=lambda r: (-r["score"], not r["fit"], r["label"]))
        return {"raw": line, "value": value, "candidates": ranking[:5]}

    def checked(self, item, rows):
        if not isinstance(rows, list) or len(rows) > 24:
            raise ValueError("词条数量过多")
        selected = []
        seen = set()
        for row in rows:
            if not isinstance(row, dict):
                raise TypeError
            key = row.get("key")
            value = row.get("value", "")
            if (
                not isinstance(key, str)
                or key not in self.records
                or key in seen
                or not isinstance(value, str)
            ):
                raise ValueError("词条无效或重复")
            seen.add(key)
            d, name, low, high = self.records[key]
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
        return selected


def summarize(entries):
    totals = {}
    for entry in entries:
        if not entry["active"]:
            continue
        for row in entry["rolls"]:
            if not row["verified"] or row["unit"] not in ("%", "数值"):
                continue
            key = (row["name"], row["unit"])
            total, slots = totals.get(key, (Decimal(0), []))
            totals[key] = (total + Decimal(row["value"].rstrip("%")), slots + [entry["slot"]])
    return [
        {"name": k, "sum": str(v) + ("%" if u == "%" else ""), "slots": slots}
        for (k, u), (v, slots) in totals.items()
    ]
