import pytest

from nioh.knowledge.catalog import TABLES, build_catalog, component
from nioh.knowledge.loadout import Loadout, slot_rules


def sample():
    docs = [
        {
            "source": "wiki",
            "item": "甲衣",
            "group": "武士轻甲",
            "attrs": {"重量": "8 | (#, 3, 2, 2, 1)", "套装": "示例", "2件效果": "强化"},
            "url": "wiki",
        },
        {
            "source": "wiki",
            "item": "试刀",
            "group": "刀",
            "attrs": {"固有词条": "加成", "套装": "示例"},
            "url": "wiki",
        },
    ]
    tables = {k: {"affixes": []} for k in TABLES}
    tables["equipment_items"] = {
        "items": [
            {"category": "武士防具", "small": "身体", "name": "甲衣 胸甲", "item_id": 1},
            {"category": "武士武器", "small": "刀", "name": "试刀", "item_id": 2},
            {"category": "远程武器", "small": "弓", "name": "试弓", "item_id": 3},
        ]
    }
    tables["accessory_items"] = {
        "items": [{"category": "武士饰品", "name": "八尺琼勾玉[武士]", "item_id": 4}]
    }
    tables["ranged_weapon_affixes"] = {
        "equipment_tags": {"0x0003": "弓"},
        "affixes": [{"effect_id": 3, "name": "测试效果", "category": "示例"}],
    }
    return Loadout(docs + list(build_catalog(tables, docs)))


def test_subweapon():
    g = sample()
    assert len(list(slot_rules())) == 10
    assert set(g.sets[0]["members"]) == {"1", "2"}
    assert g.items["1"]["attrs"]["重量"] == "3"
    r = g.evaluate("武士", {"副武器": {"id": "2"}, "身体": {"id": "1"}})
    assert not r["entries"][0]["active"] and r["sets"][0]["tiers"][0]["active"]
    assert g.evaluate("武士", {"主武器": {"id": "2"}})["entries"][0]["active"]
    assert g.evaluate("武士", {"主武器": {"id": "2"}, "饰品二": {"id": "4"}})["reduction"] == 1


def test_constraints():
    g = sample()
    assert g.find("弓", "效果") and not g.find("火枪", "效果")
    for style, slot, uid in [
        ("忍者", "身体", "1"),
        ("武士", "饰品一", "2"),
        ("武士", "主武器", "3"),
        ("武士", "远程武器", "4"),
    ]:
        with pytest.raises(ValueError):
            g.evaluate(style, {slot: {"id": uid}})
    assert g.evaluate("忍者", {"远程武器": {"id": "3"}})["entries"]


def test_components():
    assert component("重量 | (#,3,2,1,1)", 0) == ""
    assert component("获得精华 +(# ,1.6,#,1.6,#)%", 1, True) == "获得精华 +1.6%"
    assert not component("未列出", 1)
    assert not component("全身数值 +5%", 1, True)
