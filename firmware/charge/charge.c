/* SPDX-License-Identifier: MIT */
#include "charge.h"
#include <string.h>

/* 10 k NTC, B 3435, with 10 k to the supply: part of the supply, in thousandths, every 5 C from -10 C */
static const uint16_t TABLE[] = { 822, 784, 742, 697, 649, 600, 550, 500, 452, 407, 365, 326, 291, 259, 230, 204 };
/* top: mV of a full cell. cool: full current up to here, then less, down to nothing at stop, where the board opens. hardware/INTERFACES.md, "Charge board" */
static const struct { uint8_t cells; uint16_t top; uint8_t cool, stop; } PACK[CHARGE_MODELS] = {
    { 3, 4350, 40, 45 }, { 4, 4350, 40, 45 },                       /* Nano and Micro: LiHV */
    { 6, 4200, 50, 60 }, { 6, 4200, 50, 60 },                       /* Mini and Plus: Molicel P50B */
    { 12, 4200, 40, 45 },                                           /* Pro: 2 x 6S in series */
};
#define P PACK[c->model]
int charge_celsius(uint16_t v) {
    int n = (int)(sizeof TABLE / sizeof *TABLE), i = 0;
    if (v > 950) return -99;                                        /* NTC not connected */
    if (v < 50) return 199;                                         /* short circuit */
    if (v >= TABLE[0]) return -10;
    if (v <= TABLE[n - 1]) return 65;
    while (v < TABLE[i + 1]) i++;
    return -10 + 5 * i + 5 * (TABLE[i] - v) / (TABLE[i] - TABLE[i + 1]);
}

void charge_init(charge_t *c, int model) { memset(c, 0, sizeof *c); c->model = (uint8_t)model; c->cells = PACK[model].cells; }
void charge_command(charge_t *c, char l) { if (l == 'O') c->opened = 1; if (l == 'G') c->opened = 0; }

static int why(const charge_t *c, const charge_in_t *in) {
    int t = charge_celsius(in->ntc), slack = c->on ? 0 : 2;         /* better than the limit to start again: 2 C, 4 C when hot. With only 5 C between cool and stop, that is 41 C: Ave flies again at 38, so it always charges before */
    if (t < 0 + slack) return CHARGE_COLD;
    if (t >= P.stop - slack * 2) return CHARGE_HOT;
    if (in->bat < c->cells * 3000 || in->bat > c->cells * (P.top + 30)) return CHARGE_BATTERY;        /* empty, missing or too full */
    if (in->feet > c->cells * (P.top + 70)) return CHARGE_FEET;             /* a Nest for another drone */
    return CHARGE_OK;
}

int charge_step(charge_t *c, const charge_in_t *in) {
    uint32_t age = in->now - c->since;
    int w, was = c->state;
    if (in->feet < c->cells * 3000) {                               /* not on a Nest, or the Nest is off */
        c->state = CHARGE_OFF_FEET; c->on = 0; c->why = CHARGE_OK; c->latched = 0;
        if (was == CHARGE_OFF_FEET && age > 3000) c->opened = 0;
    } else if (c->opened) { c->state = CHARGE_OPENED; c->on = 0; }
    else if (c->latched) { c->on = 0; c->state = CHARGE_FAULT; }    /* until the feet leave */
    else if ((w = why(c, in)) != CHARGE_OK) { c->state = CHARGE_FAULT; c->why = (uint8_t)w; c->on = 0; }
    else {
        c->why = CHARGE_OK;
        if (!c->on) { c->state = CHARGE_WAIT; if (was == CHARGE_WAIT && age > 1000) { c->on = 1; c->state = CHARGE_ON; c->bad = 0; } }
        else {
            c->state = in->bat >= c->cells * (P.top - 20) ? CHARGE_FULL : CHARGE_ON;
            if (in->feet > in->bat + 400) {                         /* told to conduct and it does not: the hardware cut-off acted, or a part failed */
                if (!c->bad) { c->bad = 1; c->bad_since = in->now; }
                if (in->now - c->bad_since > 500) { c->latched = 1; c->on = 0; c->state = CHARGE_FAULT; c->why = CHARGE_CUTOFF; }
            } else c->bad = 0;
        }
    }
    if (c->state != was) c->since = in->now;
    return c->on;
}

int charge_percent(const charge_t *c, uint16_t ntc) {
    int t = charge_celsius(ntc);
    if (c->state != CHARGE_WAIT && c->state != CHARGE_ON && c->state != CHARGE_FULL) return 0;
    return t < 0 || t >= P.stop ? 0 : t <= P.cool ? 100 : 100 * (P.stop - t) / (P.stop - P.cool);
}

static char *num(char *p, int v) {
    char b[8]; int n = 0;
    if (v < 0) { *p++ = '-'; v = -v; }
    do b[n++] = (char)('0' + v % 10); while ((v /= 10) && n < 8);
    while (n) *p++ = b[--n];
    return p;
}
int charge_line(const charge_t *c, const charge_in_t *in, char out[44]) {
    char *p = out; unsigned x = 0;
    *p++ = '$'; *p++ = 'C'; *p++ = ','; p = num(p, c->state); *p++ = ','; p = num(p, c->why); *p++ = ','; p = num(p, in->feet); *p++ = ','; p = num(p, in->bat); *p++ = ','; p = num(p, charge_celsius(in->ntc)); *p++ = ','; p = num(p, charge_percent(c, in->ntc));
    for (char *q = out + 1; q < p; q++) x ^= (unsigned char)*q;
    *p++ = '*'; *p++ = "0123456789ABCDEF"[x >> 4]; *p++ = "0123456789ABCDEF"[x & 15]; *p++ = '\n'; *p = 0;
    return (int)(p - out);
}
