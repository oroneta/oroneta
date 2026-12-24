/* SPDX-License-Identifier: MIT */
/* AES-128 (FIPS 197) and CMAC (RFC 4493). Slow and small: a few messages per second. */
#ifndef HALT_CMAC_H
#define HALT_CMAC_H
#include <stddef.h>
#include <stdint.h>
void aes128(const uint8_t key[16], const uint8_t in[16], uint8_t out[16]);
void cmac128(const uint8_t key[16], const uint8_t *msg, size_t len, uint8_t mac[16]);
/* 1 if equal. Takes the same time whatever differs. */
int  same_bytes(const uint8_t *a, const uint8_t *b, size_t n);
#endif
