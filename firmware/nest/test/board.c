/* SPDX-License-Identifier: MIT */
#include "board.h"
#include "../core/xy6020.h"
#include <math.h>
#include <string.h>
#define PI 3.14159265358979

/* Nodes: 0 rail, 1 to 13 strips, 14 VIN of the strip board, 15 feet +, 16 feet - */
enum { RAIL, VIN = 14, FP, FN, NODES };
#define GND (-1)
static const uint8_t ORDER[13] = { 1, 13, 2, 12, 3, 11, 4, 10, 5, 9, 6, 8, 7 };
static const uint8_t AT[14] = { 0, 4, 5, 8, 9, 16, 17, 18, 19, 20, 11, 10, 7, 6 };

typedef struct { double a[NODES][NODES + 1]; } net_t;
static void g(net_t *m, int i, int j, double s) { if (i >= 0) m->a[i][i] += s; if (j >= 0) m->a[j][j] += s; if (i >= 0 && j >= 0) { m->a[i][j] -= s; m->a[j][i] -= s; } }
static void amp(net_t *m, int from, int to, double i) { if (from >= 0) m->a[from][NODES] -= i; if (to >= 0) m->a[to][NODES] += i; }
/* A resistor of s siemens with e volts against it: it takes (vi - vj - e) * s */
static void ge(net_t *m, int i, int j, double s, double e) { g(m, i, j, s); amp(m, j, i, e * s); }

static void solve(net_t *m, double *v)
{
    for (int c = 0; c < NODES; c++) {
        int p = c;
        for (int r = c + 1; r < NODES; r++) if (fabs(m->a[r][c]) > fabs(m->a[p][c])) p = r;
        if (p != c) for (int k = c; k <= NODES; k++) { double t = m->a[c][k]; m->a[c][k] = m->a[p][k]; m->a[p][k] = t; }
        for (int r = c + 1; r < NODES; r++) {
            if (m->a[r][c] == 0) continue;
            const double f = m->a[r][c] / m->a[c][c];
            for (int k = c; k <= NODES; k++) m->a[r][k] -= f * m->a[c][k];
        }
    }
    for (int c = NODES - 1; c >= 0; c--) { double s = m->a[c][NODES]; for (int k = c + 1; k < NODES; k++) s -= m->a[c][k] * v[k]; v[c] = s / m->a[c][c]; }
}

void board_init(board_t *b, bool big)
{
    memset(b, 0, sizeof *b);
    b->big = big;
    b->supply = 36;
    b->noise = 1;
    b->board_c = 35;
    for (int i = 0; i < 4; i++) b->therm[i] = 25;
    b->reg[0x5D] = 1;                   /* as it comes from the shop: on at power-up, 5 V */
    b->reg[0] = 500;
    b->reg[1] = 2000;
    b->reg[0x53] = 6200;
    b->reg[0x54] = 2100;
}

static const struct { int cells; double rid, fx, fy, dome, ah, pack; } D[] = {
    { 3, 1000, 29.9, 68.5, 2.2, .85, .075 }, { 4, 2200, 50, 62, 2.7, .85, .095 }, { 6, 4700, 50, 62, 4.2, 5, .045 }, { 6, 10000, 105.1, 130, 6.2, 15, .025 }, { 12, 22000, 150, 180, 6.2, 22, .02 },
};
void board_drone(board_t *b, int m, double x, double y, double turn, double soc)
{
    b->here = true;
    b->cells = D[m].cells;
    b->rid = D[m].rid;
    b->fx = D[m].fx; b->fy = D[m].fy; b->dome = D[m].dome;
    b->amp_hours = D[m].ah; b->pack = D[m].pack;
    b->x = x; b->y = y; b->turn = turn * PI / 180;
    b->soc = soc;
    b->ntc = 450;                       /* 30 C */
    for (int i = 0; i < 4; i++) b->contact[i] = .03;
    charge_init(&b->charge, m);
    b->dirty = true;
}
/* What a cell has at rest. It is empty at 3.4 V and full at 4.2, or 4.35 for the Nano and Micro */
double board_bat(const board_t *b) { return b->cells * (3.4 + (b->cells < 6 ? .95 : .8) * b->soc); }

