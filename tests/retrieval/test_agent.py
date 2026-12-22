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
    monkeypatch.setattr(agent.remote, "route", lambda *a, **k: ("", {}))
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


def with_graces(agent):
    wiki = []
    for name, effect in [
        ("示例天", "忍术伤害 +7.0%"),
        ("威力神", "忍术威力 +83"),
        ("条件神", "忍术伤害（无伤） +50%"),
    ]:
        wiki.append(
            {
                "source": "wiki",
                "title": "恩宠",
                "section": name,
                "group": "恩宠（将军的旅途）",
                "item": name,
                "attrs": {"3件效果": effect},
                "body": "3件效果：" + effect,
                "edges": [],
                "url": "wiki",
            }
        )
    return Assistant({"docs": agent.index.docs + wiki, "updated": "test"})


def test_grace_retrieval(agent):
    app = with_graces(agent)
    r = app.chain.invoke({"question": QUESTION})
    assert "20.5%" in r["answer"] and "示例天" in r["answer"]
    assert "威力神" in r["answer"] and "83%" not in r["answer"]
    assert "| 部位 | 装备 | 词条 | 恩宠 | 加成 |" in r["answer"]
    requirement = r["answer"].split("### 分部位配装")[0]
    assert "**恩宠需求**：" in requirement and "**示例天**" in requirement
    assert "### 套装效果" in r["answer"] and "### 恩宠效果" in r["answer"]
    assert "### 其他加成" in r["answer"] and "| 副武器 |" in r["answer"]
    assert any(
        s["tool"] == "Index.effects" and s["output"]["恩宠"] == 3 for s in r["debug"]["steps"]
    )
    assert any(d.get("item") == "示例天" for d in r["sources"])
    assert "示例天" not in app.chain.invoke({"question": QUESTION + "不要恩宠"})["answer"]
    assert "示例天" not in app.chain.invoke({"question": QUESTION, "source": "catalog"})["answer"]
    assert "示例天" not in app.chain.invoke({"question": QUESTION + "一周目"})["answer"]


def test_grace_capacity(agent):
    app = with_graces(agent)
    result = app.gear.evaluate(
        "忍者",
        {
            "主武器": {"id": "2", "grace": "示例天"},
            "副武器": {"id": "3", "grace": "示例天"},
            "饰品一": {"id": "8"},
        },
    )
    group = result["sets"][0]
    assert group["kind"] == "恩宠" and group["tiers"][0]["missing"] == 0
    assert group["slots"] == ["主武器", "副武器"]
    assert any(r["name"] == "忍术伤害" and r["sum"] == "10.3%" for r in result["combined"])
    with pytest.raises(ValueError):
        app.gear.evaluate("忍者", {"副武器": {"id": "0", "grace": "示例天"}})
    result = app.gear.evaluate("忍者", {"主武器": {"id": "2", "grace": "示例天"}})
    assert result["sets"][0]["tiers"][0]["missing"] == 2
    assert result["combined"][0]["sum"] == "3.3%"


def test_no_evidence_no_build(agent, monkeypatch):
    monkeypatch.setattr(agent.index, "effects", lambda *args, **kwargs: [])
    r = agent.chain.invoke({"question": QUESTION})
    assert "13.5%" not in r["answer"] and "配装试算" != r["mode"]


def test_retrieval_explains_indirect(agent):
    app = with_graces(agent)
    result = app.chain.invoke({"question": "有哪些忍术增伤效果？"})
    assert all(term in result["answer"] for term in ["威力神", "示例天", "条件神", "忍术威力"])
    assert "假刀" not in result["answer"]


