#pragma once
#include <stddef.h>
#include <stdint.h>

// CRC32 shared by journal records, in-memory images and chunked input.
static inline uint32_t hos_crc_update(uint32_t c, const void *buf, size_t size) {
    const uint8_t *p = (const uint8_t *)buf;
    while (size--) {
        c ^= *p++;
        for (int bit = 0; bit < 8; bit++)
            c = (c >> 1) ^ (0xedb88320u & -(c & 1));
    }
    return c;
}
static inline uint32_t hos_crc32(const void *buf, size_t size) {
    return ~hos_crc_update(~0u, buf, size);
}
