/* SPDX-License-Identifier: MIT */
#include "post.h"
#include <string.h>

#define SURE_MS    5u                   /* a switch counts when it has not moved for so long */
#define TEST_MS    60000u               /* the emitters go out for DARK_MS once a minute. Never while it closes */
#define DARK_MS    20u
#define SETTLE_MS  10u
#define WAKE_MS    5u                   /* the driver asks for 1.5 */
#define BRAKE_MS   100u
#define IDLE_MA    60u                  /* a motor that turns takes more */
#define IDLE_MS    600u
#define SENSE(mv)  ((mv) * 1100u / 470u)        /* mA: the driver gives 1/1100 of the current into 470 ohm */
#define WIDE_MV    9000u                /* the line of the lights is at 11 V or more behind a closed switch, and under 8 behind an open one */
#define LOW_MV     12000u               /* LiFePO4, four cells: under 15 percent */
#define FULL_MV    14300u               /* over this the charger is not to be trusted */
#define SAG_MV     11600u
#define SILENT_MS  2000u
#define GAP        40u                  /* 4 percent between the two ends of a limit of temperature */

#define SINCE(t)   (in->now - (t))
/* 10 k with beta 3380 at these temperatures, in thousandths of the supply */
#define NTC_COLD   700u                 /* 4 degrees: a cold LiFePO4 must not be charged */
#define NTC_HOT    329u                 /* 45 */
#define NTC_NONE   970u
#define NTC_SHORT  40u

void post_init(post_t *p, uint32_t now)
{
    memset(p, 0, sizeof *p);
    shell_init(&p->shell, now);
    p->orders = LINE_OPEN;
    p->test_at = now - TEST_MS;
    p->told_at = p->woke_at = p->low_at = p->rest_at = now;
    for (int i = 0; i < 4; i++) p->since[i] = now;
    for (int i = 0; i < 2; i++) p->turn_at[i] = p->idle_at[i] = now;
}

/* What the pin says counts when it has said the same for SURE_MS. It starts at "no": nothing is shut and nothing is wide until a switch says so */
static bool sure(post_t *p, const post_in_t *in, int i, bool raw)
{
    if (raw == p->level[i]) p->since[i] = in->now;
    else if (SINCE(p->since[i]) >= SURE_MS) { p->level[i] = raw; p->since[i] = in->now; }
    return p->level[i];
}

/* A receiver that always says "light" sees nothing. So the emitters go out, and both have to say "dark" */
static bool clear(post_t *p, const post_in_t *in)
{
    if (p->dark) {
        if (SINCE(p->test_at) < DARK_MS) return false;
        p->tested = in->sees[0] && in->sees[1];                                         /* 1: no light */
        if (p->tested) p->news &= (uint8_t)~LINE_BARRIER; else p->news |= LINE_BARRIER;
        p->dark = false;
        p->test_at = in->now;
        return false;
    }
    if (SINCE(p->test_at) < SETTLE_MS) return false;
    if (p->shell.state != SHELL_CLOSING && SINCE(p->test_at) >= TEST_MS) { p->dark = true; p->test_at = in->now; return false; }
    return p->tested && !in->sees[0] && !in->sees[1];
}

static void drive(post_t *p, const post_in_t *in, post_out_t *out, const uint16_t ma[2])
{
    const bool any = p->shell.motor[0] || p->shell.motor[1];
    if (any) p->rest_at = in->now;
    out->wake = any || SINCE(p->rest_at) < BRAKE_MS;
    if (!out->wake) p->woke_at = in->now;
    /* The driver keeps a fault until it sleeps. post_step() counts it as a touch, so shell.c stops both for longer than BRAKE_MS, and that wakes it up clean */
    if (!in->fault && out->wake && SINCE(p->woke_at) > WAKE_MS + 5) p->news |= LINE_DRIVER;
    for (int i = 0; i < 2; i++) {
        const int8_t way = p->shell.motor[i];
        if (way != p->way[i]) { p->way[i] = way; p->turn_at[i] = p->idle_at[i] = in->now; }
        const bool ready = out->wake && SINCE(p->woke_at) >= WAKE_MS, brake = !way && SINCE(p->turn_at[i]) < BRAKE_MS;
        out->in1[i] = ready && (way > 0 || brake);
        out->in2[i] = ready && (way < 0 || brake);
        if (!way || ma[i] > IDLE_MA) p->idle_at[i] = in->now;
        else if (SINCE(p->idle_at[i]) > IDLE_MS) p->news |= LINE_NO_MOTOR;
    }
}

