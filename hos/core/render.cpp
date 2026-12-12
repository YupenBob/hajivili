#include "core/runtime.hpp"
#include "nes/nes.hpp"
#include <cstring>
#ifdef ESP_PLATFORM
#include "esp_rom_crc.h"
#endif
namespace hos {
static uint32_t hashTile(const Pixel *src) {
    uint32_t h = 0;
    for (int j = 0; j < Stripe; j++, src += W) {
#ifdef ESP_PLATFORM
        h = esp_rom_crc32_le(h, reinterpret_cast<const uint8_t *>(src), 120);
#else
        for (int i = 0; i < 60; i += 2) {
            uint32_t word;
            std::memcpy(&word, src + i, 4);
            h = (h ^ word) * 16777619u;
        }
#endif
    }
    return h;
}
unsigned Renderer::render(Hal &hal, const View &s) {
    unsigned pixels = 0;
    for (int y = 0; y < H; y += Stripe) {
        Canvas v{hal.acquire(), y};
        if (s.scene == Play) {
            if (s.game.title == FC)
                nes::draw(v, s.screen);
            else
                drawGame(v, s.game);
        } else
            drawUI(v, s);
        int l = 8, r = -1;
        for (int i = 0; i < 8; i++) {
            auto &old = hashes[y / Stripe][i];
            auto h = hashTile(v.p + i * 60);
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
