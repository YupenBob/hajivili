#include "nes/nes.hpp"
#include "core/store.hpp"
#include "nes/apu.h"
#include "third_party/agnes/agnes.h"
#include <cstring>
namespace hos::nes {
namespace {
agnes_t *machine = nullptr;
uint32_t digest = 0;
constexpr auto scaleX = []() {
    struct Map {
        uint8_t index[W];
    } map{};
    for (int i = 0; i < W; i++)
        map.index[i] = i * 256 / W;
    return map;
}();
constexpr size_t offset = 8;
bool codec(uint8_t *payload, bool writing) {
    auto state = reinterpret_cast<agnes_state_t *>(payload + offset);
    if (writing) {
        std::memset(payload, 0, offset);
        std::memcpy(payload, &digest, sizeof digest);
        agnes_dump_state(machine, state);
        return true;
    }
    return !std::memcmp(payload, &digest, sizeof digest) && agnes_restore_state(machine, state);
}
bool snapshot(Hal &hal, int slot, bool writing) {
    return machine && transferSave(hal, slot + 10, offset + agnes_state_size(), writing, codec);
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
bool start(Rom rom) {
    stop();
    auto b = rom.bytes;
    if (!b || rom.size < 16 || std::memcmp(b, "NES\x1a", 4) || !b[4] || (b[7] & 0x0f) || (b[6] & 4))
        return false;
    int mapper = (b[6] >> 4) | (b[7] & 0xf0);
    if (mapper > 4 || ((mapper == 0 || mapper == 3) && b[4] > 2) || (mapper == 0 && b[5] > 1) ||
        (mapper == 3 && !b[5]) || (mapper == 2 && b[5]))
        return false;
    size_t n = 16 + b[4] * 16384 + b[5] * 8192;
    if (n > rom.size)
        return false;
    machine = agnes_make();
    if (!machine || !agnes_load_ines_data(machine, const_cast<uint8_t *>(b), n)) {
        stop();
        return false;
    }
    digest = crc(b, n);
    return true;
}
bool frame(unsigned k, Hal &hal, bool sound) {
    agnes_input_t pad{bool(k & A),  bool(k & B),    bool(k & Y),    bool(k & X),
                      bool(k & Up), bool(k & Down), bool(k & Left), bool(k & Right)};
    if (!machine)
        return false;
    agnes_set_input(machine, &pad, nullptr);
    if (!agnes_next_frame(machine))
        return false;
    int16_t samples[512];
    unsigned n = apu_drain(samples);
    if (sound && n)
        hal.pcm(samples, n);
    return true;
}
const uint8_t *pixels() {
    return machine ? agnes_indices(machine) : nullptr;
}
void draw(Canvas &v, const uint8_t *src) {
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
            std::memcpy(row, row - W, W * sizeof(Pixel));
            continue;
        }
        auto line = src + (y * 3 / 4) * 256;
        for (int x = 0; x < W; x++)
            row[x] = lut.values[line[scaleX.index[x]] & 63];
    }
}
} // namespace hos::nes
