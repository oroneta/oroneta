/* SPDX-License-Identifier: MIT */
#include "halt.h"
#include "cmac.h"
#include <string.h>

static void put32(uint8_t *p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (uint8_t)(v >> (8 * i)); }
static uint32_t get32(const uint8_t *p) { return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }

void halt_frame(const halt_key_t *k, uint8_t type, uint32_t counter, uint32_t session, uint8_t status, uint8_t cell, uint8_t f[HALT_FRAME]) {
    uint8_t mac[16];
    memset(f, 0, HALT_FRAME);
    f[0] = 0xA1; f[1] = type; f[2] = (uint8_t)k->pair; f[3] = (uint8_t)(k->pair >> 8);
    put32(f + 4, counter); put32(f + 8, session); f[12] = status; f[13] = cell;
    cmac128(k->key, f, 16, mac); memcpy(f + 16, mac, 8);
}

static int good(const halt_key_t *k, const uint8_t *f, int len) {
    uint8_t mac[16];
    if (len != HALT_FRAME || f[0] != 0xA1 || (f[2] | f[3] << 8) != k->pair) return 0;
    cmac128(k->key, f, 16, mac);
    return same_bytes(f + 16, mac, 8);
}

/* ---- drone ---- */

void halt_init(halt_t *h, const halt_key_t *k, uint32_t session, int fired) {
    memset(h, 0, sizeof *h);
    h->k = *k; h->session = session; h->fired = fired ? 1 : 0;      /* a cut from before a restart goes on, without the parachute again */
    h->step = 2;
}

int halt_receive(halt_t *h, const uint8_t *f, int len, uint32_t now) {
    if (!good(&h->k, f, len) || f[1] < HALT_BEACON || f[1] > HALT_TEST) return 0;
    if (get32(f + 8) != h->session || get32(f + 4) <= h->counter) return 0;         /* recorded before a restart, or repeated */
    h->counter = get32(f + 4); h->heard = now; h->linked = 1;
    if (f[1] == HALT_ARM) { h->armed = 1; h->armed_at = now; }
    if (f[1] == HALT_CUT && h->armed && now - h->armed_at <= HALT_ARM_MS && !h->fired) { h->fired = 1; h->fired_at = now; h->step = 0; h->test = TEST_NEVER; }
    if (f[1] == HALT_TEST) h->want_test = 1;
    return f[1];
}

static void self_test(halt_t *h, const halt_in_t *in) {
    uint32_t t = in->now - h->test_at; uint32_t r = h->ref ? in->sense * 100u / h->ref : 100u;
    if (h->step == 0) {                                             /* off: what is left on SENSE says which transistor cuts */
        h->out.drive = HALT_DRIVE_OFF;
        int clean = r > 20 && r < 55;
        if (!clean) h->test_ok_since = in->now;
        if (clean && in->now - h->test_ok_since >= 50) { h->step = 1; h->test_at = in->now; h->want_test = TEST_GOOD; }
        else if (t > HALT_TEST_MAX) { h->step = 1; h->test_at = in->now; h->want_test = r >= 85 ? TEST_NO_CUT : r >= 55 ? TEST_Q1_SHORT : TEST_Q2_SHORT; }
    } else {                                                        /* and on again */
        h->out.drive = HALT_DRIVE_ON;
        if (r >= 85 && t > 100) { h->test = h->want_test; h->want_test = 0; h->step = 2; }
        else if (t > HALT_TEST_MAX) { h->test = TEST_NO_RETURN; h->want_test = 0; h->step = 2; }
    }
}