def test_related_ninjutsu_evidence(agent):
    related = {
        "source": "wiki",
        "title": "套装",
        "section": "幻套",
        "group": "忍者套装",
        "item": "幻套",
        "style": "忍者",
        "members": ["未列部件"],
        "attrs": {
            "2件效果": "忍具术伤害 +18.0%",
            "3件效果": "幻术伤害 +10.0%",
            "4件效果": "忍术槽增加量 +10.4%",
            "5件效果": "属性攻击伤害 +10.0%",
        },
        "body": (
            "2件效果：忍具术伤害 +18.0%。3件效果：幻术伤害 +10.0%。"
            "4件效果：忍术槽增加量 +10.4%。5件效果：属性攻击伤害 +10.0%。"
        ),
        "edges": [],
        "url": "wiki",
        "wiki_url": "wiki",
    }
    app = Assistant({"docs": [*agent.index.docs, related], "updated": "test"})
    answer = app.chain.invoke({"question": "忍术增伤效果有哪些"})["answer"]
    direct, related_part = answer.split("### 相关效果")
    assert "幻术伤害" not in direct and "属性攻击伤害" not in direct and "忍具术伤害" not in direct
    assert "仅限忍具术" in related_part and "忍具术伤害 +18.0%" in related_part
    assert "仅限幻术" in related_part and "幻术伤害 +10.0%" in related_part
    assert "仅限属性攻击" in related_part and "属性攻击伤害 +10.0%" in related_part
    assert "忍术槽增加量" not in answer
    illusion = app.chain.invoke({"question": "幻术增伤效果有哪些"})
    assert illusion["mode"] == "增伤依据"
    assert "套装 · 幻套 3件 · 幻术伤害 +10.0%" in illusion["answer"]


@pytest.mark.parametrize("q", ["忍术增伤效果有哪些", "忍术相关增伤怎么提高", "如何提升忍术伤害"])
def test_effects_alias(agent, q):
    d = {
        "source": "wiki",
        "section": "武家加成",
        "title": "武家",
        "url": "wiki",
        "body": "1 服部 忍术伤害 7.5% 11.7%",
        "edges": [],
    }
    app = Assistant({"docs": [*agent.index.docs, d], "updated": "test"})
    r = app.chain.invoke({"question": q})
    assert r["mode"] == "增伤依据" and "服部" in r["answer"] and "10.2%" in r["answer"]


def test_named_and_order(agent):
    app = with_graces(agent)
    q = QUESTION + "，带威力神"
    r = app.chain.invoke({"question": q})
    assert "威力神" in r["answer"] and "83 点" in r["answer"]
    reversed_app = Assistant({"docs": app.index.docs[::-1], "updated": "test"})
    assert reversed_app.chain.invoke({"question": q})["answer"] == r["answer"]
    assert "威力神" not in app.chain.invoke({"question": QUESTION + "，不要威力神"})["answer"]


def test_named_grace_exclusion(agent):
    from nioh.retrieval.evidence import named_graces

    names = ["大山天", "巨力天", "威力神", "条件神", "示例天"]
    assert named_graces("带巨力天，不要大山天", names) == ["巨力天"]
    assert named_graces("带大山天，不要巨力天", names) == ["大山天"]
    assert named_graces("带示例天和威力神", names) == ["示例天", "威力神"]
    assert named_graces("不要示例天", names) == []
    app = with_graces(agent)
    extra = [
        {
            "source": "wiki",
            "title": "恩宠",
            "section": name,
            "group": "恩宠（将军的旅途）",
            "item": name,
            "attrs": {tier: effect},
            "body": tier + "：" + effect,
            "edges": [],
            "url": "wiki",
        }
        for name, tier, effect in [
            ("大山天", "3件效果", "忍术伤害 +3.0%"),
            ("巨力天", "7件效果", "忍术伤害 +7.0%"),
        ]
    ]
    app = Assistant({"docs": [*app.index.docs, *extra], "updated": "test"})
    # 不带勾玉时两个三件恩宠更划算；指定七件巨力天后必须给出含它的方案。
    plain = app.chain.invoke({"question": QUESTION + "，不带勾玉"})["answer"]
    assert "巨力天" not in plain and "23.5%" in plain
    chosen = app.chain.invoke({"question": QUESTION + "，不带勾玉，带巨力天，不要大山天"})["answer"]
    assert "巨力天" in chosen and "大山天" not in chosen and "20.5%" in chosen


