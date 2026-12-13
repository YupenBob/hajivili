#include "core/runtime.hpp"
#include "host/desktop.hpp"
#include <chrono>
#include <cstdio>
#include <stdexcept>
using namespace hos;
int main(int argc, char **argv) try {
    auto t0 = std::chrono::steady_clock::now();
    std::array<std::string, 4> paths{};
    std::string dir, shot;
    bool realtime = false;
    int scale = 2, game = -1, limit = 0, slot = 1;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--realtime") {
            realtime = true;
            continue;
        }
        if (a == "--help") {
            std::puts("hos [--scale 1..4] [--saves DIR] [--rom FILE | --rom1..4 FILE] [--game 0..5] "
                      "[--slot 1..4] "
                      "[--frames N] [--realtime] [--shot FILE.bmp]");
            return 0;
        }
        if (++i >= argc)
            throw std::runtime_error("missing argument");
        if (a == "--saves")
            dir = argv[i];
        else if (a == "--rom")
            paths[0] = argv[i];
        else if (a.size() == 6 && a.substr(0, 5) == "--rom" && a[5] >= '1' && a[5] <= '4')
            paths[a[5] - '1'] = argv[i];
        else if (a == "--slot")
            slot = std::stoi(argv[i]);
        else if (a == "--scale")
            scale = std::stoi(argv[i]);
        else if (a == "--frames")
            limit = std::stoi(argv[i]);
        else if (a == "--shot")
            shot = argv[i];
        else if (a == "--game") {
            auto n = std::stoi(argv[i]);
            if (n < 0 || n > Count)
                throw std::runtime_error("invalid game");
            game = n - 1;
        } else
            throw std::runtime_error("unknown option");
    }
    if (scale < 1 || scale > 4 || game >= Count || game < -1 || limit < 0 || slot < 1 || slot > 4)
        throw std::runtime_error("option out of range");
    Desktop hw(dir, paths, scale);
    Runtime rt(hw);
    Renderer renderer;
    Input input;
    if (game >= 0) {
        rt.view.selection = game;
        rt.view.slot = slot - 1;
        rt.tick({A, A, A});
        if (game == FC)
            rt.tick({A, A, A});
    }
    uint64_t origin = hw.micros(), next = origin, frames = 0, skipped = 0, steps = 0, bytes = 0,
             first = 0;
    const uint64_t started = origin;
    uint64_t edge = 0, latency = 0, events = 0, maxLatency = 0, late = 0;
    unsigned previous = 0;
    realtime |= limit == 0;
    while (hw.events()) {
        Raw r = hw.sample();
        if (r.keys & ~previous)
            edge = hw.micros();
        previous = r.keys;
        input.poll(r, rt.view.prefs);
        auto now = hw.micros();
        if (now < next && realtime) {
            SDL_Delay(2);
            continue;
        }
        int catchup = 0;
        bool pressed = false;
        do {
            auto keys = input.read();
            pressed |= bool(keys.hit);
            rt.tick(keys);
            ++steps;
            next = origin + steps * 1000000 / 60;
        } while (realtime && next <= now && ++catchup < 4);
        if (realtime && next <= now) {
            late += now - next;
            origin += now - next;
            next = now;
        }
        bytes += renderer.render(hw, rt.view) * 2;
        if (pressed && edge) {
            auto duration = hw.micros() - edge;
            maxLatency = std::max(maxLatency, duration);
            latency += duration;
            events++;
            edge = 0;
        }
        if (!frames)
            first = std::chrono::duration_cast<std::chrono::microseconds>(
                        std::chrono::steady_clock::now() - t0)
                        .count();
        ++frames;
        skipped = steps - frames;
        if (limit && frames >= unsigned(limit))
            break;
    }
    auto total = hw.micros() - started;
    if (!shot.empty())
        hw.screenshot(shot.c_str());
    std::printf("SDL frames=%llu ticks=%llu skipped_present=%llu first_present_us=%llu elapsed_us=%llu "
                "RGB565_bytes=%llu scene=%d\n",
                (unsigned long long)frames, (unsigned long long)steps, (unsigned long long)skipped,
                (unsigned long long)first, (unsigned long long)total, (unsigned long long)bytes,
                int(rt.view.scene));
    std::printf("mode=%s clock_rebase_us=%llu sampled_edges=%llu mean_sample_to_present_us=%llu "
                "max_sample_to_present_us=%llu\n",
                realtime ? "paced" : "uncapped", (unsigned long long)late, (unsigned long long)events,
                (unsigned long long)(events ? latency / events : 0), (unsigned long long)maxLatency);
    return rt.view.scene == Error ? 2 : 0;
} catch (const std::exception &e) {
    std::fprintf(stderr, "HOS: %s\n", e.what());
    return 1;
}
