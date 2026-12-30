/* SPDX-License-Identifier: MIT */
/**
 * The program of a Nest S or M: finds the drone under its feet, charges it and tells the server. The agreement is spec/NEST.md.
 * No hardware here, no dynamic memory and no globals: time and readings come in, orders go out. One call of nest_step() is one turn of the safety
 * loop, every millisecond. **The beat is in what it returns**: if nobody calls it, the strip board goes dark by itself in 82 ms.
 */
#ifndef NEST_H
#define NEST_H
#include "../../trino/aris_host.h"
#include "../../trino/trino.h"
#include "shell.h"

#define NEST_STRIPS 13
#define NEST_DRONES 64                  /* that may land here, in its configuration */

typedef enum { NEST_EMPTY, NEST_CHECK, NEST_CHARGE, NEST_FULL, NEST_WAIT, NEST_FAULT } nest_state_t;
enum { NEST_OK = 0, NEST_SILENT, NEST_ACROSS, NEST_WET, NEST_DIRTY, NEST_HOT, NEST_REFUSED, NEST_OTHER_MODEL, NEST_HELD, NEST_REVERSED,
       NEST_BAD_STRIP = 20, NEST_BAD_SWITCH, NEST_BAD_WATCHDOG, NEST_BAD_CHARGER, NEST_BAD_BEACON, NEST_BAD_SUPPLY, NEST_JUMPS, NEST_NO_BOARD };
enum { NEST_NANO, NEST_MICRO, NEST_MINI, NEST_PLUS, NEST_PRO, NEST_MODELS };

/* The 32 orders of the strip board. hardware/boards/nest-strips/README.md */
#define NEST_MAIN   (1u << 26)
#define NEST_TEST   (1u << 27)
#define NEST_SCAN   (1u << 28)
#define NEST_FAN    (1u << 29)
#define NEST_BEACON (1u << 30)
uint32_t nest_plus(int strip);          /* strip 1 to 13 */
uint32_t nest_minus(int strip);
/* The strip orders of two masks, bit 1 to 13. 0 if it asks for + and - on one strip or on two that touch: the board would refuse them, and we never ask */
uint32_t nest_join(uint16_t plus, uint16_t minus);
/* Where each reading is: three ADC of eight inputs, one after the other */
enum { ADC_RAIL = 12, ADC_CHARGER, ADC_AMPS, ADC_ALIVE, ADC_12V = 21, ADC_BEACON, ADC_FAN, NEST_ADC };
int nest_adc(int strip);

typedef struct { uint16_t id; uint8_t model, address[6]; } nest_drone_t;
typedef struct {
    char name[24], server[96], token[72];
    bool big;                           /* Nest M */
    bool shell;                         /* it is on a post, under a shell with its board */
    uint8_t level;                      /* percent */
    uint8_t n;
    nest_drone_t drone[NEST_DRONES];
} nest_cfg_t;
/* The text of its configuration. 0, the number of the line that is not understood, or -1 if something is missing. `ca`, a certificate, is only for the port */
int nest_conf(nest_cfg_t *c, const char *text);
const char *nest_model(int model);      /* "QN060" */

typedef struct {
    uint32_t now;                       /* ms */
    uint16_t adc[NEST_ADC];             /* 12 bits, all read just now */
    bool     echo;                      /* the last orders came back as they were sent */
    bool     good;                      /* the common switch says that it is closed */
    bool     mid, fed;                  /* there are over 19 V between the two transistors of the charger switch, and at the charger */
    uint16_t supply_mv;                 /* the 36 V */
    int16_t  board_c;
    bool     charger_ok;                /* the charger answered in the last second, obeys, and has no fault of its own */
    uint16_t charger_ma;                /* what it says that it gives */
    bool     online;                    /* there is a connection with the server */
    uint8_t  shell;                     /* shell_state_t, as its board says. SHELL_NONE: this Nest has no shell */
} nest_in_t;

typedef struct {
    uint32_t orders;
    bool     beat;                      /* level of the line. It only moves here */
    bool     feed_a, feed_b;            /* the two transistors in the 36 V line of the charger */
    uint16_t mv, ma;                    /* what the charger has to give. ma 0: off */
    bool     green, amber;
    bool     shell_open, shell_still;   /* for the shell board, many times a second: it has to be open. It may not move, because of the wind */
    bool     mains;                     /* the 36 V are there. Without them the battery of the shell board feeds the 12 V */
} nest_out_t;

typedef struct {
    void (*aris)(void *ctx, const uint8_t *p, size_t n);
    void (*server)(void *ctx, const char *text);        /* one JSON object */
    uint32_t (*random)(void *ctx);
    void (*log)(void *ctx, const char *text);           /* may be NULL */
} nest_ops_t;

