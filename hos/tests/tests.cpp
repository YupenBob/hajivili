#include "core/runtime.hpp"
#include "core/store.hpp"
#include "nes/nes.hpp"
#include "tests/bench_hal.hpp"
#include "third_party/agnes/agnes.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <queue>
#include <set>
using namespace hos;
#define CHECK(x)                                                                                         \
    do {                                                                                                 \
        if (!(x)) {                                                                                      \
            std::fprintf(stderr, "FAILED %s:%d %s\n", __FILE__, __LINE__, #x);                           \
            std::abort();                                                                                \
        }                                                                                                \
    } while (0)
namespace {
Keys tap(unsigned k) {
    return {k, k, k};
}
void controls() {
    Settings s;
    Input input;
    Raw r{A | Up};
    input.poll(r, s);
    CHECK(!input.read().hit);
    input.poll({}, s);
    CHECK(!input.read().down);
    input.poll(r, s);
    input.poll(r, s);
    input.poll({}, s);
    input.poll({}, s);
    auto shortTap = input.read();
    CHECK(shortTap.hit == (A | Up) && !shortTap.down);
    s.swap = 1;
    r.axis[2] = -15000;
    r.axis[3] = 13000;
    r.keys = A | L3;
    input.poll(r, s);
    input.poll(r, s);
    CHECK(input.read().down == (Left | Down | B | L3 | Menu));
    r.axis[2] = -8500;
    input.poll(r, s);
    input.poll(r, s);
    CHECK(input.read().down & Left);
    r.axis[2] = -5000;
    input.poll(r, s);
    input.poll(r, s);
    CHECK(!(input.read().down & Left));
    s.swap = 0;
    input.poll(r, s);
    input.poll(r, s);
    CHECK(!input.read().hit);
    s.center[3] = 13000;
    input.poll(r, s);
    input.poll(r, s);
    CHECK(!(input.read().down & Down));
    for (int i = 0; i < 11; i++) {
        Input one;
        Raw k{1u << i};
        one.poll(k, {});
        one.poll(k, {});
        CHECK(one.read().hit & (1u << i));
        CHECK(!one.read().hit);
    }
    std::puts("PASS debounce, short edges, AB mapping, two axes, calibration and hysteresis");
}
void storage() {
    Bench b;
    Game g;
    CHECK(crc("123456789", 9) == 0xcbf43926);
    {
        Runtime rt(b);
        auto &v = rt.view;
        CHECK(v.scene == Home);
        rt.tick(tap(Y));
        CHECK(v.scene == Options);
        rt.tick(tap(A));
        CHECK(!v.prefs.sound);
        rt.tick(tap(B));
        rt.tick(tap(Left));
        CHECK(v.focus == 1);
        rt.tick(tap(Down));
        rt.tick(tap(A));
        CHECK(v.scene == Play);
        rt.tick({Right, 0, 0});
        rt.tick(tap(Menu));
        CHECK(v.scene == Pause);
        g = v.game;
        rt.tick(tap(Down));
        rt.tick(tap(A));
        CHECK(v.saves == 1);
        rt.tick(tap(B));
        rt.tick({Right, 0, 0});
        rt.tick(tap(Menu));
        rt.tick(tap(Down));
        rt.tick(tap(A));
        CHECK(b.store.count("hos0b"));
        b.store["hos0b"].back() ^= 0x80;
    }
    Runtime rt(b);
    auto &v = rt.view;
    CHECK(!v.prefs.sound);
    rt.tick(tap(X));
    CHECK(v.scene == Saves);
    rt.tick(tap(A));
    CHECK(v.scene == Play && v.game.star.x == g.star.x);
    rt.tick(tap(Menu));
    rt.tick(tap(Down));
    b.fail = true;
    rt.tick(tap(A));
    CHECK(v.scene == Error);
    rt.tick(tap(B));
    CHECK(v.scene == Pause);
    rt.tick(tap(Down));
    rt.tick(tap(A));
    CHECK(v.game.star.x == 50);
    rt.tick(tap(Menu));
    rt.tick(tap(Up));
    rt.tick(tap(A));
    CHECK(v.scene == Home);
    rt.tick(tap(Up));
    rt.tick(tap(Left));
    rt.tick(tap(A));
    CHECK(v.scene == About);
    rt.tick(tap(B));
    CHECK(v.scene == Home);
    std::puts("PASS scene graph, settings reload, interrupted journal recovery, write failure, restart "
              "and exit");
}
void emulation() {
    Bench b;
    auto &rom = b.image;
    auto a = agnes_make();
    CHECK(a && agnes_load_ines_data(a, rom.data(), rom.size()));
    CHECK(agnes_next_frame(a));
    CHECK(agnes_ram(a, 2) == 0x3f);
    agnes_input_t pad{};
    pad.a = true;
    agnes_set_input(a, &pad, nullptr);
    CHECK(agnes_next_frame(a) && agnes_ram(a, 3) == 1);
    CHECK(agnes_next_frame(a));
    auto idx = agnes_indices(a);
    CHECK(std::count(idx, idx + nes::Screen, 0x29) > 3000);
    agnes_destroy(a);
    CHECK(!nes::start({rom.data(), rom.size() - 1}));
    auto valid = rom;
    for (int h : {0, 4, 7}) {
        rom[h] = h == 7 ? 4 : 0;
        CHECK(!nes::start(b.rom(0)));
        rom = valid;
    }
    for (int mapper : {0, 1, 2, 3, 4}) {
        rom = valid;
        rom[6] = mapper * 16;
        if (mapper == 2) {
            rom[5] = 0;
            rom.resize(16 + 16384);
        }
        CHECK(nes::start(b.rom(0)));
        for (int i = 0; i < 5; i++)
            CHECK(nes::frame(A, b, true));
        if (mapper != 2)
            CHECK(std::count(nes::pixels(), nes::pixels() + nes::Screen, 0x29) > 3000);
        CHECK(nes::save(b, 0));
        CHECK(nes::frame(0, b, false));
        CHECK(nes::load(b, 0));
        nes::stop();
    }
    CHECK(b.peak > 0 && b.samples > 9000);
    rom = valid;
    rom[55] ^= 1;
    CHECK(nes::start(b.rom(0)));
    CHECK(!nes::load(b, 0));
    nes::stop();
    // Mapper 3: select an all-zero second CHR bank before entering the same program.
    rom = valid;
    rom[6] = 0x30;
    rom[5] = 2;
    rom.resize(rom.size() + 8192);
    constexpr uint8_t switchBank[] = {0xa9, 1, 0x8d, 0x01, 0x81, 0x4c, 0x00, 0x80};
    std::copy(std::begin(switchBank), std::end(switchBank), rom.begin() + 16 + 0x100);
    rom[16 + 16384 - 3] = 0x81;
    CHECK(nes::start(b.rom(0)));
    for (int i = 0; i < 4; i++)
        CHECK(nes::frame(A, b, false));
    CHECK(std::count(nes::pixels(), nes::pixels() + nes::Screen, 1) == int(nes::Screen));
    nes::stop();
    rom = valid;
    Runtime rt(b);
    rt.tick(tap(Left));
    rt.tick(tap(A));
    CHECK(rt.view.scene == Library);
    rt.tick(tap(A));
    CHECK(rt.view.scene == Play);
    for (int i = 0; i < 5; i++)
        rt.tick({});
    rt.tick(tap(Menu));
    rt.tick(tap(Down));
    rt.tick(tap(A));
    rt.tick(tap(Down));
    rt.tick(tap(Down));
    rt.tick(tap(A));
    CHECK(rt.view.scene == Home);
    rt.tick(tap(A));
    rt.tick(tap(X));
    CHECK(rt.view.scene == Play);
    rt.tick({});
    CHECK(rt.view.screen != nullptr);
    rt.tick(tap(Menu));
    rt.tick(tap(Up));
    rt.tick(tap(A));
    rom[16] = 0x02; // unsupported opcode: return to launcher without aborting
    rt.tick(tap(A));
    rt.tick(tap(A));
    rt.tick({});
    CHECK(rt.view.scene == Error);
    rt.tick(tap(B));
    CHECK(rt.view.scene == Home);
    std::printf("PASS probe ADC=0x3f joypad=1 PPU, mapper 0-4 smoke, ROM-bound snapshot, samples=%zu "
                "peak=%d state=%zu\n",
                b.samples, b.peak, agnes_state_size());
}
void screens() {
    Bench a, b;
    for (int game = 0; game < Count; game++) {
        Renderer r, t;
        View v;
        v.scene = Play;
        start(v.game, game);
        if (game == FC) {
            CHECK(nes::start(a.rom(0)));
            for (int i = 0; i < 5; i++)
                CHECK(nes::frame(A, a, false));
            v.screen = nes::pixels();
        }
        a.poison = 0x1357;
        b.poison = 0x2468;
        CHECK(r.render(a, v) == W * H);
        CHECK(t.render(b, v) == W * H);
        CHECK(a.frame == b.frame);
        CHECK(!r.render(a, v));
        if (game == FC) {
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++) {
                    auto c = agnes_palette(v.screen[y * 240 / H * 256 + x * 256 / W]);
                    CHECK(a.frame[y * W + x] == rgb((c.r << 16) | (c.g << 8) | c.b));
                }
        }
        for (int y = 0; y < H; y++)
            CHECK(a.frame[y * W] && a.frame[y * W + W - 1]);
        for (int x = 0; x < W; x++)
            CHECK(a.frame[x] && a.frame[(H - 1) * W + x]);
        std::printf("PASS full overwrite game=%d pixels=%d frame_crc=%08x\n", game + 1, W * H,
                    crc(a.frame.data(), W * H * 2));
    }
    nes::stop();
    View v;
    v.scene = Play;
    start(v.game, Blocks);
    Renderer r;
    r.render(a, v);
    step(v.game, tap(Right));
    unsigned area = r.render(a, v);
    CHECK(area && area < W * H);
    Renderer fresh;
    fresh.render(b, v);
    CHECK(a.frame == b.frame);
    std::printf("PASS changed region %u / %d pixels, identical to full render\n", area, W * H);
}
void adventure() {
    Game g;
    start(g, Star);
    // 只用正常按键回放，保持向右冲刺，指定帧按下跳跃。
    constexpr int jumps[] = {17,  38,  108, 137, 168, 254, 282, 314, 391, 413, 445, 484,
                             508, 528, 620, 745, 768, 800, 850, 895, 954, 994, 1026};
    for (int i = 0; i < 1200 && g.result == Running; i++) {
        unsigned press = std::binary_search(std::begin(jumps), std::end(jumps), i) ? unsigned(A) : 0u;
        step(g, {Right | B | press, press, press});
    }
    CHECK(g.star.lives == 3);
    std::printf("star level=%d x=%d lives=%d ticks=%u score=%d\n", g.level, g.star.x, g.star.lives,
                g.ticks, g.score);
    CHECK(g.result == Won);
}
void race() {
    Game g;
    start(g, Race);
    for (int i = 0; i < 4000 && g.result == Running; i++) {
        auto m = g.car;
        int j = m.distance / 600 + 1;
        int target = ((j * 7 + j / 3 + g.level) % 3 - 1) * 78;
        int wanted = j % 4 == 0 ? target : (target == 0 ? -78 : 0);
        step(g, {A | (m.offset < wanted - 2 ? Right : m.offset > wanted + 2 ? Left : 0u), 0, 0});
    }
    CHECK(g.result == Won);
    std::printf("race won ticks=%u score=%d\n", g.ticks, g.score);
}
void worm() {
    Game g;
    start(g, Snake);
    int turns = 0;
    while (g.result == Running && turns++ < 1500) {
        const Worm &w = g.snake;
        struct Node {
            int pos, first;
        };
        std::queue<Node> q;
        q.push({w.body[0], -1});
        bool visited[384]{};
        for (int i = 0; i < w.length; i++)
            visited[w.body[i]] = true;
        for (int p = 0; p < 384; p++) {
            int x = p % 24, y = p / 24;
            if ((g.level >= 1 && (y == 4 || y == 12) && x >= 9 && x < 15) ||
                (g.level >= 2 && (x == 5 || x == 18) && y >= 6 && y <= 9))
                visited[p] = true;
        }
        int dir = -1;
        while (!q.empty()) {
            auto n = q.front();
            q.pop();
            if (n.pos == w.food) {
                dir = n.first;
                break;
            }
            constexpr int delta[] = {-24, 1, 24, -1};
            for (int d = 0; d < 4; d++) {
                if ((n.pos % 24 == 23 && d == 1) || (n.pos % 24 == 0 && d == 3))
                    continue;
                int next = n.pos + delta[d];
                if (next < 0 || next >= 384 || visited[next])
                    continue;
                visited[next] = true;
                q.push({next, n.first < 0 ? d : n.first});
            }
        }
        CHECK(dir >= 0);
        for (int j = 0; j < 4; j++)
            step(g, {A | 1u << dir, j ? 0u : 1u << dir, 0});
    }
    CHECK(g.result == Won);
    std::printf("snake won ticks=%u score=%d\n", g.ticks, g.score);
}
bool clearBoard(Game &g, int target, unsigned &budget, std::set<uint32_t> &visited) {
    if (g.level > target)
        return true;
    if (!budget || g.result != Running || !visited.insert(crc(g.puzzle.cells, 150)).second)
        return false;
    --budget;
    for (int i = 149; i >= 0; i--) {
        auto p = g.puzzle.cells;
        if (!p[i] || !((i >= 15 && p[i - 15] == p[i]) || (i % 15 && p[i - 1] == p[i])))
            continue;
        auto next = g;
        while (next.puzzle.x != i % 15)
            step(next, tap(Right));
        while (next.puzzle.y != i / 15)
            step(next, tap(Down));
        step(next, tap(A));
        if (clearBoard(next, target, budget, visited)) {
            g = next;
            return true;
        }
    }
    return false;
}
void puzzle() {
    Game g;
    start(g, Blocks);
    for (int i = 0; i < 3; i++) {
        std::set<uint32_t> visited;
        unsigned budget = 30000;
        CHECK(clearBoard(g, i, budget, visited));
    }
    CHECK(g.result == Won);
    std::printf("blocks won ticks=%u score=%d\n", g.ticks, g.score);
}
void stress() {
    Game g;
    unsigned seed = 1;
    for (int id = 0; id < FC; id++) {
        start(g, id);
        for (int i = 0; i < 50000; i++) {
            seed = seed * 1664525 + 1013904223;
            auto k = seed >> 24;
            step(g, {k, i % 4 ? 0 : k, i % 4 ? 0 : k});
            if (g.result != Running)
                start(g, id);
        }
    }
    std::puts("PASS 200000 randomized native ticks");
}
} // namespace
int main(int argc, char **argv) {
    std::setbuf(stdout, nullptr);
    if (argc == 2) {
        auto b = probe();
        std::ofstream out(argv[1], std::ios::binary);
        out.write((const char *)b.data(), b.size());
        return out ? 0 : 1;
    }
    controls();
    storage();
    emulation();
    screens();
    race();
    worm();
    adventure();
    puzzle();
    stress();
}
