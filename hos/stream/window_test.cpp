#include "stream/window.hpp"
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <cstdio>
#include <stdexcept>
using namespace hos;
using namespace hos::stream;
namespace {
void check(bool ok) {
    if (!ok)
        throw std::runtime_error("window test failed");
}
} // namespace
int main() {
    auto d = XOpenDisplay(nullptr);
    check(d);
    auto root = DefaultRootWindow(d);
    Window w = XCreateSimpleWindow(d, root, 0, 0, 736, 414, 0, 0, 0);
    XSelectInput(d, w, KeyPressMask | KeyReleaseMask);
    XMapWindow(d, w);
    XSetInputFocus(d, w, RevertToParent, CurrentTime);
    auto gc = DefaultGC(d, DefaultScreen(d));
    XSetForeground(d, gc, 0xff0000);
    XFillRectangle(d, w, gc, 0, 0, 736, 414);
    XSetForeground(d, gc, 0x00ff00);
    XFillRectangle(d, w, gc, 123, 98, 200, 120);
    XSync(d, False);
    {
        Capture capture(w, true);
        hos::stream::Screen image;
        capture.grab(image);
        for (int y = 0; y < H; ++y)
            for (int x = 0; x < W; ++x) {
                int u = x * 736 / W, v = y * 414 / H;
                bool inner = u >= 123 && u < 323 && v >= 98 && v < 218;
                check(image[y * W + x] == (inner ? 0x07e0 : 0xf800));
            }
        auto event = [&](KeySym code, int type) {
            XEvent e;
            XWindowEvent(d, w, KeyPressMask | KeyReleaseMask, &e);
            check(e.type == type && XLookupKeysym(&e.xkey, 0) == code);
        };
        constexpr KeySym keys[] = {XK_Up, XK_Right, XK_Down,  XK_Left, XK_s,    XK_z, XK_x, XK_a, XK_q,
                                   XK_e,  XK_Left,  XK_Right, XK_Up,   XK_Down, XK_j, XK_l, XK_i, XK_k};
        for (unsigned i = 0; i < std::size(keys); ++i) {
            Raw r;
            if (i < 10)
                r.keys = 1u << i;
            else
                r.axis[(i - 10) / 2] = i % 2 ? 32767 : -32768;
            capture.apply(r);
            event(keys[i], KeyPress);
            capture.apply(r);
            capture.apply({});
            event(keys[i], KeyRelease);
        }
        capture.apply({A, {}});
        event(XK_z, KeyPress);
        XSetInputFocus(d, root, RevertToParent, CurrentTime);
        XSync(d, False);
        capture.apply({A, {}});
        event(XK_z, KeyRelease);
        capture.apply({B, {}});
        XSetInputFocus(d, w, RevertToParent, CurrentTime);
        XSync(d, False);
        capture.apply({0, {9820, -9820, 0, 0}});
        Capture readOnly(w, false);
        readOnly.apply({X, {}});
    }
    XSync(d, False);
    check(!XPending(d));
    XDestroyWindow(d, w);
    XCloseDisplay(d);
    puts("PASS 736x414 -> 480x320 full coverage; 10 buttons, 4 axes, focus, dead zone and injection opt-in");
}
