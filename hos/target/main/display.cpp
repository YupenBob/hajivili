#include "board.hpp"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "pins.hpp"
#include <cstring>
#include <initializer_list>
namespace hos {
namespace {
void IRAM_ATTR dc(spi_transaction_t *t) {
    gpio_set_level(pins::LCD_DC, t->user != nullptr);
}
void wait(int ms) {
    vTaskDelay(pdMS_TO_TICKS(ms));
}
} // namespace
void Board::command(uint8_t cmd, const uint8_t *data, int n) {
    spi_transaction_t t{};
    t.length = 8;
    t.tx_buffer = &cmd;
    ESP_ERROR_CHECK(spi_device_polling_transmit(lcd, &t));
    if (n) {
        t.length = n * 8;
        t.tx_buffer = data;
        t.user = this;
        ESP_ERROR_CHECK(spi_device_polling_transmit(lcd, &t));
    }
}
void Board::displayInit() {
    using namespace pins;
    for (auto pin : {LCD_DC, LCD_RST})
        ESP_ERROR_CHECK(gpio_set_direction(pin, GPIO_MODE_OUTPUT));
    spi_bus_config_t bus{};
    bus.mosi_io_num = LCD_MOSI;
    bus.miso_io_num = -1;
    bus.sclk_io_num = LCD_SCK;
    bus.quadwp_io_num = -1;
    bus.quadhd_io_num = -1;
    bus.max_transfer_sz = W * Stripe * 2;
    ESP_ERROR_CHECK(spi_bus_initialize(SPI3_HOST, &bus, SPI_DMA_CH_AUTO));
    spi_device_interface_config_t dev{};
    dev.clock_speed_hz = CONFIG_HOS_LCD_MHZ * 1000000;
    dev.spics_io_num = LCD_CS;
    dev.queue_size = 12;
    dev.pre_cb = dc;
    ESP_ERROR_CHECK(spi_bus_add_device(SPI3_HOST, &dev, &lcd));
    for (auto &b : batches) {
        b.data =
            static_cast<Pixel *>(heap_caps_malloc(W * Stripe * 2, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL));
        ESP_ERROR_CHECK(b.data ? ESP_OK : ESP_ERR_NO_MEM);
    }
    gpio_set_level(LCD_RST, 0);
    wait(20);
    gpio_set_level(LCD_RST, 1);
    wait(130);
    command(0x01);
    wait(150);
    command(0x11);
    wait(120);
#ifdef CONFIG_HOS_LCD_FULL_INIT
    // ST7796S extended initialization values follow TFT_eSPI ST7796_Init.h
    // (mixed MIT/BSD upstream; see third_party/README.md) and remain a
    // candidate for the unverified panel SKU.
    auto send = [&](uint8_t cmd, std::initializer_list<uint8_t> data) {
        command(cmd, data.begin(), static_cast<int>(data.size()));
    };
    send(0xF0, {0xC3});
    send(0xF0, {0x96});
#endif
    const uint8_t rotation = CONFIG_HOS_MADCTL, format = 0x55;
    command(0x36, &rotation, 1);
    command(0x3a, &format, 1);
#ifdef CONFIG_HOS_LCD_FULL_INIT
    send(0xB4, {0x01});
    send(0xB6, {0x80, 0x02, 0x3B});
    send(0xE8, {0x40, 0x8A, 0x00, 0x00, 0x29, 0x19, 0xA5, 0x33});
    send(0xC1, {0x06});
    send(0xC2, {0xA7});
    send(0xC5, {0x18});
    wait(120);
    send(0xE0, {0xF0, 0x09, 0x0B, 0x06, 0x04, 0x15, 0x2F, 0x54, 0x42, 0x3C, 0x17, 0x14, 0x18, 0x1B});
    send(0xE1,
         {0xE0, 0x09, 0x0B, 0x06, 0x04, 0x03, 0x2B, 0x43, 0x42, 0x3B, 0x16, 0x14, 0x17, 0x1B});
    wait(120);
    send(0xF0, {0x3C});
    send(0xF0, {0x69});
    wait(120);
#endif
#ifdef CONFIG_HOS_INVERT
    constexpr bool inversion = true;
    command(0x21);
#else
    constexpr bool inversion = false;
    command(0x20);
#endif
    command(0x13);
    command(0x29);
    wait(20);
#ifdef CONFIG_HOS_LCD_FULL_INIT
    constexpr const char *initMode = "full";
#else
    constexpr const char *initMode = "minimal";
#endif
    ESP_LOGI("LCD", "ST7796S %s init, SPI3 %d MHz, MADCTL 0x%02x, inversion %d", initMode,
             CONFIG_HOS_LCD_MHZ, int(rotation), int(inversion));
}
void Board::drain(Batch &b) {
    if (!b.busy)
        return;
    for (auto &t : b.tx) {
        spi_transaction_t *done = nullptr;
        ESP_ERROR_CHECK(spi_device_get_trans_result(lcd, &done, pdMS_TO_TICKS(500)));
        ESP_ERROR_CHECK(done == &t ? ESP_OK : ESP_ERR_INVALID_STATE);
    }
    b.busy = false;
}
Pixel *Board::acquire() {
    auto &b = batches[next];
    drain(b);
    return b.data;
}
void Board::submit(int x, int y, int w, Pixel *p) {
    auto &b = batches[next];
    // 原地收拢局部窗口。目标位置总在源位置之前，可按行正向写。
    for (int j = 0; j < Stripe; j++)
        for (int i = 0; i < w; i++)
            p[j * w + i] = __builtin_bswap16(p[j * W + x + i]);
    std::memset(b.tx, 0, sizeof b.tx);
    auto pair = [&](int i, uint8_t cmd, int first, int last) {
        auto &c = b.tx[i], &d = b.tx[i + 1];
        c.length = 8;
        c.flags = SPI_TRANS_USE_TXDATA;
        c.tx_data[0] = cmd;
        d.user = this;
        if (i == 4) {
            d.length = w * Stripe * 16;
            d.tx_buffer = p;
            return;
        }
        d.length = 32;
        d.flags = SPI_TRANS_USE_TXDATA;
        d.tx_data[0] = first >> 8;
        d.tx_data[1] = first;
        d.tx_data[2] = last >> 8;
        d.tx_data[3] = last;
    };
    pair(0, 0x2a, x, x + w - 1);
    pair(2, 0x2b, y, y + Stripe - 1);
    pair(4, 0x2c, 0, 0);
    for (auto &t : b.tx)
        ESP_ERROR_CHECK(spi_device_queue_trans(lcd, &t, pdMS_TO_TICKS(500)));
    b.busy = true;
    next ^= 1;
}
void Board::present() {
    drain(batches[next]);
    drain(batches[next ^ 1]);
}
void Board::setMadctl(uint8_t value) {
    present();
    command(0x36, &value, 1);
    ESP_LOGI("LCD", "MADCTL set to 0x%02x", int(value));
}
void Board::setInversion(bool on) {
    present();
    command(on ? 0x21 : 0x20);
    ESP_LOGI("LCD", "inversion %d", int(on));
}
} // namespace hos
