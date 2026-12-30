/* SPDX-License-Identifier: MIT */
/**
 * The wire between the controller of a Nest and its shell board: one line for both ways, 9600 baud, open drain. The agreement is spec/NEST.md, "The line of the shell".
 * The controller asks every 100 ms and the board answers once. Each hears also what it says itself: the first byte tells them apart.
 *   ask     A5 orders crc crc
 *   answer  5A state news left right battery warmth crc crc
 */
#ifndef LINE_H
#define LINE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define LINE_ASK      4u
#define LINE_ANSWER   9u
#define LINE_ASK_MS   100u
#define LINE_LOST_MS  1000u             /* the controller, without an answer */

enum { LINE_OPEN = 1, LINE_STILL = 2, LINE_MAINS = 4 };                                 /* orders */
enum { LINE_DRIVER = 1, LINE_NO_MOTOR = 2, LINE_BARRIER = 4, LINE_LOW = 8, LINE_COLD = 16, LINE_HELPS = 32, LINE_CHARGES = 64 };   /* news */

typedef struct {
    uint8_t  state, news;               /* shell_state_t, and the bits above */
    uint16_t ma[2], battery_mv;
    int8_t   battery_c;
} line_answer_t;

typedef struct { uint8_t b[LINE_ANSWER]; uint8_t n; } line_rx_t;

size_t line_ask(uint8_t *b, uint8_t orders);
size_t line_answer(uint8_t *b, const line_answer_t *a);
/* A byte that has arrived. True: a whole word of that kind is in */
bool   line_heard_ask(line_rx_t *r, uint8_t byte, uint8_t *orders);
bool   line_heard_answer(line_rx_t *r, uint8_t byte, line_answer_t *a);

/* The end of the controller. "fitted" comes from its configuration: a shell that does not answer is a shell that nobody can trust, not a Nest without one */
typedef struct { line_rx_t rx; line_answer_t last; bool known; uint32_t at, asked; } line_t;
void    line_init(line_t *l, uint32_t now);
void    line_rx(line_t *l, const uint8_t *b, size_t n, uint32_t now);
size_t  line_step(line_t *l, uint8_t orders, uint32_t now, uint8_t *b);                 /* bytes to send now, or 0 */
uint8_t line_state(const line_t *l, bool fitted, uint32_t now);                         /* shell_state_t for nest_in_t */
#endif
