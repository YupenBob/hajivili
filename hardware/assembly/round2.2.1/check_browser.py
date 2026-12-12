"""T54 · 本地转台渲染和交互回归。NOT FOR FABRICATION。"""

from pathlib import Path
import hashlib, os, shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
out = Path("/tmp/hajivili-t54")
out.mkdir(exist_ok=True)
with sync_playwright() as driver:
    exe = os.getenv("CHROMIUM") or shutil.which("chromium")
    browser = driver.chromium.launch(
        executable_path=exe,
        headless=True,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
        ],
    )
    page = browser.new_page(viewport={"width": 1040, "height": 760}, offline=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "console",
        lambda msg: errors.append(msg.text[:220]) if msg.type == "error" else None,
    )
    page.goto((root / "results/index.html").as_uri())
    page.wait_for_function(
        "document.getElementById('stage').dataset.ready==='1'", timeout=20000
    )
    canvas = page.locator("#stage")

    def check(tag):
        state = canvas.get_attribute("data-state")
        image = canvas.screenshot(path=str(out / ("browser-" + tag + ".png")))
        assert len(image) > 5500 and page.evaluate(
            "document.querySelector('canvas').getContext('webgl2').getError()===0"
        ), tag
        print(tag, state, len(image))
        return hashlib.sha256(image).hexdigest()

    print("Chromium", browser.version)
    check("start")
    views = []
    for v in range(6):
        page.locator('[data-v="%d"]' % v).click()
        views.append(check(str(v)))
    assert len(set(views)) == 6

    def toggle(tag):
        state = canvas.get_attribute("data-state").split(",")
        variants = []
        for s in (0, 1, 0):
            page.locator('[data-s="%d"]' % s).click()
            state[1] = str(s)
            variants.append(check(tag + "-" + str(s)))
            assert canvas.get_attribute("data-state").split(",") == state
        assert variants[0] == variants[2] != variants[1]
        return variants[0]

    for v in (0, 1):
        page.locator('[data-v="%d"]' % v).click()
        assert toggle("face" + str(v)) == views[v]
    details = []
    for f in range(3):
        page.locator('[data-f="%d"]' % f).click()
        details.append(toggle("detail" + str(f)))
    assert len(set(details + views)) == 9
    for m in range(1, 4):
        page.locator('[data-m="%d"]' % m).click()
        check("mode" + str(m))
    page.locator("#home").click()
    canvas.focus()
    page.keyboard.press("ArrowLeft")
    page.locator("#plus").click()
    assert float(canvas.get_attribute("data-state").split(",")[3]) > 1.0
    page.locator("#spin").click()
    s = canvas.get_attribute("data-state")
    page.wait_for_function(
        "s=>document.querySelector('#stage').dataset.state!==s", arg=s
    )
    page.locator("#spin").click()
    page.locator("#home").click()
    page.set_viewport_size({"width": 390, "height": 844})
    check("mobile")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print("mobile / rotation / zoom OK", errors)
    assert not errors
    page.evaluate("Array.from(document.images).forEach(i=>i.loading='eager')")
    page.wait_for_function(
        "document.images.length===7 && [...document.images].every(i=>i.complete && i.naturalWidth>1000)"
    )
    assert not errors
    print("7/7 review plates loaded offline")
    browser.close()
