/* SPDX-License-Identifier: MIT */
/* Test of the transistors, and who stands where. Everything with 12 V through 10 k: 1.2 mA at most */
#include "nest.h"
#include <math.h>
#include <string.h>

#define SETTLE_MS 3u                    /* the filters of the board */
#define PAIR_MS   8u                    /* the 100 nF of the drone through its own resistor: 1 ms in a Plus, and 1 % wants five times that */
#define MOST      8                     /* strips that a drone can touch: three for each side, and some more */
#define SHORT     150.f                 /* ohm: the same side */
#define OPEN      50000.f
static const uint8_t ORDER[NEST_STRIPS] = { 1, 13, 2, 12, 3, 11, 4, 10, 5, 9, 6, 8, 7 };
static const float OHM[NEST_MODELS] = { 1000, 2200, 4700, 10000, 22000 };

uint32_t nest_plus(int s) { for (unsigned i = 0; i < NEST_STRIPS; i++) if (ORDER[i] == s) return 1u << 2 * i; return 0; }
uint32_t nest_minus(int s) { return nest_plus(s) << 1; }
int nest_adc(int s)
{
    static const uint8_t at[NEST_STRIPS + 1] = { 0, 4, 5, 8, 9, 16, 17, 18, 19, 20, 11, 10, 7, 6 };
    return at[s];
}
uint32_t nest_join(uint16_t plus, uint16_t minus)
{
    uint32_t o = 0;
    if (plus & (minus | minus << 1 | minus >> 1)) return 0;
    for (int s = 1; s <= NEST_STRIPS; s++) o |= (plus >> s & 1 ? nest_plus(s) : 0) | (minus >> s & 1 ? nest_minus(s) : 0);
    return o;
}

static int strips(const nest_t *n) { return n->cfg.big ? 13 : 12; }
static int count(uint16_t m) { int k = 0; for (; m; m &= (uint16_t)(m - 1)) k++; return k; }
static bool has(uint16_t m, int s) { return m >> s & 1; }
static bool apart(int a, int b) { return a > b + 1 || b > a + 1; }

/* Resistance between a strip at + and one at -, from what reaches the strips. The rail feeds other things too: its own 47 k and 115 k,
 * and the 20 k that hold the transistor of + open. Without taking them off, a Mini would read like another drone */
static float ohms(const nest_t *n, int p, int m)
{
    float ma = (n->v12 - .6f - n->rail) / 10.f - n->rail * (1 / 20.f + 1 / 47.f + 1 / 115.f);
    for (int s = 1; s <= strips(n); s++) ma -= n->strip[s] / 115.f;
    return ma < .02f ? 1e6f : 1000.f * (n->strip[p] - n->strip[m]) / ma;
}

void nest_scan_begin(nest_t *n)
{
    n->scan_step = 0;
    n->scan_at = n->in.now;
    n->group = 0;
    memset(n->rows, 0, sizeof n->rows);
    n->found = (nest_found_t){ 0 };
    n->out.orders &= NEST_FAN | NEST_BEACON;
}

/* The k-th pair of the strips that are joined to something, never two that touch each other */
static bool pair(const nest_t *n, int k, int *p, int *m)
{
    for (int a = 1; a <= strips(n); a++) for (int b = 1; b <= strips(n); b++)
        if (has(n->group, a) && has(n->group, b) && apart(a, b) && !k--) { *p = a; *m = b; return true; }
    return false;
}

static int model_of(float r) { for (int i = 0; i < NEST_MODELS; i++) if (r > OHM[i] * .9f && r < OHM[i] * 1.1f) return i; return -1; }

/* No pair reads the resistor of a drone */
static uint8_t strange(const nest_t *n)
{
    float low = 1e9f, high = 0;
    int first = 0, last = 0, p, m;
    for (int s = 1; s <= strips(n); s++) if (has(n->group, s)) { last = s; if (!first) first = s; }
    for (int k = 0; pair(n, k, &p, &m); k++) { low = fminf(low, n->ohm[p][m]); high = fmaxf(high, n->ohm[p][m]); }
    if (high < SHORT) return last - first >= 3 ? FOUND_REVERSED : FOUND_ACROSS;     /* far: both sides of a drone joined, or something of metal. Near: a strip under a foot of each side */
    if (low > 50 && low < 2000 && high > OPEN) return FOUND_REVERSED;               /* a diode and no resistor */
    return FOUND_WET;
}

