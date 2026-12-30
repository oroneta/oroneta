/* SPDX-License-Identifier: MIT */
/* The shell board, with the line to the controller byte by byte: pretend halves, drivers, light barriers, battery and 12 V. Steps of 1 ms */
#include "../core/post.h"
#include "../../test.h"
#include <math.h>
#include <stdbool.h>

static struct {
    uint32_t now;
    double at[2], block, vb;            /* 0 shut, 1 wide */
    bool cut, noise, mains, open, still, pressed, dead[2], barrier, blind, no_switch, latched, fault_now, cold, fitted;
    uint32_t woke;
    int touched, both, unready;
} w;
static post_t p;
static post_out_t out;
static line_t l;
static uint8_t down[64], up[64];
static int dn, un;

static void start(void)
{
    memset(&w, 0, sizeof w);
    w.now = 0xFFFF0000u;                /* the clock goes round after a minute */
    w.mains = w.open = w.fitted = true;
    w.vb = 13.4;
    w.at[0] = w.at[1] = .3;
    dn = un = 0;
    memset(&out, 0, sizeof out);
    post_init(&p, w.now);
    line_init(&l, w.now);
}
static void step(void)
{
    static uint8_t heard[1];
    post_in_t in = { .now = ++w.now, .fault = true, .button = !w.pressed, .ntc = w.cold ? 800 : 500 };
    /* the controller */
    uint8_t b[LINE_ANSWER];
    const size_t n = line_step(&l, (uint8_t)((w.open ? LINE_OPEN : 0) | (w.still ? LINE_STILL : 0) | (w.mains ? LINE_MAINS : 0)), w.now, b);
    if (n && !w.cut) { memcpy(down + dn, b, n); dn += (int)n; }
    /* a byte a millisecond, and each end hears everything */
    if (dn || un) {
        uint8_t x = dn ? down[0] : up[0];
        if (dn) memmove(down, down + 1, (size_t)--dn); else memmove(up, up + 1, (size_t)--un);
        if (w.noise && xs() % 6 == 0) x ^= (uint8_t)(1 << xs() % 8);
        if (!w.cut) { heard[0] = x; in.heard = heard; in.heard_n = 1; line_rx(&l, &x, 1, w.now); }
    }
    /* the drivers and the halves */
    if (!out.wake) { w.woke = w.now; w.latched = false; }
    if (w.fault_now) w.latched = true;
    in.fault = !(out.wake && w.latched);
    for (int i = 0; i < 2; i++) {
        const int m = out.in1[i] == out.in2[i] ? 0 : out.in1[i] ? 1 : -1;
        if (m && w.now - w.woke < 2) w.unready++;
        const bool turns = m && !w.latched && !w.dead[i];
        const double was = w.at[i];
        double to = fmin(1, fmax(0, was + (turns ? m / 6000. : 0)));
        double ma = turns ? 1100 : 0;
        if (!i && w.block > 0 && turns && m < 0 && to < w.block) { to = was; ma = 5000; w.touched++; }
        w.at[i] = to;
        in.m_mv[i] = (uint16_t)(ma * 470 / 1100);
        in.shut[i] = to > 0 || w.no_switch;
        in.sees[i] = !(w.blind || (out.look && !(w.barrier && !i)));
    }
    /* the line of the lights: 12 V, the two open switches, and the resistors of the board */
    const double v12 = w.mains ? 12 : out.bypass ? w.vb - .4 : w.vb - 3.1;
    const bool a = w.at[0] >= 1, c = w.at[1] >= 1;
    const double lm = a ? v12 : c ? w.vb * 57.5 / 157.5 : w.vb * 115 / 215;
    in.lm_mv = (uint16_t)(lm * 1000);
    in.lo_mv = (uint16_t)(c ? lm * 1000 : 0);
    in.vb_mv = (uint16_t)(w.vb * 1000);
    in.v12_mv = (uint16_t)(v12 * 1000);
    post_step(&p, &in, &out);
    if (out.say_n) { memcpy(up + un, out.say, out.say_n); un += out.say_n; }
    if (out.charge && (out.bypass || !w.mains || w.cold)) w.both++;
}
static void run(uint32_t ms) { while (ms--) step(); }
static bool is(int state, uint32_t ms) { while (ms--) { if (line_state(&l, w.fitted, w.now) == state) return true; step(); } return false; }