/* Feet 0 and 1 are +, on the left; 2 and 3 are - */
int board_foot(const board_t *b, int k, int strip[2])
{
    const double pitch = b->big ? 50 : 40, sx = k & 1 ? -1 : 1, sy = k < 2 ? 1 : -1, reach = pitch / 2 + .25;       /* the gap is 3 mm and a foot is wider: it always rests on a strip, and in the middle on both */
    const int N = b->big ? 13 : 12;
    const double y = b->y + sx * b->fx * sin(b->turn) + sy * b->fy * cos(b->turn), x = b->x + sx * b->fx * cos(b->turn) - sy * b->fy * sin(b->turn);
    int n = 0;
    if (!b->here || fabs(x) > (b->big ? 300 : 240)) return 0;
    for (int s = 1; s <= N && n < 2; s++) if (fabs(y - (s - 1 - (N - 1) / 2.) * pitch) < reach) strip[n++] = s;
    return n;
}

static bool order(const board_t *b, int s, int minus) { for (int i = 0; i < 13; i++) if (ORDER[i] == s) return b->orders >> (2 * i + minus) & 1; return false; }
static bool gate(const board_t *b, int s, int minus)
{
    if (s < 1 || s > 13 || !order(b, s, minus)) return false;
    for (int j = s - 1; j <= s + 1; j++) if (j >= 1 && j <= 13 && order(b, j, !minus)) return false;
    return true;
}

static void wires(board_t *b, double dt)
{
    double was[NODES], v[NODES];
    bool pon[14], non[14], body_p[14] = { 0 }, body_n[14] = { 0 };
    enum { CLOSED, STARVED, BLOCKED } gate_v[14] = { CLOSED };       /* its own rail opens a + transistor: it needs 3.4 V there */
    const bool scan = b->orders >> 28 & 1 && b->alive && !b->no_12v, test = b->orders >> 27 & 1 && b->alive;
    const double set_v = b->charger_v > 0 ? b->charger_v : b->reg[0] / 100., set_i = b->reg[1] / 100. * (b->charger_scale ? .1 : 1);
    const bool on = b->powered && b->reg[0x12];
    bool cc = false, scan_on = scan, test_full = false, q34 = false, diode = false, takes = false, free_wheel = false;
    int feet[4][2], touch[4];
    memcpy(was, b->v, sizeof was);
    memcpy(v, b->v, sizeof v);
    for (int s = 1; s <= 13; s++) {
        pon[s] = b->p[s] == STUCK_ON || (b->p[s] != STUCK_OFF && b->alive && !b->no_12v && (b->gate_p[s] || gate(b, s, 0)));
        non[s] = b->n[s] == STUCK_ON || (b->n[s] != STUCK_OFF && b->alive && !b->no_12v && gate(b, s, 1));
    }
    for (int k = 0; k < 4; k++) touch[k] = board_foot(b, k, feet[k]);
    for (int turn = 0; turn < 40; turn++) {
        net_t m;
        bool same = true;
        memset(&m, 0, sizeof m);
#define STATE(x, now_) do { const bool n_ = (now_); if ((x) != n_) { (x) = n_; same = false; } } while (0)
        g(&m, RAIL, GND, 1 / 47e3 + 1 / 115e3);
        g(&m, VIN, GND, 1 / 115e3 + 1 / 110e3);
        const double cv = 500e-6 / dt, cr = 30e-9 / dt, cf = 120e-9 / dt;
        ge(&m, VIN, GND, cv, was[VIN]);
        ge(&m, RAIL, GND, cr, was[RAIL]);
        ge(&m, FP, FN, cf, was[FP] - was[FN]);
        g(&m, FP, GND, 1e-9);
        g(&m, FN, GND, 1e-9);
        if (on) { if (cc) amp(&m, GND, VIN, set_i); else ge(&m, VIN, GND, 200, set_v); }
        if (b->closed) g(&m, VIN, RAIL, 80); else if (q34) ge(&m, RAIL, VIN, 20, .6);
        if (free_wheel) ge(&m, GND, RAIL, 20, .4);
        if (scan_on) ge(&m, RAIL, GND, 1e-4, 11.4);
        if (test) { if (test_full) amp(&m, VIN, RAIL, .043); else g(&m, VIN, RAIL, 1 / 40.); }
        for (int s = 1; s <= 13; s++) {
            g(&m, s, GND, 1 / 115e3);
            if (b->water[s] > 0 && s < 13) g(&m, s, s + 1, 1 / b->water[s]);
            if (pon[s]) {
                if (b->p[s] != STUCK_ON) g(&m, RAIL, GND, 1 / 20e3);
                if (gate_v[s] == STARVED) {     /* it lets through only what keeps the rail at 3.4 V */
                    m.a[RAIL][RAIL] += 5; m.a[RAIL][NODES] += 5 * 3.4;
                    m.a[s][RAIL] -= 5; m.a[s][NODES] -= 5 * 3.4;
                } else if (gate_v[s] == CLOSED) g(&m, RAIL, s, 300);
            } else if (body_p[s]) ge(&m, s, RAIL, 20, .6);
            if (non[s]) g(&m, s, GND, 400); else if (body_n[s]) ge(&m, GND, s, 20, .6);
        }
        if (b->bar) g(&m, FP, FN, 100);
        else if (b->here) {
            g(&m, FP, FN, 1 / b->rid + 1 / 1.1e6);
            if (diode) ge(&m, FN, FP, 2, .6);
            if (takes) ge(&m, FP, FN, 1 / b->pack, board_bat(b));
        }
        for (int k = 0; k < 4; k++) for (int t = 0; t < touch[k]; t++) if (!b->wire_cut[feet[k][t]]) g(&m, feet[k][t], k < 2 ? FP : FN, 1 / b->contact[k]);
        solve(&m, v);
        if (on) STATE(cc, cc ? v[VIN] < set_v : (set_v - v[VIN]) * 200 > set_i);
        STATE(q34, !b->closed && v[RAIL] - v[VIN] > (q34 ? .6 : .61));
        STATE(free_wheel, v[RAIL] < (free_wheel ? -.4 : -.41));
        if (scan) STATE(scan_on, v[RAIL] < (scan_on ? 11.4 : 11.39));
        if (test) STATE(test_full, v[VIN] - v[RAIL] > 1.72);
        for (int s = 1; s <= 13; s++) {
            if (pon[s] && b->p[s] != STUCK_ON) {
                const int is = gate_v[s] == CLOSED ? v[RAIL] < 3.4 && v[RAIL] >= v[s] ? STARVED : CLOSED : v[RAIL] < 3.4 ? BLOCKED : gate_v[s] == BLOCKED || (v[RAIL] - 3.4) * 5 < (v[RAIL] - v[s]) * 300 ? STARVED : CLOSED;
                if (is != (int)gate_v[s]) { gate_v[s] = is; same = false; }
            }
            if (!pon[s]) STATE(body_p[s], v[s] - v[RAIL] > (body_p[s] ? .6 : .61));
            if (!non[s]) STATE(body_n[s], -v[s] > (body_n[s] ? .6 : .61));
        }
        if (b->here && !b->bar) {
            if (!b->diode_gone) STATE(diode, v[FN] - v[FP] > (diode ? .6 : .61));
            if (b->conducts) STATE(takes, v[FP] - v[FN] > board_bat(b));
        }
        if (same) break;
    }
    double change = 0;
    for (int i = 0; i < NODES; i++) change = fmax(change, fabs(v[i] - was[i]));
    b->last_error = change;
    memcpy(b->v, v, sizeof v);
    b->amps = b->closed ? (v[VIN] - v[RAIL]) * 80 : test ? 0 : 0;
    b->charge_a = takes ? (v[FP] - v[FN] - board_bat(b)) / b->pack : 0;
    b->reg[2] = (uint16_t)lround(fmax(v[VIN], 0) * 100);
    b->reg[3] = (uint16_t)lround(fmax(on ? cc ? set_i : (set_v - v[VIN]) * 200 : 0, 0) * 100 / (b->charger_scale ? .1 : 1));
}

