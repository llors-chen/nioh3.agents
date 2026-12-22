"""Only read pinned public JSON. Never load executables, saves or CE scripts."""

import json
import re
from urllib.request import urlopen

from .store import checked

REV = "2409a4fdb9fbf948f65d3958ec94c2b31d5b5404"
REPO = "lylarcher/Nioh3EquipmentAffixEditor"
BLOB = f"https://github.com/{REPO}/blob/{REV}/data/"
SOURCE = "神烦～ · 仁王3词条装备库 v2.21"
PARTS = ("头部", "身体", "手臂", "腿部", "足部")
SLOTS = ("主武器", "副武器", "饰品一", "饰品二", "远程武器", *PARTS)
RANGED = ("弓", "火枪", "大炮")
TABLES = {
    "melee_weapon_affixes": "近战",
    "ranged_weapon_affixes": "远程",
    "armor_affixes": "防具",
    "accessory_affixes": "饰品",
}
FILES = ("equipment_items", "accessory_items", *TABLES)


def fetch_catalog():
    tables = {}
    for name in FILES:
        dest = checked(f"data/{REV}/{name}.json")
        if dest.is_file():
            raw = dest.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/{REPO}/{REV}/data/{name}.json"
            with urlopen(url, timeout=30) as r:
                raw = r.read(2_000_000)
        data = json.loads(raw)
        rows = data["items" if name.endswith("items") else "affixes"]
        if not rows or len(rows) != data["count"]:
            raise ValueError("词条表不完整")
        tables[name] = data
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                f.write(raw)
    return tables


def component(value, index, affix=False):
    """The Wiki orders components head, chest, arms, waist, feet. # is absent."""
    if not value:
        return ""
    if not affix:
        value = value.split("|")[-1].strip()
    match = re.search(r"[（(]([^()（）]*[,，][^()（）]*)[)）]?$", value.rstrip("%％"))
    if not match:
        return ""
    parts = re.split("[,，]", match[1])
    if len(parts) != 5 or not re.fullmatch(r"[0-9.]+", parts[index].strip()):
        return ""
    return value[: match.start()] + parts[index].strip() + value[match.end() :]


def catalog_doc(table, node, attrs, **extra):
    return {
        "source": "catalog",
        "title": SOURCE,
        "url": BLOB + table + ".json",
        "section": node,
        "attrs": attrs,
        "body": "。".join(f"{k}：{v}" for k, v in attrs.items()),
        "edges": [[node, k, v] for k, v in attrs.items()],
        **extra,
    }


