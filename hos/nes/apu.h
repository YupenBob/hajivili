#pragma once
#include <stdint.h>
typedef struct {
    uint8_t reg[24], length[4], envelope[4], divider[4], linear, reload, half;
    unsigned clock, sample, phase[4], lfsr;
} hos_apu;
void apu_write(hos_apu *, unsigned, uint8_t);
uint8_t apu_status(const hos_apu *);
void apu_tick(hos_apu *, unsigned);
#ifdef __cplusplus
extern "C" {
#endif
unsigned apu_drain(int16_t *samples);
#ifdef __cplusplus
}
#endif
