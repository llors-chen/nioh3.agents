import base64

import pytest

from nioh.mcp import service as mcp_service
from tests.mcp.support import make_service


def test_status_search_and_graph():
    service = make_service()
    status = service.status()
    assert status["passages"] == 9 and status["mcp_tools"] == 10
    result = service.search_knowledge("琢技")
    assert result["total"] == 1
    hit = result["hits"][0]
    assert hit["section"] == "琢技" and hit["kind"] == "doc"
    assert service.search_knowledge("琢技", source="catalog")["total"] == 0
    assert service.search_knowledge("九十九化身", source="catalog")["total"] == 1
    assert service.search_graph("仁王3")["edges"][0]["relation"] == "包含章节"
    for bad in (
        lambda: service.search_knowledge("x" * 501),
        lambda: service.search_knowledge("琢技", source="bad"),
        lambda: service.search_knowledge("琢技", limit=99),
    ):
        with pytest.raises(ValueError):
            bad()


def test_lookup_affix_set_grace_and_evaluate():
    service = make_service()
    equipment = service.lookup_equipment("武士", "手臂")
    assert equipment["total"] == 1 and equipment["items"][0]["item"] == "恶鬼手甲"
    assert service.lookup_equipment(style="武士", slot="主武器")["total"] == 0
    assert service.lookup_equipment(query="甲衣")["total"] == 1
    found = service.find_affixes("九十九化身", "近战")
    assert found["total"] == 1 and found["items"][0]["affix"].startswith("九十九化身")
    fixed = service.lookup_set_or_grace("甲套")["matches"][0]
    assert fixed["kind"] == "固定套装" and fixed["tiers"] == {"2件": "忍术伤害 +10.2%"}
    grace = service.lookup_set_or_grace("大黑天")["matches"][0]
    assert grace["kind"] == "恩宠" and grace["tiers"]["7件"] == "忍术威力 +83"
    assert service.lookup_set_or_grace("不存在")["total"] == 0
    evaluated = service.evaluate_loadout("忍者", {"主武器": {"id": "1003"}, "身体": {"id": "1002"}})
    assert evaluated["totals"] == [{"name": "忍术伤害", "sum": "3.3%", "slots": ["主武器"]}]
    assert evaluated["entries"][0]["item"] == "试棍"
    with pytest.raises(ValueError):
        service.evaluate_loadout("武士", {"主武器": {"id": "1003"}})
    with pytest.raises(TypeError):
        service.evaluate_loadout("忍者", [])


def test_ask_and_local_first_intent():
    service = make_service()
    result = service.ask("我想要九十九伤害最大化 配装是什么？")
    assert result["mode"] == "本地意图 · 相关证据"
    assert "九十九化身" in result["answer"] and "联网检索结果" not in result["answer"]
    assert result["basis"]["回答方式"] == "本地意图 · 相关证据"
    assert result["basis"]["联网检索"]["启用"] is False
    assert all(source["source"] != "web" for source in result["sources"])
    answer = service.ask("琢技如何充能？")
    assert "琢技测试充能" in answer["answer"] and answer["mode"] == "资料摘答"
    with pytest.raises(TypeError):
        service.ask("琢技", online="yes")
    with pytest.raises(ValueError):
        service.ask("琢技", source="bad")
    with pytest.raises(ValueError):
        service.ask("琢技", source="free", required=["琢技"])


def test_recommend_build_and_request_construction():
    service = make_service()
    result = service.recommend_build("刺击伤害", "武士")
    assert result["mode"] == "配装试算" and "4.2%" in result["answer"]
    assert result["request"] == {
        "goal": "刺击伤害",
        "style": "武士",
        "allow_amulet": True,
        "graces": [],
        "question": "给我一套刺击伤害最高的配装 武士风格",
    }
    seen = {}

    def fake_ask(question, source="all", online=False, required=None):
        seen.update(question=question, source=source, online=online)
        return {
            "question": question,
            "answer": "ok",
            "mode": "配装试算",
            "sources": [],
            "basis": {},
        }

    service.ask = fake_ask
    result = service.recommend_build("忍术伤害", "忍者", allow_amulet=False, graces=["大黑天"])
    assert seen["question"] == "给我一套忍术伤害最高的配装 忍者风格 不要勾玉 带大黑天"
    assert seen["source"] == "all" and seen["online"] is False
    assert result["request"]["goal"] == "忍术伤害"
    assert result["request"]["allow_amulet"] is False and result["request"]["graces"] == ["大黑天"]
    with pytest.raises(ValueError):
        service.recommend_build("不存在目标")
    with pytest.raises(ValueError):
        service.recommend_build("刺击伤害", style="法师")
    with pytest.raises(ValueError):
        service.recommend_build("刺击伤害", graces=["不存在恩宠"])
    with pytest.raises(TypeError):
        service.recommend_build("刺击伤害", allow_amulet="yes")


def test_recognize_screenshot_and_match_lines(monkeypatch):
    service = make_service()
    payload = base64.b64encode(b"fake image bytes").decode()
    monkeypatch.setattr(
        mcp_service,
        "recognize",
        lambda raw: [
            {"text": "恶鬼手甲", "confidence": 95},
            {"text": "刺击伤害 +4.2%", "confidence": 90},
        ],
    )
    result = service.recognize_screenshot(
        "data:image/png;base64," + payload, style="武士", slot="手臂", item_id="1001"
    )
    assert result["text"].splitlines() == ["恶鬼手甲", "刺击伤害 +4.2%"]
    assert result["match"]["items"][0]["item"] == "恶鬼手甲"
    assert result["match"]["items"][0]["id"] == "1001"
    text_only = service.recognize_screenshot(payload)
    assert text_only["match"] is None and "仅返回 OCR 文本" in text_only["note"]
    matched = service.match_affix_lines(["恶鬼手甲", "刺击伤害 +4.2%"], "武士", "手臂", "1001")
    assert matched["items"][0]["item"] == "恶鬼手甲" and matched["fixed"]
    with pytest.raises(ValueError):
        service.recognize_screenshot("not base64!!")
    with pytest.raises(ValueError):
        service.recognize_screenshot("")
    with pytest.raises(ValueError):
        service.recognize_screenshot(payload, style="武士")
    with pytest.raises(ValueError):
        service.match_affix_lines(["x"], "武士", "不存在槽位")
