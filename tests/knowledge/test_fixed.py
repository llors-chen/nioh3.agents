import pytest

from nioh.knowledge.catalog import TABLES, build_catalog
from nioh.knowledge.loadout import Loadout


@pytest.fixture
def gear():
    tables = {t: {"affixes": []} for t in TABLES}
    tables["equipment_items"] = {
        "items": [
            {"category": "武士武器", "small": "刀", "item_id": i, "name": name}
            for i, name in enumerate(["样刀", "木刀", "未知刀", "双效刀"])
        ]
    }
    tables["accessory_items"] = {
        "items": [
            {"category": s + "饰品", "item_id": i, "name": "手镜"}
            for i, s in enumerate(["武士", "忍者"], 10)
        ]
    }
    tables["accessory_affixes"]["affixes"] = [
        {"effect_id": 0xF7A1, "category": "掉落", "name": "(同名固定)魂核掉落率 +4.5%"},
        {"effect_id": 0xA934, "category": "掉落", "name": "(同名固定)装备品掉落率 +3.1%"},
    ]
    tables["melee_weapon_affixes"]["affixes"] = [
        {"effect_id": i, "category": "测试", "name": label}
        for i, label in enumerate(
            ["(同名固定)武技伤害 +4.0%", "武技伤害 +5.0%", "精力 +10", "精力 +15"]
        )
    ]
    wiki = [
        {"source": "wiki", "item": name, "group": "刀", "url": "wiki", "attrs": {"固有词条": v}}
        for name, v in [
            ("样刀", "武技伤害 +4.0%"),
            ("木刀", "无"),
            ("双效刀", "火伤害 +4.4% 水伤害 +3.5%"),
        ]
    ]
    return Loadout(list(build_catalog(tables, wiki)))


def test_bound(gear):
    result = gear.evaluate("武士", {"主武器": {"id": "0"}, "副武器": {"id": "0"}})
    assert result["totals"] == [{"name": "武技伤害", "sum": "4.0%", "slots": ["主武器"]}]
    assert result["entries"][0]["fixed"][0]["source"] == "reference"
    assert len(gear.evaluate("武士", {"主武器": {"id": "3"}})["totals"]) == 2
    states = [
        gear.evaluate("武士", {"主武器": {"id": uid}})["entries"][0]["fixedState"] for uid in "012"
    ]
    assert states == ["known", "none", "unknown"]
    assert gear.items["10"]["attrs"]["固有词条"].startswith("魂核")
    assert gear.items["11"]["attrs"]["固有词条"].startswith("装备品")


def test_correction(gear):
    match = gear.suggest("武士", "主武器", "0", ["武技傷害 ＋４．６％"])
    line = match["lines"][0]
    key = line["candidates"][0]["key"]
    assert key == match["fixed"][0]["key"]
    assert not any("武技伤害" in opt["label"] for opt in match["options"])
    rows = [{"key": key, "value": line["value"]}]
    data = gear.evaluate("武士", {"主武器": {"id": "0", "rolls": rows}})
    assert data["entries"][0]["fixed"][0]["source"] == "confirmed"
    assert data["totals"][0]["sum"] == "4.6%"
    for bad in ["-1%", "4", "A", "", "nan"]:
        with pytest.raises(ValueError):
            gear.evaluate("武士", {"主武器": {"id": "0", "rolls": [{"key": key, "value": bad}]}})
    for uid in ("1", "2", "3", "manual-近战"):
        with pytest.raises(ValueError):
            gear.evaluate("武士", {"主武器": {"id": uid, "rolls": rows}})


def test_collision(gear):
    def regular(i):
        return {"key": f"近战-0x000{i}", "value": "+4%" if i < 2 else "+10"}

    for uid, rows in [("1", [regular(0)]), ("0", [regular(1)]), ("2", [regular(2), regular(3)])]:
        with pytest.raises(ValueError):
            gear.evaluate("武士", {"主武器": {"id": uid, "rolls": rows}})
    assert not any(
        "同名固定" in o["label"] for o in gear.suggest("武士", "主武器", "1", [])["options"]
    )


def test_armor_and_alias():
    from nioh.knowledge.innate import armor_effect, wiki_name

    parts = "消耗 -1.0%; 精力 +20; 伤害 +4.9%; 近距离攻击伤害（地狱） +1.5%; 恢复量 +3.9%"
    assert armor_effect(parts, 1) == "精力 +20"
    assert armor_effect(parts, 3) == "近距离攻击精力伤害（地狱） +1.5%"
    assert not armor_effect("甲;乙", 1)
    assert wiki_name("独脚踏鞴之锤") == "独角踏鞴之锤"
    assert wiki_name("山贼手斧(黑)") == wiki_name("山贼手斧（黑）")


def test_reduction_lock():
    tables = {t: {"affixes": []} for t in TABLES}
    tables["equipment_items"] = {"items": []}
    tables["accessory_items"] = {
        "items": [{"item_id": 3, "category": "武士饰品", "name": "八尺琼勾玉"}]
    }
    gear = Loadout(list(build_catalog(tables, [])))
    r = gear.evaluate("武士", {"饰品一": {"id": "3"}, "饰品二": {"id": "3"}})
    assert r["reduction"] == 1 and not r["totals"]
    f = r["entries"][0]["fixed"][0]
    assert not f["editable"]
    with pytest.raises(ValueError):
        gear.evaluate("武士", {"饰品一": {"id": "3", "rolls": [{"key": f["key"], "value": "-2"}]}})