/* sure: which side is +. wet: found through water, so its model is not known: only that its resistor is not under `ohm` */
typedef struct { uint8_t result, model; bool sure, wet; uint16_t plus, minus; float ohm; } nest_found_t;
typedef struct {                        /* what a drone said last */
    uint32_t at, zero_at, on_at;
    bool     heard, zero, on, pilot;
    uint8_t  mode, charge, pct, battery;
    uint16_t off_mm;                    /* from the middle of the deck. UINT16_MAX: it does not know */
} nest_heard_t;

typedef struct {
    nest_cfg_t cfg;
    nest_ops_t ops;
    void      *ctx;
    aris_rx_t  radio;
    nest_heard_t heard[NEST_DRONES];
    nest_in_t  in;
    nest_out_t out;
    /* readings, in volts, amperes and degrees */
    float      strip[NEST_STRIPS + 1], rail, vin, amps, offset, v12, slow;
    int16_t    strip_c;                 /* the hottest thermistor */
    uint8_t    lost_c;                  /* thermistors that do not read */
    /* where it is */
    uint8_t    state, reason, phase, tries, trips, lost, before;
    uint32_t   phase_at, scan_next, wait_ms, trip_at, fan_until;
    uint8_t    seen;                    /* scans one after the other that say the same */
    bool       scanning, stop_beat, feeding;
    uint32_t   beat_at, feed_at;
    uint8_t    last;                    /* what the scan before said */
    /* scan */
    uint8_t    scan_step;
    bool       through_water;           /* the second half of a scan, with 43 mA */
    uint32_t   scan_at;
    uint16_t   rows[NEST_STRIPS + 1], group;
    float      ohm[NEST_STRIPS + 1][NEST_STRIPS + 1], drop[NEST_STRIPS + 1][NEST_STRIPS + 1];
    nest_found_t found, there;          /* the last scan, and what we charge */
    /* charge */
    int        who;                     /* in cfg.drone, or -1 */
    float      give, low_v, low_a;      /* amperes asked; first point of the contact measure */
    float      gave;                    /* before it asked for less: the charger needs a moment */
    float      base[NEST_STRIPS + 1];   /* what each strip had a moment ago, as a part of the rail */
    float      sum, leak, peak, calm_v;       /* of the leak; volts before the drone closes its board; volts of the drone, slow */
    int        sums;
    uint8_t    tried, splashes;
    uint32_t   splash_at, sag_at, wet_at, tried_at[NEST_MODELS];
    bool       rained;
    float      one_way;                 /* volts between the sides, tested the first way */
    int        contact;                 /* milliohm, -1 unknown */
    uint32_t   main_at, full_at, balanced_at, give_at, less_at, rest_at, test_at, fit_at, pause_ms;
    bool       balanced, topping, flowed, ramped, swapped, was_full, fanning;
    /* how long something has been wrong */
    uint8_t    bad[6], no_echo;
    uint32_t   charger_since, volts_since, supply_since, alive_since, differ_since;
    /* beacon */
    uint32_t   expect_at, expect_ms, near_at, ask_at, radio_at, lit_at;
    bool       expect, near, radio_ok, lit, bad_beacon;
    uint8_t    dark_leds;
    /* shell */
    uint32_t   leave_at, leave_ms, coming_at, online_at, windy_at;
    bool       leave, coming, windy, rests, gone;       /* rests: a drone stands well on the deck, motors off. gone: the last one says that it flies away from here */
    int        mine;                    /* the last that was on the deck, or -1 */
    /* server */
    bool       held;
    uint32_t   held_at, told_at, told;
    uint8_t    level;
} nest_t;

bool nest_init(nest_t *n, const nest_cfg_t *c, const nest_ops_t *ops, void *ctx, uint32_t now);
void nest_step(nest_t *n, const nest_in_t *in, nest_out_t *out);
void nest_aris_rx(nest_t *n, const uint8_t *p, size_t len);
/* A message of the server. False: it was not one of those of spec/NEST.md, and nothing changed */
bool nest_server(nest_t *n, const char *text, size_t len);
size_t nest_report(const nest_t *n, char *out, size_t cap);

/* scan.c */
enum { FOUND_NOTHING, FOUND_DRONE, FOUND_WET, FOUND_ACROSS, FOUND_REVERSED, FOUND_OTHER, FOUND_BAD_STRIP, FOUND_BAD_SWITCH };
void nest_scan_begin(nest_t *n);
bool nest_scan(nest_t *n);              /* one step. True when n->found is ready */
#endif
