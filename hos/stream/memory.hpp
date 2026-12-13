#pragma once
#include "stream/encode.hpp"
#include <algorithm>
namespace hos::stream {
// 主机测试用 LCD。仅在桌面分配完整像素副本。
struct Memory {
    Screen image{};
    Pixel strip[W * Stripe]{};
    unsigned updates = 0, submissions = 0;
    Pixel *acquire() { return strip; }
    void submitRows(int x, int y, int w, int rows, Pixel *p) {
        for (int i = 0; i < rows; ++i)
            std::copy_n(p + i * W + x, w, image.data() + (i + y) * W + x);
        ++submissions;
    }
    void present() { ++updates; }
};
} // namespace hos::stream
