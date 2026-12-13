#pragma once
#include "stream/wire.hpp"
#include <vector>
namespace hos::stream {
using Screen = std::array<Pixel, W * H>;
struct Encoded {
    std::vector<Packet> packets;
    unsigned pixels = 0, bytes = 0;
};
Encoded encode(const Screen &now, const Screen *base, uint32_t session, uint32_t seq, bool small,
               unsigned windowCost = 640);
} // namespace hos::stream
