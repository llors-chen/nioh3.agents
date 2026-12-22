import json
import os
import stat
import time
from collections import Counter
from datetime import UTC, datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from . import equipment, store
from .catalog import build_catalog, fetch_catalog
from .loadout import slot_rules

SITE = "https://www.niohwiki.com/mediawiki/"
PAGES = (
    "仁王3",
    "仁王3常见问题解答",
    "仁王3键位操作介绍",
    "三代属性加点详解",
    "三代守护灵",
    "三代魂核",
    "三代武器资料",
    "三代防具资料和套装效果",
    "三代技能树",
    "三代家族效果",
    "三代任务表",
    "被动技能/三代",
)


def parse(page):
    """Each passage owns its outgoing graph edges and revision permalink."""
    soup = BeautifulSoup(page["text"], "html.parser")
    for tag in soup.select("script,style,.mw-editsection,#toc,.toc,.reference"):
        tag.decompose()
    title = page["title"]
    url = SITE + "index.php?" + urlencode({"oldid": page["revid"]})
    if title in equipment.PAGES:
        records = list(equipment.equipment(soup, title, url))
        if not records:
            raise ValueError("装备表结构不符")
        yield from records
    section = ""
    anchor = ""
    buf = []
    links = set()

    def flush():
        if buf:
            edges = [[title, "包含章节", section]] if section else []
            edges.extend([section or title, "引用", t] for t in sorted(links))
            yield {
                "source": "wiki",
                "title": title,
                "section": section,
                "url": url + anchor,
                "body": "\n".join(buf),
                "edges": edges,
            }
            buf.clear()
            links.clear()

    for tag in soup.select("h1,h2,h3,h4,h5,h6,p,li,tr,dt,dd,pre"):
        if tag.find_parent(["li", "tr", "dd", "pre"]):
            continue
        line = " ".join(tag.stripped_strings)
        if tag.name.startswith("h"):
            yield from flush()
            section = line
            target = tag.select_one("[id]") or tag
            anchor = "#" + target["id"] if target.get("id") else ""
            continue
        if not line:
            continue
        for start in range(0, len(line), 420):
            part = line[start : start + 420]
            if sum(map(len, buf)) + len(part) > 420:
                yield from flush()
            buf.append(part)
            links.update(a["title"] for a in tag.select("a[title]") if ":" not in a["title"])
    yield from flush()


def fetch(title):
    query = urlencode(
        {
            "action": "parse",
            "page": title,
            "prop": "text|revid",
            "redirects": 1,
            "format": "json",
            "formatversion": 2,
        }
    )
    req = Request(
        SITE + "api.php?" + query, headers={"User-Agent": "Nioh3Agents/0.1 (local study)"}
    )
    with urlopen(req, timeout=22) as response:
        data = json.load(response)
    if "parse" not in data:
        raise ValueError(data.get("error", {}).get("code", "无页面"))
    docs = list(parse(data["parse"]))
    if not docs:
        raise ValueError("无正文")
    return docs


def local_docs(root):
    """Directory summaries. No file content is opened, even for logs."""

    def walk(folder):
        name = folder.relative_to(root).as_posix() if folder != root else "Nioh3"
        children, files = [], []
        with os.scandir(folder) as entries:
            for item in entries:
                if item.name.startswith(".") or item.name.lower() in ("_agents", "agents.md"):
                    continue
                s = item.stat(follow_symlinks=False)
                if (
                    store.is_link(s)
                    or getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_HIDDEN
                ):
                    continue
                if stat.S_ISDIR(s.st_mode):
                    children.append(folder / item.name)
                elif (
                    stat.S_ISREG(s.st_mode)
                    and os.stat(item.path, follow_symlinks=False).st_nlink == 1
                ):
                    files.append((item.name, s.st_size))
        types = Counter(os.path.splitext(f)[1] or "无扩展名" for f, _ in files)
        total = sum(size for _, size in files)
        detail = "、".join(f"{k} × {v}" for k, v in sorted(types.items()))
        body = f"本地游戏目录 {name} 直属文件 {len(files)} 个，共 {total:,} 字节。{detail}"
        edges = [[name, "包含目录", p.relative_to(root).as_posix()] for p in sorted(children)]
        if children:
            body += "\n子目录：" + "、".join(p.name for p in sorted(children)[:20])
        if root == folder:
            body += "\n文件：" + "、".join(f for f, _ in sorted(files))
            edges.extend([name, "包含文件", f] for f, _ in sorted(files))
        yield {
            "source": "local",
            "title": name,
            "section": "安装目录",
            "body": body,
            "url": "",
            "edges": edges,
        }
        for child in sorted(children):
            yield from walk(child)

    yield from walk(root)


def build():
    if store.ROOT.name.lower() != "_agents":
        raise ValueError("请在游戏根目录下的 _agents 中运行采集")
    docs = []
    for title in PAGES:
        print("读取", title, flush=True)
        try:
            docs.extend(fetch(title))
        except (ValueError, OSError, KeyError) as e:
            raise RuntimeError(f"{title} 采集失败，未替换快照") from e
        time.sleep(1.2)
    docs.extend(local_docs(store.ROOT.parent))
    docs.extend(build_catalog(fetch_catalog(), docs))
    docs.extend(slot_rules())
    data = {"updated": datetime.now(UTC).isoformat(), "docs": docs}
    store.save(data)
    print(len(docs), "条资料已写入", store.SNAPSHOT)


if __name__ == "__main__":
    build()
