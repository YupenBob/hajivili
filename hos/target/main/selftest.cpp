#include "board.hpp"
#include "sdkconfig.h"
#include "ui/selftest_view.hpp"
#ifdef CONFIG_HOS_SELFTEST_BOOT
#include "driver/gpio.h"
#endif
#include "esp_chip_info.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_idf_version.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <cstdio>

namespace {
using namespace hos;
constexpr const char *TAG = "H1DIAG";
constexpr uint32_t liveRefreshUs = 500000;
constexpr uint32_t outputStepUs = 700000;
constexpr int buzzerMs = 80;
Board board;
SelftestInfo info;
bool inversion =
#ifdef CONFIG_HOS_INVERT
    true;
#else
    false;
#endif
bool redraw = true;
int outputState = 3;

void readIdentity() {
    info.version = esp_get_idf_version();
    info.build = __DATE__ " " __TIME__;
    uint32_t flash = 0;
    if (esp_flash_get_size(nullptr, &flash) == ESP_OK)
        info.flashBytes = flash;
    info.heapFree = esp_get_free_heap_size();
    info.heapMin = esp_get_minimum_free_heap_size();
    info.heapLargest = heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL);
}
void configureInfo() {
    info.lcdMhz = CONFIG_HOS_LCD_MHZ;
    info.madctl = CONFIG_HOS_MADCTL;
    info.invert = inversion;
    info.fullInit =
#ifdef CONFIG_HOS_LCD_FULL_INIT
        true;
#else
        false;
#endif
    info.pcfScan =
#ifdef CONFIG_HOS_PCF_SCAN
        true;
#else
        false;
#endif
    info.pcfLow =
#ifdef CONFIG_HOS_PCF_LOW
        true;
#else
        false;
#endif
    info.switchLow =
#ifdef CONFIG_HOS_SWITCH_LOW
        true;
#else
        false;
#endif
    info.axisFlip = CONFIG_HOS_AXIS_FLIP;
    info.ledsEnabled =
#ifdef CONFIG_HOS_SELFTEST_LEDS
        true;
#else
        false;
#endif
    info.buzzerEnabled =
#ifdef CONFIG_HOS_SELFTEST_BUZZER
        true;
#else
        false;
#endif
    info.bootControl =
#ifdef CONFIG_HOS_SELFTEST_BOOT
        true;
#else
        false;
#endif
}
void logIdentity() {
    esp_chip_info_t chip{};
    esp_chip_info(&chip);
    ESP_LOGI(TAG, "HOS driver self-test %s %s", __DATE__, __TIME__);
    ESP_LOGI(TAG, "IDF %s target %s chip %d cores %d revision %d reset %d", esp_get_idf_version(),
             CONFIG_IDF_TARGET, int(chip.model), int(chip.cores), int(chip.revision),
             int(esp_reset_reason()));
    ESP_LOGI(TAG, "flash %lu KiB heap %lu min %lu largest %lu",
             static_cast<unsigned long>(info.flashBytes / 1024), static_cast<unsigned long>(info.heapFree),
             static_cast<unsigned long>(info.heapMin), static_cast<unsigned long>(info.heapLargest));
    ESP_LOGI(TAG, "LCD SPI3 %d MHz MADCTL 0x%02x INV %d init %s", info.lcdMhz, int(info.madctl),
             int(info.invert), info.fullInit ? "full" : "minimal");
    ESP_LOGI(TAG, "PCF scan=%d fixed=0x%02x axisFlip=0x%x switchLow=%d pcfLow=%d", int(info.pcfScan),
             CONFIG_HOS_PCF, info.axisFlip, int(info.switchLow), int(info.pcfLow));
    ESP_LOGI(TAG, "pages=%d bootControl=%d leds=%d buzzer=%d", kSelftestPages, int(info.bootControl),
             int(info.ledsEnabled), int(info.buzzerEnabled));
}
void readInputs() {
    uint8_t raw = 0;
    info.pcfRawOk = board.pcfReadRaw(raw);
    if (info.pcfRawOk)
        info.pcfRaw = raw;
    info.pcfAddress = board.pcfAddress();
    int axes[4];
    board.adcReadRaw(axes);
    for (int i = 0; i < 4; ++i) {
        info.axisRaw[i] = axes[i];
        info.axisOk[i] = axes[i] >= 0;
    }
    info.switchLevel[0] = board.switchLevel(0);
    info.switchLevel[1] = board.switchLevel(1);
}
void logState() {
    ESP_LOGI(TAG,
             "pcf=%d raw=0x%02x ok=%d low=0x%02x high=0x%02x sw=%d/%d adc=%d,%d,%d,%d page=%d inv=%d",
             info.pcfAddress, info.pcfRaw, int(info.pcfRawOk), uint8_t(~info.pcfRaw), info.pcfRaw,
             info.switchLevel[0], info.switchLevel[1], info.axisRaw[0], info.axisRaw[1],
             info.axisRaw[2], info.axisRaw[3], info.page, int(inversion));
}
#ifdef CONFIG_HOS_SELFTEST_BOOT
bool bootPressed = false;
bool bootLong = false;
int64_t bootStart = 0;
void pollBoot(int64_t now) {
    const int level = gpio_get_level(GPIO_NUM_0);
    if (level == 0 && !bootPressed) {
        bootPressed = true;
        bootLong = false;
        bootStart = now;
    } else if (level != 0 && bootPressed) {
        if (!bootLong && now - bootStart < 1000000) {
            info.page = (info.page + 1) % kSelftestPages;
            redraw = true;
            ESP_LOGI(TAG, "page %d", info.page);
        }
        bootPressed = false;
    } else if (bootPressed && !bootLong && now - bootStart >= 1000000) {
        bootLong = true;
        inversion = !inversion;
        info.invert = inversion;
        board.setInversion(inversion);
        redraw = true;
        ESP_LOGI(TAG, "inversion %d", int(inversion));
    }
}
void setupBootButton() {
    ESP_ERROR_CHECK(gpio_set_direction(GPIO_NUM_0, GPIO_MODE_INPUT));
    ESP_ERROR_CHECK(gpio_set_pull_mode(GPIO_NUM_0, GPIO_PULLUP_ONLY));
}
#endif
} // namespace

