#include "core/pacing.hpp"
#include "core/runtime.hpp"
#include "core/store.hpp"
#include "hal/spi_stripe.hpp"
#include "nes/apu.h"
#include "nes/nes.hpp"
#include "nes/stream.hpp"
#include "tests/bench_hal.hpp"
#include "tests/fc_roms.hpp"
#include "third_party/agnes/agnes.h"
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <memory>
#include <thread>

using namespace hos;
using namespace fc_test;
#define CHECK(x)                                                                                         \
    do {                                                                                                 \
        if (!(x)) {                                                                                      \
            std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #x);                                 \
            std::exit(1);                                                                                \
        }                                                                                                \
    } while (0)

namespace {
struct Monitor : Bench {
    std::vector<int16_t> pcmData;
    unsigned acquisitions = 0, runs = 0;
    Pixel *acquire() override {
        ++acquisitions;
        return Bench::acquire();
    }
    void submit(int x, int y, int w, Pixel *p) override {
        ++runs;
        CHECK(x >= 0 && x + w <= W && y >= 0 && y + Stripe <= H && w > 0);
        Bench::submit(x, y, w, p);
    }
    void pcm(const int16_t *data, size_t n) override {
        CHECK(n >= 350 && n <= 401);
        pcmData.insert(pcmData.end(), data, data + n);
    }
};

void run(int profile, const Image &image) {
    std::unique_ptr<agnes_t, decltype(&agnes_destroy)> core(agnes_make(), agnes_destroy);
    auto a = core.get();
    CHECK(a && agnes_load_ines_data(a, image.data(), image.size()));
    unsigned checks = 0;
    for (int i = 0; i < 64; ++i) {
        agnes_input_t pad{};
        pad.a = i & 1;
        agnes_set_input(a, &pad, nullptr);
        CHECK(agnes_next_frame(a));
        CHECK(apu_drain(nullptr) >= 350);
        if (i < 6)
            continue;
        auto mem = [&](int z) { return agnes_ram(a, z); };
        auto pixel = [&](int x, int y) { return agnes_indices(a)[y * 256 + x]; };
        CHECK(mem(3) == pad.a);
        CHECK(mem(0) == i - 2);
        switch (profile) {
        case Scroll:
            CHECK(mem(4) == mem(0) && (mem(2) & 64));
            CHECK(pixel(0, 10) == 0x16 && pixel(1, 10) == 1);
            CHECK(pixel(0, 150) == (mem(0) & 1 ? 1 : 0x16));
            break;
        case Split:
            CHECK(mem(5) == 0x5a && mem(1) == mem(0));
            for (int y = 0; y < 240; ++y) {
                if (y < 94 || y >= 98)
                    CHECK(pixel(192, y) == (y < 94 ? 0x16 : 0x2a));
            }
            break;
        case DoubleSplit: {
            CHECK(mem(5) == 0x5a && mem(1) == 2 * mem(0));
            int changes = 0;
            for (int y = 1; y < 240; ++y) {
                if (pixel(192, y) == pixel(192, y - 1))
                    continue;
                if (i == 6)
                    std::printf("MMC3 stress band y=%d color=%02x\n", y, pixel(192, y));
                CHECK(pixel(192, y) == (changes ? 0x16 : 0x2a));
                CHECK(changes ? (y >= 158 && y <= 162) : (y >= 94 && y <= 98));
                ++changes;
            }
            CHECK(changes == 2 && pixel(192, 0) == 0x16);
            break;
        }
        case Grid:
            CHECK((mem(2) & 0x60) == 0x60);
            CHECK(pixel(pad.a ? 40 : 32, 48) == 0x27);
            CHECK(pixel(pad.a ? 40 : 32, 63) == 0x27);
            CHECK(pixel(pad.a ? 32 : 40, 48) != 0x27);
            CHECK(pixel(192, 48) != 0x27);
            break;
        case Direct:
        case Conflict:
        case Banks:
            constexpr uint8_t colors[] = {1, 0x16, 0x2a, 0x30};
            CHECK(mem(5) == (profile == Direct ? 0x93 : 0x92));
            CHECK(pixel(0, 0) == colors[mem(0) & 3] && pixel(255, 239) == colors[mem(0) & 3]);
            break;
        }
        ++checks;
    }
    std::printf("PASS ROM %s frames=64 checked=%u nmi=%d irq=%d hits=%d status=%02x\n", names[profile],
                checks, agnes_ram(a, 0), agnes_ram(a, 1), agnes_ram(a, 4), agnes_ram(a, 2));
}

void replay(int profile, Monitor &hw, const char *label) {
    CHECK(nes::start(hw.rom(profile)));
    for (int i = 0; i < 12; i++)
        CHECK(nes::frame(0, hw, false));
    CHECK(!nes::save(hw, -1) && !nes::load(hw, 4));
    CHECK(nes::save(hw, profile));
    auto sequence = [&]() {
        hw.pcmData.clear();
        Image pixels;
        for (int j = 0; j < 12; j++) {
            CHECK(nes::frame((j & 1) ? A : 0u, hw, true));
            pixels.insert(pixels.end(), nes::pixels(), nes::pixels() + nes::Screen);
        }
        return pixels;
    };
    auto saved = sequence();
    auto audio = hw.pcmData;
    CHECK(*std::max_element(audio.begin(), audio.end()) > 100);
    CHECK(nes::save(hw, profile));
    auto &last = hw.store.at("hos" + std::to_string(10 + profile) + "b");
    last.back() ^= 1;
    nes::stop();
    CHECK(nes::start(hw.rom(profile)) && nes::load(hw, profile));
    CHECK(sequence() == saved && audio == hw.pcmData);
    CHECK(nes::load(hw, profile));
    hw.pcmData.clear();
    for (int j = 0; j < 12; j++) {
        bool video = j % 4 == 3;
        CHECK(nes::frame((j & 1) ? A : 0u, hw, true, video));
        if (video)
            CHECK(std::equal(nes::pixels(), nes::pixels() + nes::Screen, saved.data() + j * nes::Screen));
    }
    CHECK(audio == hw.pcmData);
    CHECK(!nes::load(hw, (profile + 1) % 4));
    hw.fail = true;
    CHECK(!nes::save(hw, profile));
    hw.fail = false;
    nes::stop();
    hw.image.back() ^= 1;
    CHECK(nes::start(hw.rom(profile)) && !nes::load(hw, profile));
    CHECK(nes::save(hw, profile));
    nes::stop();
    hw.image.back() ^= 1;
    CHECK(nes::start(hw.rom(profile)) && nes::load(hw, profile)); // valid but unrelated newer slot
    CHECK(sequence() == saved && audio == hw.pcmData);
    nes::stop();
    std::printf("PASS save %s 12 frames identical video+PCM (also with 3/4 video dropped), wrong ROM, "
                "rollback, failed write\n",
                label);
}

void checkFrame(const Monitor &h, const uint8_t *screen) {
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            auto c = agnes_palette(screen[(y * 240 / H) * 256 + x * 256 / W]);
            CHECK(h.frame[y * W + x] == rgb((c.r << 16) | (c.g << 8) | c.b));
        }
}

