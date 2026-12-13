#include "core/runtime.hpp"
#include "nes/nes.hpp"
#include <cstring>
#ifdef ESP_PLATFORM
#include "esp_rom_crc.h"
#endif
namespace hos {
static uint32_t hashTile(const uint8_t *src, int rows, int bytes, int stride) {
    uint32_t h = 0;
    for (int j = 0; j < rows; j++) {
#ifdef ESP_PLATFORM
        h = esp_rom_crc32_le(h, src + j * stride, bytes);
#else
        for (int i = 0; i < bytes; i += 4) {
            uint32_t word;
            std::memcpy(&word, src + j * stride + i, 4);
            h = (h ^ word) * 16777619u;
        }
#endif
    }
    return h;
}
unsigned Renderer::render(Hal &hal, const View &s) {
    static_assert(W == 480 && H == 320 && Stripe == 16);
    unsigned pixels = 0;
    bool fc = s.scene == Play && s.game.title == FC;
    first |= fc != indexed;
    indexed = fc;
    for (int y = 0; y < H; y += Stripe) {
        // One 16x12 index tile maps exactly to 30x16 RGB565. Hash before acquiring
        // a DMA buffer, then scale only contiguous dirty runs. Never reuse submitted memory.
        if (fc) {
            int left = -1;
            for (int i = 0; i <= 16; ++i) {
                if (i < 16) {
                    auto &old = hashes[y / Stripe][i];
                    auto h = hashTile(s.screen + (y * 3 / 4) * 256 + i * 16, 12, 16, 256);
                    if (first || h != old) {
                        old = h;
                        if (left < 0)
                            left = i * 30;
                        continue;
                    }
                }
                if (left >= 0) {
                    int right = i * 30;
                    Canvas v{hal.acquire(), y};
                    nes::draw(v, s.screen, left, right);
                    hal.submit(left, y, right - left, v.p);
                    pixels += (right - left) * Stripe;
                    left = -1;
                }
            }
            continue;
        }
        Canvas v{hal.acquire(), y};
        if (s.scene == Play)
            drawGame(v, s.game);
        else
            drawUI(v, s);
        int l = 8, r = -1;
        for (int i = 0; i < 8; i++) {
            auto &old = hashes[y / Stripe][i];
            auto h = hashTile(reinterpret_cast<const uint8_t *>(v.p + i * 60), Stripe, 120, W * 2);
            if (first || old != h) {
                l = std::min(l, i);
                r = i;
                old = h;
            }
        }
        if (r >= l) {
            int width = (r - l + 1) * 60;
            hal.submit(l * 60, y, width, v.p);
            pixels += width * Stripe;
        }
    }
    first = false;
    hal.present();
    return pixels;
}
} // namespace hos
