#include "core/store.hpp"
#include "nes/identity.h"
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
namespace hos {
uint32_t crc(const void *buf, size_t size) {
    return hos_crc32(buf, size);
}
namespace {
struct Header {
    uint32_t magic, version, size, key, seq, check;
};
constexpr uint32_t Magic = 0x314f5348, Schema = 1;
struct Journal {
    Hal &hal;
    int key;
    size_t n;
    std::unique_ptr<uint8_t[]> buf;
    char name[16]{};
    uint32_t seq = 0;
    int current = -1;
    Journal(Hal &h, int k, size_t len)
        : hal(h), key(k), n(len + sizeof(Header)), buf(new (std::nothrow) uint8_t[n]) {}
    void slot(int i) { std::snprintf(name, sizeof name, "hos%d%c", key, 'a' + i); }
    bool readSlot(int i, Header &head) {
        slot(i);
        if (!hal.get(name, buf.get(), n))
            return false;
        std::memcpy(&head, buf.get(), sizeof head);
        auto checksum = head.check;
        head.check = 0;
        std::memcpy(buf.get(), &head, sizeof head);
        return head.magic == Magic && head.version == Schema && head.size == n &&
               head.key == unsigned(key) && checksum == crc(buf.get(), n);
    }
    bool scan(void *out) {
        if (!buf)
            return false;
        for (int i = 0; i < 2; i++) {
            Header head;
            if (!readSlot(i, head))
                continue;
            if (current < 0 || int32_t(head.seq - seq) > 0) {
                seq = head.seq;
                current = i;
                if (out)
                    std::memcpy(out, buf.get() + sizeof head, n - sizeof head);
            }
        }
        return current >= 0;
    }
    bool store(const void *in, SaveCodec codec = nullptr) {
        if (!buf)
            return false;
        scan(nullptr);
        Header head{Magic, Schema, uint32_t(n), uint32_t(key), seq + 1, 0};
        std::memcpy(buf.get(), &head, sizeof head);
        if (codec) {
            if (!codec(buf.get() + sizeof head, true))
                return false;
        } else
            std::memcpy(buf.get() + sizeof head, in, n - sizeof head);
        head.check = crc(buf.get(), n);
        std::memcpy(buf.get(), &head, sizeof head);
        slot(current == 0 ? 1 : 0);
        return hal.put(name, buf.get(), n);
    }
};
} // namespace
bool transferSave(Hal &hal, int key, size_t n, bool writing, SaveCodec codec) {
    Journal j(hal, key, n);
    if (writing)
        return j.store(nullptr, codec);
    if (!j.scan(nullptr))
        return false;
    Header h;
    if (j.readSlot(j.current, h) && h.seq == j.seq && codec(j.buf.get() + sizeof h, false))
        return true;
    // A newer intact record may belong to a different ROM or state format.
    return j.readSlot(j.current ^ 1, h) && codec(j.buf.get() + sizeof h, false);
}
bool readSave(Hal &h, int k, void *out, size_t n) {
    return Journal(h, k, n).scan(out);
}
bool writeSave(Hal &h, int k, const void *in, size_t n) {
    return Journal(h, k, n).store(in);
}
} // namespace hos