def test_multi_grace_order(agent):
    app = with_graces(agent)
    luck = {
        "source": "wiki",
        "title": "恩宠",
        "section": "幸运神",
        "group": "恩宠（将军的旅途）",
        "item": "幸运神",
        "attrs": {"2件效果": "幸运 +50"},
        "body": "2件效果：幸运 +50",
        "edges": [],
        "url": "wiki",
    }
    app = Assistant({"docs": [*app.index.docs, luck], "updated": "test"})
    q = QUESTION + "，带示例天和幸运神"
    r = app.chain.invoke({"question": q})
    assert r["mode"] == "配装试算" and "20.5%" in r["answer"]
    assert "示例天" in r["answer"] and "幸运神" in r["answer"]
    reversed_app = Assistant({"docs": app.index.docs[::-1], "updated": "test"})
    assert reversed_app.chain.invoke({"question": q})["answer"] == r["answer"]
    one = app.chain.invoke({"question": QUESTION + "，带幸运神"})["answer"]
    assert "幸运神" in one and "威力神" in one and "83 点" in one


def test_negation_forms(agent):
    app = with_graces(agent)
    for phrase in ("不要示例天", "别带示例天", "不想要示例天"):
        answer = app.chain.invoke({"question": QUESTION + "，" + phrase})["answer"]
        assert "示例天" not in answer, phrase
    for phrase in ("不要勾玉", "别带勾玉", "不想要勾玉"):
        answer = app.chain.invoke({"question": QUESTION + "，" + phrase})["answer"]
        assert "八尺琼勾玉" not in answer, phrase
    for phrase in ("不要恩宠", "别带恩宠", "不想要恩宠"):
        answer = app.chain.invoke({"question": QUESTION + "，" + phrase})["answer"]
        assert "示例天" not in answer and "威力神" not in answer, phrase
    assert "八尺琼勾玉" in app.chain.invoke({"question": QUESTION + "，要不要勾玉"})["answer"]


def test_illusion_and_power_goals(agent):
    from nioh.retrieval.builds import objective

    assert objective("幻术伤害最大化配装") == ("幻术伤害", "忍者", True)
    assert objective("幻术增伤效果有哪些") == ("幻术伤害", "忍者", True)
    assert objective("忍具增伤怎么提升") == ("忍具术伤害", "忍者", True)
    assert objective("忍术威力最大化配装") == ("忍术威力", "忍者", True)
    assert objective("忍术伤害怎么增加") == ("忍术伤害", "忍者", True)
    assert objective("忍术伤害装备推荐") == ("忍术伤害", "忍者", True)
    app = with_graces(agent)
    power = app.chain.invoke({"question": "给我一套忍术威力最大化的配装"})
    assert power["mode"] == "配装试算"
    assert "忍术威力 **+83 点**" in power["answer"] and "威力神" in power["answer"]
    assert "忍术伤害直接加成" not in power["answer"]
    overview = app.chain.invoke({"question": "忍术威力怎么提升"})
    assert overview["mode"] == "增伤依据"
    assert "威力点数" in overview["answer"] and "威力神" in overview["answer"]


