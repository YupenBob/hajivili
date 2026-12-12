#pragma once
#include "hal/hal.hpp"
#include "tests/probe.hpp"
#include <array>
#include <chrono>
#include <cstring>
#include <map>
#include <string>
namespace hos {
struct Bench : Hal {
    Raw raw{};
    Led led = Led::Ready;
    bool fail = false;
    int notes = 0;
    size_t samples = 0;
    int peak = 0;
    Pixel poison = 0;
    std::map<std::string, std::vector<uint8_t>> store;
    std::vector<uint8_t> image = probe();
    std::array<Pixel, W * Stripe> stripe{};
    std::array<Pixel, W * H> frame{};
    uint64_t micros() override {
        return std::chrono::duration_cast<std::chrono::microseconds>(
                   std::chrono::steady_clock::now().time_since_epoch())
            .count();
    }
    Raw sample() override { return raw; }
    void status(Led l) override { led = l; }
    void tone(int, int) override { ++notes; }
    void pcm(const int16_t *p, size_t n) override {
        samples += n;
        for (size_t i = 0; i < n; i++)
            peak = std::max(peak, int(p[i]));
    }
    bool get(const char *k, void *p, size_t n) override {
        auto found = store.find(k);
        if (found == store.end() || found->second.size() != n)
            return false;
        std::memcpy(p, found->second.data(), n);
        return true;
    }
    bool put(const char *k, const void *p, size_t n) override {
        if (fail)
            return false;
        auto src = static_cast<const uint8_t *>(p);
        store[k].assign(src, src + n);
        return true;
    }
    Rom rom(int) override { return {image.data(), image.size()}; }
    Pixel *acquire() override {
        stripe.fill(poison);
        return stripe.data();
    }
    void submit(int x, int y, int w, Pixel *p) override {
        for (int i = 0; i < Stripe; i++)
            std::copy_n(p + W * i + x, w, frame.data() + (y + i) * W + x);
    }
    void present() override {}
};
} // namespace hos
