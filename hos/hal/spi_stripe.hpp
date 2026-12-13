#pragma once
#include "hal/hal.hpp"
#include <cstring>

namespace hos {
// On little-endian ESP32, pack just the submitted rectangle in place for SPI DMA.
// Destination never overtakes the source. Load both RGB565 pixels before writing.
inline void packForSpi(Pixel *stripe, int x, int width) {
    auto dst = stripe;
    for (int y = 0; y < Stripe; ++y) {
        const Pixel *src = stripe + y * W + x;
        int i = 0;
        for (; i + 1 < width; i += 2) {
            uint32_t pair;
            std::memcpy(&pair, src + i, sizeof pair);
            pair = ((pair & 0x00ff00ffu) << 8) | ((pair & 0xff00ff00u) >> 8);
            std::memcpy(dst, &pair, sizeof pair);
            dst += 2;
        }
        if (i < width)
            *dst++ = __builtin_bswap16(src[i]);
    }
}
} // namespace hos
