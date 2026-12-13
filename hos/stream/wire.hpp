#pragma once
#include "hal/hal.hpp"
#include <array>
#include <cstring>

namespace hos::stream {
constexpr int Tile = 30, Cols = W / Tile, Tiles = Cols * (H / Stripe);
constexpr int Header = 24, Payload = 1024, Max = Header + Payload + 4;
constexpr int Framed = Max + Max / 254 + 2;
static_assert(W % Tile == 0 && H % Stripe == 0 && Tile * Stripe * 2 <= Payload);
enum Kind : uint8_t { Hello = 1, Video, Ping, Ack, Pad };
enum Format : uint8_t { Raw565, Runs565, Raw332, Runs332, Vertical = 4 };

inline unsigned get16(const uint8_t *p) {
    return p[0] | unsigned(p[1]) << 8;
}
inline uint32_t get32(const uint8_t *p) {
    return get16(p) | get16(p + 2) << 16;
}
inline void put16(uint8_t *p, unsigned n) {
    p[0] = n;
    p[1] = n >> 8;
}
inline void put32(uint8_t *p, uint32_t n) {
    put16(p, n);
    put16(p + 2, n >> 16);
}
inline bool newer(uint32_t a, uint32_t b) {
    return a != b && a - b < 0x80000000u;
}
uint32_t checksum(const uint8_t *, int);
struct Packet {
    uint8_t b[Max];
    int size;
    void start(Kind kind, uint32_t session, uint32_t seq);
    void finish(int bytes = 0);
    bool valid() const;
    Kind kind() const { return Kind(b[3]); }
    uint32_t session() const { return get32(b + 4); }
    uint32_t seq() const { return get32(b + 8); }
    unsigned index() const { return get16(b + 12); }
    unsigned count() const { return get16(b + 14); }
    unsigned x() const { return get16(b + 16); }
    unsigned y() const { return get16(b + 20); }
    unsigned width() const { return get16(b + 22); }
    unsigned rows() const { return b[18]; }
    bool complete() const { return kind() == Ack && b[18] == 1; }
    unsigned format() const { return b[19]; }
    int bytes() const { return size - Header - 4; }
    void input(uint32_t session, uint32_t seq, const Raw &r);
    bool readInput(Raw &r) const;
};

// USB-UART 使用 COBS，0 分界。截断、溢出、开机噪声至多污染到下个分界符。
int frame(const Packet &, uint8_t *out);
class Parser {
    int left = 0, used = 0;
    bool zero = false, bad = false;

  public:
    bool push(uint8_t c, Packet &p);
};

inline uint8_t pack(Pixel p) {
    return ((p >> 8) & 224) | ((p >> 6) & 28) | ((p >> 3) & 3);
}
inline Pixel expand(uint8_t c) {
    unsigned r = c >> 5, g = c >> 2 & 7, b = c & 3;
    return ((r * 4 + r / 2) << 11) | ((g * 9) << 5) | b * 10 | (b >> 1);
}

// 调用方先校验 CRC、来源与长度。每个视频包独立覆盖一条带的一段。
class Receiver {
    uint32_t session = 0, seq = 0;
    unsigned count = 0, received = 0;
    uint32_t seen[(Tiles + 31) / 32]{};

  public:
    uint32_t active() const { return session; }
    void reset() { session = 0; }
    template <class Display> bool accept(const Packet &p, Packet &reply, Display &lcd) {
        if (!p.valid())
            return false;
        if (p.kind() == Hello && !p.bytes() && !session) {
            session = p.session();
            seq = p.seq();
            count = received = 0;
        }
        if (p.session() != session)
            return false;
        reply.start(Ack, session, p.seq());
        if (p.kind() == Video) {
            unsigned i = p.index(), n = p.count(), x = p.x(), w = p.width(), y = p.y(), h = p.rows();
            if (i >= n || n > Tiles || !w || !h || (w & 1) || (x & 1) || x + w > W || y + h > H ||
                y % Stripe + h > Stripe ||
                (p.format() > Runs332 && p.format() != (Runs332 | Vertical) &&
                 p.format() != (Runs565 | Vertical)) ||
                !p.bytes())
                return false;
            bool fresh = newer(p.seq(), seq);
            if (!fresh && (p.seq() != seq || count != n))
                return false;
            uint32_t bit = 1u << (i % 32);
            if (fresh || !(seen[i / 32] & bit)) {
                auto data = lcd.acquire();
                if (!decode(p, data + x))
                    return false;
                if (fresh) {
                    seq = p.seq();
                    count = n;
                    received = 0;
                    std::memset(seen, 0, sizeof seen);
                }
                lcd.submitRows(x, y, w, h, data);
                seen[i / 32] |= bit;
                if (++received == count)
                    lcd.present();
            }
            put16(reply.b + 12, i);
            put16(reply.b + 14, n);
            reply.b[18] = received == count;
        } else if ((p.kind() != Hello && p.kind() != Ping) || p.bytes())
            return false;
        reply.finish();
        return true;
    }

  private:
    static bool decode(const Packet &, Pixel *);
};
} // namespace hos::stream