def test_thrust_goals_build(agent):
    from nioh.retrieval.builds import build_intent, objective

    assert objective("给我一套刺击伤害最高的配装") == ("刺击伤害", "武士", True)
    assert objective("刺击伤害最高") == ("刺击伤害", "武士", True)
    assert objective("我想提高刺击伤害") == ("刺击伤害", "武士", True)
    assert build_intent("刺击伤害最高")
    assert objective("近身刺击伤害配装") == ("追击和近身刺击伤害", "武士", True)
    assert objective("追击伤害配装") == ("追击和近身刺击伤害", "武士", True)
    assert build_intent("给我一套背水伤害最高的配装")
    assert objective("给我一套背水伤害最高的配装") is None
    docs = [
        *agent.index.docs,
        {
            "source": "wiki",
            "title": "测试甲",
            "section": "测试甲",
            "group": "武士轻甲",
            "item": "测试甲",
            "attrs": {"套装": "刺套", "2件效果": "刺击伤害+8.0%"},
            "body": "套装：刺套。2件效果：刺击伤害+8.0%。",
            "edges": [],
            "url": "wiki",
        },
        {
            "source": "catalog",
            "uid": "9001",
            "item": "试枪",
            "title": "试枪",
            "section": "试枪",
            "style": "武士",
            "group": "枪",
            "slots": ["主武器", "副武器"],
            "attrs": {"风格": "武士", "固有词条": "刺击伤害 +4.2%"},
            "body": "试枪（武士·枪） 固有词条：刺击伤害 +4.2%。",
            "edges": [],
            "url": "",
            "wiki_url": "",
        },
        {
            "source": "catalog",
            "uid": "9002",
            "item": "测试甲",
            "title": "测试甲",
            "section": "测试甲",
            "style": "武士",
            "group": "身体",
            "slots": ["身体"],
            "attrs": {"套装": "刺套", "固有词条": "无", "风格": "武士"},
            "body": "测试甲 套装：刺套。",
            "edges": [],
            "url": "",
            "wiki_url": "",
        },
        {
            "source": "catalog",
            "uid": "9003",
            "item": "测试乙",
            "title": "测试乙",
            "section": "测试乙",
            "style": "武士",
            "group": "头部",
            "slots": ["头部"],
            "attrs": {"套装": "刺套", "固有词条": "无", "风格": "武士"},
            "body": "测试乙 套装：刺套。",
            "edges": [],
            "url": "",
            "wiki_url": "",
        },
        {
            "source": "catalog",
            "item": "刺套",
            "title": "刺套",
            "section": "刺套",
            "style": "武士",
            "group": "武士套装",
            "members": ["9002", "9003"],
            "attrs": {"2件效果": "刺击伤害+8.0%"},
            "body": "刺套 2件效果：刺击伤害+8.0%",
            "edges": [],
            "url": "",
            "wiki_url": "",
        },
    ]
    app = Assistant({"docs": docs, "updated": "test"})
    r = app.chain.invoke({"question": "给我一套刺击伤害最高的配装"})
    assert r["mode"] == "配装试算" and "12.2%" in r["answer"]
    assert "试枪" in r["answer"] and "刺套" in r["answer"]
    answer = r["answer"]
    assert "| 部位 | 装备 | 词条 | 恩宠 | 加成 |" in answer
    for slot in [
        "主武器",
        "副武器",
        "饰品一",
        "饰品二",
        "远程武器",
        "头部",
        "身体",
        "手臂",
        "腿部",
        "足部",
    ]:
        assert f"| {slot} |" in answer
    assert "**恩宠需求**：无" in answer and "| 主武器 | 试枪 | 刺击伤害 +4.2%" in answer
    assert "### 套装效果" in answer and "### 恩宠效果" in answer and "### 其他加成" in answer
    steps = {s["stage"]: s for s in r["debug"]["steps"]}
    assert steps["知识检索"]["tool"] == "Index.effects"
    assert "改写复查" not in steps
    assert r["debug"]["context"]["历史检索"]["窗口上限"] == 6


