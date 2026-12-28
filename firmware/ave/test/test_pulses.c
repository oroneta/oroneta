/* SPDX-License-Identifier: MIT */
/* The line of the charge board, whole: the real program of the board writes it, it travels as pulses that are not exact, and Ave reads it. */
#include "../../test.h"
#include "../../charge/charge.h"
#include "../core/ave.h"
#include "../port/pulses.h"

static uint32_t zero(void *c) { (void)c; return 0; }
static const ave_ops_t OPS = { .random = zero };
static ave_t A = { .ops = &OPS };
static pulses_line_t L;
static int lines, good;
static void out(void *c, char b) { (void)c; if (pulses_line(&L, b)) { lines++; good += ave_charge_line(&A, L.text); } }

/* As the pulse unit gives them: only the changes, each with its length. clock: how wrong that of the board is, in thousandths */
static void travel(pulses_t *p, const char *t, int n, int clock)
{
    bool level = false;
    uint32_t us10 = 0;
    const uint32_t bit = (uint32_t)(1042 * (1000 + clock) / 1000);
    for (int i = 0; i < n; i++) for (int k = 0; k < 10; k++) {
        bool b = pulses_bits(t[i]) >> k & 1;
        if (b != level && us10) { pulses_in(p, level, us10 / 10 + xs() % 5, 104, out, NULL); us10 = 0; }
        level = b;
        us10 += bit;
        if (k == 9) us10 += xs() % 7000;                                /* it does not always have the next byte ready */
    }
    pulses_in(p, level, 0, 104, out, NULL);
}

static void test_line(void)
{
    for (int clock = -20; clock <= 20; clock += 5) for (int i = 0; i < 300; i++) {
        charge_t c;
        charge_in_t in = { 5000, (uint16_t)(18000 + xs() % 8000), (uint16_t)(18000 + xs() % 7300), (uint16_t)(230 + xs() % 600) };
        char t[44];
        pulses_t p = { 0 };
        charge_init(&c, CHARGE_MINI);
        for (int k = 0; k < 300; k++) { in.now += 10; charge_step(&c, &in); }
        int n = charge_line(&c, &in, t), was = lines;
        A.charge = 99;
        if (i % 3 == 0) travel(&p, "O", 1, 0);                          /* our own letter */
        travel(&p, t, n, clock);
        EQ(lines, was + 1);
        EQ(good, lines);
        EQ(A.charge, c.state == CHARGE_FAULT ? 10 + c.why : c.state);
        EQ(A.charge_pct, charge_percent(&c, in.ntc));
    }
}

static void test_rubbish(void)
{
    pulses_t p = { 0 };
    good = 0;
    for (int i = 0; i < 300000; i++) pulses_in(&p, xs() & 1, xs() % 1500, 104, out, NULL);
    CHECK(p.left >= 0 && p.left <= 9);
    EQ(good, 0);                                                        /* the line has a sum */
}

int main(void)
{
    A.now = 10000;
    RUN(test_line);
    RUN(test_rubbish);
    DONE();
}
