#include "stream/window.hpp"
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <stdexcept>
namespace hos::stream {
Capture::Capture(Window w, bool keys) : display(XOpenDisplay(nullptr)), window(w), inject(keys) {
    if (!display)
        throw std::runtime_error("XOpenDisplay failed");
    if (!w || w == DefaultRootWindow(display)) {
        XCloseDisplay(display);
        throw std::invalid_argument("select one game window");
    }
}
Capture::~Capture() {
    if (held)
        apply({});
    XCloseDisplay(display);
}
void Capture::grab(Screen &out) {
    XWindowAttributes a{};
    if (!XGetWindowAttributes(display, window, &a) || a.map_state != IsViewable ||
        (a.visual->c_class != TrueColor && a.visual->c_class != DirectColor) ||
        a.visual->red_mask != 0xff0000 || a.visual->green_mask != 0xff00 || a.visual->blue_mask != 0xff)
        throw std::runtime_error("need a visible 24-bit RGB X11 window");
    XColor lut[256];
    bool indexed = a.visual->c_class == DirectColor;
    if (indexed) {
        for (int i = 0; i < 256; ++i)
            lut[i].pixel = i * 0x010101;
        XQueryColors(display, a.colormap, lut, 256);
    }
    auto image = XGetImage(display, window, 0, 0, a.width, a.height, AllPlanes, ZPixmap);
    if (!image)
        throw std::runtime_error("capture failed");
    const bool fast = image->bits_per_pixel == 32 && image->byte_order == LSBFirst;
    int column[W];
    for (int x = 0; x < W; ++x)
        column[x] = x * a.width / W;
    for (int y = 0; y < H; ++y) {
        int row = y * a.height / H;
        auto line = image->data + row * image->bytes_per_line;
        for (int x = 0; x < W; ++x) {
            unsigned p = fast ? get32(reinterpret_cast<uint8_t *>(line + 4 * column[x]))
                              : XGetPixel(image, column[x], row);
            if (indexed)
                p = (unsigned(lut[p >> 16 & 255].red >> 8) << 16) | (lut[p >> 8 & 255].green & 0xff00) |
                    (lut[p & 255].blue >> 8);
            out[y * W + x] = ((p >> 8) & 0xf800) | ((p >> 5) & 0x7e0) | ((p >> 3) & 31);
        }
    }
    XDestroyImage(image);
}
void Capture::apply(const Raw &r) {
    if (!inject)
        return;
    static constexpr KeySym keys[] = {XK_Up, XK_Right, XK_Down, XK_Left, XK_s, XK_z, XK_x,
                                      XK_a,  XK_q,     XK_e,    XK_j,    XK_l, XK_i, XK_k};
    static constexpr unsigned minus[] = {Left, Up, 1024, 4096}, plus[] = {Right, Down, 2048, 8192};
    unsigned down = r.keys & 1023;
    for (int i = 0; i < 4; ++i) {
        if (r.axis[i] < -9830)
            down |= minus[i];
        if (r.axis[i] > 9830)
            down |= plus[i];
    }
    if (!down && !held)
        return;
    Window focus;
    int revert;
    XGetInputFocus(display, &focus, &revert);
    if (focus != window)
        down = 0;
    if (held == down)
        return;
    for (unsigned i = 0; i < std::size(keys); ++i) {
        unsigned mask = 1u << i;
        if (!((held ^ down) & mask))
            continue;
        XEvent event{};
        auto &k = event.xkey;
        k.type = down & mask ? KeyPress : KeyRelease;
        k.display = display;
        k.window = window;
        k.root = DefaultRootWindow(display);
        k.same_screen = True;
        k.keycode = XKeysymToKeycode(display, keys[i]);
        if (k.keycode)
            XSendEvent(display, window, False, down & mask ? KeyPressMask : KeyReleaseMask, &event);
    }
    XFlush(display);
    held = down;
}
} // namespace hos::stream
