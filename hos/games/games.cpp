#include "games/games.hpp"
namespace hos {
void start(Game &g, int id) {
    g = Game{};
    g.title = id;
    if (id == Blocks)
        puzzleStart(g);
}
int step(Game &g, Keys k) {
    if (g.result != Running)
        return 0;
    ++g.ticks;
    switch (g.title) {
    case Star:
        return adventureStep(g, k);
    case Blocks:
        return puzzleStep(g, k);
    case Race:
        return raceStep(g, k);
    case Snake:
        return snakeStep(g, k);
    default:
        return 0;
    }
}
void drawGame(Canvas &v, const Game &g) {
    switch (g.title) {
    case Star:
        adventureDraw(v, g);
        break;
    case Blocks:
        puzzleDraw(v, g);
        break;
    case Race:
        raceDraw(v, g);
        break;
    case Snake:
        snakeDraw(v, g);
        break;
    }
}
} // namespace hos
