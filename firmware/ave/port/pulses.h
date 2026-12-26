/* SPDX-License-Identifier: MIT */
/**
 * Serial text (8 bits, no parity, 1 stop bit) from the lengths of its pulses. For the line of the charge board: the three serial ports of the
 * ESP32-S3 are taken, and its pulse unit (RMT) can measure this one. No hardware here: that is how it is tested on a computer.
 */
#ifndef PULSES_H
#define PULSES_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { int left; uint8_t byte; } pulses_t;                    /* left: bits that are missing, counting the stop one. 0: the line is quiet */

/* One pulse. Calls out(ctx, byte) for each good byte. us 0: the line stays like that */
static inline void pulses_in(pulses_t *s, bool high, uint32_t us, uint32_t bit_us, void (*out)(void *, char), void *ctx)
{
    uint32_t bits = us ? (us + bit_us / 2) / bit_us : 10;
    for (; bits; bits--) {
        if (!s->left) {
            if (high) return;                                           /* quiet */
            s->left = 9;
            s->byte = 0;
        } else if (--s->left) s->byte = (uint8_t)(s->byte >> 1 | high << 7);
        else if (high) out(ctx, (char)s->byte);                         /* the stop bit is there. If not, that byte is lost */
    }
}

/* The ten bits of a byte, as they travel, the lowest first */
static inline uint16_t pulses_bits(char c) { return (uint16_t)(1u << 9 | (uint16_t)(uint8_t)c << 1); }

/* A line of the board, from its bytes. What is before a '$' is our own letter: it is one wire, and we hear ourselves */
typedef struct { char text[64]; size_t n; } pulses_line_t;
static inline bool pulses_line(pulses_line_t *l, char c)                /* true: text holds a whole line */
{
    if (c == '$') l->n = 0;
    if (c == '\n') { bool ok = l->n > 0 && l->text[0] == '$'; l->text[l->n] = 0; l->n = 0; return ok; }
    if (l->n < sizeof l->text - 1) l->text[l->n++] = c;
    return false;
}
#endif
