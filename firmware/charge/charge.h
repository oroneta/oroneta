/* SPDX-License-Identifier: MIT */
/* Charge board on the drone: decides if the feet are joined to the battery. The Nest limits current and voltage. The over-voltage cut-off is hardware and does not pass through here. */
#ifndef CHARGE_H
#define CHARGE_H
#include <stdint.h>
enum { CHARGE_OFF_FEET, CHARGE_WAIT, CHARGE_ON, CHARGE_FULL, CHARGE_OPENED, CHARGE_FAULT };
enum { CHARGE_OK, CHARGE_COLD, CHARGE_HOT, CHARGE_BATTERY, CHARGE_FEET, CHARGE_CUTOFF };      /* reason of a fault */
/* The pack decides the limits. Mini and Pro have cells of the same voltage and other temperatures, so the program is told the model: it is built for one (MODEL in the Makefile) */
enum { CHARGE_NANO, CHARGE_MICRO, CHARGE_MINI, CHARGE_PLUS, CHARGE_PRO, CHARGE_MODELS };
typedef struct { uint32_t now; uint16_t feet, bat; uint16_t ntc; } charge_in_t;              /* ms, mV, mV; ntc: 0 to 1000, part of the supply on the NTC */
typedef struct { uint32_t since, bad_since; uint8_t state, why, opened, on, model, cells, bad, latched; } charge_t;
void charge_init(charge_t *c, int model);
/* Every 10 ms or so. Returns 1 if the switch must conduct. Without a call for 1 s the watchdog restarts the controller and the switch opens. */
int  charge_step(charge_t *c, const charge_in_t *in);
/* A letter from the drone computer: 'O' opens the board and keeps it open until 'G' or until the feet leave the Nest. */
void charge_command(charge_t *c, char letter);
int  charge_celsius(uint16_t ntc);
/* Part of the full current that the pack may take now, in percent. The board cannot lower the current: the drone computer passes this number to the Nest. */
int  charge_percent(const charge_t *c, uint16_t ntc);
/* "$C,state,reason,feet mV,battery mV,C,percent*xx\n" with the xor of the characters between $ and *. Returns its length. */
int  charge_line(const charge_t *c, const charge_in_t *in, char out[44]);
#endif
