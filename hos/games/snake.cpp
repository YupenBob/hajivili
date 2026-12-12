#include "games/games.hpp"
namespace hos {
namespace {
bool rock(int level, int pos) {
    int x = pos % 24, y = pos / 24;
    return (level >= 1 && (y == 4 || y == 12) && x >= 9 && x < 15) ||
           (level >= 2 && (x == 5 || x == 18) && y >= 6 && y <= 9);
}
void fruit(Game &g) {
    auto &s = g.snake;
    int p = g.random() % 384;
    while (rock(g.level, p) || std::find(s.body, s.body + s.length, p) != s.body + s.length)
        p = (p + 1) % 384;
    s.food = p;
}
} // namespace
int snakeStep(Game &g, Keys k) {
    auto &s = g.snake;
    if (s.clock < 0) {
        if (!(k.hit & (Up | Down | Left | Right | A)))
            return 0;
        s.clock = 0;
    }
    for (int d = 0; d < 4; d++)
        if (k.hit & (1u << d)) {
            int last = s.queued >= 0 ? s.queued : s.next;
            if ((d & 1) == (last & 1))
                continue;
            if (s.next == s.dir)
                s.next = d;
            else if (s.queued < 0)
                s.queued = d;
        }
    if (++s.clock < ((k.down & A) ? 4 : 10 - g.level * 2))
        return 0;
    s.clock = 0;
    s.dir = s.next;
    if (s.queued >= 0) {
        s.next = s.queued;
        s.queued = -1;
    }
    int x = s.body[0] % 24, y = s.body[0] / 24;
    x += (s.dir == 1) - (s.dir == 3);
    y += (s.dir == 2) - (s.dir == 0);
    int pos = y * 24 + x;
    bool eat = pos == s.food;
    auto end = s.body + s.length - !eat;
    if (x < 0 || x >= 24 || y < 0 || y >= 16 || rock(g.level, pos) ||
        std::find(s.body, end, pos) != end) {
        g.result = Lost;
        return 120;
    }
    if (eat)
        ++s.length;
    std::move_backward(s.body, s.body + s.length - 1, s.body + s.length);
    s.body[0] = pos;
    if (!eat)
        return 0;
    g.score += 10 * (g.level + 1);
    if (s.length >= 12) {
        if (++g.level == 3) {
            g.result = Won;
            return 1320;
        }
        s = Worm{};
        s.body[0] = 203;
        s.body[1] = 202;
        s.body[2] = 201;
        s.body[3] = 200;
        s.food = 207;
    } else
        fruit(g);
    return 850;
}
void snakeDraw(Canvas &v, const Game &g) {
    auto &s = g.snake;
    for (int y = v.top / 20; y <= (v.top + Stripe - 1) / 20; y++)
        for (int x = 0; x < 24; x++) {
            int a = x * 20, b = y * 20;
            v.box(a, b, 20, 20, (x + y) % 2 ? rgb(0x174745) : rgb(0x1b4f49));
            if ((y * 9 + x * 7) % 13 == 0) {
                v.box(a + 5, b + 9, 3, 5, rgb(0x267060));
                v.box(a + 9, b + 6, 3, 8, rgb(0x267060));
            }
            if (rock(g.level, y * 24 + x)) {
                v.round(a, b + 2, 20, 18, 5, ink);
                v.round(a, b, 20, 16, 5, rgb(0x778394));
                v.box(a + 5, b + 2, 8, 3, rgb(0xc0caca));
            }
        }
    if (s.clock < 0) {
        int x = s.body[0] % 24 * 20 + 29, y = s.body[0] / 24 * 20 + 9;
        for (int i = 0; i < 6; i++)
            v.box(x + i * 2, y - 5 + i, 2, 12 - i * 2, mint);
        v.text(152, 230, "方向键出发    收集八枚果实", paper, 14);
    }
    int fx = s.food % 24 * 20 + 10, fy = s.food / 24 * 20 + 11;
    v.disc(fx, fy, 9, red);
    v.box(fx - 1, fy - 11, 7, 4, mint);
    v.box(fx - 5, fy - 5, 4, 4, paper);
    for (int i = s.length - 1; i >= 0; i--) {
        int x = s.body[i] % 24 * 20 + 10, y = s.body[i] / 24 * 20 + 10;
        Pixel c = i == 0 ? gold : i % 2 ? rgb(0xb0df57) : rgb(0x83c852);
        if (i) {
            int a = s.body[i - 1] % 24 * 20 + 10, b = s.body[i - 1] / 24 * 20 + 10;
            v.box((x + a) / 2 - 7, (y + b) / 2 - 7, 14, 14, c);
        }
        v.round(x - 10, y - 10, 20, 20, 6, c);
        if (!i)
            for (int d : {-1, 1})
                v.disc(x + (s.dir % 2 ? (s.dir == 1 ? 4 : -4) : d * 5),
                       y + (s.dir % 2 ? d * 5 : (s.dir == 0 ? -4 : 4)), 2, ink);
        else
            v.box(x - 5, y - 6, 5, 3, rgb(0xd6f985));
    }
}
} // namespace hos
