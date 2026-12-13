#pragma once
#include <cstddef>
#include <cstdint>

namespace hos::upload {
constexpr unsigned Sector = 4096, Banks = 5, Slots = 4, Partition = 512 * 1024;
constexpr unsigned MaxSize = Partition - Sector; // sector zero is the journal
enum class Result : uint8_t { Ok, Done, BadRequest, BadImage, WrongOffset, Io, Checksum, Missing };
struct Image {
    uint32_t slot = 0, size = 0, crc = 0;
    bool operator==(Image b) const { return slot == b.slot && size == b.size && crc == b.crc; }
};
struct Location {
    Image image;
    uint32_t generation = 0;
    unsigned bank = Banks;
};
struct Flash {
    virtual ~Flash() = default;
    virtual bool read(unsigned bank, unsigned pos, void *, size_t) = 0;
    virtual bool eraseSector(unsigned bank, unsigned pos) = 0;
    virtual bool write(unsigned bank, unsigned pos, const void *, size_t) = 0;
};

// Single writer. Only BEGIN selects a bank, and only the last verified commit word publishes it.
class Store {
    Flash &flash;
    Location staging{};
    unsigned next = 0;
    Result scan(Location (&active)[Slots], Location &resume, unsigned &spare, Image requested);
    Result validate(const Location &);
    Result checksum(unsigned bank, unsigned pos, unsigned count, uint32_t &crc);
    Result recover();
    bool erase(unsigned pos);
    Result put(unsigned pos, const void *data, size_t n);

  public:
    explicit Store(Flash &f) : flash(f) {}
    Result find(unsigned slot, Location &out);
    Result begin(Image, const uint8_t *header, bool restart = false);
    Result data(Image, unsigned offset, const uint8_t *, size_t);
    Result commit(Image);
    unsigned offset() const { return next; }
    void disconnect() {
        staging = {};
        next = 0;
    }
};
} // namespace hos::upload