def test_unknown_build_uses_model(agent, monkeypatch):
    agent.remote = DeepSeek(key="fake-only")
    seen = {}

    def route(q, system, report=None):
        if report is not None:
            report["请求已发送"] = True
        return (
            '{"tool":"free_answer","goal":"背水伤害","style":"","reason":"目标不支持"}',
            report or {},
        )

    def generate(q, docs, history, **kwargs):
        seen.update(q=q, docs=docs, allow_free=kwargs.get("allow_free"))
        return "这是通用配装思路，不含本地数值。"

    monkeypatch.setattr(agent.remote, "route", route)
    monkeypatch.setattr(agent.remote, "generate", generate)
    monkeypatch.setattr(
        "nioh.retrieval.chain.infer_intent",
        lambda q, index, online=False: {
            "状态": "未命中",
            "启用": online,
            "在线": False,
            "关键词": "背水",
            "检索词": [],
            "联网结果": [],
            "关联词": [],
        },
    )
    r = agent.chain.invoke({"question": "给我一套背水伤害最高的配装"})
    assert seen == {"q": "给我一套背水伤害最高的配装", "docs": [], "allow_free": True}
    assert r["mode"] == "DeepSeek · 自由问答（无资料引用）"
    assert r["answer"].startswith("本地资料未识别到该配装目标")
    assert not r["sources"]
    stages = [s["stage"] for s in r["debug"]["steps"]]
    assert "改写复查" not in stages and "知识检索" in stages and "意图路由" in stages
    ctx = r["debug"]["context"]
    assert "本轮无资料时" in ctx["系统提示词"]["最终回答"]
    assert "意图路由" in ctx["系统提示词"]["意图路由"]
    assert {"系统提示词", "工具定义", "历史检索", "预留缓冲"} <= set(ctx)
    assert any(
        t.startswith("Sessions.read ｜") for t in ctx["工具定义"]["本机执行工具（不发送给模型）"]
    )
    assert any(
        "build_loadout" in t for t in ctx["工具定义"]["模型路由工具（随意图路由系统提示词发送）"]
    )
    assert "意图路由 · DeepSeek 选择 free_answer" in " ".join(r["trace"])


def test_model_router_build(agent, monkeypatch):
    agent.remote = DeepSeek(key="fake-only")

    def route(q, system, report=None):
        if report is not None:
            report["请求已发送"] = True
        return (
            '{"tool":"build_loadout","goal":"忍术伤害","style":"","reason":"要配装方案"}',
            report or {},
        )

    monkeypatch.setattr(agent.remote, "route", route)
    monkeypatch.setattr(agent.remote, "generate", lambda *a, **k: pytest.fail("local plan only"))
    r = agent.chain.invoke({"question": QUESTION})
    assert r["mode"] == "配装试算" and "13.5%" in r["answer"]
    steps = {s["stage"]: s for s in r["debug"]["steps"]}
    assert steps["意图路由"]["tool"] == "DeepSeek.plan" and steps["意图路由"]["state"] == "完成"
    assert steps["意图路由"]["output"]["计划"]["tool"] == "build_loadout"
    assert steps["知识检索"]["tool"] == "Index.effects"
    ctx = r["debug"]["context"]
    assert "build_loadout" in ctx["系统提示词"]["意图路由"]
    assert "未调用生成模型" in ctx["系统提示词"]["最终回答"]
    assert any(
        "build_loadout" in t for t in ctx["工具定义"]["模型路由工具（随意图路由系统提示词发送）"]
    )
    assert any(
        t.startswith("Sessions.read ｜") for t in ctx["工具定义"]["本机执行工具（不发送给模型）"]
    )
    assert "意图路由 · DeepSeek 选择 build_loadout" in " ".join(r["trace"])


def test_model_router_override_and_fallback(agent, monkeypatch):
    agent.remote = DeepSeek(key="fake-only")

    def overview(q, system, report=None):
        if report is not None:
            report["请求已发送"] = True
        return (
            '{"tool":"evidence_overview","goal":"忍术伤害","style":"","reason":"问来源"}',
            report or {},
        )

    monkeypatch.setattr(agent.remote, "route", overview)
    r = agent.chain.invoke({"question": QUESTION})
    assert r["mode"] == "增伤依据" and "### 忍术伤害 · 直接加成" in r["answer"]
    agent.remote.route = lambda q, system, report=None: ("not json", {})
    r = agent.chain.invoke({"question": QUESTION})
    assert r["mode"] == "配装试算"
    stage = next(s for s in r["debug"]["steps"] if s["stage"] == "意图路由")
    assert stage["state"] == "未采用"
    assert "本轮未调用意图路由" not in r["debug"]["context"]["系统提示词"]["意图路由"]


