#include "core/runtime.hpp"
#include "nes/nes.hpp"
#include "tests/bench_hal.hpp"
#include "third_party/agnes/agnes.h"
#include <cstdio>
#include <filesystem>
#include <fstream>
using namespace hos;
namespace {
Keys action(int id, int i) {
    if (id == Star) {
        unsigned jump = i == 17 || i == 38 || i == 108 || i == 137 || i == 168 ? A : 0u;
        return {Right | B | jump, jump, jump};
    }
    if (id == Race)
        return {unsigned(A) | (i % 96 < 24 ? Right : i % 96 < 72 ? Left : Right), 0, 0};
    if (id == Snake) {
        unsigned turn = (i / 24) % 4;
        unsigned key = i % 24 == 0 ? 1u << ((turn + 1) % 4) : 0;
        return {A | key, key, key};
    }
    if (id == Blocks) {
        unsigned button = i % 10 == 0 ? ((i / 10) % 3 == 0 ? A : (i < 100 ? Right : Down)) : 0u;
        return {button, button, button};
    }
    return {i % 32 < 16 ? A : 0u, 0, 0};
}
void capture(const std::filesystem::path &path, const Bench &hal) {
    std::ofstream file(path, std::ios::binary);
    file << "P6\n480 320\n255\n";
    for (auto c : hal.frame) {
        file.put(((c >> 11) & 31) * 255 / 31);
        file.put(((c >> 5) & 63) * 255 / 63);
        file.put((c & 31) * 255 / 31);
    }
    if (!file)
        throw std::runtime_error("capture failed");
}
} // namespace
int main(int argc, char **argv) {
    if (argc != 2)
        return 1;
    std::filesystem::path dir = argv[1];
    std::filesystem::create_directories(dir);
    std::printf("host sizeof Game=%zu View=%zu Renderer=%zu Settings=%zu agnes_state=%zu\n", sizeof(Game),
                sizeof(View), sizeof(Renderer), sizeof(Settings), agnes_state_size());
    for (int id = 0; id < Count; id++) {
        Bench hw, reference;
        Renderer renderer;
        Runtime rt(hw);
        rt.view.selection = id;
        rt.tick({A, A, A});
        if (id == FC)
            rt.tick({A, A, A});
        int frames = 0;
        uint64_t total = 0, transfer = 0;
        for (int i = 0; i < 200; i++) {
            auto t = hw.micros();
            rt.tick(action(id, i));
            if (rt.view.scene != Play)
                break;
            transfer += renderer.render(hw, rt.view) * 2;
            total += hw.micros() - t;
            Renderer fresh;
            fresh.render(reference, rt.view);
            if (reference.frame != hw.frame) {
                std::fprintf(stderr, "render mismatch id=%d tick=%d\n", id, i);
                return 2;
            }
            ++frames;
            if (i == (id == Snake ? 77 : id == Blocks ? 51 : 47))
                capture(dir / ("replay" + std::to_string(id + 1) + ".ppm"), hw);
        }
        if (frames != 200)
            return 3;
        std::printf("active game=%d matched_full_render=%d update_render_us=%llu RGB565_bytes=%llu\n",
                    id + 1, frames, (unsigned long long)total, (unsigned long long)transfer);
    }
}
