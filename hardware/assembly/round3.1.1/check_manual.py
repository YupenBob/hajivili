"""离线 HTML 交互和 A4 打印检查，截图仅写入指定的本地复核目录。"""

import argparse
from io import BytesIO
from pathlib import Path

from manual import DOCS, MANUAL
from playwright.sync_api import sync_playwright
from pypdf import PdfReader


def test(file, shots):
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(offline=True)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request", lambda r: errors.append(r.url[:120]) if r.url.startswith("http") else None
        )
        page.goto(file.resolve().as_uri())
        print("offline Chromium", browser.version, file.name)
        assert page.locator("article").count() == page.locator("#steps option").count() == 15
        assert page.evaluate(
            "Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0&&i.src.startsWith('data:image/'))"
        )
        print("images", page.locator("img").count(), "inline SVG", page.locator("svg").count())
        for w, h in ((1280, 860), (390, 844)):
            page.set_viewport_size({"width": w, "height": h})
            for i in range(1, 16):
                page.select_option("#steps", str(i - 1))
                page.wait_for_selector(f"#p{i:02}.on", timeout=3000)
                assert page.locator("article:visible").count() == 1
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (w, i)
                if shots and (w == 1280 or i in (1, 6, 14)):
                    shots.mkdir(exist_ok=True, parents=True)
                    page.screenshot(path=shots / f"{w}-{i}.png", full_page=True)
            page.click("#lookup")
            assert page.locator("#parts option").count() == 136
            assert page.evaluate("""Array.from(document.querySelectorAll('#parts option')).every(o=>{
                o.selected=true; parts.dispatchEvent(new Event('change'));
                return document.querySelector('#part b').textContent.startsWith(o.value+' × 1') &&
                       document.querySelector('#part .tags svg path').getAttribute('d').length>10 &&
                       index.scrollWidth<=index.clientWidth;
            })""")
            page.select_option("#parts", "CA09")
            assert "BACK · S01" in page.locator("#part").inner_text()
            if shots:
                page.screenshot(path=shots / f"{w}-lookup.png")
            page.keyboard.press("Escape")
            page.wait_for_selector("dialog", state="hidden")
            print(w, "15 pages + 136 CAD lookups OK")
        page.click("#prev")
        page.wait_for_selector("#p14.on")
        page.locator("article.on input").check()
        page.keyboard.press("ArrowRight")
        page.wait_for_selector("#p15.on")
        page.click("#prev")
        page.wait_for_selector("#p14.on")
        assert page.locator("article.on input").is_checked()
        page.set_viewport_size({"width": 1280, "height": 860})
        pdf = page.pdf(print_background=True, prefer_css_page_size=True)
        pages = PdfReader(BytesIO(pdf)).pages
        print("print", len(pages), "pages", pages[0].mediabox)
        assert len(pages) == 15
        for i, sheet in enumerate(pages, 1):
            txt = sheet.extract_text()
            assert "NOT FOR FABRICATION" in txt and f"{i:02} — 15" in txt, (i, txt[-100:])
            assert abs(sheet.mediabox.width - 842) < 2 and abs(sheet.mediabox.height - 595) < 2
        assert not errors, errors
        browser.close()
        print("PASS manual offline + navigation + A4 landscape, NOT FOR FABRICATION")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--html", type=Path, default=DOCS / MANUAL)
    args.add_argument("--shots", type=Path)
    opt = args.parse_args()
    test(opt.html, opt.shots)
