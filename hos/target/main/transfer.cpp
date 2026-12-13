#include "board.hpp"
#include "driver/uart.h"
#include "esp_log.h"
#include "upload/protocol.hpp"
#include <cstdio>

namespace hos {
namespace {
using namespace upload;
struct TargetFlash final : Flash {
    const esp_partition_t *parts[Banks]{};
    bool init() {
        for (unsigned i = 0; i < Banks; ++i) {
            char label[17];
            int n = snprintf(label, sizeof label, "%s%u", CONFIG_HOS_ROM, i);
            if (n <= 0 || n > 16)
                return false;
            auto p = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, label);
            // Reject R1 tables, overlapping aliases and encrypted writes. No raw addresses on the wire.
            if (!p || p->subtype != 0x40 || p->size != Partition || p->encrypted || p->readonly ||
                p->erase_size != Sector || p->address != (i ? 0x200000 + (i - 1) * Partition : 0x110000))
                return false;
            parts[i] = p;
        }
        return true;
    }
    bool read(unsigned b, unsigned pos, void *dst, size_t n) override {
        return b < Banks && esp_partition_read(parts[b], pos, dst, n) == ESP_OK;
    }
    bool eraseSector(unsigned b, unsigned pos) override {
        return b < Banks && !(pos % Sector) && esp_partition_erase_range(parts[b], pos, Sector) == ESP_OK;
    }
    bool write(unsigned b, unsigned pos, const void *src, size_t n) override {
        return b < Banks && esp_partition_write(parts[b], pos, src, n) == ESP_OK;
    }
};
TargetFlash flash;
Store images(flash);
bool layout = false;
#ifdef CONFIG_HOS_UPLOAD
Protocol receiver(images);
bool installed = false, listening = false;
constexpr auto Port = UART_NUM_0;
#endif
} // namespace

void Board::initTransfer() {
    layout = flash.init();
    if (!layout) {
        ESP_LOGE("FC", "invalid FC R1.1 partition layout, cartridge access disabled");
        return;
    }
#ifdef CONFIG_HOS_UPLOAD
    // Reuse the existing 115200 8N1 console. No pin remap or native USB assumption.
    installed = uart_driver_install(Port, 2048, 0, 0, nullptr, 0) == ESP_OK;
    if (!installed)
        ESP_LOGW("FC", "UART0 unavailable, uploads disabled");
#endif
}

void Board::unmap() {
    if (mapped) {
        esp_partition_munmap(mapping);
        mapped = false;
    }
}

// The runtime task alone services the wire. Home is reached after nes::stop().
// Discard queued input across scene changes so gameplay bytes cannot start a transfer.
void Board::pollTransfer(bool home) {
    if (home)
        unmap();
#ifdef CONFIG_HOS_UPLOAD
    if (!installed)
        return;
    if (home != listening) {
        receiver.reset();
        listening = false;
        if (uart_flush_input(Port) != ESP_OK)
            return;
        listening = home;
    }
    if (!listening)
        return;
    uint8_t bytes[512], answer[Protocol::Reply];
    const int n = uart_read_bytes(Port, bytes, sizeof bytes, 0);
    for (int i = 0; i < n; ++i) {
        auto size = receiver.feed(bytes[i], answer);
        if (size)
            uart_write_bytes(Port, answer, size);
    }
#endif
}

Rom Board::rom(int slot) {
    unmap();
    pollTransfer(false);
    if (!layout || slot < 0 || slot >= int(upload::Slots))
        return {nullptr, 0, true};
    upload::Location loc;
    auto result = images.find(slot + 1, loc);
    if (result == upload::Result::Missing)
        return {};
    if (result != upload::Result::Ok)
        return {nullptr, 0, true};
    const void *p;
    if (esp_partition_mmap(flash.parts[loc.bank], upload::Sector, loc.image.size, ESP_PARTITION_MMAP_DATA,
                           &p, &mapping) != ESP_OK)
        return {nullptr, 0, true};
    mapped = true;
    return {static_cast<const uint8_t *>(p), loc.image.size};
}
} // namespace hos
