#pragma once
#include "hal/hal.hpp"
#include <SDL.h>
#include <array>
#include <filesystem>
#include <vector>
namespace hos {
class Desktop : public Hal {
    SDL_Window *window = nullptr;
    SDL_Renderer *renderer = nullptr;
    SDL_Texture *texture = nullptr;
    SDL_AudioDeviceID audio = 0;
    SDL_GameController *pad = nullptr;
    std::filesystem::path dir;
    std::array<std::string, 4> paths;
    std::vector<uint8_t> image;
    std::vector<Pixel> surface = std::vector<Pixel>(W * H);
    Pixel stripe[W * Stripe];

  public:
    Desktop(std::string saves, std::array<std::string, 4> roms, int scale);
    ~Desktop();
    bool events();
    void screenshot(const char *path);
    uint64_t micros() override;
    Raw sample() override;
    void status(Led) override;
    void tone(int, int) override;
    void pcm(const int16_t *, size_t) override;
    bool get(const char *, void *, size_t) override;
    bool put(const char *, const void *, size_t) override;
    Rom rom(int) override;
    Pixel *acquire() override { return stripe; }
    void submit(int, int, int, Pixel *) override;
    void submitRows(int x, int y, int width, int rows, Pixel *stripe);
    void present() override;
};
} // namespace hos
