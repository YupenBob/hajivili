#include "upload/protocol.hpp"
#include "nes/identity.h"
#include <cstring>

namespace hos::upload {
namespace {
constexpr uint8_t Flag = 0x7e, Escape = 0x7d;
enum Op { Begin = 1, Data, Commit, Restart };
uint32_t get(const uint8_t *p) {
    return p[0] | (p[1] << 8) | (p[2] << 16) | (uint32_t(p[3]) << 24);
}
void put(uint8_t *p, uint32_t value) {
    for (unsigned i = 0; i < 4; ++i)
        p[i] = uint8_t(value >> (i * 8));
}
} // namespace

void Protocol::reset() {
    receiving = escaped = false;
    used = 0;
    store.disconnect();
}

size_t Protocol::feed(uint8_t b, uint8_t (&answer)[Reply]) {
    if (b == Flag) {
        auto n = receiving && !escaped ? execute(answer) : 0;
        used = 0;
        escaped = false;
        receiving = true;
        return n;
    }
    if (!receiving)
        return 0;
    if (used == sizeof frame)
        receiving = false;
    else if (escaped) {
        escaped = false;
        if ((b ^ 32) != Flag && (b ^ 32) != Escape)
            receiving = false;
        else
            frame[used++] = b ^ 32;
    } else if (b == Escape)
        escaped = true;
    else
        frame[used++] = b;
    return 0;
}

size_t Protocol::execute(uint8_t *out) {
    if (used < Header + Trailer || std::memcmp(frame, "HFC1", 4) || frame[4] & 0x80 || frame[6] ||
        frame[7] || get(frame + used - Trailer) != hos_crc32(frame, used - Trailer))
        return 0;
    auto op = frame[4];
    Image image{frame[5], get(frame + 8), get(frame + 12)};
    auto offset = get(frame + 16);
    size_t n = used - Header - Trailer;
    Result result = Result::BadRequest;
    if ((op == Begin || op == Restart) && n == 16 && !offset)
        result = store.begin(image, frame + Header, op == Restart);
    else if (op == Data)
        result = store.data(image, offset, frame + Header, n);
    else if (op == Commit && !n && offset == image.size)
        result = store.commit(image);
    frame[4] |= 0x80;
    frame[6] = uint8_t(result);
    put(frame + 16, store.offset());
    put(frame + Header, hos_crc32(frame, Header));
    size_t count = 0;
    out[count++] = Flag;
    for (size_t i = 0; i < Header + Trailer; ++i) {
        uint8_t b = frame[i];
        if (b == Flag || b == Escape) {
            out[count++] = Escape;
            b ^= 32;
        }
        out[count++] = b;
    }
    out[count++] = Flag;
    return count;
}
} // namespace hos::upload
