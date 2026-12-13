#!/usr/bin/env bash
# 用 xvfb-run -a 运行。仅本仓库原创关卡，验证 SDL 掌机 -> PC 键盘 -> 游戏存档。
set -euo pipefail
bin=$(realpath "${1:-hos/build}")
out="$bin/smoke"
mkdir -p "$out"
export SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software
for mode in udp uart; do
    dir=$(mktemp -d "$out/$mode.XXXXXX")
    "$bin/hos" --scale 1 --game 1 --saves "$dir" --realtime >"$dir/game.log" 2>&1 &
    game=$!
    cleanup() { kill "$game" ${sim:+"$sim"} ${host:+"$host"} 2>/dev/null || true; }
    trap cleanup EXIT
    window=$(timeout 6 xdotool search --sync --all --onlyvisible --pid "$game" --name HajiVILI-H1 | head -1)
    xdotool windowmove "$window" 10 10
    port=$((20000 + $$ % 30000))
    dest=$port
    if [ "$mode" = uart ]; then dest=uart; fi
    "$bin/stream/h1_sim" "$dest" --shot "$dir/view.bmp" >"$dir/sim.log" 2>&1 &
    sim=$!
    pad=$(timeout 6 xdotool search --sync --all --onlyvisible --pid "$sim" --name HajiVILI-H1 | head -1)
    test "$window" != "$pad"
    for n in {1..100}; do grep -q "^sim=" "$dir/sim.log" && break; sleep .025; done
    xdotool windowmove "$pad" 510 10 windowfocus "$window"
    xwininfo -id "$window" | grep -E "Visual|Depth|Map State"
    if [ "$mode" = uart ]; then args=(--uart "$(sed -n 's/^sim=//p' "$dir/sim.log")")
    else args=(--udp 127.0.0.1 --port "$port"); fi
    "$bin/stream/h1_stream" --window "$window" "${args[@]}" --keys --trace "$dir/capture.csv" >"$dir/pc.log" &
    host=$!
    sleep .4
    for key in q Down z; do
        xdotool keydown --window "$pad" "$key"
        sleep .12
        xdotool keyup --window "$pad" "$key"
        sleep .15
    done
    kill -TERM "$host"; wait "$host"
    kill -TERM "$sim"; wait "$sim"
    kill -TERM "$game"; wait "$game"
    trap - EXIT
    unset sim host
    cat "$dir/pc.log" "$dir/sim.log"
    test -s "$dir/hos0a.sav"
    test -s "$dir/view.bmp"
    awk -F, 'NR>1 && $8 && $9>0 && $7=="" { ok++ } END { exit !(ok>1) }' "$dir/capture.csv"
    echo "PASS $mode: simulated handheld -> PC window -> R1 game save and streamed capture"
done
