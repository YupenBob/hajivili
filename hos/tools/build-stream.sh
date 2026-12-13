#!/usr/bin/env bash
# 只编译。每种候选模式独立生成 sdkconfig，勿提交密钥、构建目录和二进制。
set -euo pipefail
cd "$(dirname "$0")/../target"
mode=${1:-uart}
defaults="sdkconfig.defaults;sdkconfig.stream"
case "$mode" in
    wifi) defaults+=";sdkconfig.wifi" ;;
    wifi-check) defaults+=";sdkconfig.wifi;sdkconfig.wifi-check" ;;
    uart) ;;
    *) echo "usage: $0 {uart|wifi|wifi-check} [menuconfig]" >&2; exit 2 ;;
esac
out="$PWD/build/$mode"
mkdir -p "$out"
idf.py -B "$out" -DSDKCONFIG="$out/sdkconfig" -DSDKCONFIG_DEFAULTS="$defaults" "${2:-build}"
if [ "${2:-build}" = build ]; then
    idf.py -B "$out" size
    grep -E '^CONFIG_(IDF_TARGET|HOS_STREAM|HOS_STREAM_WIFI|HOS_STREAM_BAUD|HOS_LCD_MHZ|HOS_PCF|ESP_CONSOLE_NONE|FREERTOS_HZ)=' "$out/sdkconfig"
    if [ "$mode" = wifi-check ]; then
        for symbol in esp_wifi_init esp_wifi_connect lwip_recvfrom lwip_sendto; do
            grep -E "^ +0x[0-9a-f]+ +$symbol$" "$out/hos.map"
        done
    fi
    sha256sum "$out/hos.bin"
fi
