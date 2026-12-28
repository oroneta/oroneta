/* SPDX-License-Identifier: MIT */
#include "xy6020.h"
#include <string.h>

enum { V_SET = 0, I_SET = 1, V_OUT = 2, I_OUT = 3, CAUSE = 0x10, ON = 0x12, OVP = 0x53, OCP = 0x54, AT_START = 0x5D, EXTRA = 0x52 };
#define ANSWER_MS 100u
#define QUIET_MS  2u                    /* 3.5 characters are 0.3 ms */

uint16_t xy6020_crc(const uint8_t *p, size_t n)
{
    uint16_t c = 0xFFFF;
    while (n--) { c ^= *p++; for (int i = 0; i < 8; i++) c = (uint16_t)(c & 1 ? c >> 1 ^ 0xA001 : c >> 1); }
    return c;
}

void xy6020_init(xy6020_t *x, uint16_t limit_ma, uint32_t now)
{
    memset(x, 0, sizeof *x);
    x->limit_ma = limit_ma;
    x->sent_at = x->heard_at = x->obeys_at = now;
}

static size_t frame(xy6020_t *x, uint8_t f, uint16_t reg, uint16_t val, uint32_t now, uint8_t out[8])
{
    out[0] = 1; out[1] = f;
    out[2] = (uint8_t)(reg >> 8); out[3] = (uint8_t)reg;
    out[4] = (uint8_t)(val >> 8); out[5] = (uint8_t)val;
    const uint16_t c = xy6020_crc(out, 6);
    out[6] = (uint8_t)c; out[7] = (uint8_t)(c >> 8);
    x->asked = f;
    x->asked_reg = reg;
    x->asked_val = val;
    x->n = 0;
    x->sent_at = now;
    return 8;
}

/* The next thing that is not as we want it. Its limits go before its volts, and it is on only at the end */
static bool wrong(const xy6020_t *x, uint16_t *reg, uint16_t *val)
{
    const uint16_t v = (uint16_t)(x->set_mv / 10), a = (uint16_t)(x->set_ma / 10), over = (uint16_t)(v + v / 50 + 20), most = (uint16_t)(x->limit_ma / 10);
    const uint16_t *e = x->extra;
#define WANT(is, r, w) if ((is) != (w)) { *reg = (r); *val = (w); return true; }
    if (!a) { WANT(x->reg[ON], ON, 0) }
    if (e[OVP - EXTRA] < over) { WANT(e[OVP - EXTRA], OVP, over) }
    WANT(e[OCP - EXTRA], OCP, most)
    WANT(e[AT_START - EXTRA], AT_START, 0)
    WANT(x->reg[V_SET], V_SET, v)
    /* From a Mini to a Nano its capacitors keep the old volts for a minute: with the new limit now, it would trip by itself.
     * And a reading from before the last order says nothing: the volts may have gone up since */
    if (!x->wrote && x->reg[V_OUT] < over) { WANT(e[OVP - EXTRA], OVP, over) }
    if (a) { WANT(x->reg[I_SET], I_SET, a) WANT(x->reg[ON], ON, 1) }
    return false;
}

size_t xy6020_step(xy6020_t *x, bool powered, uint32_t now, uint8_t out[8])
{
    uint16_t reg = 0, val = 0;
    if (!powered) {                     /* what it knew is gone, and after a cut it must be configured again */
        x->alive = x->fresh = x->extra_ok = x->ready = x->wrote = false;
        x->asked = 0;
        x->mv = x->ma = 0;
        x->heard_at = x->obeys_at = now;
        return 0;
    }
    if (x->asked && now - x->sent_at < ANSWER_MS) return 0;
    if (now - x->sent_at < QUIET_MS) return 0;
    if (x->asked) { x->asked = 0; if (now - x->heard_at > 1000) x->fresh = x->extra_ok = false; }
    if (!x->fresh) return frame(x, 3, 0, 0x13, now, out);
    if (!x->extra_ok) return frame(x, 3, EXTRA, 12, now, out);
    const bool w = wrong(x, &reg, &val);
    if (!w && !x->wrote) { x->obeys_at = now; x->ready = true; }
    x->turn++;
    if (w && x->turn % 3) return frame(x, 6, reg, val, now, out);
    if (now - x->sent_at < 20) { x->turn--; return 0; }
    return x->turn % 48 ? frame(x, 3, 0, 0x13, now, out) : frame(x, 3, EXTRA, 12, now, out);
}

void xy6020_rx(xy6020_t *x, const uint8_t *p, size_t n, uint32_t now)
{
    for (; n; n--, p++) {
        if (!x->asked) return;
        if (x->n < sizeof x->buf) x->buf[x->n++] = *p;
        if (x->buf[0] != 1) { x->n = 0; continue; }
        const size_t want = x->n < 3 ? 99 : x->buf[1] & 0x80 ? 5 : x->asked == 6 ? 8 : 5u + 2u * x->asked_val;
        if (x->n < want) continue;
        const uint16_t c = xy6020_crc(x->buf, want - 2);
        const uint8_t f = x->buf[1], asked = x->asked;
        x->n = 0;
        x->asked = 0;
        x->sent_at = now;
        if (x->buf[want - 2] != (uint8_t)c || x->buf[want - 1] != c >> 8 || f != asked) return;
        if (f == 3) {
            if (x->buf[2] != 2 * x->asked_val) return;
            uint16_t *to = x->asked_reg ? x->extra : x->reg;
            for (int i = 0; i < x->asked_val; i++) to[i] = (uint16_t)(x->buf[3 + 2 * i] << 8 | x->buf[4 + 2 * i]);
            if (x->asked_reg) x->extra_ok = true;
            else { x->fresh = true; x->wrote = false; x->mv = (uint16_t)(to[V_OUT] < 6553 ? to[V_OUT] * 10 : 65535); x->ma = (uint16_t)(to[I_OUT] < 6553 ? to[I_OUT] * 10 : 65535); x->cause = (uint8_t)to[CAUSE]; }
        } else {                        /* what we wrote. The next reading says if it is true */
            const uint16_t r = x->asked_reg;
            if (r >= EXTRA) { x->extra[r - EXTRA] = x->asked_val; x->extra_ok = false; } else x->reg[r] = x->asked_val;
            x->wrote = true;
        }
        x->heard_at = now;
        x->alive = true;
        return;
    }
}

bool xy6020_ok(const xy6020_t *x, uint32_t now) { return x->alive && x->fresh && x->ready && !x->cause && now - x->heard_at < 1000 && now - x->obeys_at < 1000; }
