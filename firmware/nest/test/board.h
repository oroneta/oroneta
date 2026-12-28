/* SPDX-License-Identifier: MIT */
/**
 * A pretend Nest: the strip board, the switch of the charger, the charger with its registers, the deck and one drone with the real program of its charge board.
 * All the wires are solved together, every turn, as resistors, diodes and transistors. It knows nothing of the program that it tests.
 */
#ifndef BOARD_H
#define BOARD_H
#include "../../charge/charge.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { FINE, STUCK_ON, STUCK_OFF };
typedef struct {
    /* what a test may break */
    bool     big;
    uint8_t  p[14], n[14];              /* + and - transistor of each strip */
    uint8_t  main, feed_a, feed_b, gate_p[14];
    bool     watchdog_stuck, no_echo, no_12v, no_beacon, wire_cut[14], charger_dead, charger_scale, charger_stays;
    double   water[14];                 /* ohm across the gap between strip i and i+1. 0: dry */
    double   supply, charger_v;         /* charger_v: it gives this and not what it says. 0: well */
    int16_t  therm[4], board_c;
    /* the drone */
    bool     here, diode_gone, bar;       /* bar: a piece of metal, not a drone */
    int      cells;
    double   rid, contact[4], x, y, turn, fx, fy, dome, soc, amp_hours, pack;
    uint16_t ntc;
    charge_t charge;
    /* orders */
    uint32_t orders, shifted;
    bool     beat, a, b;
    /* state */
    uint32_t now, beat_at, over_at, good_at, boot_at;
    bool     alive, closed, tripped, good, mid, fed, powered, conducts, was_main;
    double   v[20], amps, charge_a, cap_in, cap_mid, r_set, rail_max;
    bool     dirty;
    double   last_error;
    uint32_t noise;
    uint16_t adc[24];
    /* the charger */
    uint16_t reg[0x60];
    uint8_t  answer[64];
    size_t   answer_n;
    /* what it saw */
    double   worst_strip[14];
} board_t;

void board_init(board_t *b, bool big);
void board_drone(board_t *b, int model, double x, double y, double turn_deg, double soc);      /* 0 Nano to 4 Pro */
/* Which strips a foot touches: 0 none. Two if it stands over a gap */
int  board_foot(const board_t *b, int foot, int strip[2]);
void board_turn(board_t *b, uint32_t now);
void board_charger_rx(board_t *b, const uint8_t *p, size_t n);
double board_strip(const board_t *b, int s);
double board_bat(const board_t *b);
#endif
