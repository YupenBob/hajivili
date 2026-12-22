#!/usr/bin/env bash
# Build only. Flashing is a separate, creator-run step; see hos/SELFTEST.md.
set -euo pipefail
cd "$(dirname "$0")/../target"
out="$PWD/build/selftest"
mkdir -p "$out"
idf.py -B "$out" -DSDKCONFIG="$out/sdkconfig" \
    -DSDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.selftest" \
    "${1:-build}"
if [ "${1:-build}" = build ]; then
    idf.py -B "$out" size
    grep -E '^CONFIG_(IDF_TARGET|HOS_SELFTEST|HOS_LCD_MHZ|HOS_LCD_FULL_INIT|HOS_MADCTL|HOS_INVERT|HOS_PCF|HOS_PCF_SCAN|HOS_SELFTEST_LEDS|HOS_SELFTEST_BUZZER|HOS_SELFTEST_BOOT|ESP_CONSOLE_UART_BAUDRATE)=' "$out/sdkconfig" || true
    sha256sum "$out/hos.bin"
fi
