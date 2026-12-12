#include "games/games.hpp"
#include <cstdlib>
namespace hos {
namespace {
// 单向落脚面。每段依次给出左端、右端和高度，人物坐标以脚底为基准。
struct Ledge {
    int x, end, y;
};
constexpr Ledge worlds[3][10] = {{{0, 295, 260},
                                  {350, 560, 236},
                                  {615, 815, 258},
                                  {886, 1060, 234},
                                  {1100, 1290, 250},
                                  {1355, 1590, 216},
                                  {1655, 1920, 260},
                                  {188, 280, 193},
                                  {674, 776, 189},
                                  {1430, 1525, 146}},
                                 {{0, 195, 260},
                                  {261, 464, 206},
                                  {529, 730, 242},
                                  {813, 1025, 202},
                                  {1090, 1340, 249},
                                  {1410, 1560, 198},
                                  {1624, 1920, 255},
                                  {304, 412, 140},
                                  {861, 965, 129},
                                  {1690, 1790, 180}},
                                 {{0, 187, 260},
                                  {265, 460, 210},
                                  {531, 710, 158},
                                  {804, 988, 226},
                                  {1057, 1230, 171},
                                  {1327, 1590, 245},
                                  {1666, 1920, 192},
                                  {310, 411, 137},
                                  {826, 935, 150},
                                  {1420, 1540, 170}}};
int mover(unsigned t, int range) {
    int d = t % (2 * range);
    return d > range ? 2 * range - d : d;
}
void cloud(Canvas &v, int x, int y, Pixel c) {
    v.round(x, y, 97, 12, 6, c);
    v.round(x + 19, y - 13, 48, 22, 10, c);
    v.round(x + 41, y - 22, 31, 32, 13, c);
}
void gem(Canvas &v, int x, int y) {
    v.diamond(x, y, 12, rgb(0x96385c));
    v.diamond(x, y - 1, 10, gold);
    v.diamond(x - 2, y - 3, 5, paper);
}
} // namespace
void hero(Canvas &v, int x, int y, int s, int dir, int stride) {
    if (!v.visible(y - 17 * s, 18 * s))
        return;
    auto b = [&](int a, int d, int w, int h, Pixel c) {
        v.box(x + (dir > 0 ? a : -a - w) * s, y + d * s, w * s, h * s, c);
    };
    b(-10, -7, 8, 2, red);
    b(-12, -8, 4, 2, gold);
    b(-5, -7, 10, 5, ink);
    b(-4, -6, 8, 3, rgb(0x417cb8));
    b(-1, -6, 3, 2, mint);
    b(-5 - stride, -2, 4, 2, ink);
    b(1 + stride, -2, 4, 2, ink);
    b(-5, -16, 2, 4, ink);
    b(-6, -17, 3, 2, gold);
    b(-7, -13, 14, 6, ink);
    b(-5, -15, 10, 10, ink);
    b(-6, -12, 12, 5, paper);
    b(-4, -14, 8, 8, paper);
    b(-3, -12, 10, 5, ink);
    b(-1, -11, 2, 3, mint);
    b(4, -11, 2, 3, mint);
    b(-7, -11, 2, 3, gold);
    b(-4, -6, 9, 1, red);
}
int adventureStep(Game &g, Keys k) {
    Adventure &a = g.star;
    auto w = worlds[g.level];
    int sound = 0;
    if (a.immune)
        --a.immune;
    int dir = !!(k.down & Right) - !!(k.down & Left);
    if (dir)
        a.facing = dir;
    a.x = std::clamp(a.x + dir * ((k.down & B) ? 5 : 4), 10, 1910);
    if (k.hit & (A | Up))
        a.buffer = 7;
    if (a.buffer && a.grace) {
        a.vy = -14;
        a.grace = a.buffer = 0;
        sound = 540;
    }
    if (a.buffer)
        --a.buffer;
    if (a.grace)
        --a.grace;
    int from = a.y;
    a.vy = std::min(14, a.vy + 1);
    a.y += a.vy;
    for (int i = 0; i < 10; i++) {
        auto p = w[i];
        if (a.x > p.x - 7 && a.x < p.end + 7 && from <= p.y && a.y >= p.y) {
            a.y = p.y;
            a.vy = 0;
            a.grace = 6;
        }
    }
    for (int i = 0; i < 3; i++) {
        auto p = w[7 + i];
        if (!(a.gems & (1u << i)) && std::abs(a.x - (p.x + p.end) / 2) < 22 &&
            std::abs(a.y - 16 - (p.y - 23)) < 27) {
            a.gems |= 1u << i;
            g.score += 100;
            sound = 1050;
        }
        auto q = w[1 + 2 * i];
        int x = q.x + 20 + mover(g.ticks * (g.level + 1) / 2, q.end - q.x - 40);
        if (!a.immune && !(a.stomped & (1u << i)) && std::abs(a.x - x) < 21 && a.y > q.y - 21 &&
            a.y < q.y + 28) {
            if (from <= q.y - 19 && a.vy > 0) {
                a.stomped |= 1u << i;
                a.vy = -10;
                g.score += 50;
                sound = 840;
            } else {
                a.immune = 100;
                a.vy = -9;
                sound = 155;
                if (--a.lives == 0)
                    g.result = Lost;
            }
        }
    }
    if (a.y > 350) {
        if (--a.lives == 0) {
            g.result = Lost;
            return 120;
        }
        for (int i = 6; i >= 0; i--)
            if (a.x > w[i].x + 20) {
                a.x = w[i].x + 17;
                a.y = w[i].y;
                break;
            }
        a.vy = 0;
        a.immune = 100;
        return 180;
    }
    if (a.x >= 1830 && a.y == w[6].y) {
        g.score += 250;
        if (++g.level == 3)
            g.result = Won;
        else {
            int lives = a.lives;
            a = Adventure{};
            a.lives = lives;
        }
        return 1320;
    }
    return sound;
}
void adventureDraw(Canvas &v, const Game &g) {
    auto &a = g.star;
    int cam = std::clamp(a.x - 154, 0, 1440);
    constexpr Pixel sky[] = {rgb(0x296aad), rgb(0x994676), rgb(0x171f51)};
    constexpr Pixel horizon[] = {rgb(0xffcf91), rgb(0xffbc78), rgb(0x53d0be)};
    v.gradient(0, H, sky[g.level], horizon[g.level]);
    v.disc(374 - cam / 18, 77, 38, g.level == 2 ? paper : gold);
    for (int i = 0; i < 32; i++) {
        int x = (i * 257 + 900 - cam / 7) % 570, y = 12 + (i * 47) % 132;
        if (i % 7 == 2)
            cloud(v, x - 80, y, mix(paper, sky[g.level], 1, 4));
        else
            v.diamond(x, y, i % 3 == 0 ? 2 : 1, paper);
    }
    for (int layer = 0; layer < 2; layer++) {
        int off = cam / (layer ? 3 : 6);
        for (int i = 0; i < 10; i++) {
            int x = i * 131 - off - 42, y = (layer ? 173 : 112) + (i * 37) % 66;
            if (x < -120 || x > 600)
                continue;
            Pixel base = layer ? rgb(0x255274) : mix(sky[g.level], horizon[g.level], 2, 5);
            for (int j = std::max(y, v.top); j < v.top + Stripe; j++) {
                int d = std::min(102, ((j - y) * 3 / 4) & ~3);
                v.box(x - d, j, 2 * d + 1, 1, base);
                v.box(x, j, d, 1, mix(base, ink, 1, 6));
            }
        }
    }
    v.gradient(282, 38, rgb(0x38a7b6), rgb(0x183865));
    for (int i = 0; i < 38; i++)
        v.box((i * 147 + int(g.ticks / 3 % 525)) % 525 - 40, 284 + i * 11 % 36, 12 + i % 27, 2,
              rgb(0x74c9cf));
    auto w = worlds[g.level];
    for (int i = 0; i < 10; i++) {
        auto p = w[i];
        int x = p.x - cam, b = p.end - p.x, y = p.y;
        if (x > W || x + b < 0)
            continue;
        int h = i < 7 ? H - y : 24;
        v.box(x, y, b, h, rgb(0x1c2343));
        for (int j = 0; j < b - 17; j += 18) {
            int depth = i < 7 ? 16 + (j * 7 % 39) : 16;
            v.box(x + j, y, 16, depth, rgb(0x39406b));
            v.box(x + j, y, 6, depth - 4, rgb(0x515078));
            v.box(x + j + 6, y - 4 - (j % 7), 3, 6 + j % 7, mint);
        }
        v.box(x, y, b, 10, rgb(0x23a285));
        v.box(x, y, b, 5, mint);
        if (i >= 7 && !(a.gems & (1u << (i - 7))))
            gem(v, x + b / 2, y - 24 + mover(g.ticks / 6, 5));
        if (i < 6 && i % 2 && !(a.stomped & (1u << (i / 2)))) {
            int ex = x + 20 + mover(g.ticks * (g.level + 1) / 2, b - 40);
            v.round(ex - 13, y - 21, 26, 21, 7, ink);
            v.round(ex - 11, y - 19, 22, 16, 6, red);
            v.box(ex - 7, y - 12, 14, 5, ink);
            v.box(ex - 3, y - 12, 6, 4, gold);
        }
    }
    int gate = 1846 - cam, bottom = w[6].y;
    v.round(gate - 24, bottom - 78, 48, 78, 17, mint);
    v.round(gate - 18, bottom - 71, 36, 71, 14, ink);
    gem(v, gate, bottom - 43);
    if (a.immune % 8 < 5)
        hero(v, a.x - cam, a.y, 2, a.facing, a.vy ? 1 : (a.x / 12) % 2);
    for (int i = 0; i < a.lives; i++) {
        v.diamond(22 + 22 * i, 22, 9, ink);
        v.diamond(22 + 22 * i, 22, 6, red);
    }
    gem(v, 383, 22);
    v.number(402, 11, g.score, paper);
}
} // namespace hos