def test_router_parse():
    from nioh.retrieval.routing import parse_plan, router_system_prompt

    plan = parse_plan('{"tool":"build_loadout","goal":"刺击伤害","style":"","reason":"x"}')
    assert plan["tool"] == "build_loadout" and plan["goal"] == "刺击伤害"
    fenced = '```json\n{"tool":"evidence_overview","goal":"忍术伤害"}\n```'
    assert parse_plan(fenced)["tool"] == "evidence_overview"
    assert parse_plan('{"tool":"build_loadout","goal":"不存在"}') is None
    assert parse_plan('{"tool":"free_answer","goal":"背水伤害"}')["goal"] == ""
    assert parse_plan("not json") is None
    assert "刺击伤害" in router_system_prompt() and "build_loadout" in router_system_prompt()


def test_intent_topic_and_web_inference(monkeypatch):
    from nioh.retrieval import intent
    from nioh.retrieval.search import Index

    assert intent.topic("我想要九十九伤害最大化 配装是什么？") == ("九十九伤害", "九十九")
    assert intent.topic("是当前九十九形态下的伤害加成最大化") == ("九十九形态", "九十九")
    docs = [
        {
            "source": "catalog",
            "title": "词条",
            "section": "九十九化身时造成的伤害增加 +4.9%（近战·0x1）",
            "affix": "九十九化身时造成的伤害增加 +4.9%",
            "group": "测试",
            "attrs": {"适用部位": "近战", "类型": "造成伤害", "生效规则": "仅主武器"},
            "body": "词条：九十九化身时造成的伤害增加 +4.9%。适用部位：近战。类型：造成伤害。生效规则：仅主武器",
            "url": "",
            "edges": [],
        },
        {
            "source": "catalog",
            "title": "套装",
            "section": "神君再临（武士套装）",
            "item": "神君再临",
            "style": "武士",
            "members": ["1"],
            "attrs": {
                "3件效果": "九十九化身时的耐久力 +8.2%",
                "5件效果": "九十九化身时的属性伤害 +7.2%",
            },
            "body": "神君再临 3件效果：九十九化身时的耐久力 +8.2%。5件效果：九十九化身时的属性伤害 +7.2%。",
            "url": "",
            "wiki_url": "",
            "edges": [],
        },
        {
            "source": "wiki",
            "title": "问答",
            "section": "三代九十九武器",
            "body": "答：九十九武器可以在气喘状态中直接发动；九十九化身与九十九武器相关。",
            "attrs": {},
            "url": "https://www.niohwiki.com/mediawiki/index.php?oldid=1",
            "edges": [],
        },
    ]
    monkeypatch.setattr(
        intent,
        "web_search",
        lambda display, core: {
            "检索词": ["仁王3 九十九"],
            "结果": [
                {
                    "标题": "仁王3 九十九化身与九十九武器",
                    "摘要": "九十九化身 九十九武器 变身",
                    "链接": "https://example.com/a",
                    "来源": "example.com",
                }
            ],
        },
    )
    result = intent.infer("我想要九十九伤害最大化 配装是什么？", Index(docs), online=True)
    assert result["状态"] == "完成"
    assert result["在线"] is True
    assert set(result["关联词"]) == {"九十九化身", "九十九武器"}
    assert "九十九化身时造成的伤害增加 +4.9%" in result["答案"]
    assert "**神君再临**（套装）" in result["答案"]
    assert "5件 → 九十九化身时的属性伤害 +7.2%" in result["答案"]
    assert "### 联网检索结果" in result["答案"]
    assert any(doc["source"] == "web" for doc in result["文档"])


