"""Local service layer for the MCP server: read-only knowledge, builds and screenshot tools."""

import base64
import binascii

from ..knowledge import store
from ..knowledge.bonuses import GOALS, POWER
from ..knowledge.catalog import SLOTS
from ..knowledge.loadout import STYLES, slot_rules
from ..knowledge.rolls import canonical
from ..models.deepseek import DeepSeek
from ..recognition.screenshot import MAX_BYTES, recognize
from ..retrieval.builds import objective
from ..retrieval.chain import Assistant

STYLES_INPUT = ("", *STYLES)
SEARCH_SOURCES = ("all", "wiki", "catalog", "local")
ASK_SOURCES = (*SEARCH_SOURCES, "free")
GOALS_INPUT = tuple(dict.fromkeys((*GOALS, POWER)))


def load_remote():
    """Load the configured provider; fall back to an inactive local-only provider."""
    try:
        return DeepSeek.load()
    except SystemExit:
        return DeepSeek()


def _text(value, name, low=1, high=500):
    if not isinstance(value, str) or not low <= len(value.strip()) <= high:
        raise ValueError(f"{name}需为 {low}–{high} 字文本")
    return value.strip()


def _limit(value, high):
    if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= high:
        raise ValueError(f"limit 需为 1–{high} 的整数")
    return value


def _required(value):
    required = list(value or [])
    if len(required) > 8 or any(
        not isinstance(term, str) or not 0 < len(term) <= 60 for term in required
    ):
        raise ValueError("required 最多 8 个词，每个 1–60 字")
    return required


def _hit(doc, number):
    kind = (
        "equipment"
        if "uid" in doc
        else "affix"
        if "affix" in doc
        else "set"
        if "members" in doc
        else "doc"
    )
    result = {
        "id": number,
        "kind": kind,
        "title": doc.get("title", ""),
        "section": doc.get("section", ""),
        "source": doc.get("source", ""),
        "body": doc.get("body", ""),
        "attrs": doc.get("attrs", {}),
        "url": doc.get("url") or doc.get("wiki_url") or "",
    }
    if "affix" in doc:
        result["affix"] = doc["affix"]
        result["tags"] = doc.get("tags", [])
    return result


def _source(doc, number):
    return {
        "id": number,
        "title": doc.get("title", ""),
        "section": doc.get("section", ""),
        "source": doc.get("source", ""),
        "body": doc.get("body", ""),
        "url": doc.get("url") or doc.get("wiki_url") or "",
    }