void bench(int profile, Monitor &hw) {
    Renderer r;
    View v;
    v.scene = Play;
    start(v.game, FC);
    CHECK(nes::start(hw.rom(profile)));
    uint64_t compute = 0, render = 0, bytes = 0;
    unsigned changed = 0;
    hw.runs = 0;
    hw.pcmData.clear();
    for (int i = 0; i < 180; ++i) {
        auto t = hw.micros();
        CHECK(nes::frame(i & 1 ? A : 0u, hw, true));
        v.screen = nes::pixels();
        auto t1 = hw.micros();
        unsigned n = r.render(hw, v);
        auto t2 = hw.micros();
        compute += t1 - t;
        render += t2 - t1;
        bytes += n * 2;
        changed += n > 0;
        checkFrame(hw, v.screen);
    }
    std::printf("BENCH host %s steps=180 matched=180 core_us=%llu draw_us=%llu changed=%u runs=%u "
                "RGB565_bytes=%llu\n",
                names[profile], (unsigned long long)compute, (unsigned long long)render, changed, hw.runs,
                (unsigned long long)bytes);
    nes::stop();
}

void pack() {
    std::array<Pixel, W * Stripe> input;
    for (size_t i = 0; i < input.size(); ++i)
        input[i] = i * 251;
    for (int x = 0; x < W; x += 30) {
        for (int w = 30; w <= W - x; w += 30) {
            auto stripe = input;
            packForSpi(stripe.data(), x, w);
            for (int y = 0; y < Stripe; ++y)
                for (int i = 0; i < w; ++i)
                    CHECK(stripe[y * w + i] == __builtin_bswap16(input[y * W + x + i]));
        }
    }
    puts("PASS SPI RGB565 packing, all 136 tile-aligned windows, in-place byte order and stride");
}

