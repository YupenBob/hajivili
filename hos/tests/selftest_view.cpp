#include "hal/hal.hpp"
#include "ui/canvas.hpp"
#include "ui/selftest_view.hpp"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
namespace {
[[noreturn]] void fail(const char *message) {
    std::fprintf(stderr, "selftest_view: %s\n", message);
    std::exit(1);
}
void check(bool ok, const char *message) {
    if (!ok)
        fail(message);
}
class FrameHal final : public hos::Hal {
  public:
    std::vector<hos::Pixel> image;
    std::vector<hos::Pixel> stripe;
    bool presented{};
    FrameHal() : image(hos::W * hos::H, 0xdead), stripe(hos::W * hos::Stripe) {}
    uint64_t micros() override { return 0; }
    hos::Raw sample() override { return {}; }
    void status(hos::Led) override {}
    void tone(int, int) override {}
    void pcm(const int16_t *, size_t) override {}
    bool put(const char *, const void *, size_t) override { return true; }
    bool get(const char *, void *, size_t) override { return false; }
    hos::Rom rom(int) override { return {}; }
    hos::Pixel *acquire() override { return stripe.data(); }
    void submit(int x, int y, int width, hos::Pixel *p) override {
        for (int row = 0; row < hos::Stripe; ++row) {
            std::memcpy(&image[size_t(y + row) * hos::W + x], &p[row * hos::W + x],
                        size_t(width) * sizeof(hos::Pixel));
        }
    }
    void present() override { presented = true; }
};
void writeBmp(const std::string &path, const std::vector<hos::Pixel> &image) {
    const int w = hos::W, h = hos::H;
    const int rowBytes = (w * 3 + 3) & ~3;
    const int dataBytes = rowBytes * h;
    const uint32_t fileSize = 54u + uint32_t(dataBytes);
    std::ofstream out(path, std::ios::binary);
    check(bool(out), "cannot open BMP output");
    auto u16 = [&](uint16_t v) { out.write(reinterpret_cast<const char *>(&v), 2); };
    auto u32 = [&](uint32_t v) { out.write(reinterpret_cast<const char *>(&v), 4); };
    out.write("BM", 2);
    u32(fileSize);
    u16(0);
    u16(0);
    u32(54);
    u32(40);
    u32(uint32_t(w));
    u32(uint32_t(h));
    u16(1);
    u16(24);
    u32(0);
    u32(uint32_t(dataBytes));
    u32(2835);
    u32(2835);
    u32(0);
    u32(0);
    std::vector<char> row(size_t(rowBytes), 0);
    for (int y = h - 1; y >= 0; --y) {
        for (int x = 0; x < w; ++x) {
            hos::Pixel p = image[size_t(y) * w + x];
            int r = ((p >> 11) & 31) * 255 / 31;
            int g = ((p >> 5) & 63) * 255 / 63;
            int b = (p & 31) * 255 / 31;
            row[x * 3 + 0] = char(b);
            row[x * 3 + 1] = char(g);
            row[x * 3 + 2] = char(r);
        }
        out.write(row.data(), rowBytes);
    }
    check(out.good(), "BMP write failed");
}
} // namespace

int main(int argc, char **argv) {
    const std::string dir = argc > 1 ? argv[1] : ".";
    std::filesystem::create_directories(dir);
    hos::SelftestInfo info;
    info.version = "v5.4.2-preview";
    info.build = "host render";
    info.flashBytes = 4 * 1024 * 1024;
    info.heapFree = 201234;
    info.heapMin = 153210;
    info.heapLargest = 102400;
    info.lcdMhz = 20;
    info.madctl = 0x28;
    info.invert = true;
    info.fullInit = true;
    info.pcfScan = true;
    info.pcfLow = true;
    info.pcfAddress = 0x20;
    info.pcfRaw = 0xff;
    info.pcfRawOk = true;
    info.switchLevel[0] = 1;
    info.switchLevel[1] = 1;
    info.switchLow = true;
    info.axisRaw[0] = 2048;
    info.axisRaw[1] = 2048;
    info.axisRaw[2] = 2048;
    info.axisRaw[3] = 2048;
    for (bool &ok : info.axisOk)
        ok = true;
    info.axisFlip = 0;
    info.ledsEnabled = true;
    info.buzzerEnabled = true;
    info.bootControl = true;
    for (int page = 0; page < hos::kSelftestPages; ++page) {
        FrameHal hal;
        info.page = page;
        if (page == 4) {
            info.pcfRaw = 0xfe;
            info.axisRaw[0] = 2048;
            info.axisRaw[1] = 900;
            info.axisRaw[2] = 3300;
            info.axisRaw[3] = 2600;
            info.buzzerActive = false;
        }
        if (page == 5) {
            info.ledState = 2;
            info.buzzerActive = true;
        }
        hos::renderSelftest(hal, info);
        check(hal.presented, "present was not called");
        for (hos::Pixel p : hal.image)
            check(p != 0xdead, "page left unpainted pixels");
        if (page == 1) {
            static const hos::Pixel bars[8] = {
                hos::rgb(0xffffff), hos::rgb(0xffe000), hos::rgb(0x00e8ff), hos::rgb(0x00e000),
                hos::rgb(0xff00ff), hos::rgb(0xff0000), hos::rgb(0x0000ff), hos::rgb(0x000000)};
            for (int i = 0; i < 8; ++i)
                check(hal.image[size_t(200) * hos::W + i * 60 + 30] == bars[i],
                      "color bar order changed");
        }
        writeBmp(dir + "/selftest-page" + std::to_string(page) + ".bmp", hal.image);
    }
    return 0;
}
