#include "apu.h"
#include <string.h>
// 单机一实例。24 kHz 单声道近似混音；每帧取走样本，振荡器状态随 CPU 快照保存。
static int16_t fifo[512];
static unsigned used;
unsigned apu_drain(int16_t *samples) {
    unsigned n = used;
    if (samples)
        memcpy(samples, fifo, n * sizeof(int16_t));
    used = 0;
    return n;
}
void apu_write(hos_apu *a, unsigned index, uint8_t v) {
    static const uint8_t lengths[] = {10, 254, 20, 2,  40, 4,  80, 6,  160, 8,  60, 10, 14, 12, 26, 14,
                                      12, 16,  24, 18, 48, 20, 96, 22, 192, 24, 72, 26, 16, 28, 32, 30};
    a->reg[index] = v;
    if (index == 21) {
        for (int i = 0; i < 4; i++)
            if (!(v & (1 << i)))
                a->length[i] = 0;
    } else if (index < 16 && index % 4 == 3) {
        int i = index / 4;
        if (a->reg[21] & (1 << i))
            a->length[i] = lengths[v >> 3];
        a->envelope[i] = 15;
        a->divider[i] = a->reg[i * 4] & 15;
        if (i == 2)
            a->reload = 1;
        else if (i < 2)
            a->phase[i] = 0;
    }
}
uint8_t apu_status(const hos_apu *a) {
    uint8_t r = 0;
    for (int i = 0; i < 4; i++)
        if (a->length[i])
            r |= 1 << i;
    return r;
}
static void quarter(hos_apu *a) {
    a->half ^= 1;
    for (int i = 0; i < 4; i++) {
        uint8_t reg = a->reg[i * 4];
        if (!a->half && a->length[i] && !(reg & (i == 2 ? 128 : 32)))
            --a->length[i];
        if (i == 2) {
            if (a->reload)
                a->linear = reg & 127;
            else if (a->linear)
                --a->linear;
            if (!(reg & 128))
                a->reload = 0;
        } else if (a->divider[i])
            --a->divider[i];
        else {
            a->divider[i] = reg & 15;
            if (a->envelope[i])
                --a->envelope[i];
            else if (reg & 32)
                a->envelope[i] = 15;
        }
    }
}
static int16_t sample(hos_apu *a) {
    static const unsigned noise[] = {4,   8,   16,  32,  64,  96,   128,  160,
                                     202, 254, 380, 508, 762, 1016, 2034, 4068};
    static const int duty[] = {1, 2, 4, 6};
    int sum = 0;
    for (int i = 0; i < 4; i++) {
        if (!a->length[i])
            continue;
        const uint8_t *r = a->reg + i * 4;
        int vol = (r[0] & 16) ? r[0] & 15 : a->envelope[i];
        unsigned timer = 1 + r[2] + ((r[3] & 7) << 8);
        if (i == 3) {
            unsigned limit = noise[r[2] & 15] * 24000u;
            if (!a->lfsr)
                a->lfsr = 1;
            a->phase[i] += 1789773;
            while (a->phase[i] >= limit) {
                a->phase[i] -= limit;
                unsigned bit = (a->lfsr ^ (a->lfsr >> ((r[2] & 128) ? 6 : 1))) & 1;
                a->lfsr = (a->lfsr >> 1) | (bit << 14);
            }
            sum += (a->lfsr & 1) ? vol : -vol;
        } else {
            if ((i == 2 && !a->linear) || timer < 3 || (i < 2 && timer < 9))
                continue;
            unsigned period = timer * (i == 2 ? 32 : 16) * 24000u;
            a->phase[i] = (a->phase[i] + 1789773u) % period;
            unsigned t = a->phase[i] / (period / 32);
            if (i == 2)
                sum += 2 * (int)(t < 16 ? t : 31 - t) - 15;
            else
                sum += ((int)t < duty[r[0] >> 6] * 4) ? vol : -vol;
        }
    }
    return (int16_t)(sum * 195);
}
void apu_tick(hos_apu *a, unsigned cycles) {
    a->clock += cycles;
    a->sample += cycles * 24000u;
    if (a->clock >= 7457) {
        a->clock -= 7457;
        quarter(a);
    }
    if (a->sample >= 1789773) {
        a->sample -= 1789773;
        if (used < 512)
            fifo[used++] = sample(a);
    }
}
