"""Bounded observations of a single request, never raw provider payloads or reasoning."""

import re
from time import perf_counter

from ..models.deepseek import PRIVATE

THINK = re.compile(r"<think\b[^>]*>.*?(?:</think>|$)", re.IGNORECASE | re.DOTALL)


def public_text(text):
    text = THINK.sub("", text)
    if re.search(r"</?think\b|reasoning_content", text, re.IGNORECASE):
        return ""
    return text.strip()


def previews(docs):
    return [
        {
            "编号": n,
            "来源": d["source"],
            "标题": d["section"] or d["title"],
            "内容": d["body"][:1100] + ("…" if len(d["body"]) > 1100 else ""),
        }
        if d["source"] != "local"
        else {"编号": n, "来源": "本机目录，详情不记录"}
        for n, d in enumerate(docs, 1)
    ]


class Run:
    def __init__(self, remote, start=None):
        self.remote = remote
        self.steps = []
        self.start = self.last = start or perf_counter()
        self.corrections = 0
        self.fallback = ""

    def clean(self, v):
        if isinstance(v, str):
            if PRIVATE.search(v) or self.remote.sensitive(v):
                return "已隐藏敏感或本机信息"
            safe = public_text(v)
            return safe[:1200] + ("…" if len(safe) > 1200 else "")
        if isinstance(v, list):
            return [self.clean(x) for x in v[:16]]
        if isinstance(v, dict):
            return {k: self.clean(x) for k, x in v.items()}
        return v

    def add(self, stage, tool, inputs, output, state="完成"):
        end = perf_counter()
        self.steps.append(
            {
                "stage": stage,
                "tool": tool,
                "ms": round((end - self.last) * 1000, 3),
                "state": state,
                "input": self.clean(inputs),
                "output": self.clean(output),
            }
        )
        self.last = perf_counter()

    def finish(self, mode):
        return {
            "steps": self.steps,
            "totalMs": round((perf_counter() - self.start) * 1000, 3),
            "mode": mode,
            "corrections": self.corrections,
            "fallback": self.fallback,
            "limits": [
                "目标改写或配装试算最多一次，保留来源与必含词限制。",
                "每轮最多一次生成请求。超时、空响应或无效引用回退到原始证据，无证据时说明缺口。",
                "配装仅试算，不修改已保存的装备。单件效果与套装件数复核不符时丢弃方案。",
                "本机目录、词条原表和私有历史不发给外部模型。诊断不参与下一轮。",
            ],
        }