// The HOS runtime defines this key virtual in app.cpp. The self-test replaces
// app.cpp, so it must define it here to emit Board's vtable.
namespace hos {
Raw Board::sample() {
    return scan();
}
} // namespace hos

extern "C" void app_main() {
    configureInfo();
    board.init();
    info.pcfAddress = board.pcfAddress();
    readIdentity();
    logIdentity();
    readInputs();
    info.page = 0;
#ifdef CONFIG_HOS_SELFTEST_BOOT
    setupBootButton();
#endif
    renderSelftest(board, info);
    redraw = false;
    int lastPage = info.page;
    int64_t nextLive = esp_timer_get_time() + liveRefreshUs;
    int64_t nextLog = esp_timer_get_time() + 500000;
    int64_t nextOutput = 0;
    int64_t buzzerUntil = 0;
    bool outputWas = false;
    for (;;) {
        const int64_t now = esp_timer_get_time();
        readInputs();
#ifdef CONFIG_HOS_SELFTEST_BOOT
        pollBoot(now);
#endif
        const bool onOutput = info.page == 5;
        if (onOutput && !outputWas) {
            outputState = 3;
            nextOutput = 0;
        }
        if (!onOutput && outputWas) {
            board.lights(false, false, false);
            info.ledState = 0;
            info.buzzerActive = false;
            redraw = true;
        }
        outputWas = onOutput;
        if (info.page != lastPage) {
            lastPage = info.page;
            redraw = true;
            nextLive = now;
        }
        if (onOutput && now >= nextOutput) {
            outputState = (outputState + 1) & 3;
            if (info.ledsEnabled) {
                board.lights(outputState == 0, outputState == 1, outputState == 2);
                info.ledState = outputState == 0 ? 1 : outputState == 1 ? 2 : outputState == 2 ? 4 : 0;
            } else
                info.ledState = 0;
            if (info.buzzerEnabled && outputState == 0) {
                board.tone(2700, buzzerMs);
                buzzerUntil = now + int64_t(buzzerMs) * 1000;
            }
            nextOutput = now + outputStepUs;
            redraw = true;
        } else if (info.page == 4 && now >= nextLive) {
            nextLive = now + liveRefreshUs;
            redraw = true;
        }
        info.buzzerActive = info.buzzerEnabled && now < buzzerUntil;
        if (redraw) {
            renderSelftest(board, info);
            redraw = false;
        }
        if (now >= nextLog) {
            nextLog = now + 500000;
            logState();
        }
        vTaskDelay(pdMS_TO_TICKS(15));
    }
}