static uint8_t judge(nest_t *n)
{
    int a = 0, b = 0, model = -1, p, m, best = 0;
    /* The direction that reads the resistor is + to -. In the other one, the surge diode of the drone holds it near 0.6 V.
     * A Nano takes so few volts here that its diode may not show: then the 43 mA decide */
    for (int k = 0; pair(n, k, &p, &m); k++) {
        const int is = model_of(n->ohm[p][m]);
        if (is < 0) continue;
        const bool diode = n->drop[m][p] > .25f && n->drop[m][p] < .85f && n->ohm[m][p] < .88f * n->ohm[p][m];
        if (1 + diode > best) { best = 1 + diode; a = p; b = m; model = is; n->found.sure = diode; }
    }
    if (model < 0) return strange(n);
    if (!n->found.sure && model != NEST_NANO) return FOUND_REVERSED;        /* its surge diode is gone: nothing would say which side is + */
    const float r = n->ohm[a][b], near = .04f * r + 30;
    uint16_t plus = (uint16_t)(1u << a), minus = (uint16_t)(1u << b);
    for (int s = 1; s <= strips(n); s++) {
        if (!has(n->group, s) || s == a || s == b) continue;
        const bool from_a = apart(s, a), from_b = apart(s, b);
        /* With a side: no resistance to it or, if they touch and cannot be measured, the same resistor to the other side */
        const bool with_a = from_a && n->ohm[a][s] < SHORT ? n->ohm[s][a] < SHORT : from_b && fabsf(n->ohm[s][b] - r) < near;
        const bool with_b = from_b && n->ohm[s][b] < SHORT ? n->ohm[b][s] < SHORT : from_a && fabsf(n->ohm[a][s] - r) < near;
        if (with_a) plus |= (uint16_t)(1u << s);
        else if (with_b) minus |= (uint16_t)(1u << s);
        else return from_a || from_b ? FOUND_WET : FOUND_ACROSS;
    }
    if (plus & (minus | minus << 1 | minus >> 1)) return FOUND_ACROSS;
    for (int k = 0; pair(n, k, &p, &m); k++)                    /* each of one side to each of the other: the same resistor, and nothing beside it */
        if (has(plus, p) && has(minus, m) && fabsf(n->ohm[p][m] - r) > .06f * r + 40) return FOUND_WET;
    n->found.plus = plus;
    n->found.minus = minus;
    n->found.model = (uint8_t)model;
    return model == NEST_PRO || (model == NEST_PLUS) != n->cfg.big ? FOUND_OTHER : FOUND_DRONE;
}

static bool ends(nest_t *n, uint8_t result)
{
    n->found.result = result;
    n->out.orders &= NEST_FAN | NEST_BEACON;
    return true;
}

/* Steps: 0 all off, 1 all off with 12 V, 2.. each strip alone, and then the pairs of those that are joined. 45 ms if there is nobody */
bool nest_scan(nest_t *n)
{
    const int N = strips(n), k = n->scan_step;
    const uint32_t keep = n->out.orders & (NEST_FAN | NEST_BEACON);
    int p = 0, m = 0;
    if (n->in.now - n->scan_at < (k < 2 + N ? SETTLE_MS : PAIR_MS)) return false;
    if (k == 0) {
        if (n->rail > 1) return ends(n, FOUND_BAD_SWITCH);              /* the charger is on: the common switch does not open */
    } else if (k == 1) {
        for (int s = 1; s <= N; s++) if (n->strip[s] > .5f) return ends(n, FOUND_BAD_STRIP);
        if (n->rail < 5) return ends(n, FOUND_BAD_STRIP);               /* + and - of one strip are both closed */
    } else if (k < 2 + N) {
        const int s = k - 1;
        if (n->strip[s] < .3f) return ends(n, FOUND_BAD_STRIP);         /* its - is closed, or its + does not close */
        for (int j = 1; j <= N; j++) if (n->strip[j] > .5f) n->rows[s] |= (uint16_t)(1u << j);
        if (s == N) {
            for (int j = 1; j <= N; j++) if (count(n->rows[j]) > 1) n->group |= n->rows[j];
            if (!n->group) return ends(n, FOUND_NOTHING);
            for (int j = 1; j <= N; j++) if (has(n->group, j) && n->rows[j] != n->group) return ends(n, FOUND_WET);       /* two things, or water */
            if (count(n->group) > MOST) return ends(n, FOUND_WET);
        }
    } else if (pair(n, k - 2 - N, &p, &m)) {
        if (n->strip[m] > .5f) return ends(n, FOUND_BAD_STRIP);         /* its transistor to - does not close */
        n->ohm[p][m] = ohms(n, p, m);
        n->drop[p][m] = n->strip[p] - n->strip[m];
    }
    n->scan_step++;
    n->scan_at = n->in.now;
    if (n->scan_step < 2 + N) n->out.orders = keep | NEST_SCAN | (n->scan_step > 1 ? nest_plus(n->scan_step - 1) : 0);
    else if (pair(n, n->scan_step - 2 - N, &p, &m)) n->out.orders = keep | NEST_SCAN | nest_plus(p) | nest_minus(m);
    else return ends(n, judge(n));
    return false;
}
