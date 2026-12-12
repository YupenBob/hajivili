#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>
// HajiVILI 原创的 iNES 小程序，仅在测试时生成。无外部 ROM 或素材。
inline std::vector<uint8_t> probe() {
    std::vector<uint8_t> b(16 + 16384 + 8192);
    uint8_t header[] = {'N', 'E', 'S', 0x1a, 1, 1};
    std::copy(std::begin(header), std::end(header), b.begin());
    unsigned w = 16;
    auto emit = [&](std::initializer_list<uint8_t> bytes) {
        for (auto c : bytes)
            b[w++] = c;
    };
    auto store = [&](uint16_t addr, uint8_t v) {
        emit({0xa9, v, 0x8d, uint8_t(addr), uint8_t(addr >> 8)});
    };
    emit({0x78, 0xd8, 0x18, 0xa9, 0x15, 0x69, 0x2a, 0x85, 0x02}); // SEI CLD CLC LDA ADC STA $02
    store(0x4015, 1);
    store(0x4000, 0xbf);
    store(0x4002, 0x84);
    store(0x4003, 0x08);
    uint16_t loop = 0x8000 + w - 16;
    emit({0x2c, 0x02, 0x20, 0x10, 0xfb}); // BIT $2002 / BPL 等待垂直空白
    store(0x4016, 1);
    store(0x4016, 0);
    emit({0xad, 0x16, 0x40, 0x29, 1, 0x85, 3}); // 读取 A 至 $03
    store(0x2006, 0x3f);
    store(0x2006, 0);
    store(0x2007, 0x01);
    emit({0xa5, 3, 0x09, 0x28, 0x8d, 7, 0x20}); // 按 A 切换前景色
    store(0x2007, 0x2c);
    store(0x2007, 0x30);
    store(0x2006, 0);
    store(0x2006, 0);
    store(0x2001, 0x0a);
    emit({0x4c, uint8_t(loop), uint8_t(loop >> 8)});
    for (int i = 0; i < 6; i += 2)
        b[16 + 16384 - 5 + i] = 0x80;
    uint8_t tile[] = {0x00, 0x18, 0x18, 0x7e, 0x7e, 0x18, 0x18, 0x00,
                      0x00, 0x00, 0x18, 0x3c, 0x3c, 0x18, 0x00, 0x00};
    std::copy(std::begin(tile), std::end(tile), b.begin() + 16 + 16384);
    return b;
}
