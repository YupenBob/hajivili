#pragma once
#include "hal/hal.hpp"
namespace hos {
struct Settings {
    uint8_t sound = 1, swap = 0, zone = 30, reserved = 0;
    int16_t center[4]{};
};
struct Keys {
    unsigned down = 0, hit = 0, repeat = 0;
};
class Input {
    unsigned prev = 0, down = 0, stable = 0, latched = 0, sticks = 0;
    uint8_t held[4]{};

  public:
    unsigned poll(Raw r, const Settings &s) {
        for (int i = 0; i < 4; i++) {
            int v = r.axis[i] - s.center[i];
            unsigned minus = 1u << (2 * i), plus = minus * 2;
            int limit = s.zone * 327;
            if (v < -(limit - ((sticks & minus) ? 2500 : 0)))
                sticks |= minus;
            else
                sticks &= ~minus;
            if (v > limit - ((sticks & plus) ? 2500 : 0))
                sticks |= plus;
            else
                sticks &= ~plus;
        }
        unsigned k = r.keys;
        if (sticks & 0x11)
            k |= Left;
        if (sticks & 0x22)
            k |= Right;
        if (sticks & 0x44)
            k |= Up;
        if (sticks & 0x88)
            k |= Down;

        if (k & (L3 | R3))
            k |= Menu;
        unsigned changed = (k ^ stable) & ~(prev ^ k);
        stable ^= changed;
        auto mapped = [&](unsigned bits) {
            if (s.swap && !!(bits & A) != !!(bits & B))
                bits ^= A | B;
            return bits;
        };
        down = mapped(stable);
        auto pressed = mapped(changed & stable);
        latched |= pressed;
        prev = k;
        return pressed;
    }
    Keys read() {
        Keys k{down, latched, latched};
        latched = 0;
        for (int i = 0; i < 4; i++) {
            if (!(stable & (1u << i)))
                held[i] = 0;
            else if (++held[i] == 16) {
                held[i] = 11;
                k.repeat |= 1u << i;
            }
        }
        return k;
    }
};
} // namespace hos