/* With mains the battery rests full. Without, it feeds the Nest: at once through the diodes, and through the transistor when we know it */
static void battery(post_t *p, const post_in_t *in, post_out_t *out)
{
    const bool told = SINCE(p->told_at) < SILENT_MS, mains = told && p->orders & LINE_MAINS;
    if (told ? mains : in->v12_mv > SAG_MV && !p->bypass) p->bypass = false;
    else if (told || in->v12_mv < SAG_MV) p->bypass = true;
    const bool none = in->ntc > NTC_NONE || in->ntc < NTC_SHORT;
    const bool warm = !none && in->ntc < (p->charging ? NTC_COLD : NTC_COLD - GAP) && in->ntc > (p->charging ? NTC_HOT : NTC_HOT + GAP);
    if (warm) p->news &= (uint8_t)~LINE_COLD; else p->news |= LINE_COLD;
    p->charging = mains && warm && !p->bypass && in->vb_mv > 8000 && in->vb_mv < (p->charging ? FULL_MV : FULL_MV - 200) && in->v12_mv > SAG_MV && !p->shell.motor[0] && !p->shell.motor[1];
    if (in->vb_mv >= LOW_MV || p->shell.motor[0] || p->shell.motor[1]) { p->low_at = in->now; if (in->vb_mv >= LOW_MV + 500) p->news &= (uint8_t)~LINE_LOW; }
    else if (SINCE(p->low_at) > 10000) p->news |= LINE_LOW;
    p->news = (uint8_t)((p->news & ~(LINE_HELPS | LINE_CHARGES)) | (p->bypass ? LINE_HELPS : 0) | (p->charging ? LINE_CHARGES : 0));
    out->charge = p->charging;
    out->bypass = p->bypass;
}

static int8_t celsius(uint16_t ntc)
{
    static const uint16_t AT[] = { 908, 853, 780, 693, 597, 500, 409, 329, 262, 207, 164 };            /* -25 to 75 in steps of ten: -25, -15, ... */
    if (ntc >= AT[0]) return -25;
    for (int i = 1; i < 11; i++) if (ntc >= AT[i]) return (int8_t)(-25 + 10 * i - 10 * (ntc - AT[i]) / (AT[i - 1] - AT[i]));
    return 75;
}

void post_step(post_t *p, const post_in_t *in, post_out_t *out)
{
    memset(out, 0, sizeof *out);
    shell_in_t s = { .now = in->now };
    for (int i = 0; i < in->heard_n; i++)
        if (line_heard_ask(&p->rx, in->heard[i], &p->orders)) { s.told = true; p->told_at = in->now; }
    uint16_t ma[2];
    for (int i = 0; i < 2; i++) {
        const uint32_t x = SENSE((uint32_t)in->m_mv[i]);
        ma[i] = (uint16_t)(x > 65535 ? 65535 : x);
        s.ma[i] = ma[i];
        if (!in->fault && SINCE(p->woke_at) > WAKE_MS + 5 && (p->shell.motor[0] || p->shell.motor[1])) s.ma[i] = 65535;
        s.shut[i] = sure(p, in, i, !in->shut[i]);
    }
    s.wide[0] = sure(p, in, 2, in->lm_mv > WIDE_MV);
    s.wide[1] = sure(p, in, 3, in->lo_mv > 2000 && in->lm_mv < in->lo_mv + 1000);
    s.open = p->orders & LINE_OPEN;
    s.still = p->orders & LINE_STILL;
    s.clear = clear(p, in);
    s.looked = !in->button && p->was_pressed;
    p->was_pressed = !in->button;
    if (s.looked) p->news &= (uint8_t)~(LINE_DRIVER | LINE_NO_MOTOR);
    shell_step(&p->shell, &s);
    out->look = !p->dark;
    drive(p, in, out, ma);
    battery(p, in, out);
    const bool stuck = p->shell.state == SHELL_STUCK;
    out->red = stuck || (p->news & (LINE_DRIVER | LINE_NO_MOTOR | LINE_BARRIER | LINE_LOW) && in->now % 1000 < 500);
    out->green = !stuck && (SINCE(p->told_at) < SILENT_MS || in->now % 1000 < 100);
    if (s.told) {
        const line_answer_t a = { p->shell.state, p->news, { ma[0], ma[1] }, in->vb_mv, celsius(in->ntc) };
        out->say_n = (uint8_t)line_answer(out->say, &a);
    }
}
