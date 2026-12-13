#pragma once
#include "upload/store.hpp"

namespace hos::upload {
class Protocol {
    Store &store;
    static constexpr size_t Header = 24, Trailer = 4;
    uint8_t frame[Header + Sector + Trailer];
    size_t used = 0;
    bool receiving = false, escaped = false;
    size_t execute(uint8_t *);

  public:
    static constexpr size_t Reply = 2 * (Header + Trailer) + 2;
    explicit Protocol(Store &s) : store(s) {}
    size_t feed(uint8_t byte, uint8_t (&answer)[Reply]);
    void reset();
};
} // namespace hos::upload
