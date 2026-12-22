"""Web-assisted intent inference for unrecognized build topics.

Only the topic keyword leaves the device; local evidence is matched and cited locally.
"""

import re
import time
import urllib.parse
from collections import Counter
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from ..knowledge.rolls import canonical
from .evidence import Citations

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}
FILLER = re.compile(
    r"(?:我想要|想要|我想|请问|帮我|给我|一套|一个|配装是什么|是什么|什么|怎么|如何|何为|"
    r"指的是|是不是|能否|可以|最大化|最大|最高|最强|最好|当前|加成|增伤|提升|提高|增加|"
    r"效果|词条|装备|推荐|方案|流派|玩法|输出|的|了|呢|吗|下|[？?。，,、\s])"
)
SUFFIX = re.compile(r"(?:伤害加成|伤害|加成|增伤|效果|词条|配装|搭配|流派|玩法|输出|能力|形态)$")
WEIRD = re.compile(r"[\ufffd\u07c0-\u07ff\ue000-\uf8ff\u200b-\u200f]+")
BAD = re.compile(
    r"[与和的时在中为可是会等及或将后前下上也就都已未被把对从到让使能要不没]|状态|期间|结束|持续|相关|问答|答|三代|介绍|攻略"
)
_CACHE = {}


def topic(question):
    """Return (display topic, core keyword) after stripping intent words."""
    q = canonical(question)
    cleaned = FILLER.sub(" ", q)
    parts = [p for p in cleaned.split() if p]
    display = max(parts, key=len) if parts else ""
    core = display
    while True:
        shorter = SUFFIX.sub("", core)
        if shorter == core:
            break
        core = shorter
    return display, core


def _fetch(url, timeout=8):
    with urlopen(Request(url, headers=UA), timeout=timeout) as response:
        return response.read(800_000).decode("utf-8", "replace")


def _clean(text):
    return " ".join(WEIRD.sub(" ", text).split())


