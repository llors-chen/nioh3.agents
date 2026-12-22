"""Extract typed facts from current Nioh 3 tables without merging names across styles."""

import re

WEAPON = "三代武器资料"
ARMOR = "三代防具资料和套装效果"
SPIRIT = "三代守护灵"
PAGES = {WEAPON, ARMOR, SPIRIT}


def clean(cell):
    return " ".join(" ".join(cell.stripped_strings).split())


def fields_for(title, group, headers):
    if title == WEAPON and "崩解" in headers:
        return ["参考能力值", "崩解", "接招", "固有词条", "工法书", "备注"]
    if title == ARMOR and group.startswith("恩宠"):
        return ["恩宠效果", "备注"]
    if title == ARMOR and "坚忍度" in headers:
        return (["类型"] if "类型" in headers else []) + [
            "固有词条",
            "特殊效果需求",
            "重量",
            "坚忍度",
            "工法书",
            "备注",
        ]
    if title == SPIRIT and group in ("武士守护灵", "忍者守护灵"):
        return ["属性", "初期词条", "入手方法", "守护灵技"]
    return []


def effects(attrs):
    raw = attrs.get("固有词条", "")
    match = re.match(r"^(.{1,32}?)(?:[：:]\s*|\s+)(?=[2-9]\s*[：:])", raw)
    if match:
        attrs["套装"] = re.sub(r"（[^（）]+套装）$", "", match[1].strip())
        raw = attrs.pop("固有词条")[match.end() :]
        chunks = re.split(r"(?:^|\s)([2-9])\s*[：:]\s*", raw)
    elif "恩宠效果" in attrs:
        chunks = re.split(r"(?:^|\s)([2-9])\s+", attrs["恩宠效果"])
        if len(chunks) < 3:
            return
        del attrs["恩宠效果"]
    else:
        return
    for n, value in zip(chunks[1::2], chunks[2::2]):
        attrs[n + "件效果"] = value.strip()


def equipment(soup, title, url):
    if title not in PAGES:
        return
    for table in soup.select("table"):
        if table.find_parent("table"):
            continue
        head = table.find_previous(["h2", "h3", "h4", "h5"])
        if not head:
            continue
        group = clean(head)
        anchor = (head.select_one("[id]") or head).get("id", "")
        rows = [
            r.find_all(["th", "td"], recursive=False)
            for r in table.select("tr")
            if r.find_parent("table") is table
        ]
        if not rows:
            continue
        fields = fields_for(title, group, [clean(c) for c in rows[0]])
        if not fields:
            continue
        for i, row in enumerate(rows[1:], 1):
            if len(row) != len(fields) + 1:
                continue
            name = clean(row[0])
            if not name:
                continue
            attrs = {k: clean(c) for k, c in zip(fields, row[1:]) if clean(c)}
            if (
                title == SPIRIT
                and row[0].get("rowspan") == "2"
                and i + 1 < len(rows)
                and len(rows[i + 1]) == 1
            ):
                attrs["守护灵技"] = attrs.get("守护灵技", "") + " / " + clean(rows[i + 1][0])
            effects(attrs)
            node = f"{name}（{group}）"
            edges = [[node, "分类", group]]
            for k, v in attrs.items():
                subject = attrs.get("套装", node) if k.endswith("件效果") else node
                edges.append([subject, k, v])
            body = "。".join(f"{k}：{v}" for k, v in attrs.items())
            yield {
                "title": title,
                "section": node,
                "source": "wiki",
                "url": url + ("#" + anchor if anchor else ""),
                "body": body,
                "edges": edges,
                "item": name,
                "group": group,
                "attrs": attrs,
            }
