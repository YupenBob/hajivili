#include "board.hpp"
#include "esp_log.h"
#include "nvs_flash.h"
#include "pins.hpp"
#include <cstdio>
#include <initializer_list>
namespace hos {
using namespace pins;
namespace {
#ifdef CONFIG_HOS_LIGHT_LOW
constexpr int lightOff = 1;
#else
constexpr int lightOff = 0;
#endif
#ifdef CONFIG_HOS_BEEP_LOW
constexpr int beepOff = 1;
#else
constexpr int beepOff = 0;
#endif
void silence(void *) {
    gpio_set_level(BUZZER, beepOff);
}
} // namespace
void Board::init() {
    auto err = nvs_flash_init_partition(CONFIG_HOS_SAVE);
    if (err == ESP_OK)
        err = nvs_open_from_partition(CONFIG_HOS_SAVE, "hos", NVS_READWRITE, &saves);
    if (err != ESP_OK)
        ESP_LOGE("HOS", "NVS disabled: %s", esp_err_to_name(err));
    displayInit();
    for (auto p : {LED_R, LED_Y, LED_G, BUZZER}) {
        ESP_ERROR_CHECK(gpio_set_level(p, p == BUZZER ? beepOff : lightOff));
        ESP_ERROR_CHECK(gpio_set_direction(p, GPIO_MODE_OUTPUT));
    }
    esp_timer_create_args_t timer{};
    timer.callback = silence;
    timer.name = "hos-tone";
    ESP_ERROR_CHECK(esp_timer_create(&timer, &buzzer));
    for (auto pin : {J_LEFT_SW, J_RIGHT_SW}) {
        ESP_ERROR_CHECK(gpio_set_direction(pin, GPIO_MODE_INPUT));
#ifdef CONFIG_HOS_SWITCH_LOW
        ESP_ERROR_CHECK(gpio_set_pull_mode(pin, GPIO_PULLUP_ONLY));
#else
        ESP_ERROR_CHECK(gpio_set_pull_mode(pin, GPIO_PULLDOWN_ONLY));
#endif
    }
    adc_oneshot_unit_init_cfg_t unit{};
    unit.unit_id = ADC_UNIT_1;
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit, &adc));
    adc_oneshot_chan_cfg_t cfg{};
    cfg.bitwidth = ADC_BITWIDTH_12;
    cfg.atten = ADC_ATTEN_DB_12;
    int i = 0;
    for (auto p : {J_LEFT_X, J_LEFT_Y, J_RIGHT_X, J_RIGHT_Y}) {
        adc_unit_t id;
        ESP_ERROR_CHECK(adc_oneshot_io_to_channel(p, &id, &channels[i]));
        ESP_ERROR_CHECK(id == ADC_UNIT_1 ? ESP_OK : ESP_ERR_INVALID_ARG);
        ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, channels[i++], &cfg));
    }
    ESP_LOGI("HOS", "ADC1 channels %d,%d,%d,%d", int(channels[0]), int(channels[1]), int(channels[2]),
             int(channels[3]));
    bool pcfDisabled = true;
#if CONFIG_HOS_PCF || defined(CONFIG_HOS_PCF_SCAN)
    i2c_master_bus_config_t bus{};
    bus.i2c_port = I2C_NUM_0;
    bus.sda_io_num = IO_SDA;
    bus.scl_io_num = IO_SCL;
    bus.clk_source = I2C_CLK_SRC_DEFAULT;
    bus.glitch_ignore_cnt = 7;
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus, &i2cbus));
    pcfDisabled = false;
    if (CONFIG_HOS_PCF) {
        if (!attachPcf(static_cast<uint8_t>(CONFIG_HOS_PCF)))
            ESP_LOGE("HOS", "PCF 0x%02x unavailable", CONFIG_HOS_PCF);
    } else {
        uint8_t found = scanPcf();
        if (found) {
            if (!attachPcf(found))
                ESP_LOGE("HOS", "PCF 0x%02x unavailable", found);
        } else
            ESP_LOGW("HOS", "PCF scan found no device");
    }
