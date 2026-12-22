import json

import pytest

from nioh.knowledge.catalog import TABLES, build_catalog
from nioh.models.deepseek import DeepSeek
from nioh.retrieval.chain import Assistant
from nioh.retrieval.dialogue import Sessions

QUESTION = "给我一套能让忍术伤害最大化的配装"


@pytest.fixture
def agent(monkeypatch):
    monkeypatch.delenv("NIOH_OLLAMA_MODEL", raising=False)
    wiki = [
        {
            "source": "wiki",
            "title": "资料",
            "group": group,
            "item": item,
            "section": item,
            "attrs": attrs,
            "edges": [],
            "body": "合成资料",
            "url": "",
        }
        for group, item, attrs in [
            ("忍刀", "甲刀", {"套装": "甲套", "2件效果": "忍术伤害 +10.2%"}),
            ("忍者轻甲", "甲衣", {"套装": "甲套", "2件效果": "忍术伤害 +10.2%"}),
            ("机关棍", "试棍", {"固有词条": "忍术伤害 +3.3%"}),
            ("忍刀", "假刀", {"固有词条": "忍术伤害吸取体力 B+"}),
        ]
    ]
    tables = {t: {"affixes": []} for t in TABLES}
    tables["equipment_items"] = {
        "items": [
            {
                "category": "忍者" + ("防具" if g == "身体" else "武器"),
                "small": g,
                "item_id": i,
                "name": n,
            }
            for i, (g, n) in enumerate(
                [("忍刀", "甲刀"), ("身体", "甲衣 胸甲"), ("机关棍", "试棍"), ("忍刀", "假刀")]
            )
        ]
    }
    tables["accessory_items"] = {
        "items": [{"category": "忍者饰品", "item_id": 8, "name": "八尺琼勾玉"}]
    }
    return Assistant({"docs": wiki + list(build_catalog(tables, wiki)), "updated": "now"})


def test_free_build(agent):
    result = agent.chain.invoke({"question": QUESTION})
    assert result["mode"] == "配装试算"
    assert "13.5%" in result["answer"] and "试棍" in result["answer"]
    assert "甲套" in result["answer"] and "假刀" not in result["answer"]
    assert result["debug"]["corrections"] <= 1
    assert all(step["ms"] >= 0 and "output" in step for step in result["debug"]["steps"])
    assert "Loadout.evaluate" in str(result["debug"])
    assert "八尺琼勾玉" not in agent.chain.invoke({"question": QUESTION + "，不要勾玉"})["answer"]
    assert "配装试算" != agent.chain.invoke({"question": QUESTION, "source": "wiki"})["mode"]


@pytest.mark.parametrize(
    "constraint",
    [{"source": "local"}, {"source": "wiki"}, {"required": ["无匹配"]}, {"source": "catalog"}],
)
def test_no_escape(agent, monkeypatch, constraint):
    agent.remote = DeepSeek(key="fake-only")
    monkeypatch.setattr(agent.remote, "generate", lambda *a, **k: pytest.fail("filters bypassed"))
    r = agent.chain.invoke({"question": "完全未知的问题", **constraint})
    assert "依据" in r["answer"] and not r["sources"]


def test_conversation(agent, monkeypatch):
    agent.remote = DeepSeek(key="fake-only")
    calls = []

    def reply(q, docs, history, **kwargs):
        calls.append(kwargs.get("allow_free"))
        return "<think>内部过程</think>可以，想了解什么？"

    monkeypatch.setattr(agent.remote, "generate", reply)
    r = agent.chain.invoke({"question": "你好"})
    assert calls == [True] and "自由问答" in r["mode"]
    assert "内部过程" not in json.dumps(r, ensure_ascii=False)
    assert not r["sources"]
    agent.chain.invoke({"question": "本地目录里有什么"})
    assert len(calls) == 1
    s = Sessions(3)
    key, h = s.read("")
    s.append(key, h, "你好", r)
    assert s.history(key)[0]["debug"] == r["debug"]
    assert "debug" not in s.read(key)[1][0] and s.read(key)[1][0]["public"]
    assert not s.history("other")
    s.clear(key)
    assert not s.history(key)


