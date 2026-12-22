import pytest

from nioh.knowledge.catalog import TABLES, build_catalog
from nioh.knowledge.loadout import Loadout
from nioh.knowledge.rolls import fields
from nioh.retrieval.chain import Assistant


def sample():
    tables = {t: {"affixes": []} for t in TABLES}
    tables["equipment_items"] = {
        "items": [{"category": "武士武器", "name": "测试刀", "small": "刀", "item_id": 9}]
    }
    tables["accessory_items"] = {"items": []}
    tables["melee_weapon_affixes"] = {
        "affixes": [
            {"effect_id": 1, "name": "(星)武技伤害 +9.2% ~ +10.3%", "category": "伤害"},
            {"effect_id": 2, "name": "(星)武技伤害 +10.3% ~ +11.4%", "category": "伤害"},
            {"effect_id": 3, "name": "精力恢复 B+", "category": "精力"},
        ]
    }
    tables["accessory_affixes"] = {
        "affixes": [{"effect_id": 7, "name": "武技伤害 +5.0%", "category": "伤害"}]
    }
    return Loadout(list(build_catalog(tables, [])))


@pytest.mark.parametrize(
    "text,target",
    [
        ("(星)武技傷害 ＋９．２％ ～ ＋１０．３％", ("武技伤害", "+9.2%", "+10.3%")),
        ("(同名固定)攻擊力 +5～15", ("攻击力", "+5", "15")),
        ("伤害降低 −4.3%", ("伤害降低", "-4.3%", "")),
        ("上升(5.0%)", ("上升", "5.0%", "")),
        ("吸取体力 C+", ("吸取体力", "C+", "")),
        ("感应敌人", ("感应敌人", "", "")),
    ],
)
def test_fields(text, target):
    assert fields(text) == target


def test_fuzzy():
    g = sample()
    result = g.suggest("武士", "主武器", "9", ["測試刀", "武技傷書+10.7%", "未知字"])
    assert result["items"][0]["id"] == "9"
    top = result["lines"][1]["candidates"][0]
    assert top["key"] == "近战-0x0002" and 55 <= top["score"] < 100 and top["fit"]
    assert result["lines"][2]["candidates"] == []
    assert g.find("近战", "武技傷書")[0]["similarity"] < 100
    app = Assistant({"docs": g.affixes, "updated": "test"})
    answer = app.chain.invoke({"question": "词条匹配 武技傷書 +10.7%"})
    assert "需核对" in answer["answer"] and "相似度 75%" in answer["answer"]
    assert "+11.4%" in answer["sources"][0]["affix"]
    with pytest.raises(ValueError):
        g.suggest("忍者", "主武器", "9", [])


def test_rolls():
    g = sample()
    a = {"key": "近战-0x0001", "value": "+10.2%"}
    b = {"key": "饰品-0x0007", "value": "+5.0%"}
    choices = {
        "主武器": {"id": "9", "rolls": [a]},
        "副武器": {"id": "9", "rolls": [a]},
        "饰品一": {"id": "manual-饰品", "rolls": [b]},
    }
    r = g.evaluate("武士", choices)
    assert r["totals"] == [{"name": "武技伤害", "sum": "15.2%", "slots": ["主武器", "饰品一"]}]
    assert not r["entries"][1]["active"] and r["entries"][1]["rolls"]
    for rows in [[a, a], [b], [dict(a, value="10")], [dict(a, value="abc")], [dict(a, key="fake")]]:
        with pytest.raises(ValueError):
            g.evaluate("武士", {"主武器": {"id": "9", "rolls": rows}})
    out = g.evaluate("武士", {"主武器": {"id": "9", "rolls": [dict(a, value="96%")]}})
    assert not out["entries"][0]["rolls"][0]["verified"] and not out["totals"]
