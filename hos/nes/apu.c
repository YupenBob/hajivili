#include "apu.h"
#include <string.h>

// HOS 单机一实例，每帧排空 PCM。快照只包括产生后续样本所需的状态。
static int16_t fifo[512];
static unsigned used;
unsigned apu_drain(int16_t *samples) {
    unsigned n = used;
    if (samples)
        memcpy(samples, fifo, n * sizeof(int16_t));
    used = 0;
    return n;
}

static void restart(hos_apu *a) {
    a->dmc.address = 0xc000 + 64 * a->reg[18];
    a->dmc.remaining = 16 * a->reg[19] + 1;
}

void apu_dmc_supply(hos_apu *a, uint8_t byte) {
    hos_dmc *d = &a->dmc;
    if (d->full || !d->remaining)
        return;
    d->dma = d->load = 0;
    d->buffer = byte;
    d->full = 1;
    if (!++d->address)
        d->address = 0x8000;
    if (!--d->remaining) {
        if (a->reg[16] & 64)
            restart(a);
        else if (a->reg[16] & 128)
            d->irq = 1;
    }
}

void apu_write(hos_apu *a, unsigned index, uint8_t v) {
    static const uint8_t lengths[] = {10, 254, 20, 2,  40, 4,  80, 6,  160, 8,  60, 10, 14, 12, 26, 14,
                                      12, 16,  24, 18, 48, 20, 96, 22, 192, 24, 72, 26, 16, 28, 32, 30};
    if (index >= sizeof a->reg)
        return;
    a->reg[index] = v;
    unsigned i = index / 4;
    if (index == 23) { // $4017 立即抑制 IRQ，定序器在之后的 APU 周期重置。
        if (v & 64)
            a->frame_irq = 0;
        a->reset_delay = a->parity ? 3 : 4;
    } else if (index == 21) {
        for (unsigned j = 0; j < 4; ++j)
            if (!(v & (1 << j)))
                a->length[j] = 0;
        a->dmc.irq = 0;
        if (!(v & 16)) {
            a->dmc.remaining = 0;
            a->dmc.dma = a->dmc.load = 0;
        } else if (!a->dmc.remaining) {
            restart(a);
            a->dmc.load = !a->dmc.full;
        }
    } else if (index == 16 && !(v & 128)) {
        a->dmc.irq = 0;
    } else if (index == 17) {
        a->dmc.level = v & 127;
    } else if (index == 1 || index == 5) {
        a->sweep_reload[i] = 1;
    } else if (i < 3 && index % 4 == 2) {
        a->period[i] = (a->period[i] & 0x700) | v;
    } else if (i < 4 && index % 4 == 3) {
        if (a->reg[21] & (1 << i))
            a->length[i] = lengths[v >> 3];
        if (i < 3)
            a->period[i] = (a->period[i] & 255) | ((v & 7) << 8);
        if (i == 2)
            a->reload = 1;
        else
            a->start[i] = 1;
        if (i < 2)
            a->phase[i] = 0;
    }
}

uint8_t apu_status(hos_apu *a) {
    uint8_t r = (a->frame_irq << 6) | (a->dmc.irq << 7) | (a->dmc.remaining ? 16 : 0);
    a->frame_irq = 0;
    for (int i = 0; i < 4; i++)
        if (a->length[i])
            r |= 1 << i;
    return r;
}

static int sweep_target(const hos_apu *a, int i) {
    int period = a->period[i], reg = a->reg[4 * i + 1];
    int delta = period >> (reg & 7);
    return (reg & 8) ? period - delta - (i == 0) : period + delta;
}

static void clock_units(hos_apu *a, int half) {
    for (int i = 0; i < 4; ++i) {
        uint8_t reg = a->reg[i * 4];
        if (half && a->length[i] && !(reg & (i == 2 ? 128 : 32)))
            --a->length[i];
        if (i == 2) {
            if (a->reload)
                a->linear = reg & 127;
            else if (a->linear)
                --a->linear;
            if (!(reg & 128))
                a->reload = 0;
        } else if (a->start[i]) {
            a->start[i] = 0;
            a->divider[i] = reg & 15;
            a->envelope[i] = 15;
        } else if (a->divider[i])
            --a->divider[i];
        else {
            a->divider[i] = reg & 15;
            if (a->envelope[i])
                --a->envelope[i];
            else if (reg & 32)
                a->envelope[i] = 15;
        }
        if (i < 2 && half) {
            int sweep = a->reg[i * 4 + 1];
            int target = sweep_target(a, i);
            if (!a->sweep[i] && (sweep & 128) && (sweep & 7) && a->period[i] >= 8 && target >= 0 &&
                target <= 2047)
                a->period[i] = target;
            if (!a->sweep[i] || a->sweep_reload[i]) {
                a->sweep[i] = (sweep >> 4) & 7;
                a->sweep_reload[i] = 0;
            } else
                --a->sweep[i];
        }
    }
}

