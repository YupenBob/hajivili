#include "host/desktop.hpp"
#include "nes/cartridge.h"
#include <algorithm>
#include <fstream>
#include <stdexcept>
namespace hos {
Desktop::Desktop(std::string saves, std::array<std::string, 4> roms, int scale)
    : dir(saves), paths(roms) {
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER | SDL_INIT_TIMER))
        throw std::runtime_error(SDL_GetError());
    if (dir.empty()) {
        auto p = SDL_GetPrefPath("HajiVILI", "HOS");
        if (!p)
            throw std::runtime_error(SDL_GetError());
        dir = p;
        SDL_free(p);
    }
    std::filesystem::create_directories(dir);
    window = SDL_CreateWindow("HajiVILI-H1", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, W * scale,
                              H * scale, 0);
    if (window)
        renderer = SDL_CreateRenderer(window, -1, 0);
    if (renderer)
        texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_RGB565, SDL_TEXTUREACCESS_STREAMING, W, H);
    if (!texture)
        throw std::runtime_error(SDL_GetError());
    SDL_AudioSpec want{};
    want.freq = Rate;
    want.format = AUDIO_S16SYS;
    want.channels = 1;
    want.samples = 512;
    if (!SDL_InitSubSystem(SDL_INIT_AUDIO))
        audio = SDL_OpenAudioDevice(nullptr, 0, &want, nullptr, 0);
    if (audio)
        SDL_PauseAudioDevice(audio, 0);
    else
        SDL_Log("Audio disabled: %s", SDL_GetError());
    for (int i = 0; i < SDL_NumJoysticks() && !pad; i++)
        if (SDL_IsGameController(i))
            pad = SDL_GameControllerOpen(i);
}
Desktop::~Desktop() {
    if (audio)
        SDL_CloseAudioDevice(audio);
    if (pad)
        SDL_GameControllerClose(pad);
    SDL_DestroyTexture(texture);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
}
uint64_t Desktop::micros() {
    auto f = SDL_GetPerformanceFrequency(), t = SDL_GetPerformanceCounter();
    return t / f * 1000000 + (t % f) * 1000000 / f;
}
bool Desktop::events() {
    SDL_Event e;
    while (SDL_PollEvent(&e)) {
        if (e.type == SDL_QUIT)
            return false;
        if (e.type == SDL_CONTROLLERDEVICEADDED && !pad)
            pad = SDL_GameControllerOpen(e.cdevice.which);
        if (e.type == SDL_CONTROLLERDEVICEREMOVED && pad && !SDL_GameControllerGetAttached(pad)) {
            SDL_GameControllerClose(pad);
            pad = nullptr;
        }
        if (e.type == SDL_KEYDOWN && e.key.keysym.sym == SDLK_F12)
            screenshot("hos.bmp");
    }
    return true;
}
Raw Desktop::sample() {
    Raw r{};
    auto keys = SDL_GetKeyboardState(nullptr);
    constexpr SDL_Scancode codes[] = {SDL_SCANCODE_UP,   SDL_SCANCODE_RIGHT, SDL_SCANCODE_DOWN,
                                      SDL_SCANCODE_LEFT, SDL_SCANCODE_S,     SDL_SCANCODE_Z,
                                      SDL_SCANCODE_X,    SDL_SCANCODE_A,     SDL_SCANCODE_Q,
                                      SDL_SCANCODE_E,    SDL_SCANCODE_ESCAPE};
    constexpr SDL_GameControllerButton buttons[] = {
        SDL_CONTROLLER_BUTTON_DPAD_UP,   SDL_CONTROLLER_BUTTON_DPAD_RIGHT,
        SDL_CONTROLLER_BUTTON_DPAD_DOWN, SDL_CONTROLLER_BUTTON_DPAD_LEFT,
        SDL_CONTROLLER_BUTTON_X,         SDL_CONTROLLER_BUTTON_A,
        SDL_CONTROLLER_BUTTON_B,         SDL_CONTROLLER_BUTTON_Y,
        SDL_CONTROLLER_BUTTON_LEFTSTICK, SDL_CONTROLLER_BUTTON_RIGHTSTICK,
        SDL_CONTROLLER_BUTTON_START};
    for (unsigned i = 0; i < 11; i++)
        if (keys[codes[i]] || (pad && SDL_GameControllerGetButton(pad, buttons[i])))
            r.keys |= 1u << i;
    if (keys[SDL_SCANCODE_RETURN])
        r.keys |= A;
    if (keys[SDL_SCANCODE_BACKSPACE])
        r.keys |= B;
    if (pad)
        for (int i = 0; i < 4; i++)
            r.axis[i] = SDL_GameControllerGetAxis(pad, SDL_GameControllerAxis(i));
    return r;
}
void Desktop::status(Led s) {
    SDL_SetWindowTitle(window, s == Led::Playing ? "HajiVILI-H1   /   HOS   •   游戏中"
                               : s == Led::Alert ? "HajiVILI-H1   /   HOS   •   提示"
                                                 : "HajiVILI-H1   /   HOS");
}
void Desktop::tone(int hz, int ms) {
    if (!audio)
        return;
    SDL_ClearQueuedAudio(audio);
    int16_t buf[2048];
    int n = std::min(2048, Rate * ms / 1000);
    for (int i = 0; i < n; i++)
        buf[i] = ((2 * i * hz / Rate) % 2 ? 1 : -1) * 2400 * (n - i) / n;
    pcm(buf, n);
}
void Desktop::pcm(const int16_t *s, size_t n) {
    if (audio && SDL_GetQueuedAudioSize(audio) < Rate / 6)
        SDL_QueueAudio(audio, s, n * sizeof(*s));
}
void Desktop::submit(int x, int y, int w, Pixel *p) {
    for (int i = 0; i < Stripe; i++)
        std::copy_n(p + i * W + x, w, surface.data() + (y + i) * W + x);
    SDL_Rect rect{x, y, w, Stripe};
    if (SDL_UpdateTexture(texture, &rect, p + x, W * 2))
        throw std::runtime_error(SDL_GetError());
}
void Desktop::present() {
    if (SDL_RenderCopy(renderer, texture, nullptr, nullptr))
        throw std::runtime_error(SDL_GetError());
    SDL_RenderPresent(renderer);
}
void Desktop::screenshot(const char *path) {
    auto s = SDL_CreateRGBSurfaceWithFormatFrom(surface.data(), W, H, 16, 2 * W, SDL_PIXELFORMAT_RGB565);
    if (!s || SDL_SaveBMP(s, path))
        throw std::runtime_error(SDL_GetError());
    SDL_FreeSurface(s);
}
bool Desktop::put(const char *key, const void *data, size_t n) {
    auto path = dir / (std::string(key) + ".sav"), tmp = path;
    tmp += ".tmp";
    std::ofstream f(tmp, std::ios::binary);
    f.write(static_cast<const char *>(data), n);
    f.close();
    if (!f)
        return false;
    std::error_code ec;
    std::filesystem::rename(tmp, path, ec);
    return !ec;
}
bool Desktop::get(const char *key, void *data, size_t n) {
    std::ifstream f(dir / (std::string(key) + ".sav"), std::ios::binary | std::ios::ate);
    return f && f.tellg() == std::streamoff(n) && bool(f.seekg(0).read(static_cast<char *>(data), n));
}
Rom Desktop::rom(int i) {
    if (i < 0 || i >= 4 || paths[i].empty())
        return {};
    std::ifstream f(paths[i], std::ios::binary | std::ios::ate);
    if (!f)
        return {};
    if (f.tellg() < 16 || f.tellg() > 4 * 1024 * 1024)
        return {nullptr, 0, true};
    auto n = size_t(f.tellg());
    uint8_t header[16];
    hos_cart cart{};
    if (!f.seekg(0).read(reinterpret_cast<char *>(header), sizeof header))
        return {nullptr, 0, true};
    auto result = cart_header(header, sizeof header, &cart);
    if (result != CART_OK || n != cart.size) {
        SDL_Log("FC: %s", cart_reason(result == CART_OK ? CART_LENGTH : result));
        return {nullptr, 0, true};
    }
    image.resize(n);
    std::copy_n(header, 16, image.data());
    if (!f.read(reinterpret_cast<char *>(image.data() + 16), n - 16))
        return {nullptr, 0, true};
    return {image.data(), image.size()};
}
} // namespace hos
