"""Lexical retrieval for Chinese and file names, with explicit AND filters."""

import math
import re
from collections import defaultdict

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
        for i, d in enumerate(docs):
            text = " ".join([d["title"], d["section"], d["body"]])
            for term in set(terms(text)) | {"@" + d["source"]}:
                self.lists[term].append(i)

    def search(self, question, source="all", required=(), limit=4):
        q = keywords(question)
        tokens = set(terms(q))
        filters = set(terms(" ".join(required)))
        if source != "all":
            filters.add("@" + source)
        if any(t not in self.lists for t in filters):
            return []
        base = [self.lists[t] for t in sorted(filters)]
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
