#pragma once
#include <cstddef>
#include <cstdint>
namespace hos {
constexpr int W = 480, H = 320, Stripe = 16, Rate = 24000;
using Pixel = uint16_t;
enum Key : unsigned {
    Up = 1,
    Right = 2,
    Down = 4,
    Left = 8,
    X = 16,
    A = 32,
    B = 64,
    Y = 128,
    L3 = 256,
    R3 = 512,
    Menu = 1024
};
struct Raw {
    unsigned keys{};
    int16_t axis[4]{};
}; // signed, full range
struct Rom {
    const uint8_t *bytes{};
    size_t size{};
    bool invalid = false; // present, but unreadable or malformed
};
enum class Led { Ready, Playing, Alert };
struct Hal {
    virtual ~Hal() = default;
    virtual uint64_t micros() = 0;
    virtual Raw sample() = 0;
    virtual void status(Led) = 0;
    virtual void tone(int hz, int ms) = 0;
    virtual void pcm(const int16_t *, size_t) = 0;
    virtual bool put(const char *key, const void *, size_t) = 0;
    virtual bool get(const char *key, void *, size_t) = 0;
    virtual Rom rom(int slot) = 0;                                   // valid until next rom() or shutdown
    virtual Pixel *acquire() = 0;                                    // W x Stripe, may wait for DMA
    virtual void submit(int x, int y, int width, Pixel *stripe) = 0; // original stride W
    virtual void present() = 0;
};
} // namespace hos
