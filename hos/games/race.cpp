#include "games/games.hpp"
#include <cstdlib>
namespace hos {
namespace {
constexpr int Lap = 9600, Spacing = 600;
int lane(int i, int level) {
    return ((i * 7 + i / 3 + level) % 3 - 1) * 78;
}
int wave(int z) {
    int d = (z % 3600) - 1800;
    return (std::abs(d) - 900) / 9;
}
int center(const Motor &m, int z) {
    return 240 - m.offset + (wave(m.distance + z) - wave(m.distance)) * 360 / (360 + z);
}
} // namespace
int raceStep(Game &g, Keys k) {
    auto &m = g.car;
    if (m.immune)
        --m.immune;
    if (m.boost)
        --m.boost;
    int adjust = !!(k.down & Right) - !!(k.down & Left);
    m.offset = std::clamp(m.offset + adjust * 4, -170, 170);
    int target = (k.down & (Down | B)) ? 5 : (k.down & (Up | A)) ? 17 : 10;
    if (m.boost)
        target = 21;
    target += g.level * 2;
    if (std::abs(m.offset) > 128)
        target = 4;
    if (g.ticks % 3 == 0)
        m.speed += (target > m.speed) - (target < m.speed);
    m.distance += m.speed;
    int i = m.distance / Spacing;
    if (i > 0 && i > m.passed) {
        m.passed = i;
        bool contact = std::abs(m.offset - lane(i, g.level)) < 42;
        if (i % 4 == 0) {
            if (contact) {
                m.boost = 68;
                g.score += 120;
                return 1100;
            }
        } else if (contact && !m.immune) {
            m.immune = 75;
            m.speed = 3;
            m.boost = 0;
            if (--m.lives == 0)
                g.result = Lost;
            return 145;
        } else
            g.score += 30;
    }
    if (m.distance >= Lap) {
        g.score += 300;
        if (++g.level == 3)
            g.result = Won;
        else {
            int life = m.lives;
            m = Motor{};
            m.lives = std::min(3, life + 1);
        }
        return 1300;
    }
    return 0;
}
void carSprite(Canvas &v, int x, int y, int s, Pixel c) {
    auto b = [&](int l, int t, int w, int h, Pixel p) { v.box(x + l * s, y + t * s, w * s, h * s, p); };
    b(-10, -7, 20, 7, ink);
    b(-8, -9, 16, 7, ink);
    b(-6, -13, 12, 9, ink);
    b(-5, -12, 10, 5, c);
    b(-5, -11, 10, 4, slate);
    b(-4, -11, 6, 1, mint);
    b(-9, -7, 18, 5, c);
    b(-8, -6, 16, 3, rgb(0x482644));
    b(-8, -6, 5, 2, red);
    b(3, -6, 5, 2, red);
    b(-8, -6, 3, 1, paper);
    b(5, -6, 3, 1, paper);
    b(-2, -4, 4, 2, gold);
    b(-5, -1, 10, 1, slate);
}
void raceDraw(Canvas &v, const Game &g) {
    const auto &m = g.car;
    constexpr Pixel sky[] = {rgb(0x532d77), rgb(0x145883), rgb(0x211949)};
    v.gradient(0, 113, sky[g.level], rgb(0xff9868));
    v.disc(324, 73, 49, gold);
    for (int i = 0; i < 6; i++)
        v.box(273, 68 + i * 8, 104, 1 + i / 2, rgb(0xfc8763));
    for (int i = 0; i < 33; i++) {
        int x = i * 16 - m.offset / 12 - 20, h = 10 + (i * i * 23 + i * 59) % 46;
        if (i >= 19 && i <= 23)
            h /= 3;
        v.box(x, 113 - h, 18, h, rgb(0x47315c));
        v.box(x + 3, 117 - h, 3, 3, red);
        if (i % 4 == 0)
            v.box(x + 9, 106 - h, 2, 7, rgb(0x47315c));
        for (int j = 0; j < h / 8 - 1; j++)
            v.box(x + 8, 117 - h + j * 7, 4, 3, (i + j) % 3 ? rgb(0x7a5775) : gold);
    }
    for (int y = std::max(v.top, 113); y < v.top + Stripe; y++) {
        int d = y - 112, z = std::max(0, 26600 / d - 160), x = center(m, z), w = d * 12 / 10;
        bool phase = ((z + m.distance) / 85) % 2;
        v.box(0, y, W, 1, phase ? rgb(0x833768) : rgb(0x953e69));
        v.box(x - w - 1, y, 2 * w + 2, 1, phase ? paper : red);
        w = w * 9 / 10;
        v.box(x - w, y, 2 * w, 1, phase ? rgb(0x303351) : rgb(0x343553));
        if (phase)
            for (int side : {-1, 1})
                v.box(x + side * w / 3, y, 1 + d / 42, 1, paper);
        if (m.distance + z >= Lap - 120 && m.distance + z < Lap) {
            int step = std::max(1, w / 8);
            for (int j = -8; j < 8; j++)
                v.box(x + j * step, y, step, 1, (j + (z + m.distance) / 60) % 2 ? paper : ink);
        }
    }
    // 路侧反光柱与道路共用投影，远近尺度随深度变化。
    for (int i = m.distance / 220 + 7; i >= m.distance / 220; i--) {
        int z = i * 220 - m.distance;
        if (z < -25)
            continue;
        int d = 26600 / (z + 160), x = center(m, z), s = std::max(1, d / 26), y = 112 + d;
        for (int side : {-1, 1}) {
            int a = x + side * (d * 13 / 10 + 3);
            v.box(a - s, y - 8 * s, 2 * s, 8 * s, ink);
            v.box(a - s, y - 7 * s, 2 * s, 3 * s, gold);
        }
    }
    for (int i = std::min(15, m.distance / Spacing + 4); i >= std::max(1, m.distance / Spacing); --i) {
        int z = i * Spacing - m.distance;
        if (z < -30)
            continue;
        int d = 26600 / (z + 160), x = center(m, z) + lane(i, g.level) * d / 166, y = 112 + d;
        int s = std::max(1, d / 44);
        if (i % 4 == 0) {
            for (int j = 0; j < 7; j++)
                for (int a : {-1, 1})
                    v.box(x + a * j * s, y + (j - 9) * s, s * 2, s * 4, mint);
        } else
            carSprite(v, x, y, s, i % 2 ? rgb(0xa28ff4) : mint);
    }
    if (m.boost)
        for (int i : {-1, 1})
            v.box(238 + i * 20, 272, 6, 48, mint);
    if (m.immune % 8 < 5)
        carSprite(v, 240, 281, 4, red);
    for (int i = 0; i < m.lives; i++)
        v.diamond(22 + i * 22, 22, 7, gold);
    v.number(405, 10, (Lap - m.distance) / 10, paper);
    v.text(443, 10, "m", paper);
}
} // namespace hos
