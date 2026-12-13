#include "core/runtime.hpp"
#include "core/store.hpp"
#include "nes/nes.hpp"
namespace hos {
namespace {
constexpr int SettingsKey = 9;
bool nativeSave(Hal &h, int id, Game &g) {
    if (!readSave(h, id, &g, sizeof g) || g.snake.length < 1 || g.snake.length >= 12)
        return false;
    for (int i = 0; i < g.snake.length; i++)
        if (g.snake.body[i] >= 384)
            return false;
    return g.title == id && g.level >= 0 && g.level < 3 && g.result == Running && g.snake.queued >= -1 &&
           g.snake.queued <= 3 && g.snake.dir >= 0 && g.snake.dir < 4 && g.snake.next >= 0 &&
           g.snake.next < 4 && g.puzzle.x >= 0 && g.puzzle.x < 15 && g.puzzle.y >= 0 && g.puzzle.y < 10;
}
int move(int i, int n, Keys k) {
    int d = !!(k.repeat & (Right | Down)) - !!(k.repeat & (Left | Up));
    return (i + d + n) % n;
}
} // namespace
Runtime::Runtime(Hal &h) : hal(h) {
    Settings s;
    if (readSave(h, SettingsKey, &s, sizeof s) && s.sound <= 1 && s.swap <= 1 && s.zone >= 15 &&
        s.zone <= 60)
        view.prefs = s;
    for (int i = 0; i < FC; i++)
        if (nativeSave(h, i, view.game))
            view.saves |= 1u << i;
    view.game = Game{};
    open(Home);
}
Runtime::~Runtime() {
    nes::stop();
}
void Runtime::open(Scene s, int index) {
    view.scene = s;
    view.focus = index;
    view.toast = 0;
    hal.status(s == Play ? Led::Playing : s == Error ? Led::Alert : Led::Ready);
}
void Runtime::notify(const char *text) {
    view.toast = 90;
    view.message = text;
}
void Runtime::error(const char *text) {
    back = view.scene;
    backIndex = view.focus;
    open(Error);
    view.message = text;
}
void Runtime::leave() {
    nes::stop();
    view.screen = nullptr;
    open(Home);
}
void Runtime::launch(int title, bool resume) {
    if (title == FC) {
        nes::stop();
        view.screen = nullptr;
        auto rom = hal.rom(view.slot);
        if (!rom.bytes) {
            error(rom.invalid ? "卡带无效或内存不足" : "未找到卡带文件");
            return;
        }
        if (!nes::start(rom)) {
            error("卡带无效或内存不足");
            return;
        }
        if (resume && !nes::load(hal, view.slot)) {
            nes::stop();
            error("没有匹配的有效存档");
            return;
        }
        view.screen = nes::pixels();
        start(view.game, FC);
    } else if (resume) {
        if (!nativeSave(hal, title, view.game)) {
            error("没有匹配的有效存档");
            return;
        }
    } else
        start(view.game, title);
    view.selection = title;
    open(Play);
}
void Runtime::save() {
    auto &g = view.game;
    bool ok = g.title == FC ? nes::save(hal, view.slot) : writeSave(hal, g.title, &g, sizeof g);
    if (ok) {
        view.saves |= 1u << g.title;
        notify("已保存进度");
    } else
        error("写入失败，请检查存储");
}
void Runtime::options(Keys k) {
    auto &s = view.prefs;
    view.focus = move(view.focus, 4, {k.down, k.hit, k.repeat & (Up | Down)});
    if (k.hit & B) {
        open(Home, 2);
        return;
    }
    if (!(k.hit & (A | Left | Right)))
        return;
    Settings old = s;
    switch (view.focus) {
    case 0:
        s.sound ^= 1;
        break;
    case 1:
        s.swap ^= 1;
        break;
    case 2:
        s.zone = (k.hit & Left) ? (s.zone <= 15 ? 60 : s.zone - 5) : (s.zone >= 60 ? 15 : s.zone + 5);
        break;
    case 3: {
        auto r = hal.sample();
        for (int i = 0; i < 4; i++)
            s.center[i] = r.axis[i];
        break;
    }
    }
    if (!writeSave(hal, SettingsKey, &s, sizeof s)) {
        s = old;
        error("设置写入失败");
    } else
        notify("设置已保存");
}
void Runtime::tick(Keys k, bool video) {
    auto &v = view;
    if (v.toast)
        --v.toast;
    if (v.scene != Play && k.hit && v.prefs.sound)
        hal.tone(760, 28);
    switch (v.scene) {
    case Home:
        if (k.hit & (Up | Down))
            v.focus = v.focus ? 0 : 1;
        if (v.focus)
            v.focus = 1 + move(v.focus - 1, 3, {k.down, k.hit, k.repeat & (Left | Right)});
        else
            v.selection = move(v.selection, Count, {k.down, k.hit, k.repeat & (Left | Right)});
        if (k.hit & A) {
            if (v.focus)
                open(v.focus == 1 ? Saves : v.focus == 2 ? Options : About);
            else if (v.selection == FC)
                open(Library, v.slot);
            else
                launch(v.selection, false);
        } else if (k.hit & X)
            open(Saves, v.selection);
        else if (k.hit & Y)
            open(Options);
        break;
    case Library:
        v.focus = move(v.focus, 4, k);
        if (k.hit & B)
            open(Home);
        else if (k.hit & (A | X)) {
            v.slot = v.focus;
            launch(FC, k.hit & X);
        }
        break;
    case Saves:
        v.focus = move(v.focus, Count, k);
        if (k.hit & B)
            open(Home, 1);
        else if (k.hit & A) {
            if (v.focus == FC)
                open(Library, v.slot);
            else
                launch(v.focus, true);
        }
        break;
    case Options:
        options(k);
        break;
    case About:
        if (k.hit & (B | A))
            open(Home, 3);
        break;
    case Error:
        if (k.hit & (B | A | Menu))
            open(back, backIndex);
        break;
    case Play:
        if (k.hit & Menu) {
            open(Pause);
            break;
        }
        if (v.game.title == FC) {
            if (!nes::frame(k.down | k.hit, hal, v.prefs.sound, video)) {
                leave();
                error("模拟器已停止");
                break;
            }
            v.screen = nes::pixels();
        } else {
            int sound = step(v.game, k);
            if (sound && v.prefs.sound)
                hal.tone(sound, 65);
            if (v.game.result != Running)
                open(Finish);
        }
        break;
    case Pause:
        v.focus = move(v.focus, 4, k);
        if (k.hit & (Menu | B))
            open(Play);
        else if (k.hit & A) {
            if (v.focus == 0)
                open(Play);
            else if (v.focus == 1)
                save();
            else if (v.focus == 2) {
                int id = v.game.title;
                leave();
                launch(id, false);
            } else
                leave();
        }
        break;
    case Finish:
        if (k.hit & B)
            leave();
        else if (k.hit & A)
            launch(v.game.title, false);
        break;
    }
}
} // namespace hos
