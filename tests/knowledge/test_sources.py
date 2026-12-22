import os

import pytest

from nioh.knowledge import collect, store
from nioh.knowledge.graph import Graph


@pytest.mark.parametrize("name", ["../AGENTS.md", "data/../../x", "data/a:b", "/file"])
def test_block_escape(name):
    with pytest.raises(ValueError):
        store.checked(name)


def test_hardlink(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    (tmp_path / "a").touch()
    os.link(tmp_path / "a", tmp_path / "b")
    with pytest.raises(ValueError):
        store.checked("b")


def test_local(tmp_path):
    (tmp_path / "_agents").mkdir()
    (tmp_path / "AGENTS.md").touch()
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "sample.file").write_bytes(b"secret")
    docs = list(collect.local_docs(tmp_path))
    assert len(docs) == 2
    assert "secret" not in str(docs)
    assert "6 字节" in docs[1]["body"]
    assert "AGENTS" not in str(docs)
    assert Graph(docs).lookup("assets")[0]["left"] == "Nioh3"


def test_parse():
    page = {
        "title": "测试",
        "revid": 8,
        "text": '<h2 id="a">章节</h2><script>bad</script><p>看<a title="物品">物品</a></p><table><tr><td>清单</td></tr></table>',
    }
    docs = list(collect.parse(page))
    assert docs[0]["body"] == "看 物品\n清单"
    assert docs[0]["url"].endswith("oldid=8#a")
    assert len(Graph(docs * 2).edges) == 2


def test_snapshot_failure(tmp_path, monkeypatch):
    root = tmp_path / "_agents"
    root.mkdir()
    monkeypatch.setattr(store, "ROOT", root)
    store.save({"good": True})

    def fail(_):
        raise OSError

    monkeypatch.setattr(collect, "fetch", fail)
    with pytest.raises(RuntimeError):
        collect.build()
    assert store.load() == {"good": True}
