#pragma once
#include "nes/cartridge.h"
#include "nes/identity.h"
#include <algorithm>

namespace hos::nes {
// Adapter for a framed serial source. read returns bytes received (zero means EOF/timeout).
// write stages chunks in an inactive slot. Caller publishes only on success.
// The header is the final write, after all data and the transport CRC have been checked.
template <typename Read, typename Write>
bool receiveRom(size_t size, size_t capacity, uint32_t expected, Read read, Write write) {
    if (size < 16 || size > capacity)
        return false;
    auto exact = [&](uint8_t *dst, size_t n) {
        while (n) {
            size_t got = read(dst, n);
            if (!got || got > n)
                return false;
            dst += got;
            n -= got;
        }
        return true;
    };
    uint8_t header[16], chunk[512];
    hos_cart cart{};
    if (!exact(header, sizeof header) || cart_header(header, sizeof header, &cart) != CART_OK ||
        size != cart.size)
        return false;
    uint32_t crc = hos_crc_update(~0u, header, sizeof header);
    for (size_t pos = sizeof header; pos < size;) {
        size_t n = std::min(sizeof chunk, size - pos);
        if (!exact(chunk, n) || !write(pos, chunk, n))
            return false;
        crc = hos_crc_update(crc, chunk, n);
        pos += n;
    }
    return ~crc == expected && write(0, header, sizeof header);
}
} // namespace hos::nes
