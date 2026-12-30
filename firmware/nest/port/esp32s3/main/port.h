/* SPDX-License-Identifier: MIT */
#ifndef NEST_PORT_H
#define NEST_PORT_H
#include "../../../core/line.h"
#include "../../../core/nest.h"

/* board.c: the pins of spec/NEST.md */
void board_open(void);                  /* everything off, before anything else */
void board_read(nest_in_t *in);
/* Sends the orders, checks that they come back, and only then they count. False: they did not */
bool board_orders(uint32_t orders);
void board_lines(const nest_out_t *out);        /* charger switch, lights, and the beat at the end */
int  board_radio_read(uint8_t *b, size_t cap);
void board_radio_write(const uint8_t *b, size_t n);
int  board_charger_read(uint8_t *b, size_t cap);
void board_charger_write(const uint8_t *b, size_t n);
int  board_shell_read(uint8_t *b, size_t cap);        /* the one wire to the shell board: what it says, and what we say */
void board_shell_write(const uint8_t *b, size_t n);

/* net.c: cable and server, in the other core. It only passes text */
typedef struct { char text[256]; } net_line_t;
void net_start(const nest_cfg_t *c, const char *ca);            /* ca: NULL for the public certificates */
void net_say(const char *text);         /* never waits: if there is no server, it is lost */
bool net_hear(net_line_t *l);
bool net_online(void);
#endif
