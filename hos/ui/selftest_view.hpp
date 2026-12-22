#pragma once
#include "hal/hal.hpp"
namespace hos {
// Platform-independent layout for the ESP32 driver bring-up firmware. The
// target entry fills live values; host tests render the same pages to BMP.
struct SelftestInfo {
    int page{};
    const char *version{};
    const char *build{};
    uint32_t flashBytes{};
    uint32_t heapFree{};
    uint32_t heapMin{};
    uint32_t heapLargest{};
    int lcdMhz{};
    uint8_t madctl{};
    bool invert{};
    bool fullInit{};
    bool pcfScan{};
    bool pcfLow{true};
    int pcfAddress{-1};
    uint8_t pcfRaw{};
    bool pcfRawOk{};
    int switchLevel[2]{};
    bool switchLow{true};
    int axisRaw[4]{};
    bool axisOk[4]{};
    int axisFlip{};
    bool ledsEnabled{};
    int ledState{}; // bit 0 red, bit 1 yellow, bit 2 green
    bool buzzerEnabled{};
    bool buzzerActive{};
    bool bootControl{};
};
constexpr int kSelftestPages = 6;
void renderSelftest(Hal &hal, const SelftestInfo &info);
} // namespace hos