static void sequencer(hos_apu *a) {
    if (a->reset_delay && !--a->reset_delay) {
        a->clock = 0;
        a->five_step = a->reg[23] >> 7;
        if (a->five_step)
            clock_units(a, 1);
        return;
    }
    unsigned c = ++a->clock;
    if (c == 7457 || c == 22371)
        clock_units(a, 0);
    else if (c == 14913 || c == (a->five_step ? 37281u : 29829u))
        clock_units(a, 1);
    if (!a->five_step && c >= 29828 && !(a->reg[23] & 64))
        a->frame_irq = 1;
    if (c >= (a->five_step ? 37282u : 29830u))
        a->clock = 0;
}

static void shift_byte(hos_dmc *d) {
    d->bits = 8;
    d->active = d->full;
    d->shift = d->buffer;
    d->full = 0;
}
static void oscillators(hos_apu *a) {
    static const uint16_t noise[] = {4,   8,   16,  32,  64,  96,   128,  160,
                                     202, 254, 380, 508, 762, 1016, 2034, 4068};
    static const uint16_t rates[] = {428, 380, 340, 320, 286, 254, 226, 214,
                                     190, 160, 142, 128, 106, 84,  72,  54};
    if ((a->parity ^= 1)) {
        for (int i = 0; i < 2; ++i) {
            if (a->timer[i])
                --a->timer[i];
            else {
                a->timer[i] = a->period[i];
                a->phase[i] = (a->phase[i] + 1) & 7;
            }
        }
    }
    if (a->timer[2])
        --a->timer[2];
    else {
        a->timer[2] = a->period[2];
        if (a->length[2] && a->linear && a->period[2] > 1) {
            unsigned p = a->phase[2] = (a->phase[2] + 1) & 31;
            a->triangle = p < 16 ? 15 - p : p - 16;
        }
    }
    if (a->timer[3])
        --a->timer[3];
    else {
        a->timer[3] = noise[a->reg[14] & 15] - 1;
        unsigned r = a->lfsr ? a->lfsr : 1;
        unsigned tap = a->reg[14] & 128 ? 6 : 1;
        a->lfsr = (r >> 1) | (((r ^ (r >> tap)) & 1) << 14);
    }
    hos_dmc *d = &a->dmc;
    if (d->timer)
        --d->timer;
    else {
        d->timer = rates[a->reg[16] & 15] - 1;
        if (!d->bits)
            shift_byte(d); // power-on output unit
        if (d->active) {
            int level = d->level + ((d->shift & 1) ? 2 : -2);
            if (level >= 0 && level <= 127)
                d->level = level;
        }
        d->shift >>= 1;
        // Empty the sample buffer as the eighth bit finishes, so the next
        // memory fetch can start before the next timer edge.
        if (!--d->bits)
            shift_byte(d);
    }
}

static unsigned volume(const hos_apu *a, int i) {
    uint8_t r = a->reg[i * 4];
    return (r & 16) ? (r & 15) : a->envelope[i];
}

// NESdev APU Mixer 的两组非线性近似，按 32767 缩放。整数系数避免目标浮点运算。
static unsigned mix(const hos_apu *a) {
    static const uint8_t duty[] = {0x02, 0x06, 0x1e, 0xf9};
    unsigned pulse = 0;
    for (int i = 0; i < 2; ++i)
        if (a->length[i] && a->period[i] >= 8 && sweep_target(a, i) <= 2047 &&
            (duty[a->reg[i * 4] >> 6] & (1u << (a->phase[i] & 7))))
            pulse += volume(a, i);
    unsigned noise = a->length[3] && !(a->lfsr & 1) ? volume(a, 3) : 0;
    unsigned tnd = 3 * a->triangle + 2 * noise + a->dmc.level;
    return 3129904u * pulse / (8128 + 100 * pulse) + 5362975u * tnd / (24329 + 100 * tnd);
}

static int16_t filter(hos_apu *a, int value) {
    int centered = value - a->dc / 64;
    a->dc += centered;
    return centered < -32768 ? -32768 : centered > 32767 ? 32767 : centered;
}

void apu_tick(hos_apu *a, unsigned cycles) {
    while (cycles--) {
        sequencer(a);
        oscillators(a);
        // Average two nonlinear mixes per 24 kHz sample before DC rejection.
        a->sample += 48000;
        if (a->sample >= 1789773) {
            a->sample -= 1789773;
            unsigned value = mix(a);
            if ((a->half ^= 1)) {
                a->first_sample = value;
                continue;
            }
            int16_t v = filter(a, (value + a->first_sample + 1) / 2);
            if (used < 512)
                fifo[used++] = v;
        }
    }
}
