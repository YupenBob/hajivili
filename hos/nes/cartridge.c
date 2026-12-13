#include "cartridge.h"
#include <string.h>

const char *cart_reason(cart_error err) {
    switch (err) {
    case CART_OK:
        return "ok";
    case CART_HEADER:
        return "missing or bad iNES header";
    case CART_FORMAT:
        return "unsupported console, timing, encoding or extension";
    case CART_BOARD:
        return "unsupported mapper, submapper or bank count";
    case CART_MEMORY:
        return "unsupported cartridge RAM or trainer";
    case CART_LENGTH:
        return "ROM length mismatch";
    }
    return "invalid cartridge";
}

cart_error cart_header(const uint8_t *b, size_t available, hos_cart *out) {
    if (!b || !out || available < 16 || memcmp(b, "NES\x1a", 4))
        return CART_HEADER;
    unsigned format = b[7] & 15;
    if (format != 0 && format != 8)
        return CART_FORMAT;
    unsigned m = (b[6] >> 4) | (b[7] & 0xf0);
    unsigned sub = 0, prg = b[4], chr = b[5];
    bool battery = b[6] & 2, trainer = b[6] & 4;
    bool ram;
    if (format == 8) {
        // NTSC, linear sizes fitting the supported boards. Never truncate an extended count.
        if ((b[8] & 15) || b[9] || b[12] || b[13] || b[14] || b[15] > 1)
            return CART_FORMAT;
        sub = b[8] >> 4;
        ram = b[10] != 0;
        if ((ram && b[10] != (battery ? 0x70 : 7)) || (!ram && battery) || b[11] != (chr ? 0 : 7))
            return CART_MEMORY;
    } else {
        if (b[8] > 1)
            return CART_MEMORY;
        for (int i = 9; i < 16; ++i)
            if (b[i])
                return CART_FORMAT;
        ram = b[8] || battery || trainer || m == 1 || m == 4;
    }
    if (!prg || m > 4 || (sub && (sub > 2 || (m != 2 && m != 3))) || ((m == 0 || m == 3) && prg > 2) ||
        (m == 0 && chr > 1) || (m == 1 && (prg > 16 || chr > 16 || (b[6] & 8))) ||
        (m == 2 && (prg > 16 || chr)) || (m == 3 && (!chr || chr > 4)) ||
        (m == 4 && (prg > 32 || chr > 32)) || (prg & (prg - 1)) || (chr & (chr - 1)))
        return CART_BOARD;
    if (trainer && !ram)
        return CART_MEMORY;
    unsigned start = 16 + (trainer ? 512 : 0);
    unsigned patterns = start + prg * 16384;
    *out = (hos_cart){patterns + chr * 8192, start, patterns, m, sub, prg, chr, b[6], ram};
    return CART_OK;
}

cart_error cart_image(const uint8_t *data, size_t size, hos_cart *out) {
    cart_error err = cart_header(data, size, out);
    if (err != CART_OK)
        return err;
    return size == out->size ? CART_OK : CART_LENGTH;
}
