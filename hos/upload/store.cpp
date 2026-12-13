#include "upload/store.hpp"
#include "nes/cartridge.h"
#include "nes/identity.h"
#include <algorithm>
#include <cstring>

namespace hos::upload {
namespace {
// Little endian on the supported ESP32 and test hosts. CRC covers the immutable fields.
// The last word of the record starts erased. Torn writes are never a commit.
constexpr uint32_t Magic = 0x314a4346, Published = 0x51c047a2, Blank = 0xffffffff;
struct Record {
    uint32_t magic;
    Image image;
    uint32_t generation, check, published;
};
struct Mark {
    uint32_t crc, inverse;
};
static_assert(sizeof(Record) == 28 && sizeof(Record) + sizeof(Mark) * (MaxSize / Sector) <= Sector);
unsigned markAt(unsigned offset) {
    return sizeof(Record) + offset / Sector * sizeof(Mark);
}
bool sane(Image i) {
    return i.slot >= 1 && i.slot <= Slots && i.size >= 16 && i.size <= MaxSize;
}
bool matches(const uint8_t *header, Image i) {
    hos_cart cart{};
    return cart_header(header, 16, &cart) == CART_OK && cart.size == i.size;
}
} // namespace

Result Store::checksum(unsigned bank, unsigned pos, unsigned count, uint32_t &crc) {
    uint8_t buf[512];
    uint32_t state = ~0u;
    while (count) {
        unsigned n = std::min(count, unsigned(sizeof buf));
        if (!flash.read(bank, pos, buf, n))
            return Result::Io;
        state = hos_crc_update(state, buf, n);
        count -= n;
        pos += n;
    }
    crc = ~state;
    return Result::Ok;
}

Result Store::validate(const Location &loc) {
    uint8_t header[16];
    if (!flash.read(loc.bank, Sector, header, sizeof header))
        return Result::Io;
    if (!matches(header, loc.image))
        return Result::BadImage;
    uint32_t actual;
    if (checksum(loc.bank, Sector, loc.image.size, actual) != Result::Ok)
        return Result::Io;
    return actual == loc.image.crc ? Result::Ok : Result::Checksum;
}

Result Store::scan(Location (&active)[Slots], Location &resume, unsigned &spare, Image requested) {
    bool legacy[Banks]{}, unused[Banks]{};
    const bool lookup = requested.size == 0;
    Result lookupError = Result::Missing;
    for (unsigned b = 0; b < Banks; ++b) {
        Record r;
        if (!flash.read(b, 0, &r, sizeof r))
            return Result::Io; // never mistake a read failure for an available bank
        unused[b] = r.magic == Blank;
        legacy[b] = b && !std::memcmp(&r, "NES\x1a", 4);
        if (r.magic != Magic || !sane(r.image) || !r.generation ||
            r.check != hos_crc32(&r, offsetof(Record, check)))
            continue;
        Location loc{r.image, r.generation, b};
        if (r.published == Blank && r.image == requested) {
            resume = loc;
        } else if (r.published == Published && (!lookup || r.image.slot == requested.slot)) {
            auto &current = active[r.image.slot - 1];
            if (current.bank != Banks && int32_t(r.generation - current.generation) <= 0)
                continue;
            auto result = validate(loc);
            if (result == Result::Io)
                return result;
            if (result == Result::Ok)
                current = loc;
            else
                lookupError = result;
        }
    }
    if (lookup)
        return active[requested.slot - 1].bank < Banks ? Result::Ok : lookupError;
    // With four active logical slots there is always a fifth bank. Do not reclaim a
    // legacy R1 raw slot until an independently verified replacement exists.
    bool protectedBank[Banks]{};
    for (unsigned i = 0; i < Slots; ++i) {
        if (active[i].bank < Banks)
            protectedBank[active[i].bank] = true;
        else if (legacy[i + 1])
            protectedBank[i + 1] = true;
    }
    // Use blank banks first. Keep an older generation for fallback while space permits.
    spare = Banks;
    for (unsigned b = 0; b < Banks; ++b) {
        if (protectedBank[b])
            continue;
        if (spare == Banks || unused[b])
            spare = b;
        if (unused[b])
            break;
    }
    return spare == Banks ? Result::Io : Result::Ok;
}

Result Store::find(unsigned slot, Location &out) {
    if (slot < 1 || slot > Slots)
        return Result::BadRequest;
    Location active[Slots], resume;
    unsigned spare;
    auto result = scan(active, resume, spare, {slot, 0, 0});
    if (result != Result::Ok)
        return result;
    out = active[slot - 1];
    return Result::Ok;
}

bool Store::erase(unsigned pos) {
    // An interrupted/partial erase must not leave a previous mark or publication
    // word in a new journal. Never attempt to program a non-erased sector.
    if (!flash.eraseSector(staging.bank, pos))
        return false;
    uint8_t bytes[512];
    for (unsigned i = 0; i < Sector; i += sizeof bytes) {
        if (!flash.read(staging.bank, pos + i, bytes, sizeof bytes))
            return false;
        for (auto b : bytes)
            if (b != 0xff)
                return false;
    }
    return true;
}

Result Store::put(unsigned pos, const void *data, size_t n) {
    // Verify the exact bytes before acknowledging, including journal writes.
    if (!flash.write(staging.bank, pos, data, n))
        return Result::Io;
    uint8_t buf[256];
    auto src = static_cast<const uint8_t *>(data);
    while (n) {
        auto len = std::min(n, sizeof buf);
        if (!flash.read(staging.bank, pos, buf, len) || std::memcmp(src, buf, len))
            return Result::Io;
        pos += len;
        src += len;
        n -= len;
    }
    return Result::Ok;
}

Result Store::recover() {
    while (next < staging.image.size) {
        Mark mark;
        if (!flash.read(staging.bank, markAt(next), &mark, sizeof mark))
            return Result::Io;
        if (mark.crc == Blank && mark.inverse == Blank)
            break;
        unsigned n = std::min<unsigned>(Sector, staging.image.size - next);
        uint32_t actual;
        if (checksum(staging.bank, Sector + next, n, actual) != Result::Ok)
            return Result::Io;
        if (mark.inverse != ~mark.crc || mark.crc != actual)
            return Result::Checksum;
        next += n;
    }
    return Result::Ok;
}

Result Store::begin(Image image, const uint8_t *header, bool restart) {
    disconnect();
    if (!sane(image) || !header || !matches(header, image))
        return Result::BadImage;
    Location active[Slots], resume;
    unsigned spare;
    auto result = scan(active, resume, spare, image);
    if (result != Result::Ok)
        return result;
    auto current = active[image.slot - 1];
    if (current.image == image) {
        next = image.size;
        return Result::Done;
    }
    uint32_t generation = current.generation + 1;
    if (!generation)
        generation = 1;
    if (resume.bank < Banks && resume.generation == generation) {
        spare = resume.bank;
        if (!restart) {
            staging = resume;
            result = recover();
            if (result == Result::Ok)
                return result;
            disconnect();
            if (result == Result::Io)
                return result;
            // A torn journal entry or corrupt prefix requires a clean staging journal.
        }
    }
    staging = {image, generation, spare};
    Record r{Magic, image, generation, 0, Blank};
    r.check = hos_crc32(&r, offsetof(Record, check));
    if (!erase(0) || put(0, &r, sizeof r) != Result::Ok) {
        disconnect();
        return Result::Io;
    }
    return Result::Ok;
}

Result Store::data(Image image, unsigned offset, const uint8_t *bytes, size_t n) {
    if (staging.bank == Banks || !(image == staging.image) || !bytes || offset >= image.size ||
        offset % Sector || n != std::min<unsigned>(Sector, image.size - offset))
        return Result::BadRequest;
    if (offset > next)
        return Result::WrongOffset;
    uint32_t crc = hos_crc32(bytes, n);
    if (offset < next) { // lost ACK, no second erase
        uint32_t actual;
        if (checksum(staging.bank, Sector + offset, n, actual) != Result::Ok)
            return Result::Io;
        return actual == crc ? Result::Ok : Result::WrongOffset;
    }
    if (!offset && !matches(bytes, image))
        return Result::BadImage;
    Mark mark{crc, ~crc};
    if (!erase(Sector + offset) || put(Sector + offset, bytes, n) != Result::Ok ||
        put(markAt(offset), &mark, sizeof mark) != Result::Ok) {
        disconnect();
        return Result::Io;
    }
    next += n;
    return Result::Ok;
}

Result Store::commit(Image image) {
    if (staging.bank == Banks || !(staging.image == image) || next != image.size)
        return Result::WrongOffset;
    auto result = validate(staging);
    if (result == Result::Ok)
        result = put(offsetof(Record, published), &Published, sizeof Published);
    disconnect(); // even a failed read-back may have published, force a fresh scan
    if (result != Result::Ok)
        return result;
    next = image.size;
    return Result::Done;
}
} // namespace hos::upload