#endif
    if (pcfDisabled)
        ESP_LOGW("HOS", "PCF disabled (set HOS_PCF or enable HOS_PCF_SCAN)");
}
bool Board::attachPcf(uint8_t address) {
    i2c_device_config_t dev{};
    dev.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    dev.device_address = address;
    dev.scl_speed_hz = bus_hz;
    if (i2c_master_bus_add_device(i2cbus, &dev, &pcf) != ESP_OK) {
        pcf = nullptr;
        return false;
    }
    pcfAddr = address;
    uint8_t released = 0xff;
    if (i2c_master_transmit(pcf, &released, 1, 30) != ESP_OK)
        ESP_LOGW("HOS", "PCF 0x%02x accepted address but write failed", address);
    else
        ESP_LOGI("HOS", "PCF 0x%02x ready", address);
    return true;
}
uint8_t Board::scanPcf() {
    uint8_t first = 0;
    for (int base : {0x20, 0x38}) {
        for (int address = base; address < base + 8; ++address) {
            if (i2c_master_probe(i2cbus, address, 30) != ESP_OK)
                continue;
            ESP_LOGI("HOS", "I2C device found at 0x%02x", address);
            if (!first)
                first = static_cast<uint8_t>(address);
        }
    }
    return first;
}
Raw Board::scan() {
    Raw r;
    if (pcf) {
        uint8_t b;
        if (i2c_master_receive(pcf, &b, 1, 8) == ESP_OK) {
#ifdef CONFIG_HOS_PCF_LOW
            b ^= 0xff;
#endif
            r.keys = b;
        } else if (++errors % 256 == 1)
            ESP_LOGW("HOS", "PCF read failed");
    }
    for (int i = 0; i < 4; i++) {
        int value;
        if (adc_oneshot_read(adc, channels[i], &value) == ESP_OK) {
            int raw = (value - 2048) * 16;
            r.axis[i] = (CONFIG_HOS_AXIS_FLIP & (1 << i)) ? -1 - raw : raw;
        }
    }
#ifdef CONFIG_HOS_SWITCH_LOW
    constexpr int pressed = 0;
#else
    constexpr int pressed = 1;
#endif
    if (gpio_get_level(J_LEFT_SW) == pressed)
        r.keys |= L3;
    if (gpio_get_level(J_RIGHT_SW) == pressed)
        r.keys |= R3;
    return r;
}
void Board::status(Led s) {
    lights(s == Led::Alert, s == Led::Ready, s == Led::Playing);
}
void Board::tone(int, int ms) {
    esp_timer_stop(buzzer);
    gpio_set_level(BUZZER, !beepOff);
    if (esp_timer_start_once(buzzer, ms * 1000) != ESP_OK)
        silence(nullptr);
}
bool Board::pcfReadRaw(uint8_t &value) {
    if (!pcf)
        return false;
    uint8_t released = 0xff;
    if (i2c_master_transmit(pcf, &released, 1, 30) != ESP_OK)
        return false;
    return i2c_master_receive(pcf, &value, 1, 30) == ESP_OK;
}
bool Board::adcReadRaw(int raw[4]) {
    if (!adc) {
        for (int i = 0; i < 4; ++i)
            raw[i] = -1;
        return false;
    }
    bool ok = true;
    for (int i = 0; i < 4; ++i) {
        int value = -1;
        if (adc_oneshot_read(adc, channels[i], &value) == ESP_OK)
            raw[i] = value;
        else {
            raw[i] = -1;
            ok = false;
        }
    }
    return ok;
}
int Board::switchLevel(int which) const {
    if (which == 0)
        return gpio_get_level(J_LEFT_SW);
    if (which == 1)
        return gpio_get_level(J_RIGHT_SW);
    return -1;
}
void Board::lights(bool red, bool yellow, bool green) {
    gpio_set_level(LED_R, lightOff ^ int(red));
    gpio_set_level(LED_Y, lightOff ^ int(yellow));
    gpio_set_level(LED_G, lightOff ^ int(green));
}
bool Board::put(const char *key, const void *p, size_t n) {
    return saves && nvs_set_blob(saves, key, p, n) == ESP_OK && nvs_commit(saves) == ESP_OK;
}
bool Board::get(const char *key, void *p, size_t n) {
    size_t got = n;
    return saves && nvs_get_blob(saves, key, p, &got) == ESP_OK && got == n;
}
Rom Board::rom(int slot) {
    if (mapped) {
        esp_partition_munmap(mapping);
        mapped = false;
    }
    char label[17];
    int len = snprintf(label, sizeof label, "%s%d", CONFIG_HOS_ROM, slot + 1);
    if (len <= 0 || len > 16)
        return {};
    auto part = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, label);
    if (!part || part->subtype != 0x40)
        return {};
    const void *p;
    if (esp_partition_mmap(part, 0, part->size, ESP_PARTITION_MMAP_DATA, &p, &mapping) != ESP_OK)
        return {};
    mapped = true;
    auto b = static_cast<const uint8_t *>(p);
    if (*b == 0xff)
        return {};
    return {b, part->size};
}
} // namespace hos