class KnowledgeService:
    """Reusable local capabilities exposed to MCP clients; all methods are read-only."""

    def __init__(self, data=None, remote=None):
        self.data = data if data is not None else store.load()
        provider = remote if remote is not None else load_remote()
        self.assistant = Assistant(self.data, provider)
        self.index = self.assistant.index
        self.gear = self.assistant.gear
        self.graph = self.assistant.graph

    def status(self):
        return {**self.assistant.stats, "mcp_tools": 10}

    def search_knowledge(self, question, source="all", required=None, limit=5):
        """Search the local knowledge snapshot (never remote)."""
        q = _text(question, "question")
        if source not in SEARCH_SOURCES:
            raise ValueError("source 仅支持 all / wiki / catalog / local")
        terms = _required(required)
        limit = _limit(limit, 10)
        docs = self.index.search(q, source=source, required=tuple(terms), limit=limit)
        return {
            "query": q,
            "source": source,
            "required": terms,
            "total": len(docs),
            "hits": [_hit(doc, i) for i, doc in enumerate(docs, 1)],
        }

    def ask(self, question, source="all", online=False, required=None):
        """Run the full local-first Nioh 3 assistant chain (same as /api/ask)."""
        q = _text(question, "question")
        if source not in ASK_SOURCES:
            raise ValueError("source 仅支持 all / wiki / catalog / local / free")
        if not isinstance(online, bool):
            raise TypeError("online 必须为布尔值")
        terms = _required(required)
        if source == "free" and terms:
            raise ValueError("source=free 时不能同时提供 required")
        result = self.assistant.chain.invoke(
            {"question": q, "source": source, "required": terms, "online": online}
        )
        return {
            "question": q,
            "answer": result["answer"],
            "mode": result["mode"],
            "sources": [_source(doc, i) for i, doc in enumerate(result.get("sources", []), 1)],
            "basis": result.get("basis"),
            "trace": result.get("trace", []),
        }

    def recommend_build(self, goal, style="", allow_amulet=True, graces=None):
        """Build a local-evidence loadout for a supported goal; returns the full answer and basis."""
        name = _text(goal, "goal", 1, 40)
        if style not in STYLES_INPUT:
            raise ValueError("style 仅支持空字符串、武士、忍者")
        if not isinstance(allow_amulet, bool):
            raise TypeError("allow_amulet 必须为布尔值")
        chosen = list(graces or [])
        if any(not isinstance(g, str) or g not in self.gear.graces for g in chosen):
            raise ValueError("graces 只能包含快照中已收录的恩宠名")
        question = f"给我一套{name}最高的配装"
        if style:
            question += f" {style}风格"
        if not allow_amulet:
            question += " 不要勾玉"
        if chosen:
            question += " 带" + "和".join(chosen)
        target = objective(question)
        if not target:
            raise ValueError("不支持的配装目标；可选：" + "、".join(GOALS_INPUT))
        result = self.ask(question, source="all", online=False)
        result["request"] = {
            "goal": target[0],
            "style": style or target[1],
            "allow_amulet": allow_amulet,
            "graces": chosen,
            "question": question,
        }
        return result

    def find_affixes(self, query, tag="", limit=20):
        """Find affix-table candidates by keyword and optional slot tag."""
        if not isinstance(query, str) or len(query) > 100:
            raise ValueError("query 需为不超过 100 字的文本")
        if not isinstance(tag, str) or len(tag) > 20:
            raise ValueError("tag 需为不超过 20 字的文本")
        limit = _limit(limit, 50)
        rows = self.gear.find(tag.strip(), query.strip())
        return {
            "query": query.strip(),
            "tag": tag.strip(),
            "total": len(rows),
            "items": [
                _hit(
                    {
                        **doc,
                        "body": doc.get("body", ""),
                    },
                    i,
                )
                for i, doc in enumerate(rows[:limit], 1)
            ],
        }

    def lookup_equipment(self, style="", slot="", query="", limit=50):
        """Query the local equipment catalog by style, slot and keyword."""
        if style not in STYLES_INPUT:
            raise ValueError("style 仅支持空字符串、武士、忍者")
        if slot not in ("", *SLOTS):
            raise ValueError("slot 仅支持空字符串或十个槽位名")
        if not isinstance(query, str) or len(query) > 80:
            raise ValueError("query 需为不超过 80 字的文本")
        limit = _limit(limit, 100)
        needle = canonical(query.strip())
        rows = []
        for doc in self.gear.options()["items"]:
            if style and doc["style"] not in (style, "通用"):
                continue
            if slot and slot not in doc["slots"]:
                continue
            haystack = canonical(
                " ".join(
                    [doc["item"], doc["group"], *[str(v) for v in doc.get("attrs", {}).values()]]
                )
            )
            if needle and needle not in haystack:
                continue
            rows.append(
                {
                    "uid": doc["uid"],
                    "item": doc["item"],
                    "style": doc["style"],
                    "group": doc["group"],
                    "slots": doc["slots"],
                    "attrs": doc["attrs"],
                    "url": doc.get("url", ""),
                    "wiki_url": doc.get("wiki_url", ""),
                }
            )
        return {
            "style": style,
            "slot": slot,
            "query": query.strip(),
            "total": len(rows),
            "items": rows[:limit],
        }

    def lookup_set_or_grace(self, name):
        """Look up fixed sets and graces by name or substring."""
        key = canonical(_text(name, "name", 1, 60))
        options = self.gear.options()
        matches = []
        for item in options["sets"]:
            if key in canonical(item["item"]):
                matches.append(self._set_entry(item["item"], item))
        for grace, info in options["graceInfo"].items():
            if key in canonical(grace):
                matches.append(
                    {
                        "name": grace,
                        "kind": "恩宠",
                        "group": info.get("group", ""),
                        "tiers": {f"{k}件": v for k, v in sorted(info.get("tiers", {}).items())},
                        "url": info.get("url", ""),
                        "note": info.get("note", ""),
                        "guide": info.get("guide", ""),
                    }
                )
        return {"query": name.strip(), "total": len(matches), "matches": matches[:10]}

    def _set_entry(self, name, item):
        return {
            "name": name,
            "kind": "固定套装",
            "style": item.get("style", ""),
            "members": item.get("members", []),
            "tiers": {f"{k}件": v for k, v in sorted(self.gear.bonuses.get(name, {}).items())},
            "url": item.get("url", ""),
            "wiki_url": item.get("wiki_url", ""),
        }

    def evaluate_loadout(self, style, choices):
        """Evaluate ten-slot choices with Loadout.evaluate (read-only)."""
        if style not in STYLES:
            raise ValueError("style 仅支持武士、忍者")
        if not isinstance(choices, dict):
            raise TypeError("choices 需为槽位到选择的映射对象")
        try:
            return self.gear.evaluate(style, choices)
        except (ValueError, TypeError, KeyError, AttributeError) as err:
            raise ValueError("配装输入无效，请核对风格、槽位、uid、恩宠与词条") from err

    def match_affix_lines(self, lines, style, slot, item_id=""):
        """Match OCR lines to equipment and affix candidates without changing data."""
        if style not in STYLES or slot not in SLOTS:
            raise ValueError("style 仅支持武士、忍者；slot 需为十个槽位之一")
        if not isinstance(item_id, str) or len(item_id) > 80:
            raise ValueError("item_id 需为不超过 80 字的文本")
        if (
            not isinstance(lines, list)
            or len(lines) > 60
            or any(not isinstance(line, str) or len(line) > 128 for line in lines)
        ):
            raise ValueError("lines 最多 60 行，每行不超过 128 字")
        try:
            return self.gear.suggest(style, slot, item_id, lines)
        except (ValueError, TypeError, KeyError, AttributeError) as err:
            raise ValueError("匹配输入无效，请核对风格、槽位、装备 id 与文字") from err

    def recognize_screenshot(self, image_base64, style="", slot="", item_id=""):
        """OCR a base64 PNG/JPEG/WEBP screenshot; optionally match it to an equipment slot."""
        if not isinstance(image_base64, str) or not image_base64.strip():
            raise ValueError("image_base64 需为 PNG/JPEG/WEBP 的 base64 文本")
        payload = image_base64.strip()
        if payload.startswith("data:"):
            payload = payload.partition(",")[2]
        compact = "".join(payload.split())
        try:
            raw = base64.b64decode(compact, validate=True)
        except (binascii.Error, ValueError) as err:
            raise ValueError("image_base64 不是有效的 base64") from err
        if not 0 < len(raw) <= MAX_BYTES:
            raise ValueError("图片大小需不超过 10MB")
        try:
            lines = recognize(raw)
        except ValueError as err:
            raise ValueError("图片无效或尺寸不支持") from err
        except (RuntimeError, ImportError, OSError) as err:
            raise RuntimeError("本机 OCR 引擎不可用") from err
        if any(self.assistant.remote.sensitive(row["text"]) for row in lines):
            raise ValueError("OCR 文本疑似包含敏感信息，已拦截")
        match = None
        note = "仅返回 OCR 文本；同时提供 style 与 slot 可返回装备与词条匹配候选。"
        if style or slot or item_id:
            if style not in STYLES or slot not in SLOTS:
                raise ValueError("匹配需同时提供 style（武士/忍者）与 slot（十个槽位之一）")
            try:
                match = self.gear.suggest(style, slot, item_id, [row["text"] for row in lines])
            except (ValueError, TypeError, KeyError, AttributeError) as err:
                raise ValueError("识别结果匹配失败，请核对风格、槽位与装备 id") from err
            note = "OCR 文本可交给 match_affix_lines 再次匹配；匹配结果不写入任何数据。"
        return {
            "lines": lines,
            "text": "\n".join(row["text"] for row in lines),
            "match": match,
            "note": note,
        }

    def search_graph(self, query, limit=30):
        """Search knowledge-graph relations by left/right/relation text."""
        q = _text(query, "query", 1, 80)
        limit = _limit(limit, 30)
        return {"query": q, "edges": self.graph.lookup(q, limit)}

    def catalog_sets(self):
        return [self._set_entry(item["item"], item) for item in self.gear.options()["sets"]]

    def catalog_graces(self):
        return [
            {
                "name": grace,
                "kind": "恩宠",
                "group": info.get("group", ""),
                "tiers": {f"{k}件": v for k, v in sorted(info.get("tiers", {}).items())},
                "url": info.get("url", ""),
                "note": info.get("note", ""),
                "guide": info.get("guide", ""),
            }
            for grace, info in self.gear.options()["graceInfo"].items()
        ]

    def rules(self):
        return list(slot_rules())
