import json

import pytest

from nioh.knowledge import store
from nioh.models import deepseek
from nioh.retrieval.dialogue import Sessions

DUMMY = "sk-" + "x" * 20
DOC = {"source": "wiki", "body": "合成资料", "section": "幻刀"}


@pytest.mark.parametrize("reply", ["回答 [1]", DUMMY, None])
def test_transport(reply, monkeypatch):
    calls = []

    class Connection:
        status = 200

        def __init__(self, host, timeout):
            assert host == "api.deepseek.com"

        def request(self, method, path, body, headers):
            assert path == "/chat/completions"
            assert headers["Authorization"] == "Bearer " + DUMMY
            assert DUMMY.encode() not in body
            calls.append(json.loads(body))

        def getresponse(self):
            if reply is None:
                raise OSError
            return self

        def read(self, size):
            return json.dumps({"choices": [{"message": {"content": reply}}]}).encode()

        def close(self):
            pass

    monkeypatch.setattr(deepseek, "HTTPSConnection", Connection)
    model = deepseek.DeepSeek(key=DUMMY)
    prior = [
        {"question": "上个问题", "answer": "上个答案", "public": True},
        {"question": "私有内容", "answer": "私有回答", "public": False},
    ]
    assert not model.generate(DUMMY, [DOC], [])
    assert not model.generate("安装目录", [DOC], [])
    assert not model.generate("问题", [{**DOC, "source": "local"}], [])
    result = model.generate("属性呢", [DOC], prior)
    assert result == ("回答 [1]" if reply == "回答 [1]" else "")
    assert len(calls) == 1
    assert calls[0]["model"] == "deepseek-flash"
    assert "私有" not in str(calls)
    assert "上个问题" in str(calls)


def test_config(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    cfg = tmp_path / "config" / "models"
    cfg.mkdir(parents=True)
    (cfg / "model.example.toml").write_text('mode="auto"')
    assert not deepseek.DeepSeek.load().active
    (cfg / "deepseek.key").write_text(DUMMY)
    assert deepseek.DeepSeek.load().active
    (cfg / "model.toml").write_text('mode="offline"')
    assert not deepseek.DeepSeek.load().active
    (cfg / "model.toml").write_text('mode="bad"')
    with pytest.raises(SystemExit):
        deepseek.DeepSeek.load()


def test_sessions(monkeypatch):
    clock = [0]
    monkeypatch.setattr("nioh.retrieval.dialogue.time.monotonic", lambda: clock[0])
    s = Sessions(2)
    token, h = s.read("")
    for i in range(4):
        s.append(token, h, str(i), {"sources": [DOC], "answer": "示例"})
        token, h = s.read(token)
    assert [t["question"] for t in h] == ["2", "3"]
    assert not s.read("another")[1]
    clock[0] = 1900
    assert not s.read(token)[1]
