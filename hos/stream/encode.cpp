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
        if (used > Payload)
            return used;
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
struct Rect {
    int x0 = W, y0 = H, x1 = 0, y1 = 0;
    int area() const { return (x1 - x0) * (y1 - y0); }
    void include(Rect r) {
        x0 = std::min(x0, r.x0);
        y0 = std::min(y0, r.y0);
        x1 = std::max(x1, r.x1);
        y1 = std::max(y1, r.y1);
    }
};
Rect bounds(const Screen &now, const Screen *base, bool small, int x, int y) {
    if (!base)
        return {x, y, x + Tile, y + Stripe};
    Rect box;
    for (int j = y; j < y + Stripe; ++j) {
        auto a = &now[j * W], b = &(*base)[j * W];
        if (!std::memcmp(a + x, b + x, Tile * 2))
            continue;
        auto same = [&](int i) { return small ? pack(a[i]) == pack(b[i]) : a[i] == b[i]; };
        int l = x, r = x + Tile;
        while (l < r && same(l))
            ++l;
        if (l == r)
            continue;
        while (same(r - 1))
            --r;
        // 水平边界按两个像素对齐，保证 DMA 净数据长度是四字节倍数。
        box.include({l & ~1, j, (r + 1) & ~1, j + 1});
    }
    return box;
}
} // namespace
Encoded encode(const Screen &now, const Screen *base, uint32_t session, uint32_t seq, bool small,
               unsigned windowCost) {
    Encoded result;
    Pixel data[Stripe * W], delta[Stripe * W];
    uint8_t runs[Payload + 257], vertical[Payload + 257]; // 最后一个字面量 token 最多另写 1 + 128×2 字节。
    Rect dirty[Cols];
    auto region = [&](auto &self, int start, int end) -> void {
        Rect box;
        for (int i = start; i < end; ++i)
            box.include(dirty[i]);
        int n = 0;
        for (int y = box.y0; y < box.y1; ++y)
            for (int x = box.x0; x < box.x1; ++x) {
                Pixel c = now[y * W + x];
                data[n++] = small ? pack(c) : c;
            }
        int rle = compress(data, n, runs, small), raw = n * (small ? 1 : 2);
        // 同一区域内与上一行异或。行间图案重复时可将长段差值编码为零。
        // RGB332 的扩展只重复位，异或与扩展可交换。原始数据保留给无压缩回退。
        int width = box.x1 - box.x0;
        std::copy_n(data, width, delta);
        for (int i = width; i < n; ++i)
            delta[i] = data[i] ^ data[i - width];
        int predicted = compress(delta, n, vertical, small);
        bool useDelta = predicted < rle && predicted < raw;
        int len = useDelta ? predicted : std::min(raw, rle);
        if (len > Payload) {
            // 单个候选块至多 960 B，故拆分必定终止。
            int mid = (start + end) / 2;
            self(self, start, mid);
            self(self, mid, end);
            return;
        }
        auto &p = result.packets.emplace_back();
        p.start(Video, session, seq);
        put16(p.b + 16, box.x0);
        p.b[18] = box.y1 - box.y0;
        p.b[19] = (small ? Raw332 : Raw565) | (len < raw) | (useDelta ? Vertical : 0);
        put16(p.b + 20, box.y0);
        put16(p.b + 22, box.x1 - box.x0);
        if (len < raw)
            std::memcpy(p.b + Header, useDelta ? vertical : runs, len);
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
    for (int y = 0; y < H; y += Stripe) {
        int count = 0;
        for (int x = 0; x < W; x += Tile) {
            auto r = bounds(now, base, small, x, y);
            if (r.x0 < r.x1)
                dirty[count++] = r;
        }
        // 每条带最多 16 个候选块。最小化像素数 + 每次开窗的启发式代价。
        int cost[Cols + 1]{}, next[Cols];
        for (int i = count - 1; i >= 0; --i) {
            Rect box;
            cost[i] = 1 << 30;
            for (int j = i; j < count; ++j) {
                box.include(dirty[j]);
                int trial = box.area() + std::min(windowCost, 4096u) + cost[j + 1];
                if (trial < cost[i]) {
                    cost[i] = trial;
                    next[i] = j + 1;
                }
            }
        }
        for (int i = 0; i < count; i = next[i])
            region(region, i, next[i]);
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