def test_intent_local_only_does_not_touch_network(monkeypatch):
    from nioh.retrieval import intent
    from nioh.retrieval.search import Index

    docs = [
        {
            "source": "catalog",
            "title": "词条",
            "section": "九十九化身时造成的伤害增加 +4.9%（近战·0x1）",
            "affix": "九十九化身时造成的伤害增加 +4.9%",
            "group": "测试",
            "attrs": {"适用部位": "近战", "类型": "造成伤害", "生效规则": "仅主武器"},
            "body": "词条：九十九化身时造成的伤害增加 +4.9%。适用部位：近战。类型：造成伤害。生效规则：仅主武器",
            "url": "",
            "edges": [],
        },
        {
            "source": "wiki",
            "title": "问答",
            "section": "三代九十九武器",
            "body": "答：本问答提及九十九化身、九十九武器。",
            "attrs": {},
            "url": "https://www.niohwiki.com/mediawiki/index.php?oldid=1",
            "edges": [],
        },
    ]

    def boom(*args, **kwargs):
        raise AssertionError("local-first must not call web_search")

    monkeypatch.setattr(intent, "web_search", boom)
    result = intent.infer("我想要九十九伤害最大化 配装是什么？", Index(docs))
    assert result["状态"] == "完成" and result["在线"] is False and result["启用"] is False
    assert set(result["关联词"]) == {"九十九化身", "九十九武器"}
    assert "（本地资料推断）" in result["答案"]
    assert "未发起联网检索" in result["答案"] and "联网检索结果" not in result["答案"]
    assert all(doc["source"] != "web" for doc in result["文档"])


def test_web_intent_answer_integration(agent, monkeypatch):
    from nioh.retrieval import chain

    web_doc = {
        "source": "web",
        "title": "联网检索 · example.com",
        "section": "仁王3 九十九化身",
        "body": "九十九形态对应九十九化身",
        "url": "https://example.com/a",
        "wiki_url": "",
        "edges": [],
    }
    local_doc = {
        "source": "catalog",
        "title": "词条",
        "section": "九十九化身时造成的伤害增加 +4.9%",
        "body": "九十九化身时造成的伤害增加 +4.9%",
        "attrs": {},
        "url": "",
        "edges": [],
    }
    monkeypatch.setattr(
        chain,
        "infer_intent",
        lambda q, index, online=False: {
            "状态": "完成",
            "启用": online,
            "在线": True,
            "关键词": "九十九伤害",
            "关联词": ["九十九化身", "九十九武器"],
            "检索词": ["仁王3 九十九"],
            "联网结果": [
                {
                    "标题": "仁王3 九十九化身",
                    "摘要": "九十九形态对应九十九化身",
                    "链接": "https://example.com/a",
                    "来源": "example.com",
                }
            ],
            "答案": "### 意图推断\n- 关键词 **九十九伤害** → 关联词：**九十九化身**、**九十九武器** [1]\n- 本地示例 [2]",
            "文档": [web_doc, local_doc],
        },
    )
    r = agent.chain.invoke({"question": "我想要九十九伤害最大化 配装是什么？", "online": True})
    assert r["mode"] == "联网意图 · 相关证据"
    assert "### 意图推断" in r["answer"] and "[1]" in r["answer"]
    steps = {s["stage"]: s for s in r["debug"]["steps"]}
    assert steps["联网检索"]["tool"] == "WebSearch" and steps["联网检索"]["state"] == "完成"
    assert steps["意图推断"]["tool"] == "WebIntent"
    assert "联网意图 · 九十九伤害 → 关联词 九十九化身、九十九武器" in " ".join(r["trace"])
    basis = r["basis"]
    assert basis["回答方式"] == "联网意图 · 相关证据"
    assert basis["联网检索"]["关键词"] == "九十九伤害"
    assert {e["类别"] for e in basis["证据"]} >= {"联网检索（外部）", "装备/词条目录"}
    assert r["debug"]["context"]["联网检索"]["关键词"] == "九十九伤害"


