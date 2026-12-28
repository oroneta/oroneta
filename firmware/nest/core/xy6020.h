/* SPDX-License-Identifier: MIT */
/**
 * The charger, a Sinilink XY-6020L: Modbus RTU, 115200 8N1, address 1. Bytes and time come from outside.
 * The registers are from the protocol of a sister model and from two open libraries. NOBODY HERE HAS READ A REAL ONE. All of it is in this file.
 */
#ifndef XY6020_H
#define XY6020_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint16_t limit_ma;                  /* its own limit of current, above everything that we ask */
    uint16_t set_mv, set_ma;            /* what we want. set_ma 0: off */
    uint16_t mv, ma;                    /* what it says that it gives */
    uint8_t  cause;                     /* its protection, 0 none */
    bool     fresh, ready;              /* fresh: read since it has power. ready: it is as we want it before it may be on */
    uint16_t reg[0x13], extra[12];      /* 0x0000 to 0x0012, and 0x0052 to 0x005D */
    uint32_t heard_at, sent_at, obeys_at;
    uint8_t  buf[64], n, asked;
    bool     alive, extra_ok, wrote;    /* wrote: not read back yet */
    uint16_t asked_reg, asked_val;
    uint8_t  turn;
} xy6020_t;

void xy6020_init(xy6020_t *x, uint16_t limit_ma, uint32_t now);
/* Often. Returns the size of a frame to send, or 0. `powered`: its supply is on */
size_t xy6020_step(xy6020_t *x, bool powered, uint32_t now, uint8_t out[8]);
void   xy6020_rx(xy6020_t *x, const uint8_t *p, size_t n, uint32_t now);
/* It answered in the last second, does what we asked and has no fault */
bool   xy6020_ok(const xy6020_t *x, uint32_t now);
uint16_t xy6020_crc(const uint8_t *p, size_t n);
#endif