static uint16_t ad(board_t *b, double volts)
{
    b->noise = b->noise * 1103515245u + 12345u;
    const long v = lround(volts / 5 * 4096) + (long)(b->noise >> 16) % 3 - 1;
    return (uint16_t)(v < 0 ? 0 : v > 4095 ? 4095 : v);
}

void board_turn(board_t *b, uint32_t now)
{
    const uint32_t gone = now - b->now;
    const double dt = gone ? gone / 1000. : .001;
    static bool line;                   /* level of the beat in the turn before */
    b->now = now;
    if (b->beat && !line) { b->beat_at = now; if (!b->alive) { b->alive = true; b->dirty = true; } }
    line = b->beat;
    if (b->watchdog_stuck) b->alive = true;
    else if (now - b->beat_at > 75 && b->alive) { b->alive = false; b->orders = 0; b->dirty = true; }
    if (!b->alive) b->orders = 0;

    /* the switch in the 36 V: two transistors, and what the capacitors behind them hold */
    const bool live = now - b->beat_at <= 75;
    const bool a = b->feed_a == STUCK_ON || (b->feed_a != STUCK_OFF && b->a && live), bb = b->feed_b == STUCK_ON || (b->feed_b != STUCK_OFF && b->b && live);
    b->cap_mid = a ? b->supply : bb ? fmax(b->cap_in, b->cap_mid * exp(-dt / .05)) : b->cap_mid * exp(-dt / .01);
    b->cap_in = a && bb ? b->supply : b->cap_in * exp(-dt / 2.);
    b->mid = b->cap_mid > 19;
    b->fed = b->cap_in > 19;
    const bool power = b->cap_in > 12 && !b->charger_dead;
    if (power && !b->powered) { b->powered = true; b->boot_at = now; b->reg[0x12] = b->reg[0x5D]; b->dirty = true; }
    if (!power && b->powered) { b->powered = false; b->reg[0x12] = 0; b->dirty = true; }
    if (b->powered && b->reg[2] > b->reg[0x53]) { b->reg[0x10] = 1; b->reg[0x12] = 0; }

    /* the common switch, with its limits */
    const bool want = b->main == STUCK_ON || (b->main != STUCK_OFF && b->alive && b->orders >> 26 & 1);
    if (!want) { if (b->closed) b->dirty = true; b->closed = b->tripped = false; }
    else if (b->main == STUCK_ON) b->closed = true;
    else {
        if (b->amps > (b->big ? 18 : 11)) { if (now - b->over_at > 5) { b->tripped = true; b->closed = false; } } else b->over_at = now;
        if (!b->tripped) {
            if (b->closed && (b->v[VIN] < 9.5 || b->v[VIN] > 27.5)) b->closed = false;
            else if (!b->closed && b->v[VIN] > 11.5 && b->v[VIN] < 27) { b->closed = true; b->dirty = true; b->over_at = now; }
        }
    }
    b->good = b->closed && b->main != STUCK_OFF;

    if (b->here && !b->bar && now % 10 == 0) {
        const double feet = b->v[FP] - b->v[FN];
        const charge_in_t in = { now, (uint16_t)(feet > 0 ? feet * 1000 : 0), (uint16_t)((board_bat(b) + b->charge_a * b->pack) * 1000), b->ntc };
        const bool c = charge_step(&b->charge, &in);
        if (c != b->conducts) { b->conducts = c; b->dirty = true; }
    }
    if (!b->here || b->bar) b->conducts = false;
    if (b->charge_a > 0) b->soc += b->charge_a * dt / 3600 / b->amp_hours;
    if (b->here && b->soc > .99) b->soc -= .035 * dt / 3600 / b->amp_hours;         /* the balancers */
    if (b->dirty || b->last_error > 1e-4 || now % 50 == 0) { b->dirty = false; wires(b, dt); }

    for (int i = 0; i < 4; i++) { const double r = exp(3380 * (1 / (b->therm[i] + 273.15) - 1 / 298.15)); b->adc[i] = b->therm[i] == INT16_MAX ? 4095 : ad(b, 5 * r / (1 + r)); }
    for (int s = 1; s <= 13; s++) b->adc[AT[s]] = ad(b, b->v[s] * 15 / 115);
    b->adc[12] = ad(b, b->v[RAIL] * 15 / 115);
    b->adc[13] = ad(b, b->v[VIN] * 15 / 115);
    b->adc[14] = ad(b, .012 + b->amps * 1.03 * 50 * (b->big ? .003 : .005));
    b->adc[15] = ad(b, b->alive ? 5 : 0);
    b->adc[21] = ad(b, b->no_12v ? 0 : 12. * 47 / 147);
    b->adc[22] = ad(b, b->alive && b->orders >> 30 & 1 && !b->no_beacon ? .6 : 0);
    b->adc[23] = 0;
}
double board_strip(const board_t *b, int s) { return b->v[s]; }

