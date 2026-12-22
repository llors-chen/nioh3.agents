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
    with create(Assistant({"docs": [sample], "updated": "2026-01-01"}), 0) as server:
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


@pytest.mark.parametrize("width", [390, 1280])
def test_chat(site, width):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": width, "height": 820})
        page.set_default_timeout(5000)
        page.goto(site)
        page.get_by_text("琢技如何充能？").click()
        page.locator("summary").first.click()
        assert page.locator("details p").is_visible()
        assert "[1]" in page.locator("article").inner_text()
        page.get_by_role("button", name="知识图谱").click()
        page.locator(".edge button").last.click()
        assert page.locator("#term").input_value() == "琢技"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#reset").click()
        page.locator("#source").select_option("local")
        page.locator("#question").fill("琢技")
        page.locator("#question").press("Enter")
        page.get_by_text("现有资料没有足够依据", exact=False).wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
