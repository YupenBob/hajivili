#include "ui/canvas.hpp"
#include <cstdio>
#include <iterator>
namespace hos {
#include "glyphs.inc"
Pixel mix(Pixel a, Pixel b, int n, int total) {
    auto blend = [=](int mask) { return (((a & mask) * (total - n) + (b & mask) * n) / total) & mask; };
    return blend(0xf800) | blend(0x7e0) | blend(31);
}
void Canvas::gradient(int y, int h, Pixel a, Pixel b) {
    for (int j = std::max(top, y); j < std::min(top + Stripe, y + h); j++)
        box(0, j, W, 1, mix(a, b, j - y, h));
}
void Canvas::round(int x, int y, int w, int h, int r, Pixel c) {
    if (!visible(y, h))
        return;
    for (int j = std::max(top, y); j < std::min(top + Stripe, y + h); j++) {
        int d = r - std::min(j - y, y + h - 1 - j), inset = 0;
        if (d > 0)
            while ((r - inset) * (r - inset) + d * d > r * r)
                ++inset;
        box(x + inset, j, w - 2 * inset, 1, c);
    }
}
void Canvas::diamond(int x, int y, int r, Pixel c) {
    for (int j = std::max(y - r, top); j <= std::min(top + Stripe - 1, y + r); j++) {
        int d = r - std::abs(j - y);
        box(x - d, j, 2 * d + 1, 1, c);
    }
}
static void stamp(Canvas &v, int x, int y, const uint8_t *src, int w, int h, Pixel c) {
    for (int j = std::max(y, v.top); j < std::min(y + h, v.top + Stripe); j++) {
        auto line = src + ((w + 3) / 4) * (j - y);
        for (int i = std::max(0, -x); i < std::min(W - x, w); i++) {
            int alpha = (line[i / 4] >> (2 * (i % 4))) & 3;
            Pixel &dst = v.row(j)[x + i];
            if (alpha)
                dst = alpha == 3 ? c : mix(dst, c, alpha, 3);
        }
    }
}
void Canvas::logo(int x, int y) {
    stamp(*this, x, y, brand, 30, 24, 0xffff);
}
void Canvas::text(int x, int y, const char *s, Pixel c, int size) {
    if (!visible(y, size + 4))
        return;
    auto data = size == 14 ? font14 : size == 26 ? font26 : font18;
    auto widths = size == 14 ? widths14 : size == 26 ? widths26 : widths18;
    auto str = reinterpret_cast<const uint8_t *>(s);
    while (*str && x < W) {
        unsigned u = *str++;
        if (u >= 128) {
            int n = u >= 240 ? 3 : u >= 224 ? 2 : 1;
            u &= (1u << (6 - n)) - 1;
            while (n-- && *str)
                u = u * 64 + (*str++ & 63);
        }
        auto it = std::lower_bound(std::begin(codes), std::end(codes), u);
        size_t k = it != std::end(codes) && *it == u ? it - codes : '?' - 32;
        stamp(*this, x, y, data + k * ((size + 5) / 4) * (size + 4), size + 2, size + 4, c);
        x += widths[k];
    }
}
void Canvas::number(int x, int y, int n, Pixel c, int size) {
    char t[16];
    std::snprintf(t, sizeof t, "%d", n);
    text(x, y, t, c, size);
}
} // namespace hos