void dirty() {
    Monitor hw;
    Renderer r;
    Image img(nes::Screen, 1);
    View v;
    v.scene = Play;
    start(v.game, FC);
    v.screen = img.data();
    CHECK(r.render(hw, v) == W * H);
    hw.acquisitions = hw.runs = 0;
    CHECK(r.render(hw, v) == 0 && hw.acquisitions == 0);
    img[0] = img[255] = img.back() = 0x23;
    CHECK(r.render(hw, v) == 3 * 30 * 16 && hw.runs == 3 && hw.acquisitions == 3);
    checkFrame(hw, img.data());
    v.scene = Pause;
    CHECK(r.render(hw, v) == W * H);
    v.scene = Play;
    CHECK(r.render(hw, v) == W * H);
    checkFrame(hw, img.data());
    puts("PASS 480x320 edge pixels, disjoint runs, zero idle acquire, pause invalidation");
}

std::vector<int16_t> mixProbe(uint8_t channels) {
    auto image = generate(DoubleSplit, channels);
    Monitor hw;
    CHECK(nes::start({image.data(), image.size()}));
    for (int i = 0; i < 12; ++i)
        CHECK(nes::frame(0, hw, true, false));
    nes::stop();
    return hw.pcmData;
}
void fiveChannels() {
    auto full = mixProbe(31);
    for (unsigned i = 0; i < 5; ++i) {
        auto without = mixProbe(31 ^ (1 << i));
        CHECK(without.size() == full.size() || without.size() + 1 == full.size() ||
              full.size() + 1 == without.size());
        unsigned changed = 0;
        for (size_t j = 0; j < std::min(full.size(), without.size()); ++j)
            changed += full[j] != without[j];
        CHECK(changed > 500);
        std::printf("PASS five-channel PCM omitted=%u changed=%u samples=%zu\n", i, changed, full.size());
    }
}

void ownership() {
    Monitor hw;
    hw.image = generate(Grid);
    uint8_t buffer[nes::Screen];
    std::fill_n(buffer, nes::Screen, 0x77);
    CHECK(nes::useDisplayBuffer(&buffer));
    CHECK(nes::start(hw.rom(0)));
    CHECK(!nes::useDisplayBuffer(nullptr));
    CHECK(nes::pixels() == buffer);
    for (int i = 0; i < 8; ++i)
        CHECK(nes::frame(0, hw, false, false));
    CHECK(std::all_of(buffer, buffer + nes::Screen, [](uint8_t c) { return c == 0x77; }));
    CHECK(nes::frame(A, hw, false) && buffer[48 * 256 + 40] == 0x27);
    Image held(buffer, buffer + nes::Screen);
    CHECK(nes::save(hw, 0) && nes::frame(0, hw, false, false));
    CHECK(nes::load(hw, 0));
    nes::stop();
    CHECK(nes::start(hw.rom(0)));
    CHECK(std::equal(held.begin(), held.end(), buffer));
    nes::stop();
    CHECK(nes::useDisplayBuffer(nullptr));
    puts("PASS display ownership across boot, skipped frames, snapshot, destroy and restart");
}

void latency() {
    uint64_t t = 0;
    Pacer pacer(t);
    for (int i = 0; i < 600; ++i)
        t += pacer.next(t, false);
    CHECK(t == 10000000);
    for (int i = 0; i < 6000; ++i)
        t += pacer.next(t, true);
    CHECK(t == 10000000 + 6000ull * 178683 * 1000000 / (6 * 1789773));
    t += 1000000;
    CHECK(pacer.next(t, true) == 0 && pacer.next(t, true) >= 16600);
    Input pad;
    Raw axis{};
    axis.axis[0] = 20000;
    CHECK(!pad.poll(axis, {}) && pad.poll(axis, {}) == Right && pad.read().hit == Right);
    CHECK(!pad.poll({}, {}) && !pad.poll({}, {}) && !pad.read().down);
    Monitor hw;
    hw.image = generate(Grid);
    Renderer render;
    View v;
    v.scene = Play;
    start(v.game, FC);
    CHECK(nes::start(hw.rom(0)));
    for (int i = 0; i < 10; ++i)
        CHECK(nes::frame(0, hw, false));
    v.screen = nes::pixels();
    render.render(hw, v);
    std::vector<unsigned> times;
    for (int i = 0; i < 100; ++i) {
        Raw raw{};
        raw.keys = i % 2 ? 0u : A;
        auto then = hw.micros();
        CHECK(!pad.poll(raw, {}));
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
        CHECK(pad.poll(raw, {}) == raw.keys);
        auto k = pad.read();
        CHECK(k.down == raw.keys && k.hit == raw.keys);
        auto old = hw.frame[64 * W + 75];
        CHECK(nes::frame(k.down | k.hit, hw, false));
        CHECK(render.render(hw, v) > 0);
        times.push_back(unsigned(hw.micros() - then));
        CHECK(hw.frame[64 * W + 75] != old && (v.screen[48 * 256 + 40] == 0x27) == bool(raw.keys));
    }
    nes::stop();
    std::sort(times.begin(), times.end());
    std::printf("BENCH host input 100 changes grid A, sample through 2ms sleep + immediate tick + memory "
                "present us p50=%u p95=%u max=%u\n",
                times[49], times[94], times[99]);
}

