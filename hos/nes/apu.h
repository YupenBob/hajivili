#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    uint16_t address, remaining, timer;
    uint8_t full, buffer, shift, bits, active, level, irq, dma, load;
} hos_dmc;
typedef struct {
    uint8_t reg[24], length[4], envelope[4], divider[4], start[4], linear, reload;
    uint8_t sweep[2], sweep_reload[2], phase[3], triangle, parity;
    uint8_t frame_irq, five_step, reset_delay;
    uint16_t period[3], timer[4], lfsr;
    unsigned clock, sample;
    int32_t dc;
    uint16_t first_sample;
    uint8_t half;
    hos_dmc dmc;
} hos_apu;

void apu_write(hos_apu *, unsigned, uint8_t);
uint8_t apu_status(hos_apu *);
void apu_tick(hos_apu *, unsigned);
void apu_dmc_supply(hos_apu *, uint8_t);
unsigned apu_drain(int16_t *samples);
#ifdef __cplusplus
}
#endif
