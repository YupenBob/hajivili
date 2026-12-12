#!/usr/bin/env bash
# 在隔离的 Xvfb 中运行。输入真实进入 SDL 事件队列。
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
export SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software
build/hos --scale 1 --game 1 --saves "$dir" --realtime --frames 240 --shot "$dir/end.bmp" &
pid=$!
window=$(timeout 6 xdotool search --sync --onlyvisible --pid "$pid" --name 'HajiVILI-H1' | head -1)
xdotool windowfocus "$window"
sleep .25
press() {
    xdotool keydown "$1"
    sleep .075
    xdotool keyup "$1"
    sleep .09
}
xdotool keydown Right
press z
sleep .25
xdotool keyup Right
press Escape
press Down
press Return
press Down
press Down
press Return
wait "$pid"
test -s "$dir/hos0a.sav"
echo "PASS X11 key events -> play -> pause -> disk save -> exit"
