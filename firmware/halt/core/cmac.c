/* SPDX-License-Identifier: MIT */
#include "cmac.h"
#include <string.h>

static uint8_t dbl(uint8_t x) { return (uint8_t)((x << 1) ^ ((x >> 7) * 0x1b)); }

/* The S-box is calculated once, at the first use: inverse in GF(2^8) and the affine step. The Cortex-M0+ has no cache, so reading the table takes the same time for any key. */
static uint8_t mul(uint8_t a, uint8_t b) {
    uint8_t r = 0;
    for (int i = 0; i < 8; i++) { r ^= (uint8_t)(a & (uint8_t)-(b & 1)); a = dbl(a); b >>= 1; }
    return r;
}
static uint8_t make(uint8_t x) {
    uint8_t p = x, r = 1;                                           /* x^254 */
    for (int i = 0; i < 7; i++) { p = mul(p, p); r = mul(r, p); }
    uint8_t s = r;
    for (int i = 0; i < 4; i++) { r = (uint8_t)((r << 1) | (r >> 7)); s ^= r; }
    return s ^ 0x63;
}
static uint8_t box[256];
static uint8_t sbox(uint8_t x) { return box[x]; }

void aes128(const uint8_t key[16], const uint8_t in[16], uint8_t out[16]) {
    uint8_t k[16], s[16], t[16], rc = 1;
    if (!box[0]) for (int i = 255; i >= 0; i--) box[i] = make((uint8_t)i);        /* box[0] is 0x63, and it is written last */
    memcpy(k, key, 16);
    for (int i = 0; i < 16; i++) s[i] = in[i] ^ k[i];
    for (int round = 1; round <= 10; round++) {
        for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) t[4 * c + r] = sbox(s[4 * ((c + r) & 3) + r]);
        for (int c = 0; c < 4; c++) {
            uint8_t *q = t + 4 * c, all = q[0] ^ q[1] ^ q[2] ^ q[3], first = q[0];
            for (int r = 0; r < 4; r++) s[4 * c + r] = round == 10 ? q[r] : (uint8_t)(q[r] ^ all ^ dbl((uint8_t)(q[r] ^ (r < 3 ? q[r + 1] : first))));
        }
        uint8_t w[4] = { sbox(k[13]), sbox(k[14]), sbox(k[15]), sbox(k[12]) };
        w[0] ^= rc; rc = dbl(rc);
        for (int i = 0; i < 16; i++) { k[i] ^= i < 4 ? w[i] : k[i - 4]; s[i] ^= k[i]; }
    }
    memcpy(out, s, 16);
}

static void shift(uint8_t b[16]) {
    uint8_t top = b[0] >> 7;
    for (int i = 0; i < 15; i++) b[i] = (uint8_t)((b[i] << 1) | (b[i + 1] >> 7));
    b[15] = (uint8_t)((b[15] << 1) ^ (top * 0x87));
}

void cmac128(const uint8_t key[16], const uint8_t *msg, size_t len, uint8_t mac[16]) {
    uint8_t sub[16] = { 0 }, x[16] = { 0 };
    aes128(key, sub, sub); shift(sub);
    while (len > 16) { for (int i = 0; i < 16; i++) x[i] ^= *msg++; aes128(key, x, x); len -= 16; }
    if (len < 16) { shift(sub); x[len] ^= 0x80; }
    for (size_t i = 0; i < len; i++) x[i] ^= msg[i];
    for (int i = 0; i < 16; i++) x[i] ^= sub[i];
    aes128(key, x, mac);
}

int same_bytes(const uint8_t *a, const uint8_t *b, size_t n) {
    uint8_t d = 0;
    while (n--) d |= *a++ ^ *b++;
    return d == 0;
}
