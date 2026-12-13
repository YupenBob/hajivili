// HajiVILI-H1 / H1 Stream. 仅目标编译候选，NOT FOR FABRICATION。
#include "sdkconfig.h"
#if defined(CONFIG_SPIRAM) || defined(CONFIG_FREERTOS_UNICORE)
#error "H1 Stream requires two cores and internal RAM"
#endif
#include "board.hpp"
#include "stream/wire.hpp"
#include "ui/canvas.hpp"
#include "esp_task_wdt.h"
#include "freertos/queue.h"
#ifdef CONFIG_HOS_STREAM_WIFI
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "nvs_flash.h"
#include <atomic>
#else
#include "driver/uart.h"
#include "esp_log.h"
#endif

namespace hos {
Raw Board::sample() {
    return scan();
}
namespace {
using namespace stream;
Board board;
QueueHandle_t latest;
Receiver receiver;
Packet rx{}, tx{};
#ifdef CONFIG_HOS_STREAM_WIFI
constexpr auto mode = "Wi-Fi  /  UDP";
std::atomic<bool> connected{false}, retry{true};
int sock = -1;
sockaddr_in peer{};
uint32_t allowed;
void event(void *, esp_event_base_t base, int32_t id, void *) {
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP)
        connected = true;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        connected = false;
        retry = true;
    }
}
bool setup() {
    wifi_config_t cfg{};
    constexpr auto ssid = CONFIG_HOS_STREAM_SSID, pass = CONFIG_HOS_STREAM_PASS;
    if (!*ssid || strlen(ssid) > sizeof cfg.sta.ssid || strlen(pass) < 8 ||
        strlen(pass) >= sizeof cfg.sta.password || inet_pton(AF_INET, CONFIG_HOS_STREAM_PC, &allowed) != 1)
        return false;
    memcpy(cfg.sta.ssid, ssid, strlen(ssid));
    memcpy(cfg.sta.password, pass, strlen(pass));
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, event, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, event, nullptr));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(CONFIG_HOS_STREAM_PORT);
    timeval timeout{0, 4000};
    return sock >= 0 && setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof timeout) == 0 &&
           bind(sock, reinterpret_cast<sockaddr *>(&addr), sizeof addr) == 0;
}
bool receive() {
    static uint64_t next = 0;
    auto now = board.micros();
    if (!connected) {
        if (now >= next && retry.exchange(false)) {
            if (esp_wifi_connect() != ESP_OK)
                retry = true;
            next = now + 1500000;
        }
        vTaskDelay(pdMS_TO_TICKS(10));
        return false;
    }
    sockaddr_in from{};
    socklen_t len = sizeof from;
    uint8_t bytes[Max + 1];
    int n = recvfrom(sock, bytes, sizeof bytes, 0, reinterpret_cast<sockaddr *>(&from), &len);
    if (n <= 0 || n > Max || from.sin_addr.s_addr != allowed ||
        (receiver.active() && from.sin_port != peer.sin_port))
        return false;
    if (!receiver.active())
        peer = from;
    memcpy(rx.b, bytes, n);
    rx.size = n;
    return true;
}
void sendPacket() {
    sendto(sock, tx.b, tx.size, MSG_DONTWAIT, reinterpret_cast<sockaddr *>(&peer), sizeof peer);
}
#else
constexpr auto mode = "USB  /  UART";
bool setup() {
    esp_log_level_set("*", ESP_LOG_NONE);
    uart_config_t cfg{};
    cfg.baud_rate = CONFIG_HOS_STREAM_BAUD;
    cfg.data_bits = UART_DATA_8_BITS;
    cfg.parity = UART_PARITY_DISABLE;
    cfg.stop_bits = UART_STOP_BITS_1;
    cfg.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
    cfg.source_clk = UART_SCLK_DEFAULT;
    return uart_param_config(UART_NUM_0, &cfg) == ESP_OK &&
           uart_driver_install(UART_NUM_0, 8192, 1024, 0, nullptr, 0) == ESP_OK;
}
bool receive() {
    static Parser parser;
    static uint8_t bytes[512];
    static int pos = 0, end = 0;
    if (pos >= end) {
        pos = 0;
        end = uart_read_bytes(UART_NUM_0, bytes, sizeof bytes, pdMS_TO_TICKS(2));
    }
    while (pos < end)
        if (parser.push(bytes[pos++], rx))
            return true;
    return false;
}
void sendPacket() {
    uint8_t buf[Framed];
    int n = frame(tx, buf);
    uart_write_bytes(UART_NUM_0, buf, n);
}
#endif
void local(const char *message) {
    board.status(Led::Ready);
    for (int y = 0; y < H; y += Stripe) {
        Canvas c{board.acquire(), y};
        c.gradient(0, H, slate, ink);
        c.logo(80, 92);
        c.text(124, 88, "H1 Stream", paper, 26);
        c.text(82, 137, mode, mint);
        c.text(82, 174, message, paper);
        c.text(82, 220, "L3 + R3    暂停 / 继续", gold, 14);
        board.submit(0, y, W, c.p);
    }
    board.present();
}
// 实体键两次稳定后更新。保留四个独立有符号轴，方向映射留给 PC。
void scanTask(void *) {
    unsigned prev = 0, stable = 0;
    for (;;) {
        Raw r = board.scan();
        stable ^= (r.keys ^ stable) & ~(prev ^ r.keys);
        prev = r.keys;
        r.keys = stable;
        xQueueOverwrite(latest, &r);
        vTaskDelay(pdMS_TO_TICKS(4));
    }
}
void streamTask(void *) {
    if (!setup()) {
        local("Check local config");
        vTaskDelete(nullptr);
        return;
    }
    local("Waiting for PC");
    ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
    uint64_t last = 0, next = 0, yield = 0;
    uint32_t serial = 0, frameNumber = 0, elapsed = 0;
    uint64_t firstPacket = 0;
    bool held = false, paused = false;
    Raw r;
    for (;;) {
        ESP_ERROR_CHECK(esp_task_wdt_reset());
        bool packet = receive();
        auto now = board.micros();
        xQueuePeek(latest, &r, 0);
        bool chord = (r.keys & (L3 | R3)) == (L3 | R3);
        if (chord && !held) {
            paused = !paused;
            receiver.reset();
            local(paused ? "暂停" : "Waiting for PC");
        }
        held = chord;
        if (receiver.active() && now - last > 1200000) {
            receiver.reset();
            local("Waiting for PC");
        }
        bool wasActive = receiver.active();
        if (!paused && !chord && packet && receiver.accept(rx, tx, board)) {
            if (rx.kind() == Video) {
                if (!firstPacket || rx.seq() != frameNumber) {
                    frameNumber = rx.seq();
                    firstPacket = now;
                    elapsed = 0;
                }
                // 最后一次 present 已 drain 两个 DMA 队列，重复 ACK 复用第一次完成的时间。
                if (tx.complete()) {
                    if (!elapsed)
                        elapsed = board.micros() - firstPacket;
                    tx.b[19] = 1;
                    put32(tx.b + 20, elapsed);
                    tx.finish();
                }
            }
            sendPacket();
            if (!wasActive) {
                firstPacket = 0;
                serial = 0;
                board.status(Led::Playing);
            }
            last = now;
        }
        if (receiver.active() && now >= next) {
            tx.input(receiver.active(), ++serial, r);
            sendPacket();
            next = now + 8000;
        }
        if (now >= yield) {
            yield = now + 20000;
            vTaskDelay(1);
        }
    }
}
} // namespace
void startStream() {
    board.init();
    latest = xQueueCreate(1, sizeof(Raw));
    ESP_ERROR_CHECK(latest ? ESP_OK : ESP_ERR_NO_MEM);
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(scanTask, "pad", 4096, nullptr, 6, nullptr, 0) == pdPASS
                        ? ESP_OK
                        : ESP_ERR_NO_MEM);
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(streamTask, "stream", 8192, nullptr, 5, nullptr, 1) == pdPASS
                        ? ESP_OK
                        : ESP_ERR_NO_MEM);
}
} // namespace hos
extern "C" void app_main() {
    hos::startStream();
}
