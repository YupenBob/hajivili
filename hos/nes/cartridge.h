#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

// All offsets are derived from a validated 16-byte header. The caller still checks body length.
typedef struct {
    size_t size;
    unsigned prg_start, chr_start;
    uint8_t mapper, submapper, prg16, chr8, flags, ram;
} hos_cart;
typedef enum { CART_OK, CART_HEADER, CART_FORMAT, CART_BOARD, CART_MEMORY, CART_LENGTH } cart_error;
cart_error cart_header(const uint8_t *data, size_t available, hos_cart *out);
cart_error cart_image(const uint8_t *data, size_t size, hos_cart *out);
const char *cart_reason(cart_error);
#ifdef __cplusplus
}
#endif
