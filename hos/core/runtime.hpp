#pragma once
#include "games/games.hpp"
namespace hos {
enum Scene { Home, Options, About, Saves, Library, Play, Pause, Finish, Error };
struct View {
    Game game;
    Settings prefs;
    Scene scene = Home;
    int focus = 0, selection = 0, slot = 0;
    unsigned saves = 0;
    const char *message = nullptr;
    int toast = 0;
    const uint8_t *screen = nullptr;
};
class Runtime {
    Hal &hal;
    Scene back = Home;
    int backIndex = 0;
    void open(Scene s, int index = 0);
    void notify(const char *text);
    void error(const char *text);
    void launch(int title, bool resume);
    void leave();
    void save();
    void options(Keys k);

  public:
    View view;
    explicit Runtime(Hal &);
    ~Runtime();
    Runtime(const Runtime &) = delete;
    void tick(Keys, bool video = true);
};
void drawUI(Canvas &, const View &);
class Renderer {
    uint32_t hashes[H / Stripe][16]{};
    bool first = true, indexed = false;

  public:
    unsigned render(Hal &, const View &);
};
} // namespace hos