def test_local_intent_answer_without_network(monkeypatch):
    from nioh.retrieval import intent
    from nioh.retrieval.chain import Assistant

    docs = [
        {
            "source": "catalog",
            "title": "词条",
            "section": "九十九化身时造成的伤害增加 +4.9%（近战·0x1）",
            "affix": "九十九化身时造成的伤害增加 +4.9%",
            "group": "测试",
            "attrs": {"适用部位": "近战", "类型": "造成伤害", "生效规则": "仅主武器"},
            "body": "词条：九十九化身时造成的伤害增加 +4.9%。适用部位：近战。类型：造成伤害。生效规则：仅主武器",
            "url": "",
            "edges": [],
        },
        {
            "source": "wiki",
            "title": "问答",
            "section": "三代九十九武器",
            "body": "答：本问答提及九十九化身、九十九武器。",
            "attrs": {},
            "url": "https://www.niohwiki.com/mediawiki/index.php?oldid=1",
            "edges": [],
        },
    ]

    def boom(*args, **kwargs):
        raise AssertionError("default local-first path must not call web_search")

    monkeypatch.setattr(intent, "web_search", boom)
    app = Assistant({"docs": docs, "updated": "test"})
    r = app.chain.invoke({"question": "我想要九十九伤害最大化 配装是什么？"})
    assert r["mode"] == "本地意图 · 相关证据"
    assert "（本地资料推断）" in r["answer"] and "联网检索结果" not in r["answer"]
    steps = {s["stage"]: s for s in r["debug"]["steps"]}
    assert steps["联网检索"]["state"] == "跳过"
    assert steps["意图推断"]["tool"] == "WebIntent"
    assert r["basis"]["联网检索"]["启用"] is False and r["basis"]["联网检索"]["在线"] is False
    assert "未发起联网请求" in " ".join(r["trace"])


def test_read_context(tmp_path):
    s = Sessions(3, tmp_path / "ctx.sqlite")
    token, history = s.read("")
    assert history == []
    for i in range(4):
        s.append(
            token,
            history,
            f"问题{i}",
            {
                "sources": [{"section": f"主题{i}", "source": "wiki"}],
                "answer": f"答{i}",
                "mode": "资料摘答",
            },
        )
    token, history, memory = s.read_context(token, "主题0怎么办")
    assert memory["已存轮数"] == 4 and memory["窗口上限"] == 3
    assert memory["同主题预留槽位"] == 1
    assert memory["同主题召回"]["命中"] is True and memory["同主题召回"]["话题"] == "主题0"
    assert [t["question"] for t in history] == ["问题0", "问题2", "问题3"]
    assert memory["最终载入轮数"] == 3 and memory["同主题召回"]["保留最近轮数"] == 2
    _, _, miss = s.read_context(token, "完全不相关")
    assert miss["同主题召回"]["命中"] is False and miss["最终载入轮数"] == 3
    token2, history2 = s.read(token, "主题0怎么办")
    assert token2 == token and [t["question"] for t in history2] == ["问题0", "问题2", "问题3"]
    s.db.close()


def test_separate_groups(agent):
    app = with_graces(agent)
    choices = {
        "主武器": {"id": "2", "grace": "示例天"},
        "副武器": {"id": "3", "grace": "威力神"},
        "饰品一": {"id": "8", "grace": "示例天"},
        "远程武器": {"id": "manual-弓", "grace": "威力神"},
    }
    r = app.gear.evaluate("忍者", choices)
    assert len(r["sets"]) == 2 and all(d["count"] == 2 for d in r["sets"])
    assert {d["name"]: d["sum"] for d in r["combined"]} == {"忍术伤害": "10.3%", "忍术威力": "83"}


def test_combined_guardrails():
    from nioh.knowledge.bonuses import combined

    groups = [
        {
            "name": "测试天",
            "tiers": [
                {"pieces": n, "effect": effect, "active": n < 7}
                for n, effect in enumerate(
                    [
                        "体力 +230",
                        "忍术伤害 +20%（无伤）",
                        "忍术伤害吸取体力 B+",
                        "忍术伤害 +9%",
                        "忍术威力 +83",
                        "忍术伤害 +70%",
                    ],
                    2,
                )
            ],
        }
    ]
    assert {r["name"]: r["sum"] for r in combined([], groups)} == {
        "体力": "230",
        "忍术伤害": "9%",
        "忍术威力": "83",
    }
