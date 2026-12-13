#include "nes/nes.hpp"
#include "core/store.hpp"
#include "nes/apu.h"
#include "nes/cartridge.h"
#include "third_party/agnes/agnes.h"
#include <cstdio>
#include <cstring>
namespace hos::nes {
namespace {
agnes_t *machine = nullptr;
uint32_t digest = 0;
uint8_t *displayBuffer = nullptr;
constexpr auto scaleX = []() {
    struct Map {
        uint8_t index[W];
    } map{};
    for (int i = 0; i < W; i++)
        map.index[i] = i * 256 / W;
    return map;
}();
constexpr uint32_t StateFormat = 0x33434648; // HFC3, local ABI
constexpr size_t offset = 8;
bool codec(uint8_t *payload, bool writing) {
    auto state = reinterpret_cast<agnes_state_t *>(payload + offset);
    if (writing) {
        std::memcpy(payload + 4, &StateFormat, 4);
        std::memcpy(payload, &digest, sizeof digest);
        agnes_dump_state(machine, state);
        return true;
    }
    return !std::memcmp(payload + 4, &StateFormat, 4) && !std::memcmp(payload, &digest, sizeof digest) &&
           agnes_restore_state(machine, state);
}
bool snapshot(Hal &hal, int slot, bool writing) {
    return machine && slot >= 0 && slot < 4 &&
           transferSave(hal, slot + 10, offset + agnes_state_size(), writing, codec);
}
} // namespace
bool save(Hal &h, int i) {
    return snapshot(h, i, true);
}
bool load(Hal &h, int i) {
    return snapshot(h, i, false);
}
void stop() {
    agnes_destroy(machine);
    machine = nullptr;
    apu_drain(nullptr);
}
bool useDisplayBuffer(uint8_t (*buffer)[Screen]) {
    if (machine)
        return false;
    displayBuffer = buffer ? *buffer : nullptr;
    return true;
}
bool start(Rom rom) {
    stop();
    hos_cart cart{};
    auto result = cart_image(rom.bytes, rom.size, &cart);
    if (result != CART_OK) {
        std::fprintf(stderr, "FC: %s\n", cart_reason(result));
        return false;
    }
    machine = displayBuffer ? agnes_make_headless() : agnes_make();
    if (!machine || !agnes_load_ines_data(machine, rom.bytes, rom.size)) {
        stop();
        return false;
    }
    digest = agnes_digest(machine);
    std::fprintf(stderr, "FC: mapper=%u sub=%u PRG16=%u CHR8=%u CRC32=%08lx\n", cart.mapper,
                 cart.submapper, cart.prg16, cart.chr8, (unsigned long)digest);
    return true;
}
bool frame(unsigned k, Hal &hal, bool sound, bool video) {
    agnes_input_t pad{bool(k & A),  bool(k & B),    bool(k & Y),    bool(k & X),
                      bool(k & Up), bool(k & Down), bool(k & Left), bool(k & Right)};
    if (!machine)
        return false;
    agnes_set_input(machine, &pad, nullptr);
    if (!(video ? (displayBuffer ? agnes_frame_to(machine, displayBuffer) : agnes_next_frame(machine))
                : agnes_skip_frame(machine)))
        return false;
    int16_t samples[512];
    unsigned n = apu_drain(samples);
    if (sound && n)
        hal.pcm(samples, n);
    return true;
}
const uint8_t *pixels() {
    return machine ? (displayBuffer ? displayBuffer : agnes_indices(machine)) : nullptr;
}
void draw(Canvas &v, const uint8_t *src, int left, int right) {
    static const auto lut = []() {
        struct Palette {
            Pixel values[64];
        } p{};
        for (int i = 0; i < 64; i++) {
            auto c = agnes_palette(i);
            p.values[i] = rgb((c.r << 16) | (c.g << 8) | c.b);
        }
        return p;
    }();
    for (int y = v.top; y < v.top + Stripe; y++) {
        auto row = v.row(y);
        if (y != v.top && y % 4 == 1) {
            std::memcpy(row + left, row - W + left, (right - left) * sizeof(Pixel));
            continue;
        }
        auto line = src + (y * 3 / 4) * 256;
        for (int x = left; x < right; x++)
            row[x] = lut.values[line[scaleX.index[x]] & 63];
    }
}
} // namespace hos::nes
