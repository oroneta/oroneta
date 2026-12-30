/* SPDX-License-Identifier: MIT */
/**
 * The program of the shell board: the two halves over a Nest on a post. The agreement is spec/NEST.md, "The shell, on a post".
 * It decides nothing about drones: the controller says "it has to be open" or "it may close", many times a second. If it stops saying it, the shell opens.
 * No hardware here and no globals: switches and currents come in, two motors go out. One call of shell_step() every 10 ms or less.
 */
#ifndef SHELL_H
#define SHELL_H
#include <stdbool.h>
#include <stdint.h>

typedef enum { SHELL_NONE, SHELL_CLOSED, SHELL_OPENING, SHELL_OPEN, SHELL_CLOSING, SHELL_STUCK } shell_state_t;
#define SHELL_SAFE_MM 80                /* hardware/nest/post: a Mini so far from the middle is clear of the halves */
#define SHELL_WIND_MS 20                /* over this it does not move */

typedef struct {
    uint32_t now;                       /* ms */
    bool     shut[2], wide[2];          /* the switches at both ends of each half */
    uint16_t ma[2];                     /* of each motor */
    bool     clear;                     /* nothing in the two light barriers */
    bool     told;                      /* a word of the controller has just arrived: the next two are its own */
    bool     open, still;
    bool     looked;                    /* a person has looked at it and presses the button */
} shell_in_t;

typedef struct {
    uint8_t  state, touches;
    int8_t   motor[2];                  /* 1 opens, -1 closes, 0 off: the worm gear holds it */
    bool     open, still, paused;
    uint32_t told_at, need_at, last, moved, ran, pause_at, touch_at, wait_ms;
} shell_t;

void shell_init(shell_t *s, uint32_t now);
void shell_step(shell_t *s, const shell_in_t *in);
const char *shell_name(int state);      /* "open", or NULL */
#endif
