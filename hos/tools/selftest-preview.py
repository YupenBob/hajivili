#!/usr/bin/env python3
"""Compose the six host-rendered selftest BMP pages into a 2x3 PNG preview.

Run after `ctest -R selftest_view`; the BMPs are host layout previews, not
device captures. Requires Pillow, already used by tools/glyphs.py.
"""
from pathlib import Path
import sys
from PIL import Image


def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "hos/build/selftest")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/preview/hos-drivers/pages.png")
    pages = [Image.open(src / f"selftest-page{i}.bmp").convert("RGB") for i in range(6)]
    width, height = pages[0].size
    sheet = Image.new("RGB", (width * 2, height * 3), "black")
    for i, page in enumerate(pages):
        sheet.paste(page, ((i % 2) * width, (i // 2) * height))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
