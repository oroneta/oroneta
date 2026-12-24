/* SPDX-License-Identifier: MIT */
/* Big endian numbers, without alignment nor undefined shifts. */
#ifndef TRINO_BYTES_H
#define TRINO_BYTES_H
#include <stdint.h>

static inline void put_u16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)(v >> 8); p[1] = (uint8_t)v; }
static inline void put_u32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)(v >> 24); p[1] = (uint8_t)(v >> 16); p[2] = (uint8_t)(v >> 8); p[3] = (uint8_t)v; }
static inline uint16_t get_u16(const uint8_t *p) { return (uint16_t)(p[0] << 8 | p[1]); }
static inline uint32_t get_u32(const uint8_t *p) { return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3]; }
static inline int32_t to_i32(uint32_t v) { return v & 0x80000000u ? -(int32_t)(~v) - 1 : (int32_t)v; }
static inline int32_t get_i32(const uint8_t *p) { return to_i32(get_u32(p)); }
#endif
