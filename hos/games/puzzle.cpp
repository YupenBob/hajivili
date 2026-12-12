#include "games/games.hpp"
#include <cstring>
namespace hos {
namespace {
int group(const Puzzle &p, int index, bool *seen) {
    auto c = p.cells[index];
    if (!c)
        return 0;
    int count = 1;
    uint8_t list[150];
    list[0] = index;
    seen[index] = true;
    for (int i = 0; i < count; i++) {
        int pos = list[i];
        auto add = [&](int j) {
            if (!seen[j] && p.cells[j] == c) {
                seen[j] = true;
                list[count++] = j;
            }
        };
        if (pos >= 15)
            add(pos - 15);
        if (pos < 135)
            add(pos + 15);
        if (pos % 15)
            add(pos - 1);
        if (pos % 15 != 14)
            add(pos + 1);
    }
    return count;
}
bool pair(const Puzzle &p) {
    for (int i = 0; i < 150; i++)
        if (p.cells[i] &&
            ((i >= 15 && p.cells[i] == p.cells[i - 15]) || (i % 15 && p.cells[i] == p.cells[i - 1])))
            return true;
    return false;
}
void fall(Puzzle &p) {
    int col = 0;
    for (int x = 0; x < 15; x++) {
        int row = 9;
        for (int y = 9; y >= 0; y--)
            if (auto c = p.cells[y * 15 + x]) {
                p.cells[y * 15 + x] = 0;
                p.cells[row-- * 15 + col] = c;
            }
        if (row < 9)
            col++;
    }
    p.x = std::min(p.x, std::max(0, col - 1));
    while (p.y < 9 && !p.cells[p.y * 15 + p.x])
        ++p.y;
}
} // namespace
void puzzleStart(Game &g) {
    auto &p = g.puzzle;
    p = Puzzle{};
    // 横竖多米诺混排；从底部完整移除同色组不会拆散原始竖对。
    for (int y = 0; y < 10; y += 2)
        for (int x = 0; x < 15;) {
            int pos = y * 15 + x;
            auto color = [&]() { return 1 + g.random() % (3 + g.level); };
            if (x < 14 && g.random() % 3 == 0) {
                p.cells[pos] = p.cells[pos + 1] = color();
                p.cells[pos + 15] = p.cells[pos + 16] = color();
                x += 2;
            } else {
                p.cells[pos] = p.cells[pos + 15] = color();
                ++x;
            }
        }
}
int puzzleStep(Game &g, Keys k) {
    auto &p = g.puzzle;
    if (p.flash)
        --p.flash;
    if (k.repeat & Right)
        p.x = (p.x + 1) % 15;
    if (k.repeat & Left)
        p.x = (p.x + 14) % 15;
    if (k.repeat & Up)
        p.y = (p.y + 9) % 10;
    if (k.repeat & Down)
        p.y = (p.y + 1) % 10;
    if ((k.hit & B) && p.undo) {
        std::memcpy(p.cells, p.backup, 150);
        p.undo = 0;
        g.score = p.prevScore;
        p.flash = 0;
        return 340;
    }
    if (!(k.hit & A))
        return 0;
    bool seen[150]{};
    int n = group(p, p.y * 15 + p.x, seen);
    p.last = n;
    p.flash = 15;
    if (n < 2)
        return 125;
    p.undo = 1;
    p.prevScore = g.score;
    g.score += n * n;
    std::memcpy(p.backup, p.cells, 150);
    for (int i = 0; i < 150; i++)
        if (seen[i])
            p.cells[i] = 0;
    fall(p);
    if (!p.cells[135]) {
        if (++g.level == 3)
            g.result = Won;
        else
            puzzleStart(g);
        return 1250;
    }
    if (!pair(p))
        g.result = Lost;
    return 490 + std::min(n, 20) * 33;
}
void puzzleDraw(Canvas &v, const Game &g) {
    auto &p = g.puzzle;
    constexpr Pixel colors[] = {ink,           rgb(0xe95268), rgb(0x3ac8a4),
                                rgb(0xf5b741), rgb(0x8174df), rgb(0x419de1)};
    v.clear(ink);
    bool seen[150]{};
    int n = group(p, p.y * 15 + p.x, seen);
    int y = v.top / 32;
    for (int j = 0; j < 15; j++) {
        int i = y * 15 + j, x = j * 32, b = y * 32;
        int id = p.cells[i] % 6;
        v.round(x + 1, b + 1, 30, 30, 5, slate);
        if (!id) {
            v.diamond(x + 16, b + 16, 2, rgb(0x405575));
            continue;
        }
        Pixel c = colors[id], dark = mix(c, ink, 2, 5);
        if (n > 1 && seen[i])
            c = mix(c, paper, 1, 3);
        v.round(x + 1, b + 1, 30, 30, 6, dark);
        v.round(x + 1, b + 1, 30, 26, 6, c);
        v.box(x + 6, b + 3, 18, 2, mix(c, paper, 1, 2));
        x += 16;
        b += 15;
        switch (id) {
        case 1:
            v.disc(x, b, 6, dark);
            v.disc(x, b, 3, c);
            break;
        case 2:
            v.diamond(x, b, 7, dark);
            v.diamond(x, b, 3, c);
            break;
        case 3:
            v.box(x - 6, b - 2, 12, 4, dark);
            v.box(x - 2, b - 6, 4, 12, dark);
            break;
        case 4:
            v.box(x - 6, b - 6, 12, 12, dark);
            v.box(x - 3, b - 3, 6, 6, c);
            break;
        case 5:
            v.box(x - 5, b - 6, 3, 12, dark);
            v.box(x + 2, b - 6, 3, 12, dark);
            break;
        }
    }
    int x = p.x * 32, y0 = p.y * 32;
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++) {
            Pixel c = p.flash && p.last < 2 ? red : 0xffff;
            v.box(x + i * 20, y0 + j * 28, 12, 4, c);
            v.box(x + i * 28, y0 + j * 20, 4, 12, c);
        }
}
} // namespace hos