void loader() {
    auto image = generate(Banks);
    hos_cart info{};
    CHECK(cart_image(nullptr, 0, &info) == CART_HEADER);
    CHECK(cart_image(image.data(), 15, &info) == CART_HEADER);
    CHECK(cart_image(image.data(), image.size() - 1, &info) == CART_LENGTH);
    CHECK(cart_image(image.data(), image.size() + 1, &info) == CART_LENGTH);
    auto bad = [&](int index, int value, cart_error e) {
        auto copy = image;
        copy[index] = value;
        CHECK(cart_image(copy.data(), copy.size(), &info) == e);
        auto a = agnes_make();
        CHECK(a && !agnes_load_ines_data(a, copy.data(), copy.size()));
        agnes_destroy(a);
    };
    bad(0, 0, CART_HEADER);
    bad(4, 0, CART_BOARD);
    bad(4, 255, CART_BOARD);
    bad(5, 3, CART_BOARD);
    bad(6, 0x50, CART_BOARD);
    bad(6, 0x20, CART_BOARD);
    bad(6, 0x34, CART_LENGTH);
    bad(7, 0x10, CART_BOARD);
    bad(7, 1, CART_FORMAT);
    bad(8, 2, CART_MEMORY);
    bad(9, 1, CART_FORMAT);
    image[7] = 8;
    image[8] = 0x20;
    CHECK(cart_image(image.data(), image.size(), &info) == CART_OK && info.submapper == 2);
    bad(8, 0x30, CART_BOARD);
    bad(8, 1, CART_FORMAT);
    bad(9, 0x0f, CART_FORMAT);
    bad(9, 0x10, CART_FORMAT);
    bad(10, 0x77, CART_MEMORY);
    bad(11, 7, CART_MEMORY);
    bad(12, 1, CART_FORMAT);
    bad(14, 1, CART_FORMAT);
    bad(15, 2, CART_FORMAT);
    bad(6, 0x34, CART_MEMORY);
    auto stream = [&](size_t limit, size_t cap, bool fail, unsigned corrupt) {
        size_t pos = 0;
        Image dest(cap, 255);
        auto read = [&](uint8_t *p, size_t n) {
            n = std::min({size_t(31), n, limit - pos});
            std::copy_n(image.data() + pos, n, p);
            pos += n;
            return n;
        };
        auto write = [&](size_t offset, const uint8_t *p, size_t n) {
            CHECK(offset + n <= cap && n <= 512);
            if (fail && offset >= 512)
                return false;
            std::copy_n(p, n, dest.data() + offset);
            return true;
        };
        bool ok =
            nes::receiveRom(image.size(), cap, crc(image.data(), image.size()) ^ corrupt, read, write);
        if (ok)
            CHECK(image == dest);
        else
            CHECK(dest[0] == 255);
        return ok;
    };
    size_t n = image.size();
    CHECK(stream(n, n, false, 0));
    CHECK(!stream(n, n - 1, false, 0));
    CHECK(!stream(n - 1, n, false, 0));
    CHECK(!stream(n, n, true, 0));
    CHECK(!stream(n, n, false, 1));
    image[5] = 0;
    image.resize(16 + 32768);
    image[6] = 0x20;
    CHECK(cart_image(image.data(), image.size(), &info) == CART_MEMORY);
    image[11] = 7;
    CHECK(cart_image(image.data(), image.size(), &info) == CART_OK);
    puts("PASS iNES/NES2 bounds and fragmented input, timeout, capacity, sink error, bad CRC");
}
} // namespace

int main(int argc, char **argv) {
    CHECK(argc == 2);
    std::filesystem::path dir = argv[1];
    std::filesystem::create_directories(dir);
    loader();
    pack();
    dirty();
    ownership();
    latency();
    fiveChannels();
    for (int i = 0; i <= Conflict; ++i) {
        Monitor hw;
        hw.image = generate(i);
        std::ofstream out(dir / (std::string(names[i]) + ".nes"), std::ios::binary);
        out.write(reinterpret_cast<const char *>(hw.image.data()), hw.image.size());
        out.close();
        CHECK(out);
        run(i, hw.image);
        if (i <= Banks) {
            replay(i, hw, names[i]);
            bench(i, hw);
        } else if (i == DoubleSplit)
            replay(Split, hw, names[i]);
    }
}