static void opens_and_closes(void)
{
    start();
    CHECK(is(SHELL_OPENING, 300)); CHECK(is(SHELL_OPEN, 6000)); EQ(w.at[0] >= 1 && w.at[1] >= 1, 1);
    run(200); CHECK(!out.wake && !out.in1[0] && !out.in2[0]);
    w.open = false; run(29000); EQ(p.shell.state, SHELL_OPEN);
    CHECK(is(SHELL_CLOSED, 9000)); EQ(w.at[0] <= 0 && w.at[1] <= 0, 1);
    EQ(l.last.news & ~LINE_CHARGES, 0); EQ(l.last.battery_mv, 13400); EQ(l.last.battery_c, 25);
    run(200000); EQ(p.shell.state, SHELL_CLOSED); CHECK(w.at[0] <= 0);
    w.open = true; CHECK(is(SHELL_OPEN, 6600));
    EQ(w.unready, 0); EQ(w.both, 0);
}
static void when_the_line_breaks(void)
{
    start(); w.open = false; CHECK(is(SHELL_CLOSED, 45000));
    w.cut = true; run(9000); EQ(p.shell.state, SHELL_OPEN);
    EQ(line_state(&l, true, w.now), SHELL_STUCK); EQ(line_state(&l, false, w.now), SHELL_STUCK);        /* it was there once */
    run(100000); EQ(p.shell.state, SHELL_OPEN); EQ(line_state(&l, true, w.now), SHELL_STUCK);
    w.cut = false; CHECK(is(SHELL_CLOSED, 45000));
    /* one that never answered */
    start(); w.cut = true; run(3000); EQ(line_state(&l, true, w.now), SHELL_STUCK); EQ(line_state(&l, false, w.now), SHELL_NONE);
    /* one bit wrong in every sixth byte: words are lost, none is believed */
    start(); w.noise = true; w.open = false; CHECK(is(SHELL_CLOSED, 60000)); run(60000); EQ(p.shell.state, SHELL_CLOSED);
}
static void words(void)
{
    line_rx_t r = { 0 }, q = { 0 };
    uint8_t o, b[LINE_ANSWER];
    line_answer_t a = { SHELL_CLOSING, 255, { 9000, 0 }, 60000, -20 }, g;
    int taken = 0;
    size_t n = line_answer(b, &a);
    static const char ROM[] = "ESP-ROM:esp32s3-20210327\r\n";
    for (size_t i = 0; i < sizeof ROM; i++) CHECK(!line_heard_answer(&q, (uint8_t)ROM[i], &g));
    for (size_t i = 0; i < n; i++) if (line_heard_answer(&q, b[i], &g)) taken++;
    EQ(taken, 1); EQ(g.state, SHELL_CLOSING); EQ(g.ma[0], 8160); EQ(g.ma[1], 0); EQ(g.battery_mv, 25500); EQ(g.battery_c, -20);
    /* every word with one or two bits changed is dropped */
    for (int i = 0; i < 32; i++) for (int j = i; j < 32; j++) {
        line_ask(b, LINE_OPEN); b[i / 8] ^= (uint8_t)(1 << i % 8); if (j != i) b[j / 8] ^= (uint8_t)(1 << j % 8);
        memset(&r, 0, sizeof r); for (int k = 0; k < 4; k++) if (line_heard_ask(&r, b[k], &o)) CHECK(!"believed");
    }
    int wrong = 0; memset(&r, 0, sizeof r);
    for (int i = 0; i < 3000000; i++) wrong += line_heard_ask(&r, (uint8_t)xs(), &o);
    CHECK(wrong <= 3);                  /* one in 16 million bytes */
}
static void touches(void)
{
    start(); w.open = false; w.block = .5;
    CHECK(is(SHELL_CLOSING, 45000)); run(5000); CHECK(p.shell.state == SHELL_OPENING || p.shell.state == SHELL_OPEN); CHECK(w.touched > 90 && w.touched < 130);
    w.block = 0; CHECK(is(SHELL_CLOSED, 90000));
    /* something in the light */
    start(); w.open = false; CHECK(is(SHELL_CLOSING, 45000)); run(2000); w.barrier = true; run(20); EQ(p.shell.state, SHELL_OPENING);
    run(100000); EQ(p.shell.state, SHELL_OPEN); w.barrier = false; CHECK(is(SHELL_CLOSED, 90000));
}
static void barriers_that_lie(void)
{
    start(); w.open = false; CHECK(is(SHELL_CLOSED, 45000)); w.open = true; CHECK(is(SHELL_OPEN, 7000));
    /* the receivers always say "light" from now on: the next test finds it, and it does not close again */
    w.blind = true; run(61000); w.open = false; run(200000); EQ(p.shell.state, SHELL_OPEN); CHECK(l.last.news & LINE_BARRIER);
    w.blind = false; CHECK(is(SHELL_CLOSED, 100000)); CHECK(!(l.last.news & LINE_BARRIER));
}
static void things_that_break(void)
{
    start(); w.dead[1] = true; run(300); CHECK(is(SHELL_STUCK, 14000)); CHECK(l.last.news & LINE_NO_MOTOR); CHECK(out.red && !out.green);
    w.dead[1] = false; run(30000); EQ(p.shell.state, SHELL_STUCK);
    w.pressed = true; run(100); w.pressed = false; CHECK(is(SHELL_OPEN, 7000)); CHECK(!(l.last.news & LINE_NO_MOTOR));
    /* a driver that stops once: it is woken up again and goes on */
    start(); run(1000); w.fault_now = true; run(5); w.fault_now = false; CHECK(is(SHELL_OPEN, 9000)); CHECK(l.last.news & LINE_DRIVER);
    /* and one that stops always */
    start(); w.fault_now = true; run(300); CHECK(is(SHELL_STUCK, 14000)); CHECK(l.last.news & LINE_DRIVER);
    /* the wire of a closed switch: it never says "closed", so it opens again and says so */
    start(); w.open = false; w.no_switch = true; CHECK(is(SHELL_CLOSING, 45000)); run(20000); EQ(p.shell.state, SHELL_OPEN);
}
static void power_cut(void)
{
    start(); run(8000); CHECK(out.charge && !out.bypass);
    w.mains = false; w.vb = 13.2; run(130); CHECK(out.bypass && !out.charge); CHECK(l.last.news & LINE_HELPS || is(SHELL_OPEN, 200));
    run(100000); CHECK(out.bypass);
    w.cut = true; run(60000); CHECK(out.bypass);                                        /* the controller starts again: its 12 V stay */
    w.cut = false; w.mains = true; run(300); CHECK(!out.bypass); run(1000); CHECK(out.charge);
    w.vb = 11.8; w.mains = false; run(12000); CHECK(l.last.news & LINE_LOW);
    w.vb = 13; w.mains = true; run(1000); CHECK(!(l.last.news & LINE_LOW));
    w.cold = true; run(300); CHECK(!out.charge && (l.last.news & LINE_COLD)); w.cold = false; run(300); CHECK(out.charge);
    w.vb = 14.5; run(300); CHECK(!out.charge); w.vb = 13.6; run(300); CHECK(out.charge);
    /* the line and the mains at the same time */
    start(); w.cut = true; run(8000); w.mains = false; run(10); CHECK(out.bypass);
    EQ(w.both, 0);
}
static void rubbish(void)
{
    start();
    uint8_t h[8];
    for (int i = 0; i < 2000000; i++) {
        for (int k = 0; k < 8; k++) h[k] = (uint8_t)xs();
        if (xs() % 4 == 0) line_ask(h, (uint8_t)xs());
        const uint32_t r = xs();
        const post_in_t in = { .now = w.now += 1 + r % 3, .m_mv = { (uint16_t)(xs() % 3300), (uint16_t)(xs() % 3300) }, .vb_mv = (uint16_t)(xs() % 20000), .v12_mv = (uint16_t)(xs() % 20000), .lm_mv = (uint16_t)(xs() % 20000), .lo_mv = (uint16_t)(xs() % 20000),
            .ntc = (uint16_t)(xs() % 1001), .shut = { r >> 2 & 1, r >> 3 & 1 }, .sees = { r >> 4 & 1, r >> 5 & 1 }, .fault = r >> 6 & 1, .button = r >> 7 & 1, .heard = h, .heard_n = (uint8_t)(xs() % 9) };
        post_step(&p, &in, &out);
        if (out.charge && out.bypass) CHECK(!"feeds and charges at once");
        if (!out.wake && (out.in1[0] || out.in1[1] || out.in2[0] || out.in2[1])) CHECK(!"asks a sleeping driver");
    }
    checks++;
}
int main(void)
{
    RUN(words);
    RUN(opens_and_closes);
    RUN(when_the_line_breaks);
    RUN(touches);
    RUN(barriers_that_lie);
    RUN(things_that_break);
    RUN(power_cut);
    RUN(rubbish);
    DONE();
}
