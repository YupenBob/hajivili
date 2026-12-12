"""T44 • 离线图册交互回归，需 Playwright 和 Chromium。NOT FOR FABRICATION。"""

import os, shutil
from playwright.sync_api import sync_playwright
from pathlib import Path

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM", shutil.which("chromium")),
        headless=True,
        args=["--disable-dev-shm-usage", "--no-sandbox"],
    )
    page = b.new_page(viewport={"width": 1360, "height": 940})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto((Path(__file__).resolve().parent / "results/index.html").as_uri())
    for key in [
        "front",
        "hero",
        "inside",
        "side",
        "open",
        "back",
        "explode",
        "boards",
        "carrier",
        "section",
        "art",
    ]:
        page.locator("[data-page=" + key + "]").click(timeout=3000)
        page.wait_for_function(
            "document.querySelector('#image').complete && document.querySelector('#image').naturalWidth>0"
        )
        print(key, page.locator("#image").get_attribute("src"))
    for s in "ABC":
        page.locator("[data-art=" + s + "]").click()
        page.wait_for_function(
            "document.querySelector('#image').complete && document.querySelector('#image').naturalWidth>0"
        )
        page.locator("#only").check()
        assert page.locator("#layers input").count() == 11
        page.locator("#layers input").first.uncheck()
        assert not page.locator("#vector #strip").is_visible()
        assert page.locator("#vector #bezel").is_visible()
        page.locator("#only").uncheck()
        print("toggle OK", s)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print("mobile OK", errors)
    assert not errors
    b.close()
