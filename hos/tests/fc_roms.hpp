#pragma once
#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <vector>

// HajiVILI 原创诊断程序，MIT。仅包含 6502 指令、条纹和色块。
// 代码均放在最后 8 KiB。$00 NMI 次数，$01 IRQ 次数，$02 状态，$03 手柄，$04 命中次数。
namespace fc_test {
enum Profile { Scroll, Split, Grid, Banks, DoubleSplit, Direct, Conflict };
constexpr const char *names[] = {"nrom-scroll",       "mmc3-split",   "nrom-grid", "cnrom-banks",
                                 "mmc3-two-irqs-dmc", "cnrom-direct", "cnrom-and"};
using Image = std::vector<uint8_t>;

inline Image generate(int profile, uint8_t channels = 31) {
    const bool two = profile == DoubleSplit;
    const bool mmc = profile == Split || two, grid = profile == Grid;
    const bool cn = profile == Banks || profile == Direct || profile == Conflict;
    unsigned prg = mmc ? 16 : grid ? 1 : 2, chr = mmc ? 16 : cn ? 4 : 1;
    unsigned patterns = 16 + prg * 16384;
    Image b(patterns + chr * 8192);
    uint8_t header[] = {
        'N', 'E', 'S', 0x1a, uint8_t(prg), uint8_t(chr), uint8_t(mmc ? 0x40 : cn ? 0x31 : grid ? 0 : 1)};
    std::copy(std::begin(header), std::end(header), b.begin());
    if (profile == Direct || profile == Conflict) {
        b[7] = 8;
        b[8] = profile == Direct ? 0x10 : 0x20;
    }
    // Background CHR, plus one sprite in table 1. Distinct CHR bits drive the bank tests.
    for (unsigned bank = 0; bank < (cn ? 4u : 1u); bank++) {
        unsigned base = patterns + 8192 * bank;
        if (cn)
            b[base + 32] = 0x90 + bank;
        for (unsigned y = 0; y < 8; y++) {
            b[base + y] = cn ? (bank & 1 ? 255 : 0) : grid ? 0xff : mmc ? 255 : 0xaa;
            b[base + y + 8] = cn ? (bank & 2 ? 255 : 0) : grid && y == 0 ? 0xff : 0;
            b[base + 4096 + y] = 0xff;
            b[base + 4096 + y + 16] = 0xff;
            if (mmc)
                b[base + 2048 + y + 8] = 0xff;
        }
    }
    unsigned pc = 0xe000;
    auto emit = [&](std::initializer_list<uint8_t> code) {
        for (auto byte : code) {
            if (pc >= 0x10000)
                throw std::runtime_error("program overflow");
            b.at(patterns - (0x10000 - pc++)) = byte;
        }
    };
    auto abs = [&](uint8_t op, unsigned addr) { emit({op, uint8_t(addr), uint8_t(addr >> 8)}); };
    auto set = [&](unsigned addr, uint8_t v) {
        emit({0xa9, v});
        abs(0x8d, addr);
    };
    auto branch = [&](uint8_t op, unsigned target) {
        int offset = int(target) - int(pc) - 2;
        if (offset < -128 || offset > 127)
            throw std::runtime_error("branch range");
        emit({op, uint8_t(offset)});
    };
    auto seek = [&](unsigned address) {
        if (pc > address)
            throw std::runtime_error("overlap");
        pc = address;
    };
    emit({0x78, 0xd8, 0xa2, 0xff, 0x9a}); // SEI CLD LDX #$ff TXS
    set(0x4017, 0x40);
    set(0x2000, 0);
    set(0x2001, 0);
    if (mmc)
        set(0xe000, 0);
    for (int i = 0; i < 6; i++)
        set(i, 0);
    for (int i = 0; i < 2; ++i)
        emit({0x2c, 2, 0x20, 0x10, 0xfb}); // BIT PPUSTATUS / BPL
    set(0x2006, 0x20);
    set(0x2006, 0);
    emit({0xa0, 8, 0xa2, 0, 0xa9, 0}); // clear two nametables
    unsigned clear = pc;
    abs(0x8d, 0x2007);
    emit({0xe8});
    branch(0xd0, clear);
    emit({0x88});
    branch(0xd0, clear);
    if (cn) {
        set(0xeff1, 3); // 3 AND 2 selects bank 2
        set(0x2006, 0);
        set(0x2006, 32);
        abs(0xad, 0x2007);
        abs(0xad, 0x2007);
        emit({0x85, 5}); // unique bank signature
        set(0xeff0, 0);
    }
    if (mmc) {
        for (unsigned i = 0; i < 8; i++) {
            constexpr uint8_t init[] = {0, 2, 4, 5, 6, 7, 3, 1};
            set(0x8000, i);
            set(0x8001, init[i]);
        }
        set(0xa001, 0x80);
        abs(0xad, 0x8000);
        abs(0x8d, 0x6000);
        set(0xa001, 0xc0);
        set(0x6000, 99);
        abs(0xad, 0x6000);
        emit({0x85, 5});
    }
    set(0x2006, 0x3f);
    set(0x2006, 0);
    for (int i = 0; i < 20; ++i) {
        constexpr uint8_t colors[] = {1, 0x16, 0x2a, 0x30};
        set(0x2007, i == 17 ? 0x27 : colors[i & 3]);
    }
    emit({0xa2, 0, 0xa9, 0xff, 0x9d, 0, 2, 0xe8, 0xd0, 0xfa}); // fill OAM page
    for (int i = 0; i < (grid ? 9 : 1); ++i) {
        set(0x200 + i * 4, 47);
        set(0x201 + i * 4, grid ? 1 : 0);
        set(0x202 + i * 4, 0);
        set(0x203 + i * 4, 32 + i * 20);
    }
    if (two) {
        // Repeating 17-byte DPCM waveform at $C000 in fixed PRG bank 30.
        for (int i = 0; i < 17; ++i)
            b[16 + 30 * 8192 + i] = i & 1 ? 0x33 : 0xf0;
        set(0x4010, 0x4f);
        set(0x4011, 64);
        set(0x4012, 0);
        set(0x4013, 1);
    }
    set(0x4015, two ? channels : 15);
    for (unsigned i = 0; i < 4; ++i) {
        set(0x4000 + i * 4, i == 2 ? 0xbf : 0xb6);
        set(0x4002 + i * 4, i == 3 ? 8 : 120 + 20 * i);
        set(0x4003 + i * 4, 8);
    }
    set(0x2006, 0);
    set(0x2006, 0);
    set(0x2000, grid ? 0xa0 : 0x88);
    emit({0x58}); // CLI
    unsigned loop = pc;
    if (profile == Scroll) {
        emit({0xa5, 0, 0xc5, 4, 0xf0,
              0xfa});                      // wait for NMI in RAM, avoid polling PPUSTATUS at vblank onset
        emit({0x2c, 2, 0x20, 0x70, 0xfb}); // BVS: wait for old hit to clear
        emit({0x2c, 2, 0x20, 0x50, 0xfb}); // BVC: wait for new hit
        emit({0xe6, 4, 0xa5, 0});
        abs(0x8d, 0x2005);
        set(0x2005, 0);
    }
    abs(0x4c, loop);
    seek(0xe400);          // NMI
    emit({0x48, 0xe6, 0}); // PHA INC $00
    abs(0xad, 0x2002);
    emit({0x85, 2});
    set(0x4016, 1);
    set(0x4016, 0);
    abs(0xad, 0x4016);
    emit({0x29, 1, 0x85, 3});
    if (grid) {
        emit({0x0a, 0x0a, 0x0a, 0x09, 32});
        abs(0x8d, 0x203);
    }
    set(0x2003, 0);
    set(0x4014, 2);
    if (mmc) {
        set(0x8000, 0);
        set(0x8001, 0);
        set(0xc000, 95);
        set(0xc001, 0);
        set(0xe001, 0);
    }
    if (cn) {
        emit({0xa5, 0, 0x29, 3});
        abs(0x8d, 0xeff0);
    }
    set(0x2005, 0);
    set(0x2005, 0);
    set(0x2001, 0x1e);
    emit({0x68, 0x40}); // PLA RTI
    seek(0xe500);       // IRQ changes background patterns for the lower screen
    emit({0x48, 0xe6, 1});
    if (mmc) {
        set(0xe000, 0);
        set(0x8000, 0);
        if (two) {
            emit({0xa5, 1, 0x29, 1, 0xf0, 0x17}); // even IRQ jumps to restore
            set(0x8001, 2);
            set(0xc000, 63);
            set(0xc001, 0);
            set(0xe001, 0);
            abs(0x4c, pc + 8); // skip restore
            set(0x8001, 0);
        } else {
            set(0x8001, 2);
        }
    }
    emit({0x68, 0x40});
    seek(0xeff0);
    emit({0xff, 2});
    seek(0xfffa);
    emit({0, 0xe4, 0, 0xe0, 0, 0xe5});
    if (mmc)
        b[16 + 3 * 8192] = 0x5a;
    return b;
}
} // namespace fc_test
