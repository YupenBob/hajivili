#pragma once
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_partition.h"
#include "esp_timer.h"
#include "hal/hal.hpp"
#include "nvs.h"
namespace hos {
class Board final : public Hal {
    struct Batch {
        Pixel *data{};
        spi_transaction_t tx[6]{};
        bool busy = false;
    } batches[2];
    int next = 0;
    spi_device_handle_t lcd{};
    adc_oneshot_unit_handle_t adc{};
    adc_channel_t channels[4]{};
    i2c_master_bus_handle_t i2cbus{};
    i2c_master_dev_handle_t pcf{};
    uint8_t pcfAddr{};
    nvs_handle_t saves{};
    bool mapped = false;
    esp_partition_mmap_handle_t mapping{};
    esp_timer_handle_t buzzer{};
    unsigned errors = 0;
    void displayInit();
    void drain(Batch &);
    void command(uint8_t cmd, const uint8_t *data = nullptr, int n = 0);
    bool attachPcf(uint8_t address);
    uint8_t scanPcf();

  public:
    void init();
    uint64_t micros() override { return esp_timer_get_time(); }
    Raw sample() override;
    Raw scan();
    int pcfAddress() const { return pcf ? static_cast<int>(pcfAddr) : -1; }
    bool pcfReadRaw(uint8_t &value);
    bool adcReadRaw(int raw[4]);
    int switchLevel(int which) const;
    void lights(bool red, bool yellow, bool green);
    void setMadctl(uint8_t value);
    void setInversion(bool on);
    void status(Led) override;
    void tone(int hz, int ms) override;
    void pcm(const int16_t *, size_t) override {} // 有源蜂鸣器不输出 PCM
    bool put(const char *, const void *, size_t) override;
    bool get(const char *, void *, size_t) override;
    Rom rom(int) override;
    Pixel *acquire() override;
    void submit(int, int, int, Pixel *) override;
    void present() override;
};
} // namespace hos
