#include "stream/wire.hpp"
#ifdef ESP_PLATFORM
#include "esp_rom_crc.h"
#endif
namespace hos::stream {
uint32_t checksum(const uint8_t *p, int n) {
#ifdef ESP_PLATFORM
    return esp_rom_crc32_le(0, p, n);
#else
    static constexpr auto table = [] {
        std::array<uint32_t, 256> a{};
        for (unsigned i = 0; i < a.size(); ++i) {
            uint32_t v = i;
            for (int j = 0; j < 8; ++j)
                v = (v >> 1) ^ (v & 1 ? 0xedb88320u : 0u);
            a[i] = v;
        }
        return a;
    }();
    uint32_t c = ~0u;
    while (n--)
        c = table[uint8_t(c ^ *p++)] ^ (c >> 8);
    return ~c;
#endif
}
void Packet::start(Kind k, uint32_t s, uint32_t f) {
    std::memset(b, 0, Header);
    b[0] = 'H';
    b[1] = '1';
    b[2] = 2;
    b[3] = k;
    put32(b + 4, s);
    put32(b + 8, f);
}
void Packet::finish(int n) {
    size = Header + n + 4;
    put32(b + Header + n, checksum(b, Header + n));
}
bool Packet::valid() const {
    return size >= Header + 4 && size <= Max && b[0] == 'H' && b[1] == '1' && b[2] == 2 && session() &&
           checksum(b, size - 4) == get32(b + size - 4);
}
void Packet::input(uint32_t s, uint32_t f, const Raw &r) {
    start(Pad, s, f);
    put16(b + Header, r.keys & 1023);
    for (int i = 0; i < 4; ++i)
        put16(b + Header + 2 + i * 2, r.axis[i]);
    finish(10);
}
bool Packet::readInput(Raw &r) const {
    if (!valid() || kind() != Pad || bytes() != 10 || get16(b + Header) > 1023)
        return false;
    r.keys = get16(b + Header);
    for (int i = 0; i < 4; ++i)
        r.axis[i] = int16_t(get16(b + Header + 2 + i * 2));
    return true;
}
int frame(const Packet &p, uint8_t *out) {
    int pos = 0, n = 1;
    for (int i = 0; i < p.size; ++i) {
        if (p.b[i])
            out[n++] = p.b[i];
        if (!p.b[i] || n - pos == 255) {
            out[pos] = n - pos;
            pos = n++;
        }
    }
    out[pos] = n - pos;
    out[n++] = 0;
    return n;
}
bool Parser::push(uint8_t c, Packet &p) {
    if (!c) {
        bool ok = !bad && !left && used;
        p.size = used;
        *this = {};
        return ok;
    }
    if (used >= Max && (left || zero))
        bad = true;
    if (bad)
        return false;
    if (left) {
        p.b[used++] = c;
        --left;
    } else {
        if (zero)
            p.b[used++] = 0;
        zero = c != 255;
        left = c - 1;
    }
    return false;
}
bool Receiver::decode(const Packet &p, Pixel *dst) {
    const auto *src = p.b + Header, *end = src + p.bytes();
    int width = p.width(), total = width * p.rows();
    bool runs = p.format() & 1, small = p.format() & 2;
    int step = small ? 1 : 2;
    auto pixel = [&]() {
        Pixel c = small ? expand(*src) : get16(src);
        src += step;
        return c;
    };
    Pixel *first = dst;
    bool vertical = p.format() & Vertical;
    int x = 0;
    while (total > 0) {
        if (src == end)
            return false;
        uint8_t token = runs ? *src++ : 0;
        int n = runs ? (token & 127) + 1 : total;
        bool repeat = token & 128;
        if (n > total || end - src < (repeat ? 1 : n) * step)
            return false;
        Pixel c = repeat ? pixel() : 0;
        total -= n;
        while (n--) {
            Pixel value = repeat ? c : pixel();
            if (vertical && dst != first)
                value ^= dst[x - W];
            dst[x++] = value;
            if (x == width && total + n) {
                x = 0;
                dst += W;
            }
        }
    }
    return src == end;
}
} // namespace hos::stream
