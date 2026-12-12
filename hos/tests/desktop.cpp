#include "host/desktop.hpp"
#include "core/runtime.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
using namespace hos;
#define CHECK(x)                                                                                         \
    do {                                                                                                 \
        if (!(x)) {                                                                                      \
            std::fprintf(stderr, "SDL test line %d: %s (%s)\n", __LINE__, #x, SDL_GetError());           \
            std::abort();                                                                                \
        }                                                                                                \
    } while (0)
int main(int argc, char **argv) {
    CHECK(argc == 2);
    std::filesystem::path folder = argv[1];
    std::filesystem::create_directories(folder);
    auto tmp =
        folder / ("saves-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1"); // SDL dummy 没有窗口焦点
    Desktop h(tmp, {}, 1);
    int i = SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER, 6, SDL_CONTROLLER_BUTTON_MAX, 0);
    CHECK(i >= 0);
    auto pad = SDL_JoystickOpen(i);
    CHECK(pad);
    Runtime rt(h);
    Renderer renderer;
    Input input;
    auto &s = rt.view;
    auto draw = [&]() { renderer.render(h, s); };
    auto capture = [&](const char *name) {
        draw();
        h.screenshot((folder / (std::string(name) + ".bmp")).c_str());
    };
    auto scan = [&]() {
        CHECK(h.events());
        input.poll(h.sample(), s.prefs);
        SDL_Delay(2);
        CHECK(h.events());
        input.poll(h.sample(), s.prefs);
        rt.tick(input.read());
    };
    auto press = [&](SDL_GameControllerButton key) {
        auto start = h.micros();
        CHECK(SDL_JoystickSetVirtualButton(pad, key, 1) == 0);
        scan();
        draw();
        auto elapsed = h.micros() - start;
        CHECK(SDL_JoystickSetVirtualButton(pad, key, 0) == 0);
        scan();
        return elapsed;
    };
    capture("launcher");
    std::vector<uint64_t> samples;
    for (int n = 0; n < 50; n++) {
        unsigned long long us = press(SDL_CONTROLLER_BUTTON_DPAD_RIGHT);
        samples.push_back(us);
        if (s.selection != (n + 1) % Count)
            std::fprintf(stderr, "virtual %s game controller=%d scene=%d selection=%d step=%d\n",
                         SDL_JoystickName(pad), SDL_IsGameController(i), s.scene, s.selection, n);
        CHECK(s.selection == (n + 1) % Count);
    }
    std::sort(samples.begin(), samples.end());
    std::printf("Virtual pad -> two polls (2 ms gap) -> tick -> SDL_RenderPresent, n=50 p50_us=%llu "
                "p95_us=%llu max_us=%llu\n",
                (unsigned long long)samples[24], (unsigned long long)samples[47],
                (unsigned long long)samples.back());
    auto a = SDL_CONTROLLER_BUTTON_A, b = SDL_CONTROLLER_BUTTON_B;
    auto up = SDL_CONTROLLER_BUTTON_DPAD_UP, down = SDL_CONTROLLER_BUTTON_DPAD_DOWN;
    press(a);
    CHECK(s.scene == Play);
    CHECK(SDL_JoystickSetVirtualAxis(pad, SDL_CONTROLLER_AXIS_LEFTX, 26000) == 0);
    scan();
    CHECK(s.game.star.x > 50);
    CHECK(SDL_JoystickSetVirtualAxis(pad, SDL_CONTROLLER_AXIS_LEFTX, 0) == 0);
    scan();
    press(SDL_CONTROLLER_BUTTON_START);
    CHECK(s.scene == Pause);
    press(down);
    press(a);
    capture("pause");
    CHECK(s.saves & 1);
    press(down);
    press(down);
    press(a);
    CHECK(s.scene == Home);
    press(SDL_CONTROLLER_BUTTON_X);
    CHECK(s.scene == Saves);
    capture("saves");
    press(a);
    CHECK(s.scene == Play && s.game.star.x > 50);
    press(SDL_CONTROLLER_BUTTON_LEFTSTICK);
    press(up);
    press(a);
    press(SDL_CONTROLLER_BUTTON_Y);
    CHECK(s.scene == Options);
    press(down);
    press(down);
    press(SDL_CONTROLLER_BUTTON_DPAD_RIGHT);
    CHECK(s.prefs.zone == 35);
    capture("settings");
    press(b);
    press(SDL_CONTROLLER_BUTTON_DPAD_RIGHT);
    press(a);
    CHECK(s.scene == About);
    capture("about");
    press(b);
    press(up);
    press(SDL_CONTROLLER_BUTTON_DPAD_LEFT);
    press(a);
    CHECK(s.scene == Library);
    capture("library");
    press(a);
    CHECK(s.scene == Error);
    capture("error");
    SDL_JoystickClose(pad);
    CHECK(!SDL_JoystickDetachVirtual(i));
    CHECK(h.events());
    std::filesystem::remove_all(tmp);
    std::puts(
        "PASS SDL virtual controller lifecycle, analog, persisted save, settings, about, missing ROM");
}
