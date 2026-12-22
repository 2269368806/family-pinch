from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile
import os

with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(
        channel=os.environ.get("TEST_BROWSER") or None,
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
    )
    page = browser.new_page(viewport={"width": 1280, "height": 932}, locale="zh-CN")
    page.set_default_timeout(9000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    uri = (Path(__file__).resolve().parents[1] / "docs" / "index.html").as_uri()
    page.goto(uri)
    page.context.set_offline(True)

    def click(s):
        page.locator(s).first.click()

    def fill(s, v):
        page.locator(s).first.fill(v)

    def test(expr):
        assert page.evaluate(expr), expr

    def wait(expr):
        for _ in range(120):
            if page.evaluate(expr):
                return
            page.wait_for_timeout(100)
        raise AssertionError(expr)

    def download(s):
        with page.expect_download(timeout=18000) as dl:
            click(s)
        assert not dl.value.failure()
        return dl.value.path().read_bytes()

    for width in [360, 390, 768, 1024, 1380]:
        page.set_viewport_size({"width": width, "height": 950})
        test("document.documentElement.scrollWidth<=innerWidth")

    wait("!$('read').inert")
    click("#fridge")
    fill("#stock", "西红柿 鸡蛋")
    test("$('suggest').firstChild.textContent.includes('番茄炒蛋')")
    assert "\n□ 葱花" in download("#suggest .box button:last-child").decode()
    click("#suggest button")
    click("#more")
    test("$('items').innerText.includes('3 克')")
    click("#change")
    for width in [360, 390, 768, 1024]:
        page.set_viewport_size({"width": width, "height": 900})
        test("document.documentElement.scrollWidth<=innerWidth")
    fill("#dish", "Memory")
    click("#record")
    wait("rec?.state==='recording'")
    page.wait_for_timeout(850)
    click("#record")
    wait("!!draft.sound && !busy")
    test("media===null")
    png = page.screenshot()
    page.evaluate("picking=draft.items[0]")
    page.set_input_files(
        "#picture", {"name": "test.png", "mimeType": "image/png", "buffer": png}
    )
    wait("!!draft.items[0].pic")
    fill("#method input[type=number]", "1")
    click("#save")
    wait("!$('read').hidden && $('title').textContent==='Memory'")
    page.reload()
    wait("!$('read').inert && recipes.length===13")
    test(
        "recipes[0].sound.startsWith('data:audio/') && recipes[0].items[0].pic.startsWith('data:image/')"
    )
    click(".shot")
    click("#hide")
    click("#cook")
    click("#start")
    wait("!loop && remain===0")
    click("#forward")
    click("#back")
    click("#exit")
    click("#share")
    item = download("#single")
    assert b"Memory" in item and b"data:audio/" in item
    assert b"Memory" in download("#backup")
    click("#delete")
    wait("recipes.length===12")
    data = {"name": "book.json", "mimeType": "application/json", "buffer": item}
    page.set_input_files("#input", data)
    wait("recipes.length===13")
    fill("#search", "Memory")
    test("$('list').children.length===1")
    click("#new")
    fill("#dish", "Soup")
    fill("#ingredients input", "Water")
    fill("#ingredients label:nth-child(3) input", "L")
    fill("#method textarea", "Boil")
    click("#save")
    wait("recipes.length===14")
    test("recipes[0].items[0].q===1")
    page.set_input_files("#input", {**data, "buffer": b'{"pinch":1,"recipes":[{}]}'})
    wait("$('notice').textContent.includes('导入失败')")
    test("recipes.length===14")

    assert not errors, errors
    browser.close()
    print("Passed browser tests")
