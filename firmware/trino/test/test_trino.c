/* SPDX-License-Identifier: MIT */
#include "../../test.h"
#include "../aris_host.h"
#include "../bytes.h"
#include "../trino.h"
#include "vectors.h"

/* ---- Trino ---- */

#define GOOD(msg, kind, exact) for (size_t i = 0; i < sizeof kind##_##msg / sizeof kind##_##msg[0]; i++) { \
        trino_##msg##_t v; uint8_t b[200]; int before = fails; \
        memset(&v, 0xEE, sizeof v); \
        CHECK(trino_##msg##_decode(&v, kind##_##msg[i].hex, kind##_##msg[i].len) == TRINO_OK); \
        CHECK(same_##msg(&v, &kind##_##msg[i].want)); \
        size_t n = trino_##msg##_encode(&kind##_##msg[i].want, b, sizeof b); \
        if (exact) CHECK(n == kind##_##msg[i].len && !memcmp(b, kind##_##msg[i].hex, n)); \
        for (size_t cap = 0; cap < n; cap++) { uint8_t *t = malloc(cap + 1); CHECK(!trino_##msg##_encode(&kind##_##msg[i].want, t, cap)); free(t); } \
        if (fails != before) printf("    in: %s\n", kind##_##msg[i].name); }

#define F(x) (a->x == b->x)
static bool same_state(const trino_state_t *a, const trino_state_t *b)
{
    return F(has_position) && F(has_altitude) && F(has_speed) && F(has_direction) && F(has_battery) && F(has_mode) && F(has_order) && F(lat_e7) && F(lon_e7) &&
           F(alt_cm) && F(speed_cms) && F(dir_ddeg) && F(battery) && F(mode) && F(short_id) && F(last_order) && F(has_no_fly) && F(no_fly) && F(has_eyes) && F(eyes) && F(has_charge) && F(charge) && F(charge_pct) && F(has_time) && F(time) && F(pilot) && F(has_off) && F(off_mm);
}
static bool same_order(const trino_order_t *a, const trino_order_t *b)
{
    return F(op) && F(dest) && F(target) && F(validity_s) && F(id) && F(issued_at) && F(lat_e7) && F(lon_e7) && F(alt_m) && F(speed_dms) && F(radius_m) && F(route_id) &&
           F(turns) && F(bits) && F(message_id);
}
static bool same_reply(const trino_reply_t *a, const trino_reply_t *b) { return F(short_id) && F(order_id) && F(result) && F(data); }
static bool same_alert(const trino_alert_t *a, const trino_alert_t *b)
{
    return F(short_id) && F(id) && F(time) && F(cls) && F(confidence) && F(sensor) && F(lat_e7) && F(lon_e7) && F(error_m);
}
static bool same_route(const trino_route_t *a, const trino_route_t *b)
{
    bool ok = F(id) && F(part) && F(parts) && F(n);
    for (int i = 0; ok && i < b->n; i++) ok = F(points[i].lat_e7) && F(points[i].lon_e7) && F(points[i].alt_m) && F(points[i].wait_s);
    return ok;
}

static bool same_beacon(const trino_beacon_t *a, const trino_beacon_t *b) { return F(time) && F(flags); }

static void test_vectors(void)
{
    GOOD(state, good, true)
    GOOD(state, lenient, false)
    GOOD(order, good, true)
    GOOD(reply, good, true)
    GOOD(alert, good, true)
    GOOD(route, good, true)
    GOOD(beacon, good, true)
}

static trino_err_t decode_any(const char *msg, const uint8_t *p, size_t n)
{
    union { trino_state_t s; trino_order_t o; trino_reply_t r; trino_alert_t a; trino_route_t t; trino_beacon_t b; } u;
    return *msg == 'b' ? trino_beacon_decode(&u.b, p, n) : *msg == 's' ? trino_state_decode(&u.s, p, n) : *msg == 'o' ? trino_order_decode(&u.o, p, n) : *msg == 'a' ? trino_alert_decode(&u.a, p, n) :
           msg[1] == 'e' ? trino_reply_decode(&u.r, p, n) : trino_route_decode(&u.t, p, n);
}

static void test_bad_vectors(void)
{
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) {
        int before = fails;
        CHECK(decode_any(bad[i].msg, bad[i].hex, bad[i].len) != TRINO_OK);
        if (fails != before) printf("    in: %s\n", bad[i].name);
    }
}

/* Any bytes: no crash, no read outside, and what is taken as good is written again the same */
static void test_fuzz(void)
{
    static const char *const msgs[] = { "state", "order", "reply", "alert", "route", "beacon" };
    for (int i = 0; i < 400000; i++) {
        size_t n = xs() % 150;
        uint8_t *p = malloc(n ? n : 1);                 /* exact size, for the address sanitizer */
        for (size_t k = 0; k < n; k++) p[k] = (uint8_t)xs();
        if (n && xs() % 8) p[0] = xs() % 2 ? 1 : (uint8_t[]){ 4, 15, 16, 48, 49, 192, 193, 194 }[xs() % 8];
        if (n > 12 && xs() % 2) { p[1] = (uint8_t)(xs() % 10); p[10] = 0; p[12] = (uint8_t)(xs() % 4); }
        for (int m = 0; m < 6; m++) decode_any(msgs[m], p, n);
        trino_order_t o;
        trino_route_t r;
        uint8_t b[200];
        if (trino_order_decode(&o, p, n) == TRINO_OK) CHECK(trino_order_encode(&o, b, sizeof b) == n && !memcmp(b, p, n));
        if (trino_route_decode(&r, p, n) == TRINO_OK) CHECK(trino_route_encode(&r, b, sizeof b) == n && !memcmp(b, p, n));
        free(p);
    }
}

/* ---- the ARIS module ---- */

static int got;
static uint8_t got_type;
static size_t got_len;
static uint8_t got_data[4096];
static void on_frame(void *ctx, uint8_t type, const uint8_t *p, size_t len) { (void)ctx; got++; got_type = type; got_len = len; memcpy(got_data, p, len); }

static void test_host_frame(void)
{
    static aris_rx_t r;
    /* The example of the public documentation, byte by byte */
    static const uint8_t ask[] = { 0xA5, 0x00, 0x01, 0x01, 0xEF, 0x8C };
    static const uint8_t answer[] = { 0xA5, 0x00, 0x1D, 0x81, 0x04, 0x00, 0x03, 0x00, 0xB2, 0xAB, 0xFE, 0x75, 0x4F, 0xE8, 0x00, 0x07, 0x33, 0xC1, 0x34, 0xE0, 0x00,
                                      0x01, 0xE8, 0x48, 0x01, 0x08, 0x00, 0x32, 0x2E, 0x31, 0x2E, 0x30, 0x85, 0xE5 };
    uint8_t b[64];
    aris_info_t i;
    CHECK(aris_crc((const uint8_t *)"123456789", 9) == 0x29B1);
    CHECK(aris_frame(ARIS_INFO, NULL, 0, b, sizeof b) == sizeof ask && !memcmp(b, ask, sizeof ask));
    aris_rx_init(&r, on_frame, NULL);
    got = 0;
    for (size_t k = 0; k < sizeof answer; k++) aris_rx(&r, answer + k, 1, 0);
    CHECK(got == 1 && got_type == ARIS_IS_INFO && aris_info(got_data, got_len, &i) && i.state == 0 && i.role == 0 && i.mac[0] == 0xB2 && i.mac[5] == 0xE8 && i.max_len == 2048);
    CHECK(!aris_info(got_data, 22, &i));
    static const uint8_t to[6] = { 2, 0, 0, 0, 0, 9 }, data[] = { 7, 8 };
    size_t n = aris_send_typed(1, to, true, 0xFF10, data, 2, b, sizeof b);
    static const uint8_t want[] = { 0xA5, 0, 14, 0x10, 9, 1, 1, 2, 0, 0, 0, 0, 9, 0xFF, 0x10, 7, 8 };
    CHECK(n == sizeof want + 2 && !memcmp(b, want, sizeof want) && get_u16(b + n - 2) == aris_crc(b + 1, n - 3));
    CHECK(!aris_send_typed(1, to, true, 0xFF10, data, 2, b, n - 1));
}

static void test_host_noise(void)
{
    static aris_rx_t r;
    uint8_t b[9000];
    aris_rx_init(&r, on_frame, NULL);
    for (int round = 0; round < 3000; round++) {
        size_t n = 0;
        int sent = 0;
        got = 0;
        uint32_t now = (uint32_t)round * 10000u + 0xFFFFF000u;          /* the clock goes round */
        for (int k = 0; k < 5; k++) {
            for (uint32_t j = xs() % 20; j; j--) b[n++] = xs() % 4 ? (uint8_t)xs() : 0xA5;      /* false starts */
            uint8_t p[300];
            size_t len = xs() % sizeof p;
            for (size_t j = 0; j < len; j++) p[j] = xs() % 3 ? (uint8_t)xs() : 0xA5;
            n += aris_frame((uint8_t)xs(), p, len, b + n, sizeof b - n);
            sent++;
        }
        for (size_t i = 0; i < n;) { size_t k = 1 + xs() % 700; if (k > n - i) k = n - i; aris_rx(&r, b + i, k, now); i += k; }
        aris_rx_idle(&r, now + 301);                    /* a false start may be waiting for bytes that will not come */
        CHECK(got >= sent);                             /* noise with a good CRC is possible, 1 in 65536 */
        CHECK(r.n == 0);
    }
    for (int i = 0; i < 200000; i++) { uint8_t c = xs() % 3 ? (uint8_t)xs() : 0xA5; aris_rx(&r, &c, 1, (uint32_t)i); }
    /* the longest one, and one byte more */
    static uint8_t big[ARIS_RX_MAX + 20], zero[ARIS_RX_MAX + 1];
    aris_rx_idle(&r, 10000000);
    got = 0;
    size_t n = aris_frame(9, zero, ARIS_RX_MAX, big, sizeof big);
    aris_rx(&r, big, n, 10000000);
    CHECK(got == 1 && got_len == ARIS_RX_MAX);
    n = aris_frame(9, zero, ARIS_RX_MAX + 1, big, sizeof big);
    aris_rx(&r, big, n, 10000000);
    CHECK(got == 1);
}

/* The module restarts in the middle of a frame. READY and the answers that come behind must not be lost with it */
static void test_host_cut(void)
{
    static aris_rx_t r;
    static uint8_t b[ARIS_RX_MAX + 8], next[64], p[ARIS_RX_MAX];
    static const uint8_t ok = 0;
    for (size_t j = 0; j < sizeof p; j++) p[j] = j % 3 ? (uint8_t)xs() : 0xA5;
    size_t m = aris_frame(ARIS_READY, &ok, 1, next, sizeof next);
    size_t n = aris_frame(ARIS_IS_PEERS, p, 3712, b, sizeof b);
    for (size_t cut = 1; cut < n; cut += cut < 40 ? 1 : 97) {
        aris_rx_init(&r, on_frame, NULL);
        got = 0;
        aris_rx(&r, b, cut, 1000);
        aris_rx_idle(&r, 1300);
        CHECK(got == 0);
        aris_rx(&r, next, m, 1301);                                     /* after a silence: at once */
        CHECK(got >= 1 && got_type == ARIS_READY && got_len == 1);
        aris_rx_init(&r, on_frame, NULL);
        got = 0;
        aris_rx(&r, b, cut, 1000);
        aris_rx(&r, next, m, 1200);                                     /* without a silence: at the next one */
        aris_rx_idle(&r, 1501);
        CHECK(got >= 1 && got_type == ARIS_READY && r.n == 0);
    }
}

static void test_host_reports(void)
{
    aris_msg_t m;
    uint8_t p[40] = { 1, 1, 3, 'O', 'R', 'N', 'B', 2, 0, 0, 0, 0, 7, 2, 0, 0, 0, 0, 8, 0xFF, 0x10, 42 };
    CHECK(aris_message(ARIS_TYPED, p, 22, &m) && m.net == 1 && m.authenticated && m.hops == 3 && m.origin[5] == 7 && m.dest[5] == 8 && m.type == 0xFF10 && m.len == 1 && m.data[0] == 42);
    CHECK(aris_message(ARIS_MESSAGE, p, 22, &m) && !m.typed && m.len == 3);
    CHECK(!aris_message(ARIS_TYPED, p, 20, &m) && !aris_message(ARIS_MESSAGE, p, 18, &m) && !aris_message(ARIS_RESULT, p, 22, &m));
    uint8_t q[58] = { 0 };
    q[29] = 1; q[30] = 5; q[32] = 4; q[33] = 0xF6; q[29 + 9] = 2; q[29 + 14] = 0x55;
    aris_peer_t e;
    CHECK(aris_peers(58) == 2 && aris_peers(28) == 0);
    aris_peer(q, 1, &e);
    CHECK(e.net == 1 && e.route && !e.neighbour && e.authenticated && e.metric == 4 && e.snr == -10 && e.mac[0] == 2 && e.mac[5] == 0x55);
}

int main(void)
{
    RUN(test_vectors);
    RUN(test_bad_vectors);
    RUN(test_fuzz);
    RUN(test_host_frame);
    RUN(test_host_noise);
    RUN(test_host_cut);
    RUN(test_host_reports);
    DONE();
}