def _parse_so(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for item in soup.select("li.res-list"):
        text = _clean(item.get_text(" ", strip=True))
        if not text or text.startswith("AI正在分析"):
            continue
        anchor = item.select_one("a[data-mdurl]")
        if not anchor:
            continue
        url = (anchor.get("data-mdurl") or "").strip()
        title = _clean(anchor.get_text(" ", strip=True))
        if not url.startswith("http") or len(title) < 4:
            continue
        snippet = text.replace(title, "", 1).strip()
        snippet = re.sub(r"\s*(?:反馈|查看全文|阅读更多)$", "", snippet).strip()
        if "仁王" not in title + snippet:
            continue
        rows.append(
            {
                "标题": title[:120],
                "摘要": snippet[:240],
                "链接": url,
                "来源": urllib.parse.urlparse(url).netloc.replace("www.", ""),
            }
        )
    return rows


def _decode_bing(url):
    target = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("u", [""])[0]
    if target.startswith("a1") and len(target) > 4:
        import base64

        try:
            return base64.urlsafe_b64decode(target[2:] + "===").decode("utf-8", "replace")
        except (ValueError, UnicodeDecodeError):
            return ""
    return ""


def _parse_bing(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for item in soup.select("li.b_algo"):
        anchor = item.select_one("h2 a")
        if not anchor:
            continue
        title = _clean(anchor.get_text(" ", strip=True))
        url = _decode_bing(anchor.get("href", "")) or anchor.get("href", "")
        para = item.select_one(".b_caption p") or item.select_one("p")
        snippet = _clean(para.get_text(" ", strip=True)) if para else ""
        if not url.startswith("http") or "仁王" not in title + snippet:
            continue
        rows.append(
            {
                "标题": title[:120],
                "摘要": snippet[:240],
                "链接": url,
                "来源": urllib.parse.urlparse(url).netloc.replace("www.", ""),
            }
        )
    return rows


def web_search(display, core):
    """Search public web results for the core keyword. Returns no local data."""
    cached = _CACHE.get(core)
    if cached and time.time() - cached[0] < 600:
        return cached[1]
    queries = []
    for term in (core, display):
        if term and len(term) >= 2 and f"仁王3 {term}" not in queries:
            queries.append(f"仁王3 {term}")
    results = []
    tried = []
    for query in queries[:2]:
        tried.append(query)
        enc = urllib.parse.quote(query)
        for parser, url in (
            (_parse_so, "https://www.so.com/s?q=" + enc),
            (_parse_bing, "https://www.bing.com/search?q=" + enc + "&ensearch=1"),
        ):
            try:
                rows = parser(_fetch(url))
            except (OSError, ValueError, TypeError, AttributeError):
                rows = []
            for row in rows:
                if all(
                    row["链接"] != old["链接"] and row["标题"] != old["标题"] for old in results
                ):
                    results.append(row)
            if len(results) >= 3:
                break
        if len(results) >= 3:
            break
    result = {"检索词": tried, "结果": results[:5]}
    _CACHE[core] = (time.time(), result)
    return result


def _corpus(docs):
    parts = []
    for doc in docs:
        attrs = " ".join(str(value) for value in doc.get("attrs", {}).values())
        fields = [doc.get("title", ""), doc.get("section", ""), doc.get("body", ""), attrs]
        parts.append("|".join("".join(str(field).split()) for field in fields if field))
    return "|".join(parts)


def _local_base(display, core, docs):
    local = _corpus(docs)
    if core and core in local:
        return core, local
    for n in range(len(display), 1, -1):
        if display[:n] in local:
            return display[:n], local
    return "", local


def _related_terms(display, base, web, local):
    web_text = "".join(row["标题"] + row["摘要"] for row in web["结果"]).replace(" ", "")
    if not base:
        return []
    counts = Counter()
    for match in re.findall(re.escape(base) + r"[\u4e00-\u9fff]{0,4}", local):
        for size in range(len(base) + 2, len(match) + 1):
            prefix = match[:size]
            if prefix in web_text:
                counts[prefix] += 1
    related = []
    for term, count in counts.most_common(80):
        if term == display:
            continue
        if BAD.search(term[len(base) :]):
            continue
        if term in web_text:
            related.append((count, term))
    related.sort(reverse=True)
    return [term for _, term in related[:4]] or ([base] if base in local else [])


def _local_related(display, base, local):
    """Infer related terms from local corpus alone (no network)."""
    counts = Counter()
    for match in re.findall(re.escape(base) + r"[\u4e00-\u9fff]{0,4}", local):
        for size in range(len(base) + 2, len(match) + 1):
            prefix = match[:size]
            if prefix == display or BAD.search(prefix[len(base) :]):
                continue
            counts[prefix] += 1
    standalone = {
        term: len(re.findall(re.escape(term) + r"(?![\u4e00-\u9fff])", local)) for term in counts
    }
    ranked = []
    if len(re.findall(re.escape(base) + r"(?![\u4e00-\u9fff])", local)) >= 2:
        ranked.append(base)
    minimum = 2 if ranked else 1
    candidates = sorted(
        (
            (standalone.get(term, 0), counts[term], term)
            for term in counts
            if len(term) <= len(base) + 2 and standalone.get(term, 0) >= minimum
        ),
        reverse=True,
    )
    for _, _, term in candidates:
        if term != base and term not in ranked:
            ranked.append(term)
        if len(ranked) >= 4:
            break
    return ranked or ([base] if base in local else [])


def _group_affixes(docs, terms):
    groups = {}
    for doc in docs:
        if "affix" not in doc:
            continue
        attrs = doc.get("attrs", {})
        damage = "造成伤害" in doc.get("body", "")
        target = groups.setdefault("damage" if damage else "other", {})
        entry = target.setdefault(doc["affix"], {"parts": [], "docs": []})
        part = attrs.get("适用部位", "")
        rule = attrs.get("生效规则", "")
        if part and (part, rule) not in entry["parts"]:
            entry["parts"].append((part, rule))
        entry["docs"].append(doc)
    return groups


def _affix_lines(groups, cite, limit=None):
    lines = []
    items = sorted(groups.items(), key=lambda item: (item[0].startswith("(星)"), item[0]))
    for affix, entry in items[:limit]:
        extra = ""
        if entry["parts"]:
            extra += " · " + "、".join(
                f"{part}（{rule}）" if rule else part for part, rule in entry["parts"]
            )
        cites = " ".join(cite(doc) for doc in entry["docs"])
        lines.append(f"- **{affix}**{extra} {cites}")
    return lines


def infer(question, index, online=False):
    """Local-first intent inference; web search is optional and only sends keywords."""
    display, core = topic(question)
    if not core or len(core) < 2:
        return {
            "状态": "未识别关键词",
            "启用": online,
            "在线": False,
            "关键词": display,
            "检索词": [],
            "联网结果": [],
            "关联词": [],
        }
    base, local = _local_base(display, core, index.docs)
    if not base:
        return {
            "状态": "本地无关键词",
            "启用": online,
            "在线": False,
            "关键词": display,
            "检索词": [],
            "联网结果": [],
            "关联词": [],
        }
    web = web_search(display, core) if online else {"检索词": [], "结果": []}
    online_hit = bool(web["结果"])
    related = _related_terms(display, base, web, local) if online_hit else []
    if not related:
        related = _local_related(display, base, local)
    if not related:
        return {
            "状态": "未找到关联词",
            "关键词": display,
            "启用": online,
            "在线": False,
            "检索词": web["检索词"],
            "联网结果": web["结果"],
            "关联词": [],
        }
    cite = Citations()
    web_docs = []
    if online_hit:
        for row in web["结果"]:
            web_docs.append(
                {
                    "source": "web",
                    "title": "联网检索 · " + row["来源"],
                    "section": row["标题"],
                    "body": row["摘要"],
                    "url": row["链接"],
                    "wiki_url": "",
                    "edges": [],
                }
            )
    docs = []
    for term in related:
        for doc in index.effects([term], "all", ()):
            if doc not in docs:
                docs.append(doc)
    groups = _group_affixes(docs, related)
    sets = []
    for doc in docs:
        if not ("members" in doc or doc.get("group", "").startswith("恩宠")):
            continue
        hits = [
            (key, value)
            for key, value in doc.get("attrs", {}).items()
            if key.endswith("件效果") and any(term in value for term in related)
        ]
        if hits:
            sets.append((doc, hits))
    wiki = []
    seen = set()
    for term in related:
        for doc in index.search(term, source="wiki", limit=4):
            key = (doc.get("title", ""), doc.get("section", ""))
            if key in seen:
                continue
            if term in doc.get("title", "") + doc.get("section", "") + doc.get("body", ""):
                seen.add(key)
                wiki.append(doc)
            if len(wiki) >= 2:
                break
    cited_web = " ".join(cite(doc) for doc in web_docs[:3])
    if online_hit:
        source_note = "联网检索补充"
        second = "- 联网结果仅用于推测词义；以下增伤与数值均取自本地已收录资料，需按实际装备核对。"
    elif online:
        source_note = "联网补充未命中，按本地资料推断"
        second = "- 联网补充未命中；以下增伤与数值均取自本地已收录资料，需按实际装备核对。"
    else:
        source_note = "本地资料推断"
        second = "- 未发起联网检索；以下增伤与数值均取自本地已收录资料，需按实际装备核对。"
    lines = [
        "### 意图推断",
        f"- 关键词 **{display}**（{source_note}）→ 关联词：{'、'.join(f'**{term}**' for term in related)} {cited_web}",
        second,
    ]
    damage = groups.get("damage", {})
    other = groups.get("other", {})
    if damage:
        lines += ["### 相关增伤词条（本地词条表 · 随机词条）", *_affix_lines(damage, cite)]
    else:
        lines += [
            "### 相关增伤词条（本地词条表 · 随机词条）",
            "- 未检出明确标注为“造成伤害”的词条。",
        ]
    if other:
        lines += ["### 其他相关词条", *_affix_lines(other, cite, limit=6)]
    if sets:
        lines += ["### 相关恩宠与套装（本地资料）"]
        for doc, hits in sets:
            kind = "恩宠" if doc.get("group", "").startswith("恩宠") else "套装"
            details = "；".join(f"{key.replace('件效果', '')}件 → {value}" for key, value in hits)
            lines.append(f"- **{doc.get('item', '')}**（{kind}）：{details} {cite(doc)}")
    if wiki:
        lines += ["### Wiki 说明"]
        for doc in wiki:
            excerpt = " ".join(doc.get("body", "").split())
            lines.append(
                f"- **{doc.get('section') or doc.get('title')}**：{excerpt[:180]} {cite(doc)}"
            )
    lines += ["### 配装含义"]
    if damage:
        lines.append(
            "- 直接增伤候选主要是上述随机词条（多为主武器或手臂），不在固定词条试算内，无法据此给出确定性的十槽最大值。"
        )
    if sets:
        names = "、".join(f"{doc.get('item', '')}" for doc, _ in sets)
        lines.append(f"- 可叠加的恩宠/套装层面：{names}；其中属性伤害类效果只作用于对应属性攻击。")
    lines.append(
        f"- 当前资料没有找到只靠固定词条、固定套装或恩宠直接百分比就能做十槽求和的『{display}』目标；建议按上述随机词条与恩宠方向收集，或改问已收录目标（刺击/忍术/幻术等）。"
    )
    if web_docs:
        lines += ["### 联网检索结果（外部，仅用于理解词义）"]
        for doc in web_docs:
            lines.append(f"- {doc['section']}（{doc['title']}） {cite(doc)}")
    return {
        "状态": "完成",
        "关键词": display,
        "核心词": core,
        "启用": online,
        "在线": online_hit,
        "关联词": related,
        "检索词": web["检索词"],
        "联网结果": web["结果"],
        "答案": "\n".join(lines),
        "文档": cite.docs,
    }
