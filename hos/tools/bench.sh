#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo 'HOS R1 / host only / NOT FOR FABRICATION'
date -u
uname -sm
c++ --version | head -1
pkg-config --modversion sdl2
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software
build/hos_tests build/probe.nes
build/hos_tests
build/hos_replay build/captures
build/hos_pad build/captures
for id in 0 1 2 3 4 5; do
    echo "scene_input=$id scale=1 no live input"
    /usr/bin/time -f 'maxrss_kib=%M' build/hos --scale 1 --saves build/saves --game "$id" --frames 300 --rom build/probe.nes
done
unset SDL_VIDEODRIVER
xvfb-run -a bash tools/keyboard.sh
