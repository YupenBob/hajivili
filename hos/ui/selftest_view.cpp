#include "ui/selftest_view.hpp"
#include "ui/canvas.hpp"
#include <cstdarg>
#include <cstdio>
namespace hos {
namespace {
constexpr Pixel black = rgb(0x000000), white = rgb(0xffffff);
constexpr Pixel dark = rgb(0x101820), panel = rgb(0x1e2b3c);
constexpr Pixel axisColor = rgb(0x2f9e8f);

const char *safe(const char *text) {
    return text ? text : "?";
}
void label(Canvas &c, int x, int y, Pixel color, int size, const char *fmt, ...) {
    char line[160];
    va_list args;
    va_start(args, fmt);
    std::vsnprintf(line, sizeof line, fmt, args);
    va_end(args);
    c.text(x, y, line, color, size);
}
void boxed(Canvas &c, int x, int y, int w, int h, const char *text, Pixel color, int size = 14) {
    c.box(x, y, w, h, black);
    c.text(x + 4, y + 3, text, color, size);
}
void keyLine(char *out, size_t n, bool ok, uint8_t pressed) {
    if (!ok) {
        std::snprintf(out, n, "--");
        return;
    }
    static constexpr char names[] = "URDLXABY";
    size_t pos = 0;
    for (int i = 0; i < 8 && pos + 4 < n; ++i) {
        out[pos++] = names[i];
        out[pos++] = ':';
        out[pos++] = ((pressed >> i) & 1) ? '1' : '0';
        if (i != 7 && pos + 1 < n)
            out[pos++] = ' ';
    }
    out[pos] = 0;
}
void drawOverview(Canvas &c, const SelftestInfo &i) {
    c.box(0, 0, W, H, ink);
    c.box(0, 0, W, 3, gold);
    c.box(0, H - 3, W, 3, gold);
    c.logo(16, 16);
    c.text(56, 8, "H1 DRIVER TEST", paper, 26);
    c.text(56, 40, "HajiVILI-H1 hardware bring-up", mint, 14);
    label(c, 8, 78, paper, 14, "IDF: %s   build: %s", safe(i.version), safe(i.build));
    label(c, 8, 100, paper, 14, "LCD: SPI3 %d MHz  MADCTL 0x%02x  INV %d  INIT %s", i.lcdMhz,
          int(i.madctl), int(i.invert), i.fullInit ? "full" : "minimal");
    label(c, 8, 122, paper, 14, "PCF: %s  scan %d  ADC: 4x12-bit  PCF LOW %d",
          i.pcfAddress >= 0 ? "found" : "none", int(i.pcfScan), int(i.pcfLow));
    label(c, 8, 144, paper, 14, "FLASH: %lu KiB  HEAP: %lu  MIN: %lu  BLK: %lu",
          static_cast<unsigned long>(i.flashBytes / 1024), static_cast<unsigned long>(i.heapFree),
          static_cast<unsigned long>(i.heapMin), static_cast<unsigned long>(i.heapLargest));
    label(c, 8, 166, paper, 14, "AXIS FLIP 0x%x  SWITCH LOW %d  LED TEST %d  BUZZER %d", i.axisFlip,
          int(i.switchLow), int(i.ledsEnabled), int(i.buzzerEnabled));
    if (i.bootControl)
        label(c, 8, 196, mint, 14, "BOOT: short=next page, hold 1s=invert");
    else
        label(c, 8, 196, red, 14, "BOOT: control disabled; page stays fixed");
    label(c, 8, 218, paper, 14, "Pages: 1 colors  2 ramps  3 geometry  4 live  5 outputs");
    label(c, 8, 250, red, 14, "NOT FOR FABRICATION - bring-up firmware only");
    label(c, 8, 280, paper, 14, "https://github.com/YupenBob/hajivili");
    c.text(392, 8, "PAGE 0/6", mint, 14);
}
void drawColors(Canvas &c) {
    static constexpr Pixel bars[8] = {white,     rgb(0xffe000), rgb(0x00e8ff), rgb(0x00e000),
                                      rgb(0xff00ff), rgb(0xff0000), rgb(0x0000ff), black};
    static constexpr char names[8] = {'W', 'Y', 'C', 'G', 'M', 'R', 'B', 'K'};
    c.box(0, 0, W, H, black);
    for (int i = 0; i < 8; ++i)
        c.box(i * 60, 48, 60, H - 48, bars[i]);
    c.box(0, 0, W, 48, black);
    c.text(6, 4, "COLOR BARS: W Y C G M R B K", paper, 14);
    c.text(400, 4, "PAGE 1/6", mint, 14);
    for (int i = 0; i < 8; ++i) {
        char letter[2] = {names[i], 0};
        c.text(i * 60 + 24, 22, letter, paper, 18);
    }
    boxed(c, 0, H - 24, 140, 24, "BOTTOM LEFT", paper);
    boxed(c, W - 140, H - 24, 140, 24, "BOTTOM RIGHT", paper);
}
void drawRamps(Canvas &c) {
    for (int y = c.top; y < c.top + Stripe && y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            int v = (x * 255 + (W - 1) / 2) / (W - 1);
            Pixel p = black;
            if (y < 80)
                p = rgb((v << 16) | (v << 8) | v);
            else if (y < 160)
                p = rgb(v << 16);
            else if (y < 240)
                p = rgb(v << 8);
            else
                p = rgb(v);
            c.row(y)[x] = p;
        }
    }
    c.box(0, 0, W, 20, black);
    label(c, 6, 2, paper, 14, "RAMPS: GRAY / RED / GREEN / BLUE  (0-255)");
    c.text(400, 2, "PAGE 2/6", mint, 14);
    c.box(0, 80, W, 1, black);
    c.box(0, 160, W, 1, black);
    c.box(0, 240, W, 1, black);
    boxed(c, 0, 22, 130, 20, "GRAY 0-255", paper);
    boxed(c, 0, 88, 130, 20, "RED 0-255", paper);
    boxed(c, 0, 168, 130, 20, "GREEN 0-255", paper);
    boxed(c, 0, 248, 130, 20, "BLUE 0-255", paper);
}
void drawGeometry(Canvas &c) {
    for (int y = c.top; y < c.top + Stripe && y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            Pixel p = black;
            if (y < 160 && x < 240)
                p = ((x + y) & 1) ? white : black;
            else if (y < 160)
                p = (x & 1) ? white : black;
            else if (x < 240)
                p = (y & 1) ? white : black;
            else
                p = (((x >> 3) + (y >> 3)) & 1) ? white : black;
            c.row(y)[x] = p;
        }
    }
    c.box(239, 0, 2, H, rgb(0x00ff00));
    c.box(0, 159, W, 2, rgb(0x00ff00));
    c.box(0, 0, W, 2, red);
    c.box(0, H - 2, W, 2, red);
    c.box(0, 0, 2, H, red);
    c.box(W - 2, 0, 2, H, red);
    boxed(c, 6, 6, 150, 22, "1PX CHECKER", paper);
    boxed(c, 246, 6, 150, 22, "1PX VERTICAL", paper);
    boxed(c, 6, 166, 166, 22, "1PX HORIZONTAL", paper);
    boxed(c, 246, 166, 150, 22, "8PX CHECKER", paper);
    c.text(392, 6, "PAGE 3/6", mint, 14);
}
void drawLive(Canvas &c, const SelftestInfo &i) {
    c.box(0, 0, W, H, ink);
    c.box(0, 0, W, 2, gold);
    c.text(8, 6, "LIVE INPUT", paper, 26);
    c.text(360, 14, "PAGE 4/6", mint, 14);
    if (i.pcfAddress < 0)
        label(c, 8, 44, red, 14, "PCF: no device  raw: --");
    else if (!i.pcfRawOk)
        label(c, 8, 44, red, 14, "PCF 0x%02x  raw read error", i.pcfAddress);
    else
        label(c, 8, 44, mint, 14, "PCF 0x%02x  raw 0x%02x  raw-low 0x%02x  raw-high 0x%02x", i.pcfAddress,
              i.pcfRaw, uint8_t(~i.pcfRaw), i.pcfRaw);
    char low[64], high[64];
    keyLine(low, sizeof low, i.pcfRawOk, uint8_t(~i.pcfRaw));
    keyLine(high, sizeof high, i.pcfRawOk, i.pcfRaw);
    label(c, 8, 66, paper, 14, "LOW pressed:  %s", low);
    label(c, 8, 88, paper, 14, "HIGH pressed: %s", high);
    bool l3 = i.switchLow ? i.switchLevel[0] == 0 : i.switchLevel[0] != 0;
    bool r3 = i.switchLow ? i.switchLevel[1] == 0 : i.switchLevel[1] != 0;
    label(c, 8, 110, paper, 14, "SW: L3 level %d pressed %d   R3 level %d pressed %d",
          i.switchLevel[0], int(l3), i.switchLevel[1], int(r3));
    label(c, 8, 132, paper, 14, "ADC raw: LX %d  LY %d  RX %d  RY %d", i.axisRaw[0], i.axisRaw[1],
          i.axisRaw[2], i.axisRaw[3]);
    int ctr[4];
    for (int k = 0; k < 4; ++k) {
        int v = (i.axisRaw[k] - 2048) * 16;
        ctr[k] = (i.axisFlip & (1 << k)) ? -1 - v : v;
    }
    label(c, 8, 154, paper, 14, "ADC centered x16: LX %d  LY %d  RX %d  RY %d", ctr[0], ctr[1], ctr[2],
          ctr[3]);
    static constexpr char axisNames[4][3] = {"LX", "LY", "RX", "RY"};
    for (int k = 0; k < 4; ++k) {
        int y = 182 + k * 26;
        c.text(8, y, axisNames[k], mint, 14);
        c.box(44, y + 4, 392, 14, panel);
        c.box(239, y + 1, 2, 20, paper);
        if (!i.axisOk[k]) {
            c.text(52, y, "ERR", red, 14);
            continue;
        }
        int raw = i.axisRaw[k];
        if (raw < 0)
            raw = 0;
        if (raw > 4095)
            raw = 4095;
        int x1 = 44 + (raw * 392) / 4095;
        if (x1 >= 240)
            c.box(240, y + 4, x1 - 240, 14, axisColor);
        else
            c.box(x1, y + 4, 240 - x1, 14, gold);
    }
    if (i.bootControl)
        label(c, 8, 294, mint, 14, "BOOT: short=next page, hold 1s=invert");
    else
        label(c, 8, 294, red, 14, "BOOT control disabled");
}
void drawOutput(Canvas &c, const SelftestInfo &i) {
    c.box(0, 0, W, H, ink);
    c.box(0, 0, W, 2, gold);
    c.text(8, 6, "OUTPUT TEST", paper, 26);
    c.text(360, 14, "PAGE 5/6", mint, 14);
    if (i.ledsEnabled)
        label(c, 8, 50, mint, 14, "LED test enabled - cycling RED/YELLOW/GREEN/OFF");
    else
        label(c, 8, 50, red, 14, "LED test disabled in Kconfig");
    if (i.buzzerEnabled)
        label(c, 8, 72, mint, 14, "Buzzer %s", i.buzzerActive ? "ON" : "ready");
    else
        label(c, 8, 72, red, 14, "Buzzer test disabled in Kconfig");
    static constexpr Pixel colors[3] = {red, gold, mint};
    static constexpr char names[3][7] = {"RED", "YELLOW", "GREEN"};
    for (int k = 0; k < 3; ++k) {
        int x = 40 + k * 140;
        bool on = i.ledsEnabled && (i.ledState & (1 << k));
        c.round(x, 118, 120, 120, 18, on ? colors[k] : panel);
        c.text(x + 34, 250, names[k], on ? paper : slate, 18);
        c.text(x + 44, 274, on ? "ON" : "OFF", on ? white : paper, 14);
    }
    if (i.bootControl)
        label(c, 8, 298, mint, 14, "BOOT: short=next page, hold 1s=invert");
    else
        label(c, 8, 298, red, 14, "BOOT control disabled");
}
void drawPage(Canvas &c, const SelftestInfo &i) {
    switch (i.page) {
    case 0:
        drawOverview(c, i);
        break;
    case 1:
        drawColors(c);
        break;
    case 2:
        drawRamps(c);
        break;
    case 3:
        drawGeometry(c);
        break;
    case 4:
        drawLive(c, i);
        break;
    case 5:
        drawOutput(c, i);
        break;
    default:
        c.clear(dark);
        label(c, 8, 8, red, 18, "Unknown page %d", i.page);
        break;
    }
}
} // namespace
void renderSelftest(Hal &hal, const SelftestInfo &info) {
    for (int y = 0; y < H; y += Stripe) {
        Pixel *pixel = hal.acquire();
        Canvas c{pixel, y};
        c.clear(black);
        drawPage(c, info);
        hal.submit(0, y, W, pixel);
    }
    hal.present();
}
} // namespace hos
