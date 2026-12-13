#pragma once
#include <cstdint>
namespace hos {
// Absolute deadlines with fractional carry. A long pause must not cause a burst of ticks.
class Pacer {
    uint64_t deadline;
    unsigned fraction = 0;
    bool lastFc = false;

  public:
    explicit Pacer(uint64_t now) : deadline(now) {}
    unsigned next(uint64_t now, bool fc) {
        // Mean rendered NTSC frame = (341*262 - 0.5) dots, 3 dots/CPU cycle.
        constexpr uint64_t Numerator = 178683ull * 1000000;
        constexpr unsigned Denominator = 6 * 1789773;
        if (lastFc != fc) {
            fraction = 0;
            lastFc = fc;
        }
        deadline += fc ? Numerator / Denominator : 1000000 / 60;
        fraction += fc ? Numerator % Denominator : 1000000 % 60;
        unsigned base = fc ? Denominator : 60;
        if (fraction >= base) {
            fraction -= base;
            ++deadline;
        }
        if (deadline <= now) {
            if (now - deadline >= 16666)
                deadline = now;
            return 0;
        }
        return unsigned(deadline - now);
    }
};
} // namespace hos
