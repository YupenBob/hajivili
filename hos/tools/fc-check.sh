#!/usr/bin/env bash
# HajiVILI-H1 · FC R1.1 · software-only · NOT FOR FABRICATION
# Run from the repository root. Only the generated probes are used.
set -eo pipefail
mkdir -p hos/build/tmp
export TMPDIR="$PWD/hos/build/tmp" PYTHONDONTWRITEBYTECODE=1
trap 'status=$?; date -u; echo "exit=$status"' EXIT
echo "HajiVILI-H1 software-only NOT FOR FABRICATION"
date -u
git rev-parse HEAD
git branch --show-current
case "$1" in
    release|san)
        dir="hos/build/$1"
        set -x
        uname -sm
        cc --version
        pkg-config --modversion sdl2
        python3 -c 'import serial; print("pyserial", serial.__version__)'
        if [[ "$1" = san ]]; then
            flags="-O1 -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie"
            export ASAN_OPTIONS=detect_leaks=1:halt_on_error=1
            export UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1
            cmake -S hos -B "$dir" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
                -DCMAKE_C_FLAGS="$flags" -DCMAKE_CXX_FLAGS="$flags" -DCMAKE_EXE_LINKER_FLAGS=-no-pie
        else
            cmake -S hos -B "$dir" -G Ninja -DCMAKE_BUILD_TYPE=Release
        fi
        cmake --build "$dir" -j4
        ctest --test-dir "$dir" --output-on-failure -j2
        sha256sum "$dir"/fc-roms/*.nes
        ;;
    bench)
        set -x
        dir=hos/build/release
        "$dir/fc_upload_tests"
        python3 -B hos/tests/fc_pty.py "$dir/fc_upload_tests" "$dir/fc-roms/mmc3-split.nes"
        "$dir/fc_bus"
        "$dir/fc_tests" "$dir/fc-roms"
        export SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=dummy
        for slot in 1 2 3 4; do
            "$dir/hos" --game 5 --frames 120 --scale 1 --saves "$dir/saves" --slot "$slot" \
                --rom1 "$dir/fc-roms/nrom-scroll.nes" --rom2 "$dir/fc-roms/mmc3-split.nes" \
                --rom3 "$dir/fc-roms/nrom-grid.nes" --rom4 "$dir/fc-roms/cnrom-banks.nes"
        done
        head -c 512 "$dir/fc-roms/mmc3-split.nes" > "$dir/truncated.nes"
        status=0
        "$dir/hos" --game 5 --frames 2 --saves "$dir/saves" --rom "$dir/truncated.nes" || status=$?
        test "$status" = 2
        ;;
    target)
        . "${IDF_PATH:?Set IDF_PATH to the ESP-IDF installation}/export.sh"
        cd hos/target
        set -x
        idf.py --version
        idf.py build
        idf.py size
        xtensa-esp32-elf-gdb -nx -batch -ex 'p sizeof(agnes_t)' -ex 'p sizeof(hos::Renderer)' \
            -ex 'p sizeof(hos::View)' \
            -ex 'p sizeof(hos::Game)' -ex 'p sizeof(hos::Settings)' build/hos.elf
        xtensa-esp32-elf-nm -C -S --radix=d build/hos.elf |
            grep -E 'hos::\(anonymous namespace\)::(receiver|indexed|images|pending|flash)$'
        grep -E 'CONFIG_(HOS_|ESP_CONSOLE_UART|FREERTOS_HZ|FREERTOS_UNICORE|ESPTOOLPY_FLASHSIZE|SPIRAM[ =])' sdkconfig
        grep -q '^CONFIG_HOS_UPLOAD=y' sdkconfig
        cat partitions.csv
        stat -c '%n %s bytes' build/hos.bin
        sha256sum build/hos.bin
        ;;
    *) echo "usage: bash hos/tools/fc-check.sh release|san|bench|target"; exit 2 ;;
esac
