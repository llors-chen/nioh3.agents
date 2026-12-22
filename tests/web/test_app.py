import json
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from playwright.sync_api import sync_playwright

from nioh.retrieval.chain import Assistant
from nioh.web.server import create


@pytest.fixture
def site(monkeypatch):
    monkeypatch.delenv("NIOH_OLLAMA_MODEL", raising=False)
    sample = {
        "title": "仁王3",
        "section": "琢技",
        "body": "琢技测试充能。",
        "source": "wiki",
        "url": "",
        "edges": [["仁王3", "包含章节", "琢技"]],
    }
    item = {
        **sample,
        "section": "幻刃（刀）",
        "item": "幻刃",
        "group": "刀",
        "body": "样例资料",
        "attrs": {"崩解": "76", "接招": "31"},
    }
    with create(Assistant({"docs": [sample, item], "updated": "2026-01-01"}), 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield "http://127.0.0.1:" + str(server.server_port)
        finally:
            server.shutdown()
            thread.join()


def test_api(site):
    def post(params, **extra):
        req = Request(
            site + "/api/search",
            data=json.dumps(params).encode(),
            headers={"Content-Type": "application/json", **extra},
        )
        with urlopen(req) as res:
            return json.load(res)

    assert post({"question": "琢技"})[0]["section"] == "琢技"
    for params, status, extra in [
        ({}, 400, {}),
        ([], 400, {}),
        ({"question": "琢技"}, 403, {"Origin": "https://example.org"}),
    ]:
        with pytest.raises(HTTPError) as err:
            post(params, **extra)
        assert err.value.code == status
    with pytest.raises(HTTPError) as err:
        urlopen(site + "/../data/knowledge.json")
    assert err.value.code == 404


def test_turns(site):
    def ask(q, token="", path="ask"):
        req = Request(
            site + "/api/" + path,
            data=json.dumps({"question": q, "session": token}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req) as response:
            return json.load(response)

    first = ask("幻刃的崩解")
    assert "76" in first["answer"]
    assert "31" in ask("那接招呢", first["session"])["answer"]
    assert "31" not in ask("那接招呢")["answer"]
    ask("", first["session"], "reset")
    assert "31" not in ask("那接招呢", first["session"])["answer"]
    dummy = "sk-" + "z" * 24
    with pytest.raises(HTTPError) as err:
        ask(dummy)
    assert err.value.code == 422 and dummy.encode() not in err.value.read()
    with pytest.raises(HTTPError) as bad:
        req = Request(
            site + "/api/ask",
            data=json.dumps({"question": "幻刃", "online": "yes"}).encode(),
            headers={"Content-Type": "application/json"},
        )
        urlopen(req)
    assert bad.value.code == 400
    with pytest.raises(HTTPError) as missing:
        urlopen(site + "/config/models/deepseek.key")
    assert missing.value.code == 404


@pytest.mark.parametrize("width", [390, 1280])
def test_chat(site, width):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": width, "height": 820})
        page.set_default_timeout(5000)
        page.goto(site)
        assert not page.locator("#online").is_checked()
        page.get_by_text("琢技如何充能？").click()
        page.locator("details:not(.trace) summary").first.click()
        assert page.locator("details p").is_visible()
        assert "[1]" in page.locator("article").inner_text()
        page.get_by_role("button", name="知识图谱").click()
        page.locator("#term").fill("仁王3")
        page.locator("#term").press("Enter")
        page.locator(".edge button").last.click()
        assert page.locator("#term").input_value() == "琢技"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#reset").click()
        for q, part in [("幻刃的崩解", "76"), ("那接招呢", "31")]:
            page.locator("#question").fill(q)
            page.locator("#question").press("Enter")
            page.locator("article p").filter(has_text=part).first.wait_for()
        page.locator(".trace summary").last.click()
        assert "追问主题" in page.locator(".trace").last.inner_text()
        assert '"回答方式"' in page.locator(".trace").last.inner_text()
        page.locator(".inspect").first.click()
        assert page.locator("#debugTurn").input_value() == "0"
        assert (
            page.locator("#debugPanel").is_visible() and not page.locator("#history").is_visible()
        )
        page.get_by_role("button", name="展开全部").click()
        page.locator(".debugField pre").filter(has_text="幻刃的崩解").first.wait_for()
        assert "Index.search" in page.locator("#debugBody").inner_text()
        dbg = page.locator("#debugBody").inner_text()
        for term in [
            "上下文装配",
            "系统提示词",
            "工具定义",
            "历史检索",
            "预留缓冲",
            "同主题预留槽位",
        ]:
            assert term in dbg, term
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#debugTurn").select_option("1")
        page.locator("#toAnswer").click()
        assert page.locator("#history").is_visible()
        assert page.locator(".answer h3").last.inner_text().startswith("幻刃")
        assert page.locator(".answer li strong").last.inner_text() == "接招"
        page.reload()
        page.locator("article p").filter(has_text="31").first.wait_for()
        assert page.locator(".trace").count() == 2
        page.locator(".trace summary").last.click()
        assert '"回答方式"' in page.locator(".trace").last.inner_text()
        page.locator("#debugTab").click()
        assert page.locator("#debugTurn option").count() == 2
        assert page.locator(".stage").count() >= 5
        page.locator("#chat").click()
        assert page.locator(".answer li strong").last.inner_text() == "接招"
        page.evaluate(
            """text => renderAnswer(document.getElementById('history'), text)""",
            "结论 [1]\n### 数值\n- **伤害** +5%\n1. 核对\n|名称|效果|\n|---|---|\n|弓|<img src=x>|",
        )
        assert page.locator(".answer table td").last.inner_text() == "<img src=x>"
        assert not page.locator(".answer img").count()
        assert page.locator(".answer ol li").last.inner_text() == "核对"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#gearTab").click()
        page.locator(".slot").first.wait_for()
        assert page.locator(".slot").count() == 10
        page.locator("#style").select_option("忍者")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#chat").click()
        page.once("dialog", lambda d: d.accept())
        page.locator("#forget").click()
        page.locator("#welcome").wait_for()
        page.locator("#debugTab").click()
        assert not page.locator(".stage").count()
        page.locator("#chat").click()
        page.locator("#reset").click()
        dummy = "sk-" + "z" * 24
        page.locator("#question").fill(dummy)
        page.locator("#question").press("Enter")
        assert dummy not in page.locator("#history").inner_text()
        page.locator("#reset").click()
        page.locator("#source").select_option("free")
        assert page.locator("#required").is_disabled()
        page.locator("#source").select_option("local")
        assert page.locator("#required").is_enabled()
        page.locator("#question").fill("琢技")
        page.locator("#question").press("Enter")
        page.get_by_text("现有资料没有足够依据", exact=False).wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()


def test_profile_feedback_api(site):
    def post(path, payload):
        req = Request(
            site + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req) as response:
            return json.load(response)

    def profile(user):
        with urlopen(site + "/api/profile?user=" + user) as response:
            return json.load(response)

    user = "api-profile-user"
    first = post("/api/ask", {"question": "幻刃的崩解", "user": user})
    feedback = post(
        "/api/feedback",
        {
            "user": user,
            "session": first["session"],
            "turn": 1,
            "verdict": "down",
        },
    )
    assert feedback["recorded"] is True and feedback["feedback"]["down"] == 1
    data = profile(user)
    assert data["routing"]["turns"] == 1 and data["habits"]["total"] == 1
    assert data["feedback"]["down"] == 1
    memorized = post(
        "/api/ask",
        {"question": "记住我常玩忍者，以后默认不要勾玉", "user": user},
    )
    assert memorized["mode"] == "记忆已更新"
    assert profile(user)["preferences"] == {
        "style": "忍者",
        "allow_amulet": False,
        "graces": [],
    }
    recall = post("/api/ask", {"question": "老样子配一套", "user": user})
    assert recall["mode"] == "记忆提示" and "还没有可复用的配装记忆" in recall["answer"]
    updated = post(
        "/api/profile",
        {"user": user, "action": "set", "style": "武士", "allow_amulet": True, "graces": []},
    )
    assert updated["preferences"] == {"style": "武士", "allow_amulet": True, "graces": []}
    with pytest.raises(HTTPError) as bad:
        post("/api/profile", {"user": user, "action": "set", "allow_amulet": "yes"})
    assert bad.value.code == 400
    with pytest.raises(HTTPError) as bad_turn:
        post(
            "/api/feedback",
            {"user": user, "session": first["session"], "turn": 99, "verdict": "up"},
        )
    assert bad_turn.value.code == 400
    cleared = post("/api/profile", {"user": user, "action": "clear"})
    assert cleared["preferences"] == {"style": "", "allow_amulet": None, "graces": []}
    assert cleared["habits"]["total"] == 0 and cleared["feedback"]["down"] == 0


def test_memory_panel(site):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1100, "height": 900})
        page.set_default_timeout(8000)
        page.goto(site)
        page.locator("#memoryTab").click()
        page.locator("#profileTitle").wait_for()
        assert "长期记忆与习惯" in page.locator("#profilePanel").inner_text()
        page.locator("#prefStyle").select_option("忍者")
        page.locator("#profileState").filter(has_text="已保存").wait_for()
        page.reload()
        page.locator("#memoryTab").click()
        page.locator("#prefStyle").wait_for()
        page.wait_for_function("document.getElementById('prefStyle').value === '忍者'")
        page.locator("#chat").click()
        page.locator("#question").fill("记住我常玩武士，默认不要勾玉")
        page.locator("#question").press("Enter")
        page.locator(".answer").filter(has_text="已记住你的长期偏好").wait_for()
        page.locator(".feedback button").filter(has_text="有帮助").click()
        page.locator(".feedbackState").filter(has_text="已记录").wait_for()
        page.locator("#memoryTab").click()
        page.locator("#profileBody").filter(has_text="有帮助 1 次").wait_for()
        assert page.locator("#prefStyle").input_value() == "武士"
        assert page.locator("#prefAmulet").is_checked()
        assert "默认不带勾玉" in page.locator("#profileSummary").inner_text()
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#clearProfile").click()
        page.locator("#profileState").filter(has_text="已清除").wait_for()
        assert page.locator("#prefStyle").input_value() == ""
        assert not page.locator("#prefAmulet").is_checked()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