def build_catalog(tables, wiki):
    refs = [d for d in wiki if d.get("item") and d["source"] == "wiki"]
    members = {}
    for table in ("equipment_items", "accessory_items"):
        for row in tables[table]["items"]:
            cat = row["category"]
            name = re.sub(r"\[(武士|忍者)\]$", "", row["name"]).strip()
            style = cat[:2] if cat[:2] in ("武士", "忍者") else "通用"
            group = row.get("small", "饰品")
            if cat in ("武士武器", "忍者武器"):
                slots = SLOTS[:2]
            elif cat in ("武士饰品", "忍者饰品") and table == "accessory_items":
                slots = SLOTS[2:4]
            elif cat == "远程武器" and group in RANGED:
                slots = SLOTS[4:5]
            elif cat in ("武士防具", "忍者防具") and group in PARTS:
                slots = (group,)
            else:
                continue
            attrs = {"风格": style, "部位": group, "可用位置": " / ".join(slots)}
            node = f"{name}（{style}·{group}）"
            ref = None
            linked = None
            if group == "饰品":
                if name == "八尺琼勾玉":
                    attrs["固有词条"] = "组合效果的所需装备数 -1"
                linked = next(
                    (
                        d
                        for d in refs
                        if style in d["group"]
                        and f"饰品“{name}”" in d["attrs"].get("备注", "")
                        and "套装" in d["attrs"]
                    ),
                    None,
                )
                if linked:
                    attrs["套装"] = linked["attrs"]["套装"]
            if group in PARTS:
                options = [
                    d
                    for d in refs
                    if style in d["group"]
                    and "守护灵" not in d["group"]
                    and (
                        name == d["item"]
                        or name.startswith(d["item"] + " ")
                        or (
                            "／" in name
                            and "/".join(part.split(" ")[0] for part in name.split("／"))
                            == d["item"]
                        )
                        or (
                            d["item"] == "弓手装束"
                            and name in {"弓手上衣", "弓手斗笠", "弓手臂甲", "弓手裤裙", "弓手草鞋"}
                        )
                        or (d["item"] == "道服" and name in ("道服上衣", "道服裤裙"))
                    )
                ]
                if len(options) == 1:
                    ref = options[0]
                    attrs["防具系列"] = ref["item"]
                    for k in ("重量", "坚忍度", "固有词条"):
                        raw = ref["attrs"].get(k, "")
                        v = (
                            raw
                            if "特殊头盔" in ref["group"]
                            else component(raw, PARTS.index(group), k == "固有词条")
                        )
                        if v:
                            attrs[k] = v
            elif group != "饰品":
                ref = next((d for d in refs if d["item"] == name and d["group"] == group), None)
                if ref:
                    attrs.update(
                        {
                            k: v
                            for k, v in ref["attrs"].items()
                            if k in ("崩解", "接招", "固有词条", "参考能力值")
                        }
                    )
                if group not in RANGED:
                    attrs["生效规则"] = "主武器词条生效，副武器仅计入套装件数"
            if ref:
                for field in ("特殊效果需求", "套装", "工法书"):
                    if field in ref["attrs"]:
                        attrs[field] = ref["attrs"][field]
            doc = catalog_doc(
                table,
                node,
                attrs,
                item=name,
                style=style,
                group=group,
                slots=list(slots),
                uid=str(row["item_id"]),
                wiki_url=ref["url"] if ref else "",
            )
            if linked:
                doc["wiki_url"] = linked["url"]
            for slot in slots:
                doc["edges"].append([node, "可装备于", slot])
            if "套装" in attrs:
                members.setdefault(attrs["套装"], []).append(doc)
            yield doc
    for name, docs in sorted(members.items()):
        for style in ("武士", "忍者"):
            group_docs = [d for d in docs if d["style"] in (style, "通用")]
            if not any(d["style"] == style for d in group_docs):
                continue
            group_docs.sort(key=lambda d: (SLOTS.index(d["slots"][0]), d["item"]))
            attrs = {"已核对部件": "、".join(f"{d['item']}〔{d['group']}〕" for d in group_docs)}
            for d in refs:
                if d["attrs"].get("套装") == name:
                    for key, value in d["attrs"].items():
                        if key.endswith("件效果"):
                            attrs.setdefault(key, value)
            node = f"{name}（{style}套装）"
            record = catalog_doc(
                "equipment_items",
                node,
                attrs,
                item=name,
                group=style + "套装",
                wiki_url=group_docs[0]["wiki_url"],
                members=[d["uid"] for d in group_docs],
                style=style,
            )
            record["edges"] = [[name, "已核对部件", d["section"]] for d in group_docs]
            yield record
    for table, kind in TABLES.items():
        data = tables[table]
        for row in data["affixes"]:
            code = f"0x{row['effect_id']:04x}"
            tags = data.get("equipment_tags", {}).get(code, kind).split("/")
            if kind == "防具":
                allowed = [s for s in tags if s in PARTS]
            elif kind == "远程":
                allowed = [s for s in tags if s in RANGED] or ["远程"]
            else:
                allowed = [kind]
            name = row["name"].strip()
            attrs = {
                "词条": name,
                "适用部位": " / ".join(allowed) or "待核实",
                "类型": row["category"],
            }
            if kind == "近战":
                attrs["生效规则"] = "仅主武器"
            node = f"{name}（{kind}·{code}）"
            doc = catalog_doc(table, node, attrs, affix=name, tags=allowed, group=kind)
            doc["edges"].extend([node, "适用", s] for s in allowed)
            yield doc
