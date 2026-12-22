import pytest

from nioh.knowledge.collect import parse
from nioh.knowledge.equipment import ARMOR, SPIRIT, WEAPON
from nioh.knowledge.graph import Graph
from nioh.retrieval.chain import Assistant


def table(section, rows):
    return (
        f'<h2 id="sample">{section}</h2><table>'
        + "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
        + "</table>"
    )


def read(title, html):
    return [d for d in parse({"title": title, "text": html, "revid": 123}) if "item" in d]


def test_equipment(monkeypatch):
    monkeypatch.delenv("NIOH_OLLAMA_MODEL", raising=False)
    rows = [
        ["名称", "参考能力值", "崩解", "接招", "固有词条", "工法书", "备注"],
        ["试制刀", "心", "30", "21", "样例套装： 2：效果甲 3：效果乙", "", ""],
    ]
    docs = read(WEAPON, table("刀", rows) + table("忍刀", rows))
    assert len(docs) == 2
    assert docs[0]["url"].endswith("oldid=123#sample")
    assert docs[0]["attrs"]["3件效果"] == "效果乙"
    graph = Graph(docs)
    assert len(graph.lookup("样例套装")) == 4
    assert len(graph.lookup("接招")) == 2
    app = Assistant({"updated": "now", "docs": docs})
    assert len(app.index.search("试制刀崩解")) == 2
    assert app.index.search("试制刀", required=["忍刀"]) == [docs[1]]
    assert not app.index.search("试制刀", source="local")
    result = app.chain.invoke({"question": "试制刀三件效果？", "required": ["忍刀"]})
    assert "效果乙" in result["answer"] and "效果甲" not in result["answer"]


def test_armor():
    rows = [
        ["名称", "词条", "需求", "重量", "坚忍度", "工法书", "备注"],
        ["样衣", "测试套 2：效果一 3：效果二", "体", "5", "30", "", ""],
    ]
    armor = read(ARMOR, table("武士轻甲", rows))[0]
    assert armor["attrs"]["重量"] == "5"
    assert armor["attrs"]["套装"] == "测试套"
    grace = read(
        ARMOR,
        table("恩宠（测试）", [["名称", "效果", "备注"], ["样例", "2 体力 +50 3 术力 +20", ""]]),
    )
    assert grace[0]["attrs"]["3件效果"] == "术力 +20"


def test_spirit():
    h = table(
        "武士守护灵",
        [
            ["图标", "属性", "词条", "入手", "技能"],
            ["样灵", "风", "加成", "测试任务", "甲"],
            ["乙"],
        ],
    )
    d = read(SPIRIT, h.replace("<td>样灵", '<td rowspan="2">样灵'))[0]
    assert d["attrs"]["守护灵技"] == "甲 / 乙"
    with pytest.raises(ValueError):
        read(SPIRIT, "<h2>旧版</h2>")
