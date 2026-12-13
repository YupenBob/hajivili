#pragma once
#include "stream/encode.hpp"
#include <X11/Xlib.h>

namespace hos::stream {
class Capture {
    Display *display;
    Window window;
    bool inject;
    unsigned held = 0;

  public:
    Capture(Window, bool keys);
    Capture(const Capture &) = delete;
    ~Capture();
    void grab(Screen &);
    void apply(const Raw &);
};
} // namespace hos::stream
