import random

import pytest

from nioh.retrieval import chain
from nioh.retrieval.skiplist import SkipList, intersect


def test_skiplist():
    rng = random.Random(15)
    for _ in range(25):
        samples = [set(rng.sample(range(100), rng.randrange(100))) for _ in range(4)]
        lists = []
        for sample in samples:
            s = SkipList()
            for n in sorted(sample):
                s.append(n)
            lists.append(s)
        assert list(intersect(lists)) == sorted(set.intersection(*samples))
    with pytest.raises(ValueError):
        lists[0].append(-1)


def test_where(monkeypatch):
    monkeypatch.delenv("NIOH_OLLAMA_MODEL", raising=False)
    docs = [
        {"title": "一", "section": "样例", "body": t, "source": s, "url": "", "edges": []}
        for s, t in [("wiki", "测试条件蓝色"), ("wiki", "测试条件绿色"), ("local", "测试条件蓝色")]
    ]
    a = chain.Assistant({"docs": docs, "updated": "today"})
    assert a.index.search("测试", source="wiki", required=["蓝色", "条件"]) == [docs[0]]
    assert a.index.search("测试", required=["不存在"]) == []
    assert a.index.search("测试", source="local") == [docs[2]]
    assert "依据" in a.chain.invoke({"question": "月球基地"})["answer"]
    assert "[1]" in a.chain.invoke({"question": "测试"})["answer"]
    a.model = "fake"
    monkeypatch.setattr(chain, "ollama", lambda prompt, model: "测试回答 [1]")
    assert a.chain.invoke({"question": "测试"})["mode"] == "本地模型"

    def offline(*args):
        raise OSError

    monkeypatch.setattr(chain, "ollama", offline)
    assert "不可用" in a.chain.invoke({"question": "测试"})["mode"]
