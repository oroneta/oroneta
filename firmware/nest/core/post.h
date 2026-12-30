/* SPDX-License-Identifier: MIT */
/**
 * What the shell board does around shell.c: it cleans the switches, tests the light barriers, moves the two drivers, and looks after the battery and the 12 V of the Nest.
 * Voltages come in, levels of pins go out. No hardware here and no globals. One call of post_step() every millisecond, or a little more.
 */
#ifndef POST_H
#define POST_H
#include "line.h"
#include "shell.h"

typedef struct {
    uint32_t now;                       /* ms */
    uint16_t m_mv[2];                   /* at the pins: motor currents */
    uint16_t vb_mv, v12_mv;             /* battery, 12 V of the Nest */
    uint16_t lm_mv, lo_mv;              /* landing lights: after the left open switch, after the right one. Volts of the line, not of the pin */
    uint16_t ntc;                       /* 0 to 1000 of the supply. 10 k to minus, 10 k to plus */
    bool     shut[2], sees[2];          /* the pins as they are: 0 is "shut", 0 is "there is light" */
    bool     fault, button;             /* 0 is a fault, 0 is pressed */
    const uint8_t *heard; uint8_t heard_n;
} post_in_t;

typedef struct {
    bool     wake, in1[2], in2[2];      /* drivers: 1 0 opens, 0 1 closes, 1 1 brakes, 0 0 nothing */
    bool     look, charge, bypass, green, red;
    uint8_t  say[LINE_ANSWER], say_n;
} post_out_t;

typedef struct {
    shell_t   shell;
    line_rx_t rx;
    uint8_t   orders, news;
    bool      level[4], tested, dark, charging, bypass, was_pressed;
    int8_t    way[2];
    uint32_t  since[4], test_at, told_at, woke_at, turn_at[2], idle_at[2], low_at, rest_at;
} post_t;

void post_init(post_t *p, uint32_t now);
void post_step(post_t *p, const post_in_t *in, post_out_t *out);
#endif
