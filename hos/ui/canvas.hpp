#pragma once
#include "hal/hal.hpp"
#include <algorithm>
namespace hos {
constexpr Pixel rgb(unsigned c) {
    return ((c >> 8) & 0xf800) | ((c >> 5) & 0x7e0) | ((c >> 3) & 31);
}
constexpr Pixel ink = rgb(0x0c1829), paper = rgb(0xfff5db), mint = rgb(0x68edd1), gold = rgb(0xffcc59),
                red = rgb(0xff6759), slate = rgb(0x233751);
Pixel mix(Pixel a, Pixel b, int n, int total);
struct Canvas {
    Pixel *p;
    int top;
    bool visible(int y, int h) const { return y < top + Stripe && y + h > top; }
    Pixel *row(int y) { return p + (y - top) * W; }
    void box(int x, int y, int w, int h, Pixel c) {
        int l = std::max(x, 0), r = std::min(x + w, W);
        if (l >= r)
            return;
        for (int j = std::max(y, top); j < std::min(y + h, top + Stripe); j++)
            std::fill(row(j) + l, row(j) + r, c);
    }
    void clear(Pixel c) { std::fill_n(p, W * Stripe, c); }
    void round(int x, int y, int w, int h, int r, Pixel c);
    void disc(int x, int y, int r, Pixel c) { round(x - r, y - r, 2 * r + 1, 2 * r + 1, r, c); }
    void diamond(int x, int y, int r, Pixel c);
    void gradient(int y, int height, Pixel a, Pixel b);
    void text(int x, int y, const char *s, Pixel c, int size = 18);
    void number(int x, int y, int n, Pixel c, int size = 18);
    void logo(int x, int y);
};
} // namespace hos
