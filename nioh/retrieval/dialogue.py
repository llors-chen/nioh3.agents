"""Durable local sessions. Persist whitelisted final fields only."""

import json
import re
import secrets
import sqlite3
from collections import OrderedDict
from threading import Lock

from ..models.deepseek import PRIVATE

FOLLOW = re.compile(
    r"^(?:那|它|这个|这把|该|还有|再说|继续|前者|后者|他|她)|(?:呢|几件|[二三四五六七八九2-9]件|工法书|重量|崩解|接招|套装|怎么获得|怎么拿|入手|坚忍度|词条)[？?。]*$"
)


class Sessions:
    def __init__(self, limit, path=":memory:"):
        self.limit = limit
        self.diagnostics = OrderedDict()
        self.lock = Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("PRAGMA temp_store=MEMORY")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY, token TEXT, data TEXT)"
        )
        self.db.execute("CREATE INDEX IF NOT EXISTS by_token ON turns(token,id)")

    def read_context(self, token, question=""):
        """Return history plus a bounded description of how the window was assembled."""
        with self.lock:
            total = self.db.execute(
                "SELECT COUNT(*) FROM turns WHERE token=?", (token,)
            ).fetchone()[0]
            rows = self.db.execute(
                "SELECT data FROM turns WHERE token=? ORDER BY id DESC LIMIT ?", (token, self.limit)
            ).fetchall()
            memory = {
                "已存轮数": total,
                "窗口上限": self.limit,
                "同主题预留槽位": 1 if self.limit > 1 else 0,
                "初始载入轮数": len(rows),
                "同主题召回": {
                    "命中": False,
                    "原因": "无历史"
                    if not rows
                    else "窗口未满"
                    if len(rows) < self.limit
                    else "未找到更早的同主题",
                },
            }
            if not rows:
                memory["最终载入轮数"] = 0
                return secrets.token_urlsafe(24), [], memory
            history = [json.loads(r[0]) for r in reversed(rows)]
            if question and len(history) == self.limit and self.limit > 1:
                # Reserve one context slot for an earlier matching topic.
                older = self.db.execute(
                    "SELECT data FROM turns WHERE token=? ORDER BY id DESC LIMIT -1 OFFSET ?",
                    (token, self.limit),
                )
                for row in older:
                    turn = json.loads(row[0])
                    topic = turn["focus"].split("（")[0].strip()
                    if len(topic) > 1 and topic in question:
                        replaced = history[0]["question"]
                        history = [turn, *history[1:]]
                        memory["同主题召回"] = {
                            "命中": True,
                            "话题": topic,
                            "召回轮次": "更早一轮",
                            "替换最早轮": replaced[:100],
                            "保留最近轮数": len(history) - 1,
                        }
                        break
            memory["最终载入轮数"] = len(history)
            return token, history, memory

    def read(self, token, question=""):
        token, history, _ = self.read_context(token, question)
        return token, history

    def history(self, token, preview=False):
        with self.lock:
            return [
                {**json.loads(r[0]), **({} if preview else self.diagnostics.get((token, r[1]), {}))}
                for r in self.db.execute(
                    "SELECT data,id FROM turns WHERE token=? ORDER BY id"
                    + (" LIMIT 1" if preview else ""),
                    (token,),
                )
            ]

    def clear(self, token):
        with self.lock, self.db:
            self.db.execute("DELETE FROM turns WHERE token=?", (token,))
            for k in list(self.diagnostics):
                if k[0] == token:
                    del self.diagnostics[k]

    def append(self, token, history, question, result):
        docs = result["sources"]
        focus = docs[0]["section"] or docs[0]["title"] if docs else ""
        public = (
            (bool(docs) or result.get("mode", "").startswith("DeepSeek · 自由问答"))
            and all(d["source"] == "wiki" for d in docs)
            and not PRIVATE.search(question)
            and not (history and history[-1]["local"] and FOLLOW.search(question))
        )
        turn = {
            "question": question,
            "answer": result["answer"],
            "focus": focus[:100],
            "mode": result.get("mode", "资料摘答"),
            "public": bool(public),
            "local": any(d["source"] == "local" for d in docs),
            "sources": [
                {k: d.get(k, "") for k in ("source", "section", "title", "url", "body", "wiki_url")}
                for d in docs
            ],
            "basis": result.get("basis"),
        }
        with self.lock, self.db:
            cursor = self.db.execute(
                "INSERT INTO turns(token,data) VALUES(?,?)",
                (token, json.dumps(turn, ensure_ascii=False)),
            )
            if "debug" in result:
                self.diagnostics[token, cursor.lastrowid] = {"debug": result["debug"]}
                if len(self.diagnostics) > 60:
                    self.diagnostics.popitem(last=False)


def resolve(index, question, history):
    if not history or index.entities(question) or not FOLLOW.search(question):
        return question
    for turn in reversed(history):
        if turn["focus"]:
            return turn["focus"] + " " + question
    return question