def test_invalid_citation(agent, monkeypatch):
    agent.remote = DeepSeek(key="fake-only")
    monkeypatch.setattr(agent.remote, "generate", lambda *a, **k: "错误引用 [99]")
    r = agent.chain.invoke({"question": "试棍", "source": "wiki"})
    assert "3.3%" in r["answer"] and "错误引用" not in str(r)
    assert r["debug"]["fallback"] and "引用" in str(r["debug"])


def test_free_mode(agent, monkeypatch):
    agent.remote = DeepSeek(key="fake-only")
    seen = []

    def generate(q, docs, history, **k):
        assert k["allow_free"] and not docs
        seen.append(history)
        return "自由回答"

    monkeypatch.setattr(agent.remote, "generate", generate)
    private = {
        "question": "私人问答",
        "answer": "本机信息",
        "public": False,
        "local": True,
        "focus": "某话题",
    }
    r = agent.chain.invoke({"question": QUESTION, "source": "free", "history": [private]})
    assert seen == [[]] and r["answer"] == "自由回答"
    assert "私人问答" not in str(r["debug"])
    assert "跳过" in str(r["debug"])


def test_timeout(agent, monkeypatch):
    from nioh.models import deepseek

    class Timeout:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, *args, **kwargs):
            raise TimeoutError

        def close(self):
            pass

    monkeypatch.setattr(deepseek, "HTTPSConnection", Timeout)
    agent.remote = DeepSeek(key="fake-only")
    r = agent.chain.invoke({"question": "随便聊聊", "source": "free"})
    assert "超时" in r["debug"]["fallback"] and "fake-only" not in str(r)
    assert "没有可引用" not in str(r)


def test_bad_plan(agent, monkeypatch):
    def reject(*args):
        raise ValueError("hidden")

    monkeypatch.setattr(agent.gear, "evaluate", reject)
    agent.remote = DeepSeek(key="fake-only")
    monkeypatch.setattr(agent.remote, "generate", lambda *a, **k: pytest.fail("no retry"))
    r = agent.chain.invoke({"question": QUESTION})
    assert "撤销" in r["debug"]["fallback"]
    assert "hidden" not in str(r)


@pytest.mark.parametrize(
    "status,finish,expected",
    [
        (200, "stop", "成功"),
        (200, "length", "生成上限"),
        (401, None, "HTTP 401"),
        (429, None, "HTTP 429"),
    ],
)
def test_transport_boundary(agent, monkeypatch, status, finish, expected):
    from nioh.models import deepseek

    sent = []

    class Mock:
        def __init__(self, *args, **kwargs):
            self.status = status

        def request(self, method, path, data, headers):
            sent.append(json.loads(data))

        def getresponse(self):
            return self

        def read(self, cap):
            return json.dumps(
                {
                    "choices": [
                        {
                            "message": {"content": "成功", "reasoning_content": "private-data"},
                            "finish_reason": finish,
                        }
                    ],
                    "usage": {"total_tokens": 123},
                }
            ).encode()

        def close(self):
            pass

    monkeypatch.setattr(deepseek, "HTTPSConnection", Mock)
    agent.remote = DeepSeek(key="fake-only")
    r = agent.chain.invoke({"question": "想随便聊聊"})
    assert len(sent) == 1 and sent[0]["reasoning_effort"] == "high"
    assert expected in str(r["debug"])
    assert "private-data" not in str(r) and "fake-only" not in str(r)
    if finish == "stop":
        assert r["answer"] == "成功" and "123" in str(r["debug"])
    else:
        assert r["debug"]["fallback"] and "成功" not in str(r)


def test_volatile_history(tmp_path):
    path = tmp_path / "volatile.sqlite"
    s = Sessions(2, path)
    key, h = s.read("")
    for i in range(61):
        s.append(key, h, "合成问题", {"answer": "合成回答", "sources": [], "debug": {"request": i}})
    rows = s.history(key)
    assert "debug" not in rows[0] and rows[-1]["debug"]["request"] == 60
    assert "debug" not in s.history(key, preview=True)[0]
    s.db.close()
    again = Sessions(2, path)
    assert not any("debug" in t for t in again.history(key))
    again.db.close()
