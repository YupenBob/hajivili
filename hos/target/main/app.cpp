#include "sdkconfig.h"
#if defined(CONFIG_SPIRAM) || defined(CONFIG_FREERTOS_UNICORE)
#error "HOS R1 requires a dual-core build with internal RAM only"
#endif
#include "board.hpp"
#include "core/runtime.hpp"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "freertos/semphr.h"
#include "nes/nes.hpp"
#include "third_party/agnes/agnes.h"
#include <algorithm>
#include <cstring>
namespace hos {
namespace {
Board hw;
Input input;
Settings prefs;
Raw raw;
portMUX_TYPE inputLock = portMUX_INITIALIZER_UNLOCKED;
View pending;
uint8_t indexed[nes::Screen];
SemaphoreHandle_t empty, ready;
uint64_t edgeTime = 0, pendingEdge = 0;
void scanTask(void *) {
    for (;;) {
        Raw r = hw.scan();
        auto time = hw.micros();
        portENTER_CRITICAL(&inputLock);
        if (r.keys & ~raw.keys)
            edgeTime = time;
        raw = r;
        input.poll(r, prefs);
        portEXIT_CRITICAL(&inputLock);
        vTaskDelay(pdMS_TO_TICKS(4));
    }
}
void renderTask(void *) {
    Renderer render;
    ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
    unsigned frames = 0, transfers = 0;
    uint64_t total = 0, previous = hw.micros();
    for (;;) {
        ESP_ERROR_CHECK(esp_task_wdt_reset());
        if (!xSemaphoreTake(ready, pdMS_TO_TICKS(500)))
            continue;
        auto px = render.render(hw, pending);
        auto now = hw.micros();
        if (!frames)
            ESP_LOGI("LCD", "first completed us=%llu", now);
        if (pendingEdge && px)
            ESP_LOGI("LCD", "button sample to DMA completion us=%llu", now - pendingEdge);
        xSemaphoreGive(empty);
        total += px;
        transfers += px != 0;
        if (++frames % 120 == 0) {
            ESP_LOGI("LCD", "120 presentations us=%llu DMA frames=%u pixels=%llu min_heap=%lu stack=%u",
                     now - previous, transfers, total, (unsigned long)esp_get_minimum_free_heap_size(),
                     unsigned(uxTaskGetStackHighWaterMark(nullptr)));
            previous = now;
            total = transfers = 0;
        }
        vTaskDelay(1);
    }
}
void gameTask(void *) {
    Runtime rt(hw);
    ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
    uint64_t deadline = hw.micros(), lastEdge = 0;
    unsigned missed = 0, steps = 0, fcTicks = 0;
    uint64_t window = deadline, fcTime = 0;
    bool dirty = true;
    for (;;) {
        ESP_ERROR_CHECK(esp_task_wdt_reset());
        // 锁内只消费按键边沿，不调用存储、模拟器和外设 API。
        portENTER_CRITICAL(&inputLock);
        Keys keys = input.read();
        if (keys.hit && edgeTime)
            lastEdge = edgeTime;
        edgeTime = keys.hit ? 0 : edgeTime;
        prefs = rt.view.prefs;
        portEXIT_CRITICAL(&inputLock);
        auto old = rt.view.scene;
        int toast = rt.view.toast;
        bool fc = old == Play && rt.view.game.title == FC;
        auto start = hw.micros();
        // Only the game task takes empty. A busy display may finish during this tick,
        // but a skipped image must never be published as the new frame.
        bool video = !fc || (keys.hit & Menu) || uxSemaphoreGetCount(empty);
        rt.tick(keys, video);
        hw.pollTransfer(rt.view.scene == Home);
        if (fc) {
            ++fcTicks;
            fcTime += hw.micros() - start;
        }
        auto &v = rt.view;
        dirty |= keys.repeat || old != v.scene || v.scene == Play || (toast && !v.toast);
        // 队列深度为一。DMA 未完成时继续推进逻辑，下一次只提交最新画面。
        if (dirty && video && xSemaphoreTake(empty, 0)) {
            pending = v;
            if (v.scene == Play && v.game.title == FC) {
                std::memcpy(indexed, v.screen, sizeof indexed);
                pending.screen = indexed;
            } else
                pending.screen = nullptr;
            pendingEdge = lastEdge;
            lastEdge = 0;
            dirty = false;
            xSemaphoreGive(ready);
        } else if (dirty)
            ++missed;
        if (++steps % 600 == 0) {
            auto now = hw.micros();
            ESP_LOGI(
                "HOS", "600 ticks us=%llu FC ticks=%u FC compute us=%llu skipped snapshots=%u stack=%u",
                now - window, fcTicks, fcTime, missed, unsigned(uxTaskGetStackHighWaterMark(nullptr)));
            window = now;
            fcTime = fcTicks = missed = 0;
        }
        deadline += 16666 + (steps % 3 != 0);
        auto now = hw.micros();
        if (now > deadline + 50000)
            deadline = now;
        vTaskDelay(deadline > now ? std::max(1u, unsigned((deadline - now) / 1000)) : 1u);
    }
}
} // namespace
Raw Board::sample() {
    portENTER_CRITICAL(&inputLock);
    Raw r = raw;
    portEXIT_CRITICAL(&inputLock);
    return r;
}
void boot() {
    ESP_LOGI("HOS", "HajiVILI-H1 R1 candidate, NOT FOR FABRICATION, reset=%d", int(esp_reset_reason()));
    ESP_LOGI("HOS", "Game=%u View=%u Renderer=%u NES state=%u", unsigned(sizeof(Game)),
             unsigned(sizeof(View)), unsigned(sizeof(Renderer)), unsigned(agnes_state_size()));
    hw.init();
    ready = xSemaphoreCreateBinary();
    empty = xSemaphoreCreateBinary();
    ESP_ERROR_CHECK(ready && empty ? ESP_OK : ESP_ERR_NO_MEM);
    xSemaphoreGive(empty);
    auto task = [](TaskFunction_t fn, const char *name, int bytes, int priority, int core) {
        auto ok = xTaskCreatePinnedToCore(fn, name, bytes, nullptr, priority, nullptr, core);
        ESP_ERROR_CHECK(ok == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    };
    task(scanTask, "buttons", 4096, 7, 0);
    task(renderTask, "display", 6144, 4, 0);
    task(gameTask, "runtime", 12288, 5, 1);
}
} // namespace hos
extern "C" void app_main() {
    hos::boot();
}
