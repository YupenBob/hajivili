#!/usr/bin/env bash
# 仅将 CTest 的 RGB565 画面无损转存为 PNG。
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:-../docs/preview/hos-r1}
mkdir -p "$out"
for name in launcher about settings pause saves library error; do
    convert "build/captures/$name.bmp" -strip "$out/$name.png"
done
for i in 1 2 3 4 5; do
    convert "build/captures/replay$i.ppm" -strip "$out/game$i.png"
done
identify -format '%f %wx%h\n' "$out"/*.png