/* The other end of the serial port */
void board_charger_rx(board_t *b, const uint8_t *p, size_t n)
{
    uint8_t *o = b->answer;
    b->answer_n = 0;
    if (!b->powered || b->now - b->boot_at < 400 || n != 8 || p[0] != 1) return;
    uint16_t c = xy6020_crc(p, 6);
    if (p[6] != (uint8_t)c || p[7] != c >> 8) return;
    const unsigned r = (unsigned)p[2] << 8 | p[3], v = (unsigned)p[4] << 8 | p[5];
    if (p[1] == 6 && r < 0x60) {
        if (!b->charger_stays) b->reg[r] = (uint16_t)v;
        b->dirty = true;
        memcpy(o, p, 8);
        b->answer_n = 8;
        return;
    }
    if (p[1] != 3 || r + v > 0x60 || v > 27) return;
    o[0] = 1; o[1] = 3; o[2] = (uint8_t)(2 * v);
    for (unsigned i = 0; i < v; i++) { o[3 + 2 * i] = (uint8_t)(b->reg[r + i] >> 8); o[4 + 2 * i] = (uint8_t)b->reg[r + i]; }
    c = xy6020_crc(o, 3 + 2 * v);
    o[3 + 2 * v] = (uint8_t)c; o[4 + 2 * v] = (uint8_t)(c >> 8);
    b->answer_n = 5 + 2 * v;
}
