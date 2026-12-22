"""Ephemeral per-tab context with bounded lifetime and capacity."""

import re
import secrets
import time
from collections import OrderedDict
from threading import Lock

from ..models.deepseek import PRIVATE

FOLLOW = re.compile(
    r"^(?:那|它|这个|这把|该|还有|再说|继续|前者|后者|他|她)|(?:呢|几件|[二三四五六七八九2-9]件|工法书|重量|崩解|接招|套装|怎么获得|怎么拿|入手|坚忍度|词条)[？?。]*$"
)


class Sessions:
    def __init__(self, limit):
        self.limit = limit
        self.cache = OrderedDict()
        self.lock = Lock()

    def read(self, token):
        with self.lock:
            while self.cache and next(iter(self.cache.values()))[0] < time.monotonic() - 1800:
                self.cache.popitem(last=False)
            if token in self.cache:
                return token, self.cache[token][1]
            return secrets.token_urlsafe(24), []

    def clear(self, token):
        with self.lock:
            self.cache.pop(token, None)

    def append(self, token, history, question, result):
        docs = result["sources"]
        focus = ""
        if docs:
            first = docs[0]
            focus = first.get("item") or first["section"] or first["title"]
            if first.get("item"):
                focus = first["section"]
        public = (
            bool(docs)
            and all(d["source"] == "wiki" for d in docs)
            and not PRIVATE.search(question)
            and not (history and history[-1]["local"] and FOLLOW.search(question))
        )
        turn = {
            "question": question,
            "answer": result["answer"],
            "focus": focus[:100],
            "public": bool(public),
            "local": any(d["source"] == "local" for d in docs),
        }
        with self.lock:
            self.cache[token] = (time.monotonic(), (history + [turn])[-self.limit :])
            self.cache.move_to_end(token)
            if len(self.cache) > 100:
                self.cache.popitem(last=False)


def resolve(index, question, history):
    if not history or index.entities(question) or not FOLLOW.search(question):
        return question
    for turn in reversed(history):
        if turn["focus"]:
            return turn["focus"] + " " + question
    return question
