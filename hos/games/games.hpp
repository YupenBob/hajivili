#pragma once
#include "core/input.hpp"
#include "ui/canvas.hpp"
namespace hos {
enum Title { Star, Blocks, Race, Snake, FC, Count };
enum Result { Running, Won, Lost };
struct Adventure {
    int x = 50, y = 260, vy = 0, lives = 3, grace = 4, buffer = 0, facing = 1, immune = 0;
    unsigned gems = 0, stomped = 0;
};
struct Puzzle {
    uint8_t cells[150]{}, backup[150]{};
    int x = 7, y = 5, last = 0, flash = 0, undo = 0, prevScore = 0;
};
struct Motor {
    int distance = 0, offset = 0, speed = 4, lives = 3, immune = 0, boost = 0, passed = -1;
};
struct Worm {
    uint16_t body[12]{195, 194, 193, 192};
    int length = 4, food = 203, dir = 1, next = 1, queued = -1, clock = -1;
};
struct Game {
    int title = 0, level = 0, score = 0, result = Running;
    unsigned ticks = 0, seed = 0xbaff1e;
    Adventure star;
    Puzzle puzzle;
    Motor car;
    Worm snake;
    unsigned random() {
        seed = seed * 1664525u + 1013904223u;
        return seed >> 8;
    }
};
void start(Game &, int);
int step(Game &, Keys);
void drawGame(Canvas &, const Game &);
void hero(Canvas &, int x, int y, int scale, int dir, int stride);
int adventureStep(Game &, Keys);
void adventureDraw(Canvas &, const Game &);
void puzzleStart(Game &);
int puzzleStep(Game &, Keys);
void puzzleDraw(Canvas &, const Game &);
int raceStep(Game &, Keys);
void raceDraw(Canvas &, const Game &);
int snakeStep(Game &, Keys);
void snakeDraw(Canvas &, const Game &);
void carSprite(Canvas &, int x, int y, int scale, Pixel);
} // namespace hos
