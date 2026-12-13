#pragma once
#include "ui/canvas.hpp"
namespace hos::nes {
constexpr size_t Screen = 256 * 240;
// Set before start. The display owner provides one 256x240 index buffer for the session.
bool useDisplayBuffer(uint8_t (*buffer)[Screen]);
bool start(Rom);
bool frame(unsigned input, Hal &, bool sound, bool video = true);
void stop();
const uint8_t *pixels();
void draw(Canvas &, const uint8_t *, int left = 0, int right = W);
bool save(Hal &, int slot);
bool load(Hal &, int slot);
} // namespace hos::nes
