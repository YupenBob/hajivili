#include "stream/encode.hpp"
#include <algorithm>
namespace hos::stream {
namespace {
// PackBits 风格。每个 token 覆盖 1..128 个像素，最高位为重复标志。
int compress(const Pixel *in, int n, uint8_t *out, bool small) {
    int used = 0;
    auto emit = [&](Pixel p) {
        out[used++] = p;
        if (!small)
            out[used++] = p >> 8;
    };
    for (int i = 0; i < n;) {
        int start = i++;
        if (i < n && in[i] == in[start]) {
            while (i < n && in[i] == in[start] && i - start < 128)
                ++i;
            out[used++] = 128 | (i - start - 1);
            emit(in[start]);
        } else {
            while (i < n && i - start < 128 && (i + 1 == n || in[i] != in[i + 1]))
                ++i;
            out[used++] = i - start - 1;
            while (start < i)
                emit(in[start++]);
        }
    }
    return used;
}
} // namespace
Encoded encode(const Screen &now, const Screen *base, uint32_t session, uint32_t seq, bool small) {
    Encoded result;
    Pixel data[Stripe * W];
    uint8_t runs[Stripe * W * 3];
    auto changed = [&](int tile) {
        if (!base)
            return true;
        int pos = (tile / Cols) * Stripe * W + tile % Cols * Tile;
        for (int y = 0; y < Stripe; ++y, pos += W) {
            if (!small) {
                if (std::memcmp(&now[pos], &(*base)[pos], Tile * 2))
                    return true;
            } else {
                for (int x = pos; x < pos + Tile; ++x)
                    if (pack(now[x]) != pack((*base)[x]))
                        return true;
            }
        }
        return false;
    };
    auto region = [&](auto &self, int t, int span) -> void {
        int width = Tile * span, n = 0;
        int pos = (t / Cols) * Stripe * W + t % Cols * Tile;
        for (int y = 0; y < Stripe; ++y, pos += W)
            for (int x = pos; x < pos + width; ++x)
                data[n++] = small ? pack(now[x]) : now[x];
        int rle = compress(data, n, runs, small), raw = n * (small ? 1 : 2);
        int len = std::min(raw, rle);
        if (len > Payload) {
            self(self, t, span / 2);
            self(self, t + span / 2, span - span / 2);
            return;
        }
        auto &p = result.packets.emplace_back();
        p.start(Video, session, seq);
        put16(p.b + 16, t);
        p.b[18] = span;
        p.b[19] = (small ? Raw332 : Raw565) + (rle < raw);
        if (rle < raw)
            std::memcpy(p.b + Header, runs, len);
        else
            for (int i = 0; i < n; ++i) {
                if (small)
                    p.b[Header + i] = data[i];
                else
                    put16(p.b + Header + 2 * i, data[i]);
            }
        p.size = Header + len + 4;
        result.pixels += n;
        result.bytes += p.size;
    };
    for (int t = 0; t < Tiles;) {
        if (!changed(t)) {
            ++t;
            continue;
        }
        int start = t++;
        while (t % Cols && changed(t))
            ++t;
        region(region, start, t - start);
    }
    for (unsigned i = 0; i < result.packets.size(); ++i) {
        auto &p = result.packets[i];
        put16(p.b + 12, i);
        put16(p.b + 14, result.packets.size());
        p.finish(p.bytes());
    }
    return result;
}
} // namespace hos::stream