const halt_out_t *halt_step(halt_t *h, const halt_in_t *in) {
    uint32_t now = in->now;
    h->out.drive = HALT_DRIVE_NONE; h->out.para = 0;
    if (h->linked && now - h->heard > HALT_LINK_MS) h->linked = 0;
    if (h->armed && now - h->armed_at > HALT_ARM_MS) h->armed = 0;
    h->cell_ok = in->cell >= (h->cell_ok ? HALT_CELL_LOW : HALT_CELL_OK);
    if (in->open) { h->wire = 1; h->dark = 0; h->fresh = 0; }       /* a wire that failed once is not believed again until a restart */

    if (h->fired) {
        uint32_t t = now - h->fired_at;
        h->out.drive = t < 500 || t % 1000 < 100 ? HALT_DRIVE_OFF : HALT_DRIVE_NONE;        /* said again every second */
        if (h->step == 0 && t >= HALT_PARA_MS) h->out.para = 1;
        if (h->step == 0 && t >= HALT_PARA_MS + HALT_PARA_LEN) { h->step = 2; h->out.para = 0; }
        h->test = TEST_NEVER; h->power = in->sense > 1700;
    } else if (h->test == TEST_RUNNING) {
        if (in->open) { h->out.drive = HALT_DRIVE_ON; h->test = TEST_NEVER; h->want_test = 0; h->step = 2; }
        else self_test(h, in);
    } else {
        h->power = in->sense > 1700;
        if (in->sense < 300 && !h->wire) {
            if (!h->dark) { h->dark = 1; h->dark_since = now; }
            if (now - h->dark_since >= HALT_FRESH_MS) { h->fresh = 1; h->test = TEST_NEVER; }
        } else h->dark = 0;
        if (h->want_test) {
            if (h->fresh && h->power && !h->wire && h->cell_ok) { h->test = TEST_RUNNING; h->step = 0; h->ref = in->sense; h->test_at = h->test_ok_since = now; h->fresh = 0; }
            h->want_test = 0;
        }
        if (h->power && !h->wire && h->test == TEST_NO_RETURN) h->out.drive = HALT_DRIVE_NONE;
    }
    h->out.fired = h->fired;
    h->out.ready = !h->fired && h->linked && h->cell_ok && !h->wire && h->power && h->test == TEST_GOOD;
    return &h->out;
}

void halt_status(const halt_t *h, uint16_t cell, uint8_t f[HALT_FRAME]) {
    uint8_t s = (uint8_t)((h->out.ready ? HALT_S_READY : 0) | (h->fired ? HALT_S_FIRED : 0) | (h->test == TEST_GOOD ? HALT_S_TESTED : 0) | (h->wire ? HALT_S_WIRE : 0) |
                          (h->cell_ok ? HALT_S_CELL : 0) | (h->power ? HALT_S_POWER : 0) | (h->armed ? HALT_S_ARMED : 0));
    halt_frame(&h->k, HALT_STATUS, h->counter, h->session, s, (uint8_t)(cell / 20 > 255 ? 255 : cell / 20), f);
}

void halt_clear(halt_t *h) { h->fired = 0; h->armed = 0; h->fresh = 0; h->dark = 0; h->test = TEST_NEVER; h->want_test = 0; h->step = 2; }

/* ---- handset ---- */

void handset_init(handset_t *h, const halt_key_t *k) { memset(h, 0, sizeof *h); h->k = *k; }

int handset_receive(handset_t *h, const uint8_t *f, int len, uint32_t now) {
    if (!good(&h->k, f, len) || f[1] != HALT_STATUS) return 0;
    uint32_t s = get32(f + 8), c = get32(f + 4);
    if (s < h->session) return 0;                                   /* recorded before the last restart of the drone */
    if (s > h->session) h->counter = c;
    else if (c > h->counter) h->counter = c;
    h->session = s; h->status = f[12]; h->cell = f[13]; h->heard = now;
    if (!h->linked) { h->linked = 1; h->sent = 0; }                 /* answer at once: a drone that saves its cell listens only for a moment */
    return 1;
}

int handset_step(handset_t *h, int arm, int cut, int test, uint32_t now, uint8_t f[HALT_FRAME]) {
    uint8_t type = HALT_BEACON; uint32_t every = 1000;
    if (h->linked && now - h->heard > HALT_LINK_MS) h->linked = 0;
    if (!h->session) return 0;                                      /* it has never heard the drone: nothing it says would be accepted */
    if (arm) { type = HALT_ARM; every = 200; h->arm_until = now + HALT_ARM_MS; }
    if (cut && h->arm_until && (int32_t)(h->arm_until - now) > 0) { type = HALT_CUT; every = 200; }
    else if (test && !arm && !cut) { type = HALT_TEST; every = 500; }
    if (type != h->last && (type == HALT_ARM || type == HALT_CUT)) every = HALT_AIR_MS;      /* a new order does not wait for its turn, only for the message before it */
    if (h->sent && now - h->sent < every) return 0;
    h->last = type;
    h->sent = now ? now : 1;
    halt_frame(&h->k, type, ++h->counter, h->session, 0, 0, f);
    return 1;
}
