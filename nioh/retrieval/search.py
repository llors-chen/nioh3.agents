"""Lexical retrieval for Chinese and file names, with explicit AND filters."""

import math
import re
from collections import defaultdict

from ..knowledge.catalog import PARTS
from .skiplist import SkipList, intersect


def terms(text):
    for token in re.findall(r"[\u3400-\u9fff]+|[a-z0-9_]+", text.lower()):
        if token.isascii() or len(token) == 1:
            yield token
        else:
            for i in range(len(token) - 1):
                yield token[i : i + 2]


def keywords(q):
    return re.sub(
        r"仁王\s*3|请问|如何|怎样|怎么|什么|有哪些|区别|不同|为什么|哪里|多少|介绍一下|[的是和与了有吗呢]",
        " ",
        q,
    ).strip()


class Index:
    def __init__(self, docs):
        self.docs = docs
        self.lists = defaultdict(SkipList)
        self.names = set()
        for i, d in enumerate(docs):
            if "item" in d:
                for name in {
                    d["item"].replace(" ", ""),
                    d["attrs"].get("套装", ""),
                    d["attrs"].get("防具系列", ""),
                } - {""}:
                    self.names.add(name)
                    self.lists["#" + name].append(i)
            text = " ".join([d["title"], d["section"], d["body"]])
            for term in set(terms(text)) | {"@" + d["source"]}:
                self.lists[term].append(i)

    def effects(self, phrases, source="all", required=()):
        """Retrieve every exact supporting field, with no top-k cutoff before scoring."""
        found = set()
        for phrase in phrases:
            keys = set(terms(phrase))
            if source != "all":
                keys.add("@" + source)
            if not keys or not keys <= self.lists.keys():
                continue
            for i in intersect([self.lists[k] for k in sorted(keys)]):
                doc = self.docs[i]
                if doc["source"] not in ("wiki", "catalog"):
                    continue
                content = " ".join([doc["title"], doc["section"], doc["body"]])
                if phrase in content and all(t in content for t in required):
                    found.add(i)
        return sorted(
            (self.docs[i] for i in found), key=lambda d: (d["section"], d.get("uid", ""), d["body"])
        )

    def entities(self, question):
        question = question.replace(" ", "")
        matches = [
            name
            for name in self.names
            if name in question
            and (len(name) > 1 or name == question.strip() or "守护灵" in question)
        ]
        return sorted(
            (name for name in matches if not any(name != s and name in s for s in matches)),
            key=lambda n: (question.index(n), -len(n), n),
        )

    def search(self, question, source="all", required=(), limit=4):
        q = keywords(question)
        tokens = set(terms(q))
        filters = set(terms(" ".join(required)))
        if source != "all":
            filters.add("@" + source)
        if any(t not in self.lists for t in filters):
            return []
        base = [self.lists[t] for t in sorted(filters)]
        if source in ("all", "catalog") and not required:
            for slot in ("副武器", "主武器", "远程武器"):
                if (
                    slot in question
                    and not self.entities(question)
                    and not ("哪些" in question or "列表" in question)
                ):
                    return [d for d in self.docs if d["source"] == "rules" and d["section"] == slot]
        names = self.entities(question)
        if names and source != "local":
            rows = []
            for pos, name in enumerate(names):
                for i in intersect([self.lists["#" + name], *base]):
                    d = self.docs[i]
                    if not all(
                        w.lower() in " ".join([d["title"], d["section"], d["body"]]).lower()
                        for w in required
                    ):
                        continue
                    group = d["group"]
                    rest = question.replace(name, "")
                    priority = len(group) if group in rest else 0
                    if "members" in d:
                        priority += (
                            80 if not re.search(r"[二三四五六七八九2-9]\s*件", rest) else -15
                        )
                    if "uid" in d:
                        priority -= 10
                        if (
                            group in PARTS
                            and (group in rest or name == d["item"].replace(" ", ""))
                            or group == "饰品"
                            or ("部位" in rest or "散件" in rest or "位置" in rest)
                        ):
                            priority += 30
                        if d["style"] in rest:
                            priority += 4
                    if "件效果" in question or "件套" in question:
                        priority += 50 if any(k.endswith("件效果") for k in d["attrs"]) else 0
                    if group.startswith(("武士", "忍者")) and group[:2] in rest:
                        priority += 2
                    if group.startswith("忍") and "忍者" in rest:
                        priority += 1
                    rows.append((pos, -priority, i))
            if not rows:
                return []
            best = {pos: min(v for p, v, i in rows if p == pos) for pos, _, _ in rows}
            ids = dict.fromkeys(i for pos, v, i in sorted(rows) if v == best[pos])
            return [self.docs[i] for i in list(ids)[:limit]]
        scores = defaultdict(float)
        hits = defaultdict(int)
        for term in sorted(tokens):
            if term not in self.lists:
                continue
            posting = self.lists[term]
            weight = 1 + math.log((len(self.docs) + 1) / (posting.size + 1))
            for i in intersect([posting, *base]):
                d = self.docs[i]
                heading = d["section"].lower()
                boost = 5 if term in heading else 3 if term in d["title"].lower() else 1
                scores[i] += boost * weight
                hits[i] += 1
        ranked = []
        for i, score in scores.items():
            if hits[i] < len(tokens) * 0.33:
                continue
            d = self.docs[i]
            if "affix" in d:
                if any(w in question for w in ("词条", "部位", "饰品", "适用")):
                    score += 20
                else:
                    score *= 0.4
            if "uid" in d:
                score *= 0.5
            if not all(
                v.lower() in " ".join([d["title"], d["section"], d["body"]]).lower()
                for v in required
            ):
                continue
            if d["section"] and d["section"] in question:
                score += 16
            if d["section"].endswith("风格") and d["section"][:-2] in tokens:
                score += 40
            score += len(tokens & set(terms(re.split(r"[。！？\n]", d["body"], 1)[0])))
            score += 3 * max(
                (len(tokens & set(terms(s))) for s in re.split(r"[。！？\n]", d["body"])), default=0
            )
            if d["title"].lower() in question.lower():
                score += 12
            ranked.append((-score, i))
        result = []
        seen = set()
        for _, i in sorted(ranked):
            d = self.docs[i]
            key = (d["title"], d["section"])
            if key not in seen:
                result.append(d)
                seen.add(key)
            if len(result) == limit:
                break
        return result
