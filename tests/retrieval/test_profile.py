from nioh.retrieval.profile import (
    ProfileStore,
    apply_preferences,
    build_recall_question,
    parse_command,
    recall_requested,
)
from tests.mcp.support import make_service


def test_profile_commands_and_preferences():
    store = ProfileStore(":memory:")
    assert store.intercept("u", "今天天气不错", ["大黑天"]) is None
    result = store.intercept("u", "记住我常玩忍者，以后默认不要勾玉，常用大黑天", ["大黑天"])
    assert result["mode"] == "记忆已更新" and "忍者" in result["answer"]
    view = store.view("u")
    assert view["preferences"] == {
        "style": "忍者",
        "allow_amulet": False,
        "graces": ["大黑天"],
    }
    assert view["preferences"] == result["basis"]["长期记忆"]["偏好"]
    store.intercept("u", "以后默认带勾玉", ["大黑天"])
    assert store.view("u")["preferences"]["allow_amulet"] is True
    store.intercept("u", "记住不要大黑天了", ["大黑天"])
    assert store.view("u")["preferences"]["graces"] == []
    cleared = store.intercept("u", "清除我的长期记忆", ["大黑天"])
    assert cleared["mode"] == "记忆已清除"
    view = store.view("u")
    assert view["preferences"] == {"style": "", "allow_amulet": None, "graces": []}
    assert view["habits"]["total"] == 0 and view["feedback"]["up"] == 0


def test_parse_command_requires_explicit_intent():
    assert parse_command("忍者怎么玩？", ["大黑天"]) is None
    assert parse_command("我常用忍者吗？", ["大黑天"]) is None
    assert parse_command("记住我常玩忍者", ["大黑天"]) == {"action": "set", "style": "忍者"}
    assert parse_command("以后默认不要勾玉", ["大黑天"]) == {
        "action": "set",
        "allow_amulet": False,
    }
    assert parse_command("记住我常用大黑天", ["大黑天"]) == {
        "action": "set",
        "graces": ["大黑天"],
    }
    assert parse_command("忘记我的偏好", ["大黑天"]) == {"action": "clear"}


def test_apply_preferences_and_recall_question():
    question, applied = apply_preferences(
        "给我一套刺击伤害最高的配装",
        {"style": "忍者", "allow_amulet": False, "graces": ["大黑天"]},
        ["大黑天"],
    )
    assert "忍者风格" in question and "不要勾玉" in question and "带大黑天" in question
    assert applied == ["风格 忍者", "不带勾玉", "恩宠 大黑天"]
    explicit = "给我一套刺击伤害最高的配装 武士风格 不要勾玉 带大黑天"
    unchanged, none = apply_preferences(
        explicit, {"style": "忍者", "allow_amulet": False, "graces": ["大黑天"]}, ["大黑天"]
    )
    assert unchanged == explicit and none == []
    assert recall_requested("老样子配一套") and not recall_requested("给我一套配装")
    last = {
        "goal": "刺击伤害",
        "style": "武士",
        "allow_amulet": False,
        "graces": ["大黑天"],
    }
    assert build_recall_question(last) == "给我一套刺击伤害最高的配装 武士风格 不要勾玉 带大黑天"
    assert build_recall_question({}) == ""


def test_chain_applies_preferences_and_recall():
    app = make_service().assistant
    recalled = app.chain.invoke(
        {
            "question": "老样子配一套",
            "preferences": {
                "style": "",
                "allow_amulet": None,
                "graces": [],
                "last_build": {
                    "goal": "刺击伤害",
                    "style": "武士",
                    "allow_amulet": False,
                    "graces": [],
                },
            },
        }
    )
    assert recalled["mode"] == "配装试算" and "4.2%" in recalled["answer"]
    assert "长期记忆 · 已套用 上次配装" in recalled["trace"]
    assert "追问主题" not in " ".join(recalled["trace"])
    assert recalled["basis"]["长期记忆"]["已套用"] == ["上次配装"]
    preferred = app.chain.invoke(
        {
            "question": "给我一套刺击伤害最高的配装",
            "preferences": {"style": "", "allow_amulet": False, "graces": []},
        }
    )
    assert preferred["mode"] == "配装试算" and "4.2%" in preferred["answer"]
    assert "长期记忆 · 已套用 不带勾玉" in preferred["trace"]
    assert preferred["basis"]["长期记忆"]["已套用"] == ["不带勾玉"]
    explicit = app.chain.invoke(
        {
            "question": "给我一套刺击伤害最高的配装 武士风格",
            "preferences": {"style": "忍者", "allow_amulet": None, "graces": []},
        }
    )
    assert explicit["mode"] == "配装试算"
    assert "长期记忆" not in " ".join(explicit["trace"])
    assert "长期记忆" not in explicit["basis"]


def test_observe_habits_routing_feedback_and_clear():
    app = make_service().assistant
    store = ProfileStore(":memory:")
    build = app.chain.invoke({"question": "给我一套刺击伤害最高的配装"})
    store.observe("u", "给我一套刺击伤害最高的配装", build, ["大黑天"])
    view = store.view("u")
    assert view["habits"]["total"] == 1 and view["habits"]["builds"] == 1
    assert view["habits"]["goals"] == {"刺击伤害": 1}
    assert view["habits"]["styles"] == {"武士": 1}
    assert view["habits"]["topics"] == {"刺击伤害": 1}
    assert view["last_build"]["goal"] == "刺击伤害"
    assert view["last_build"]["allow_amulet"] is True
    assert view["routing"]["requested"] == 1
    assert view["routing"]["used"] == {"未启用": 1}
    local = app.chain.invoke({"question": "我想要九十九伤害最大化 配装是什么？"})
    store.observe("u", "我想要九十九伤害最大化 配装是什么？", local, ["大黑天"])
    view = store.view("u")
    assert view["routing"]["local_intent"] == 1 and view["routing"]["turns"] == 2
    assert any("本地意图接手" in line for line in view["suggestions"])
    assert view["habits"]["modes"]["本地意图 · 相关证据"] == 1
    store.feedback("u", "s", 1, "down", "配装试算", "build_loadout", "刺击伤害")
    view = store.view("u")
    assert view["feedback"]["down"] == 1
    assert view["feedback"]["by_tool"]["build_loadout"]["down"] == 1
    assert any("没帮助" in line for line in view["suggestions"])
    store.clear("u")
    view = store.view("u")
    assert view["habits"]["total"] == 0 and view["last_build"] is None
    assert view["feedback"]["down"] == 0 and view["routing"]["turns"] == 0


def test_recall_without_saved_build():
    store = ProfileStore(":memory:")
    result = store.intercept("u", "老样子配一套", [])
    assert result is not None and result["mode"] == "记忆提示"
    assert "还没有可复用的配装记忆" in result["answer"]
    assert result["basis"]["长期记忆"]["上次配装"] is None
