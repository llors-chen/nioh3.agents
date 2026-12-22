import io
import json
from threading import Thread

import pytest
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

from nioh.knowledge.catalog import TABLES, build_catalog
from nioh.recognition.screenshot import decode, merge_lines, recognize
from nioh.retrieval.chain import Assistant
from nioh.web import server


def png():
    im = Image.new("RGB", (590, 125), "#18242c")
    ImageDraw.Draw(im).text(
        (30, 25), "ATTACK +10.2%", font=ImageFont.load_default(size=46), fill="white"
    )
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_images():
    with pytest.raises(ValueError):
        decode(b"not an image")
    assert decode(png()).width == 1180
    assert "10" in "".join(row["text"] for row in recognize(png()))


def test_merge():
    boxes = [
        ([[10, 9], [50, 9], [50, 27], [10, 27]], "武技伤害", 0.97),
        ([[70, 8], [90, 8], [90, 26], [70, 26]], "+10.2%", 0.71),
        ([[10, 48], [60, 48], [60, 68], [10, 68]], "另一行", 0.9),
    ]
    assert merge_lines(boxes) == [
        {"text": "武技伤害+10.2%", "confidence": 71},
        {"text": "另一行", "confidence": 90},
    ]


@pytest.mark.parametrize("width", [390, 1280])
def test_import(width, monkeypatch):
    tables = {t: {"affixes": []} for t in TABLES}
    tables["equipment_items"] = {
        "items": [{"category": "武士武器", "name": "测试刀", "small": "刀", "item_id": 9}]
    }
    tables["accessory_items"] = {"items": []}
    tables["melee_weapon_affixes"] = {
        "affixes": [
            {"effect_id": 1, "name": "(星)武技伤害 +9.2% ~ +10.3%", "category": "伤害"},
            {"effect_id": 2, "name": "(同名固定)精力 +20", "category": "精力"},
        ]
    }
    wiki = [
        {
            "item": "测试刀",
            "group": "刀",
            "source": "wiki",
            "attrs": {"固有词条": "精力 +20"},
            "url": "wiki",
        }
    ]
    grace = {
        "item": "示例天",
        "section": "示例天",
        "title": "测试",
        "group": "恩宠（测试）",
        "source": "wiki",
        "url": "",
        "edges": [],
        "body": "武技伤害 +5.0%",
        "attrs": {"2件效果": "武技伤害 +5.0%"},
    }
    app = Assistant({"docs": [grace, *build_catalog(tables, wiki)], "updated": "today"})
    monkeypatch.setattr(
        server,
        "recognize",
        lambda data: [
            {"text": "测试刀", "confidence": 98},
            {"text": "武技傷書+10.2%", "confidence": 75},
            {"text": "精力+25", "confidence": 97},
            {"text": "精力+25", "confidence": 97},
        ],
    )
    with server.create(app, 0) as httpd, sync_playwright() as w:
        t = Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            browser = w.chromium.launch(channel="chrome", headless=True)
            p = browser.new_page(viewport={"width": width, "height": 844})
            p.set_default_timeout(7000)
            p.goto("http://127.0.0.1:" + str(httpd.server_port))
            p.locator("#gearTab").click()
            p.locator(".editBtn").first.wait_for()
            p.locator("#openImport").click()
            p.locator("#shot").set_input_files(
                {"name": "s.png", "mimeType": "image/png", "buffer": png()}
            )
            p.locator("#itemHints button").first.click()
            tick = p.locator("#review input[type=checkbox]:enabled")
            tick.nth(2).wait_for()
            assert not tick.first.is_checked()
            assert p.locator("#locked input").input_value() == "+20"
            assert not p.locator("#locked button").filter(has_text="移除").count()
            assert p.locator("#editor").evaluate("e=>e.scrollWidth<=e.clientWidth")
            for i in range(3):
                tick.nth(i).check()
            p.locator("#saveRolls").click()
            p.locator("#bonuses").filter(has_text="10.2%").wait_for()
            assert "精力　25" in p.locator("#bonuses").inner_text()
            assert "精力　45" not in p.locator("#bonuses").inner_text()
            stored = p.evaluate("localStorage.getItem('nioh.gear.v1')")
            assert "武技傷書" not in stored
            assert json.loads(stored)["武士"]["主武器"]["rolls"][0]["value"] == "+10.2%"
            p.reload()
            p.locator("#gearTab").click()
            p.locator("#bonuses").filter(has_text="10.2%").wait_for()
            p.locator(".editBtn").first.click()
            assert p.locator("#locked input").input_value() == "+25"
            p.locator("#locked button").click()
            p.locator(".rollRow input").fill("+9.7%")
            p.locator("#saveRolls").click()
            p.locator("#bonuses").filter(has_text="9.7%").wait_for()
            assert "精力　20" in p.locator("#bonuses").inner_text()
            legacy = {
                "武士": {"主武器": {"id": "9", "rolls": [{"key": "近战-0x0002", "value": "+22"}]}}
            }
            p.evaluate("x=>localStorage.setItem('nioh.gear.v1',JSON.stringify(x))", legacy)
            p.reload()
            p.locator("#gearTab").click()
            p.locator("#bonuses").filter(has_text="精力　22").wait_for()
            assert "精力　42" not in p.locator("#bonuses").inner_text()
            p.locator("#graceGuide").select_option("示例天")
            p.locator("#graceInfo").filter(has_text="还差 2 件").wait_for()
            p.get_by_label("主武器恩宠").select_option("示例天")
            p.locator("#graceInfo").filter(has_text="还差 1 件").wait_for()
            p.locator('select[aria-label="副武器"]').select_option("9")
            p.get_by_label("副武器恩宠").select_option("示例天")
            p.locator("#bonuses").filter(has_text="武技伤害　5.0%").wait_for()
            assert "主武器、副武器" in p.locator("#bonuses").inner_text()
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            browser.close()
        finally:
            httpd.shutdown()
            t.join()
