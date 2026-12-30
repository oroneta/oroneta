/* SPDX-License-Identifier: MIT */
#include "../../test.h"
#include "../../trino/bytes.h"
#include "fake_copter.h"

/* ---- a pretend ARIS module and a world of one drone and two Centinelas ---- */

static const uint8_t T1[6] = { 2, 0, 0, 0, 0, 1 }, T2[6] = { 2, 0, 0, 0, 0, 2 }, ME[6] = { 2, 0, 0, 0, 0, 77 }, PEER[6] = { 2, 0, 0, 0, 0, 99 };
static ave_t A;
static copter_t C;
static uint32_t now, T0;
static bool link_up, flock_dead, backbone_up, tower_deaf, module_dead, module_busy, lose_acks;
static uint8_t signal_bits, signal_msg;
static ave_cfg_t base;
static aris_rx_t from_ave;
static uint16_t next_handle;

typedef struct { uint32_t at; uint16_t type; bool reliable, all; uint8_t net, dest[6]; size_t len; uint8_t data[200]; } said_t;
static said_t S[4000];
static int nS;

static void to_ave(uint8_t type, const uint8_t *p, size_t n) { uint8_t b[600]; size_t k = aris_frame(type, p, n, b, sizeof b); ave_aris_rx(&A, b, k, now); }

/* Answers wait here: a module does not answer inside our own write */
static struct { uint32_t at; uint8_t type, n, p[70]; } W[400];
static int nW;
static void answer(uint32_t wait, uint8_t type, const uint8_t *p, size_t n) { if (nW < 400) { W[nW].at = now + wait; W[nW].type = type; W[nW].n = (uint8_t)n; memcpy(W[nW++].p, p, n); } }

static void on_order(void *ctx, uint8_t type, const uint8_t *p, size_t n)
{
    (void)ctx;
    if (module_dead) return;
    if (type == ARIS_INFO) {
        uint8_t i[28] = { 4, 0, 3, 0 };
        memcpy(i + 4, ME, 6);
        put_u16(i + 21, 2048);
        answer(10, ARIS_IS_INFO, i, sizeof i);
    } else if (type == ARIS_PEERS) {
        uint8_t q[58] = { 0 };
        for (int k = 0; k < 2; k++) { uint8_t *e = q + 29 * k; e[1] = link_up && !flock_dead ? 7 : 2; e[3] = 1; e[4] = (uint8_t)(k ? 20 : 10); memcpy(e + 9, k ? T2 : T1, 6); }
        answer(10, ARIS_IS_PEERS, q, sizeof q);
    } else if (type == ARIS_SEND) {
        uint8_t e[2] = { ARIS_SEND, ARIS_ERR_NO_RESOURCES }, h[3];
        CHECK(n >= 11 && p[2] == 1 && (p[0] & ARIS_WITH_TYPE));
        if (module_busy) { answer(5, ARIS_ERROR, e, 2); return; }
        put_u16(h, next_handle++);
        answer(5, ARIS_IS_SENT, h, 2);
        said_t *s = &S[nS < 4000 ? nS++ : 3999];
        s->at = now; s->type = get_u16(p + 9); s->reliable = p[0] & 1; s->net = p[1]; s->len = n - 11;
        s->all = !memcmp(p + 3, ARIS_ALL, 6);
        memcpy(s->dest, p + 3, 6);
        memcpy(s->data, p + 11, s->len);
        CHECK(!(s->reliable && s->all));
        h[2] = (s->net ? backbone_up : link_up && !flock_dead) && !lose_acks;
        answer(s->reliable && !h[2] ? 3000 : 60, ARIS_RESULT, h, 3);
    }
}

static void w_aris(void *c, const uint8_t *p, size_t n) { (void)c; aris_rx(&from_ave, p, n, now); }
/* Between Ave and the autopilot, as in a real cable: nobody receives inside its own write */
static struct { uint8_t b[60000]; size_t n; } up, down;
static void w_mav(void *c, const uint8_t *p, size_t n) { (void)c; if (up.n + n <= sizeof up.b) { memcpy(up.b + up.n, p, n); up.n += n; } }
static void w_copter(void *c, const uint8_t *p, size_t n) { (void)c; if (down.n + n <= sizeof down.b) { memcpy(down.b + down.n, p, n); down.n += n; } }
static void cable(void)
{
    static uint8_t b[60000];
    size_t n = up.n;
    memcpy(b, up.b, n); up.n = 0;
    mav_rx(&C.rx, b, n);
    n = down.n;
    memcpy(b, down.b, n); down.n = 0;
    ave_mav_rx(&A, b, n, now);
}
static uint32_t w_rnd(void *c) { (void)c; return xs(); }
static void w_signal(void *c, uint8_t bits, uint8_t m) { (void)c; signal_bits = bits; signal_msg = m; }
static char pose_line[160];
static int poses;
static void w_pose(void *c, const char *l) { (void)c; poses++; snprintf(pose_line, sizeof pose_line, "%s", l); }
static char letters[4000];
static int nL;
static void w_charge(void *c, char l) { (void)c; if (nL < 3999) letters[nL++] = l; }
static int rests, wakes_n;
static void w_rest(void *c, bool sleeps) { (void)c; if (sleeps) rests++; else wakes_n++; }
static const ave_ops_t OPS = { w_aris, w_mav, w_rnd, w_signal, NULL, w_pose, w_charge, w_rest };

/* The sensor that looks down, and the beacon of the nest. The drone leans as the pretend copter says: 0.1, -0.05, to the west */
static bool beacon_on, no_metres;
static float beacon_from, beacon_to;                                    /* it only sees it between these heights */
static ave_place_t beacon;
static void sensor(void)
{
    const float north = (float)(beacon.lat - C.pos.lat) * 0.0111319f, east = (float)(beacon.lon - C.pos.lon) * 0.0111319f * 0.7722f;
    if (!beacon_on || C.alt < beacon_from || C.alt > beacon_to) return;
    const float z = C.alt + 0.06f, ahead = -east, right = north, sr = sinf(0.1f), cr = cosf(0.1f), sp = sinf(-0.05f), cp = cosf(-0.05f);
    const float x = ahead * cp - z * sp, k = ahead * sp + z * cp, y = right * cr + k * sr, d = -right * sr + k * cr;
    if (d <= 0 || atanf(hypotf(x, y) / d) > 1.23f) return;               /* 141 degrees */
    char l[80];
    snprintf(l, sizeof l, "target %.4f %.4f %.2f 40", (double)atanf(y / d), (double)-atanf(x / d), no_metres ? 0. : (double)sqrtf(x * x + y * y + d * d));
    CHECK(ave_target_line(&A, l));
}

static void tell(uint8_t net, const uint8_t from[6], const uint8_t to[6], bool auth, uint16_t type, const uint8_t *d, size_t n)
{
    uint8_t p[400] = { net, auth, 1, 'O', 'R', 'N', 'B' };
    memcpy(p + 7, from, 6);
    memcpy(p + 13, to, 6);
    put_u16(p + 19, type);
    memcpy(p + 21, d, n);
    to_ave(ARIS_TYPED, p, 21 + n);
}

static uint32_t next_beacon;
static void run(uint32_t ms)
{
    for (uint32_t end = now + ms; now != end;) {
        now += 50;
        for (int i = 0; i < nW;) {
            if ((int32_t)(now - W[i].at) < 0) { i++; continue; }
            uint8_t t = W[i].type, n = W[i].n, p[70];
            memcpy(p, W[i].p, n);
            memmove(W + i, W + i + 1, sizeof *W * (size_t)(--nW - i));
            to_ave(t, p, n);
        }
        if ((int32_t)(now - next_beacon) >= 0) {
            uint8_t b[6];
            next_beacon = now + 10000;
            trino_beacon_encode(&(trino_beacon_t){ C.unix0 + C.now / 1000, (uint8_t)(1 | tower_deaf << 1) }, b, 6);
            if (link_up && !flock_dead) tell(0, T1, ARIS_ALL, true, TRINO_BEACON, b, 6);
            if (backbone_up) { tell(1, T1, ARIS_ALL, true, TRINO_BEACON, b, 6); tell(1, T2, ARIS_ALL, true, TRINO_BEACON, b, 6); }
        }
        copter_step(&C, 50);
        sensor();
        cable();
        ave_tick(&A, now);
    }
}

static const ave_place_t NEST = { 394500000, -3200000 };
static ave_place_t at(float north, float east) { return ave_offset(NEST, north, east); }

static ave_cfg_t config(void)
{
    ave_cfg_t c = { .short_id = 7, .groups = { 3, 4 }, .n_groups = 2, .n_fence = 4, .n_zones = 1, .n_towers = 2, .min_alt_m = 5, .max_alt_m = 100, .cruise_dms = 100,
                    .max_dms = 200, .return_dms = 50, .flight_s = 1200, .reserve_pct = 25, .signals = 1, .state_ms = 5000, .link_lost_ms = 30000, .link_hold_ms = 60000, .gnss = true };
    c.fence[0] = at(-100, -100); c.fence[1] = at(-100, 600); c.fence[2] = at(600, 600); c.fence[3] = at(600, -100);
    c.zones[0] = (ave_zone_t){ at(100, 100), 20 };
    memcpy(c.towers[0], T1, 6);
    memcpy(c.towers[1], T2, 6);
    return c;
}

static void world(void)
{
    base = config();
    link_up = true;
    module_dead = module_busy = lose_acks = flock_dead = backbone_up = tower_deaf = false;
    nS = nW = nL = rests = wakes_n = 0;
    beacon_on = no_metres = false; beacon_from = 0; beacon_to = 15; beacon = NEST;
    up.n = down.n = 0;
    now = T0;
    next_beacon = now;
    aris_rx_init(&from_ave, on_order, NULL);
    copter_init(&C, NEST, w_copter, NULL);
}
static void start(void)
{
    CHECK(ave_init(&A, &base, &OPS, NULL, now));
    run(3000);
}

static uint32_t unix_now(void) { return C.unix0 + C.now / 1000; }
static uint32_t next_id = 1000;
static trino_order_t order(uint8_t op) { return (trino_order_t){ .op = op, .dest = TRINO_TO_ONE, .target = 7, .validity_s = 60, .id = ++next_id, .issued_at = unix_now() }; }
static trino_order_t go(ave_place_t p, uint16_t alt) { trino_order_t o = order(TRINO_GO); o.lat_e7 = p.lat; o.lon_e7 = p.lon; o.alt_m = alt; return o; }

/* Raw writer: the encoder refuses what is wrong, and here we want it */
static size_t raw(const trino_order_t *o, uint8_t *b)
{
    trino_order_t good = *o;
    good.validity_s = 60; good.dest = 1;
    size_t n = trino_order_encode(&good, b, 64);
    CHECK(n);
    put_u16(b + 10, o->validity_s);
    b[12] = o->dest;
    return n;
}
static void send(const trino_order_t *o) { uint8_t b[64]; size_t n = raw(o, b); tell(0, T1, o->dest == 1 ? ME : ARIS_ALL, true, TRINO_ORDER, b, n); }

/* Last reply about an order: result, or -1 */
static int count_replies(uint32_t id, int result) { int k = 0; for (int i = 0; i < nS; i++) k += S[i].type == TRINO_REPLY && get_u32(S[i].data + 3) == id && (result < 0 || S[i].data[7] == result); return k; }
static int result_of(const trino_order_t *o, int *data)
{
    run(3500);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_REPLY && get_u32(S[i].data + 3) == o->id) { if (data) *data = S[i].data[8]; return S[i].data[7]; }
    return -1;
}
static int try_order(trino_order_t o) { send(&o); return result_of(&o, NULL); }
static void fly(void) { trino_order_t o = go(at(200, 0), 30); EQ(try_order(o), TRINO_ACCEPTED); run(60000); EQ(count_replies(o.id, TRINO_FINISHED), 1); EQ(ave_mode(&A), TRINO_HOLDING); }

/* ---- rules ---- */

static void test_flight(void)
{
    world(); start();
    EQ(ave_mode(&A), TRINO_IN_NEST);
    trino_order_t o = go(at(200, 100), 30);
    send(&o);
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
    run(1000);
    EQ(ave_mode(&A), TRINO_TAKING_OFF);
    run(15000);
    EQ(ave_mode(&A), TRINO_EN_ROUTE);
    run(40000);
    CHECK(ave_distance(C.pos, at(200, 100)) < 3 && fabsf(C.alt - 30) < 2);
    EQ(count_replies(o.id, TRINO_FINISHED), 1);
    EQ(ave_mode(&A), TRINO_HOLDING);
    o = order(TRINO_RETURN);
    EQ(try_order(o), TRINO_ACCEPTED);
    EQ(ave_mode(&A), TRINO_RETURNING);
    run(90000);
    CHECK(!C.armed && ave_distance(C.pos, NEST) < 2);
    EQ(count_replies(o.id, TRINO_FINISHED), 1);
    EQ(ave_mode(&A), TRINO_IN_NEST);
    /* the replies go to whoever asked, with acknowledgement; the state to all, without */
    for (int i = 0; i < nS; i++) {
        if (S[i].type == TRINO_REPLY) CHECK(S[i].reliable && !memcmp(S[i].dest, T1, 6));
        else { EQ(S[i].type, TRINO_STATE); CHECK(S[i].all && !S[i].reliable); }
    }
}

static void test_not_for_me(void)
{
    world(); start();
    uint8_t b[64];
    trino_order_t o = go(at(50, 0), 20);
    size_t n = raw(&o, b);
    tell(0, T1, ME, false, TRINO_ORDER, b, n);                          /* 1: not authenticated */
    b[0] = 2; tell(0, T1, ME, true, TRINO_ORDER, b, n); b[0] = 1;       /* 2: another version */
    tell(0, T1, ME, true, TRINO_ORDER, b, 14);                          /* cut */
    tell(0, T1, ME, true, TRINO_ORDER, b, 0);
    o.target = 8; send(&o);                                             /* 3: for another drone */
    o.dest = TRINO_TO_GROUP; o.target = 5; send(&o);
    o.dest = 3; o.target = 7; send(&o);
    run(5000);
    EQ(count_replies(o.id, -1), 0);
    CHECK(!C.armed && !A.has_order);
    o.dest = TRINO_TO_GROUP; o.target = 4; send(&o);                    /* and none of them spent the id */
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
}

static void test_repeated(void)
{
    int data = -1;
    world(); start();
    trino_order_t o = go(at(5000, 0), 20);
    send(&o);
    EQ(result_of(&o, NULL), TRINO_OUTSIDE);
    nS = 0;
    send(&o);
    EQ(result_of(&o, &data), TRINO_REPEATED);
    EQ(data, TRINO_OUTSIDE);
    /* An order for all: three copies, one reply, by broadcast and not at once */
    int spread = 0;
    for (int k = 0; k < 10; k++) {
        o = order(TRINO_HOLD);
        o.dest = TRINO_TO_ALL; o.target = 0;
        uint32_t t = now;
        nS = 0;
        for (int i = 0; i < 3; i++) { send(&o); run(1000); }
        run(3000);
        EQ(count_replies(o.id, -1), 1);
        EQ(count_replies(o.id, TRINO_ACCEPTED), 1);
        for (int i = 0; i < nS; i++) if (S[i].type == TRINO_REPLY) { CHECK(S[i].all && S[i].at - t <= 3200); spread += S[i].at - t > 1000; }
    }
    CHECK(spread > 0);
    /* It remembers 32, and the 33rd pushes the first one out */
    trino_order_t first = order(TRINO_HOLD);
    EQ(try_order(first), TRINO_ACCEPTED);
    for (int i = 0; i < 31; i++) { o = order(TRINO_HOLD); send(&o); run(300); }
    nS = 0; send(&first); EQ(result_of(&first, NULL), TRINO_REPEATED);
    o = order(TRINO_HOLD); send(&o); run(300);
    nS = 0; first.issued_at = unix_now(); send(&first); EQ(result_of(&first, NULL), TRINO_ACCEPTED);
}

static void test_time(void)
{
    world(); start();
    trino_order_t o = go(at(50, 0), 20);
    o.issued_at = unix_now() - 61;
    EQ(try_order(o), TRINO_EXPIRED);
    o = go(at(50, 0), 20); o.issued_at = unix_now() + 7;     /* our clock is behind */
    EQ(try_order(o), TRINO_NO_CLOCK);
    CHECK(!C.armed);
    run(3000);                                                          /* the clock catches up: the same id is still good, and it is not "repeated" */
    nS = 0;
    send(&o);
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
    o = go(at(50, 0), 20); o.issued_at = 0xFFFFFFFF; o.validity_s = 3600;           /* must not go round */
    EQ(try_order(o), TRINO_NO_CLOCK);
    o = order(TRINO_LAND); o.issued_at = unix_now() + 600;
    EQ(try_order(o), TRINO_NO_CLOCK);
    o = order(TRINO_HOLD); o.issued_at = unix_now() + 600;             /* the safe ones are obeyed */
    EQ(try_order(o), TRINO_ACCEPTED);
    o = order(TRINO_RETURN); o.issued_at = unix_now() + 600;
    EQ(try_order(o), TRINO_ACCEPTED);
    o = order(TRINO_HOLD); o.issued_at = unix_now() - 61;              /* late is late for all */
    EQ(try_order(o), TRINO_EXPIRED);
    o = order(TRINO_RETURN); o.issued_at = unix_now() - 61;
    EQ(try_order(o), TRINO_EXPIRED);
    o = go(at(50, 0), 20); o.issued_at = unix_now() - 59;
    EQ(try_order(o), TRINO_ACCEPTED);
    o = go(at(50, 0), 20); o.issued_at = unix_now() + 4;
    EQ(try_order(o), TRINO_ACCEPTED);
    CHECK(!A.fault);
}

static void test_no_clock(void)
{
    world();
    C.fix = 0;                                                          /* no GNSS, no time */
    start();
    trino_order_t o = go(at(50, 0), 20), h = order(TRINO_HOLD), r = order(TRINO_RETURN), l = order(TRINO_LAND);
    send(&o);
    EQ(result_of(&o, NULL), TRINO_NO_CLOCK);
    EQ(try_order(l), TRINO_NO_CLOCK);
    h.issued_at = 0;
    EQ(try_order(h), TRINO_ACCEPTED);
    EQ(try_order(r), TRINO_ACCEPTED);
    C.fix = 3;                                                          /* and with the clock, the same id is still good */
    run(2000);
    nS = 0;
    send(&o);
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
}

static void test_nano(void)
{
    world();
    base.gnss = false;
    base.start = NEST;
    C.fix = 0;
    C.pos = (ave_place_t){ 0, 0 };                                      /* it does not know where it is until Ave tells it */
    link_up = false;
    start();
    run(8000);
    CHECK(ave_distance(C.pos, NEST) < 1);
    EQ(try_order(go(at(50, 0), 20)), TRINO_NO_CLOCK);
    ave_set_time(&A, unix_now(), now);
    EQ(try_order(go(at(50, 0), 20)), TRINO_ACCEPTED);
    run(12u * 3600u * 1000u / 100);                                     /* the clock of the nest is good for 12 hours */
    CHECK(A.has_time);
    now += 12u * 3600u * 1000u;
    ave_tick(&A, now);
    CHECK(!A.has_time);
    link_up = true;                                                     /* a BEACON brings the time as well */
    next_beacon = now;
    run(200);
    CHECK(A.has_time);
}

static void test_malformed(void)
{
    uint8_t b[64];
    world(); start();
    trino_order_t o = go(at(50, 0), 20);
    size_t n = raw(&o, b);
    tell(0, T1, ME, true, TRINO_ORDER, b, n - 1);
    EQ(result_of(&o, NULL), TRINO_MALFORMED);
    o = go(at(50, 0), 20); n = raw(&o, b); b[n] = 0;
    tell(0, T1, ME, true, TRINO_ORDER, b, n + 1);
    EQ(result_of(&o, NULL), TRINO_MALFORMED);
    o = go(at(50, 0), 20); o.validity_s = 3601;
    EQ(try_order(o), TRINO_MALFORMED);
    o = go(at(50, 0), 20); n = raw(&o, b); b[1] = 9;
    tell(0, T1, ME, true, TRINO_ORDER, b, n);
    EQ(result_of(&o, NULL), TRINO_NOT_SUPPORTED);
    CHECK(!C.armed);
}

static void test_limits(void)
{
    world(); start();
    EQ(try_order(go(at(700, 0), 20)), TRINO_OUTSIDE);
    EQ(try_order(go(at(50, 0), 4)), TRINO_OUTSIDE);
    EQ(try_order(go(at(50, 0), 101)), TRINO_OUTSIDE);
    trino_order_t o = go(at(50, 0), 20); o.speed_dms = 201;
    EQ(try_order(o), TRINO_OUTSIDE);
    o = order(TRINO_ORBIT); ave_place_t p = at(500, 300); o.lat_e7 = p.lat; o.lon_e7 = p.lon; o.alt_m = 20; o.radius_m = 120;
    EQ(try_order(o), TRINO_OUTSIDE);                                    /* the centre is inside, the circle is not */
    o.id = ++next_id; o.radius_m = 4;
    EQ(try_order(o), TRINO_OUTSIDE);
    o = order(TRINO_LOOK); p = at(0, 700); o.lat_e7 = p.lat; o.lon_e7 = p.lon;
    EQ(try_order(o), TRINO_OUTSIDE);
    CHECK(!C.armed && C.looks == 0);
    /* a fence with a notch: both ends inside, but not the way between them */
    world();
    base.n_fence = 8;
    const float f[8][2] = { {-50,-50}, {-50,500}, {300,500}, {300,300}, {100,300}, {100,200}, {300,200}, {300,-50} };
    for (int i = 0; i < 8; i++) base.fence[i] = at(f[i][0], f[i][1]);
    start();
    EQ(try_order(go(at(250, 100), 20)), TRINO_ACCEPTED);
    run(60000);
    EQ(try_order(go(at(250, 400), 20)), TRINO_OUTSIDE);
    EQ(try_order(go(at(50, 100), 20)), TRINO_ACCEPTED);
    run(40000);
    EQ(try_order(go(at(50, 400), 20)), TRINO_ACCEPTED);
    /* without a position nothing can be checked */
    world(); C.pos = (ave_place_t){ 0, 0 }; start();
    EQ(try_order(go(at(50, 0), 20)), TRINO_OUTSIDE);
}

static void test_battery(void)
{
    world(); C.battery = 30; start();
    EQ(try_order(go(at(500, 500), 20)), TRINO_LOW_BATTERY);
    EQ(try_order(order(TRINO_HOLD)), TRINO_ACCEPTED);
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    /* in flight: it returns by itself while there is still enough */
    world(); C.drain = 0.1f; start();
    fly();
    for (int i = 0; i < 900 && C.armed; i++) run(1000);
    CHECK(!C.armed && ave_distance(C.pos, NEST) < 2);
    CHECK(C.battery >= 25);
    /* refused while it comes back */
    world(); start(); fly(); C.battery = 26; run(2000);
    EQ(ave_mode(&A), TRINO_RETURNING);
    EQ(try_order(go(at(10, 0), 20)), TRINO_LOW_BATTERY);
}

static void test_leaves_fence(void)
{
    world(); start(); fly();
    C.pos = at(620, 0); C.target = C.pos;                               /* a gust, or a bad position */
    run(3000);
    EQ(ave_mode(&A), TRINO_RETURNING);
}

static void test_land(void)
{
    int data = -1;
    world(); start(); fly();
    trino_order_t o = order(TRINO_LAND);
    send(&o);
    EQ(result_of(&o, &data), TRINO_ACCEPTED);
    EQ(data, 1);                                                        /* no zone below: it returns */
    EQ(ave_mode(&A), TRINO_RETURNING);
    o = go(at(100, 100), 20); EQ(try_order(o), TRINO_ACCEPTED);
    run(40000);
    o = order(TRINO_LAND); send(&o);
    EQ(result_of(&o, &data), TRINO_ACCEPTED);
    EQ(data, 0);
    EQ(ave_mode(&A), TRINO_LANDING);
    run(30000);
    CHECK(!C.armed && ave_distance(C.pos, at(100, 100)) < 5);
}

static void test_orbit_look_signal(void)
{
    world(); start();
    trino_order_t o = order(TRINO_ORBIT); ave_place_t p = at(200, 200);
    o.lat_e7 = p.lat; o.lon_e7 = p.lon; o.alt_m = 25; o.radius_m = 40; o.turns = 2;
    EQ(try_order(o), TRINO_ACCEPTED);
    run(35000);
    EQ(ave_mode(&A), TRINO_OBSERVING);
    float lo = 1e9f, hi = 0;
    for (int i = 0; i < 30; i++) { run(500); float d = ave_distance(C.pos, p); if (d < lo) lo = d; if (d > hi) hi = d; }
    CHECK(lo > 30 && hi < 46);
    EQ(count_replies(o.id, TRINO_FINISHED), 0);
    run(60000);
    EQ(count_replies(o.id, TRINO_FINISHED), 1);
    o = order(TRINO_LOOK); o.lat_e7 = p.lat; o.lon_e7 = p.lon;
    EQ(try_order(o), TRINO_ACCEPTED);
    EQ(C.looks, 1);
    EQ(ave_mode(&A), TRINO_OBSERVING);
    o = order(TRINO_SIGNAL); o.bits = 1; o.message_id = 9;
    EQ(try_order(o), TRINO_ACCEPTED);
    CHECK(signal_bits == 1 && signal_msg == 9);
    o = order(TRINO_SIGNAL); o.bits = 2;                                /* it has no speaker */
    EQ(try_order(o), TRINO_NOT_SUPPORTED);
}

static trino_route_t part(uint16_t id, int k, int parts, int n, float north)
{
    trino_route_t r = { .id = id, .part = (uint8_t)k, .parts = (uint8_t)parts, .n = (uint8_t)n };
    for (int i = 0; i < n; i++) { ave_place_t p = at(north + 15.f * (float)i, 40.f * (float)k); r.points[i] = (trino_point_t){ p.lat, p.lon, 25, (uint8_t)(i == 1 ? 3 : 0) }; }
    return r;
}
static void send_part(trino_route_t r, const uint8_t *to) { uint8_t b[200]; size_t n = trino_route_encode(&r, b, sizeof b); CHECK(n); tell(0, T1, to, true, TRINO_ROUTE, b, n); }
static int fly_route(uint16_t id, uint8_t laps, uint32_t *oid) { trino_order_t o = order(TRINO_FLY_ROUTE); o.route_id = id; o.turns = laps; if (oid) *oid = o.id; return try_order(o); }

static void test_route(void)
{
    uint32_t id;
    world(); start();
    EQ(fly_route(5, 1, NULL), TRINO_NO_ROUTE);
    send_part(part(5, 1, 2, 3, 100), ME);                               /* the second one first */
    EQ(fly_route(5, 1, NULL), TRINO_NO_ROUTE);
    send_part(part(5, 0, 2, 4, 100), ARIS_ALL);                         /* to all: ignored */
    EQ(fly_route(5, 1, NULL), TRINO_NO_ROUTE);
    send_part(part(5, 0, 2, 4, 100), ME);
    EQ(fly_route(6, 1, NULL), TRINO_NO_ROUTE);
    EQ(fly_route(5, 2, &id), TRINO_ACCEPTED);
    EQ(C.n_items, 1 + 7 + 1);
    CHECK(C.item[8].cmd == MAV_CMD_DO_JUMP && C.item[8].p2 == 1 && C.item[2].p1 == 3 && C.item[1].alt == 25);
    ave_place_t p5 = at(100, 40);
    CHECK(C.item[5].at.lat == p5.lat && C.item[5].at.lon == p5.lon);    /* the parts are in order */
    run(20000);
    EQ(C.mode, COPTER_AUTO);
    EQ(ave_mode(&A), TRINO_EN_ROUTE);
    send_part(part(9, 0, 1, 2, 300), ME);                               /* another one arrives: the one in the air does not change */
    EQ(C.n_items, 9);
    run(30000);
    EQ(count_replies(id, TRINO_FINISHED), 0);
    run(90000);
    EQ(count_replies(id, TRINO_FINISHED), 1);
    EQ(ave_mode(&A), TRINO_HOLDING);
    EQ(fly_route(5, 1, NULL), TRINO_NO_ROUTE);                          /* it was replaced */
    trino_route_t bad = part(10, 0, 1, 3, 590);                         /* leaves the fence at its end */
    send_part(bad, ME);
    EQ(fly_route(10, 1, NULL), TRINO_OUTSIDE);
    /* the autopilot refuses the mission */
    C.refuse_mission = true;
    send_part(part(11, 0, 1, 3, 100), ME);
    EQ(fly_route(11, 1, NULL), TRINO_ACCEPTED);
    EQ(ave_mode(&A), TRINO_FAULT);
    EQ(C.mode, COPTER_GUIDED);
    C.refuse_mission = false;
    EQ(fly_route(11, 0, NULL), TRINO_ACCEPTED);                         /* without end */
    run(60000);
    EQ(ave_mode(&A), TRINO_EN_ROUTE);
    /* 96 points */
    world(); start();
    for (int k = 7; k >= 0; k--) send_part(part(20, k, 8, 12, 0), ME);
    EQ(fly_route(20, 1, NULL), TRINO_ACCEPTED);
    run(5000);
    EQ(C.n_items, 97);
}

static void test_link_loss(void)
{
    /* it waits, goes on if the link comes back */
    world(); start();
    trino_order_t o = go(at(500, 500), 30); o.speed_dms = 40;
    EQ(try_order(o), TRINO_ACCEPTED);
    run(20000);
    link_up = false;
    run(26000);                                                         /* 30 s since the last message, not since the last try */
    if (ave_mode(&A) != TRINO_NO_LINK) run(12000);
    EQ(ave_mode(&A), TRINO_NO_LINK);
    ave_place_t p = C.pos;
    run(20000);
    CHECK(ave_distance(p, C.pos) < 6 && ave_distance(C.pos, at(500, 500)) > 100);
    link_up = true;
    run(12000);
    EQ(ave_mode(&A), TRINO_EN_ROUTE);
    run(180000);
    EQ(count_replies(o.id, TRINO_FINISHED), 1);
    CHECK(ave_distance(C.pos, at(500, 500)) < 3);
    /* it does not come back: it returns and lands */
    link_up = false;
    run(30000 + 60000 + 15000);
    EQ(C.mode, COPTER_GUIDED);
    EQ(ave_mode(&A), TRINO_RETURNING);
    run(300000);
    CHECK(!C.armed && ave_distance(C.pos, NEST) < 2);
}

static void test_link_loss_finish(void)
{
    world(); base.finish = true; start();
    send_part(part(5, 0, 1, 12, 100), ME);
    EQ(fly_route(5, 0, NULL), TRINO_ACCEPTED);                          /* without end */
    run(25000);
    link_up = false;
    run(42000);
    EQ(C.mode, COPTER_AUTO);                                            /* it goes on without link */
    EQ(ave_mode(&A), TRINO_NO_LINK);
    run(200000);                                                        /* finishes the lap, waits a minute, returns */
    CHECK(A.goal == AVE_RETURN || !C.armed);
    run(60000);
    CHECK(!C.armed);
}

static void test_module_dies(void)
{
    world(); start(); fly();
    module_dead = true; link_up = false;                                /* the cable, or the board */
    run(110000);
    EQ(A.goal, AVE_RETURN);
    run(100000);
    CHECK(!C.armed);
}

static void test_somebody_else(void)
{
    world(); start(); fly();
    int n = C.modes_set;
    C.mode = COPTER_LOITER;                                             /* the pilot takes it */
    run(20000);
    EQ(C.mode, COPTER_LOITER);
    EQ(C.modes_set, n);
    EQ(try_order(go(at(50, 0), 20)), TRINO_NOT_SUPPORTED);
    EQ(try_order(order(TRINO_RETURN)), TRINO_NOT_SUPPORTED);
    link_up = false;
    run(120000);
    EQ(C.mode, COPTER_LOITER);                                          /* without link either */
    link_up = true;
    C.mode = COPTER_GUIDED;                                             /* and gives it back */
    run(12000);
    EQ(try_order(go(at(50, 0), 20)), TRINO_ACCEPTED);
    run(10000);
    C.mode = COPTER_RTL;                                                /* the autopilot decides to return: nobody argues */
    n = C.modes_set;
    run(8000);
    CHECK(C.mode == COPTER_RTL && C.modes_set == n);
    EQ(ave_mode(&A), TRINO_RETURNING);
}

static void test_autopilot_trouble(void)
{
    world(); C.no_arm = true; start();
    EQ(try_order(go(at(50, 0), 20)), TRINO_ACCEPTED);
    run(60000);
    EQ(ave_mode(&A), TRINO_FAULT);
    C.no_arm = false;
    run(5000);
    CHECK(!C.armed);                                                    /* it does not take off later on its own */
    EQ(try_order(go(at(50, 0), 20)), TRINO_ACCEPTED);
    run(30000);
    CHECK(C.armed && !A.fault);
    C.dead = true;
    run(4000);
    EQ(ave_mode(&A), TRINO_FAULT);
    EQ(try_order(go(at(50, 0), 20)), TRINO_NOT_SUPPORTED);
}

static void test_state(void)
{
    world(); start();
    nS = 0; run(600000);
    CHECK(nS >= 16 && nS <= 24);                                        /* every 30 s in the nest */
    fly();
    nS = 0; run(300000);
    CHECK(nS >= 54 && nS <= 68);                                        /* every 5 s in flight */
    uint32_t lo = 1000000, hi = 0;
    for (int i = 1; i < nS; i++) { uint32_t d = S[i].at - S[i - 1].at; if (d < lo) lo = d; if (d > hi) hi = d; }
    CHECK(lo >= 4400 && hi <= 5600 && hi - lo > 300);
    trino_state_t s;
    CHECK(trino_state_decode(&s, S[nS - 1].data, S[nS - 1].len) == TRINO_OK);
    CHECK(s.short_id == 7 && s.mode == TRINO_HOLDING && s.has_order && s.last_order == next_id && s.has_battery && s.has_position && abs(s.alt_cm - 3000) < 200);
    CHECK(S[nS - 1].len <= 40 && !s.has_no_fly);                                         /* what the experiment of the radio assumes */
}

static void test_queue(void)
{
    world(); start();
    module_busy = true;                                                 /* the duty cycle is spent: it waits and does not lose it */
    trino_order_t o = order(TRINO_HOLD);
    send(&o); run(1500);
    EQ(count_replies(o.id, -1), 0);
    module_busy = false;
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
}

static void test_alerts(void)
{
    world(); start(); run(6000);
    CHECK(!ave_alert(&A, 0, 50, 0, 0, 0, 0) && !ave_alert(&A, 1, 101, 0, 0, 0, 0));
    nS = 0;
    CHECK(ave_alert(&A, 3, 88, NEST.lat, NEST.lon, 1, 12));
    run(2000);
    trino_alert_t a;
    int k = -1, n = 0;
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_ALERT) { k = i; n++; }
    EQ(n, 1);
    CHECK(k >= 0 && S[k].reliable && !memcmp(S[k].dest, T2, 6) && trino_alert_decode(&a, S[k].data, S[k].len) == TRINO_OK);      /* T2 is heard better */
    CHECK(a.cls == 3 && a.confidence == 88 && a.error_m == 12 && a.short_id == 7 && a.time >= C.unix0);
    lose_acks = true; nS = 0;                                           /* that Centinela does not answer: to all of them */
    CHECK(ave_alert(&A, 1, 90, NEST.lat, NEST.lon, 0, TRINO_NO_DISTANCE));
    run(60000);
    int one = 0, all = 0; uint32_t id = 0; bool same_id = true;
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_ALERT) { one += S[i].reliable; all += S[i].all; if (id && id != get_u32(S[i].data + 3)) same_id = false; id = get_u32(S[i].data + 3); }
    CHECK(one == 1 && all >= 3 && all <= 5 && same_id);
    lose_acks = false;
    fly(); nS = 0; C.fix = 1; run(10000);                               /* GNSS lost in flight */
    n = 0;
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_ALERT) { n++; EQ(S[i].data[7], 10); }
    EQ(n, 1);
}

/* A zone as a rectangle, in metres from the nest */
static void no_fly(float n0, float e0, float n1, float e1)
{
    int k = base.n_no_fly ? base.no_fly_end[base.n_no_fly - 1] : 0;
    base.no_fly[k++] = at(n0, e0); base.no_fly[k++] = at(n0, e1); base.no_fly[k++] = at(n1, e1); base.no_fly[k++] = at(n1, e0);
    base.no_fly_end[base.n_no_fly++] = (uint8_t)k;
    base.no_fly_version = 12;
}
static bool entered;                        /* did it ever fly inside a zone? */
static void run_out(uint32_t ms) { for (uint32_t i = 0; i < ms; i += 50) { run(50); if (C.alt > 0.5f && ave_no_fly(&base, C.pos)) entered = true; } }

static void test_no_fly_orders(void)
{
    world(); no_fly(100, -50, 150, 50); start();
    trino_order_t o;
    EQ(try_order(go(at(125, 0), 20)), TRINO_OUTSIDE);                   /* inside */
    EQ(try_order(go(at(200, 0), 20)), TRINO_OUTSIDE);                   /* on the other side */
    o = order(TRINO_LOOK); o.lat_e7 = at(125, 0).lat; o.lon_e7 = at(125, 0).lon;
    EQ(try_order(o), TRINO_OUTSIDE);
    o = order(TRINO_ORBIT); o.lat_e7 = at(200, 200).lat; o.lon_e7 = at(200, 200).lon; o.alt_m = 20; o.radius_m = 175; o.turns = 1;
    EQ(try_order(o), TRINO_OUTSIDE);                                    /* the circle cuts it */
    CHECK(!C.armed && !C.looks);
    /* the route: the way to its first point, a leg, and the way from the last one to the first */
    const float legs[3][4][2] = { { {200, 0}, {200, 100}, {200, 200}, {200, 300} }, { {50, 0}, {50, 100}, {50, 20}, {200, 20} }, { {50, 0}, {50, 200}, {200, 200}, {200, 0} } };
    for (int i = 0; i < 3; i++) {
        trino_route_t r = { .id = (uint16_t)(20 + i), .parts = 1, .n = 4 };
        for (int k = 0; k < 4; k++) { ave_place_t p = at(legs[i][k][0], legs[i][k][1]); r.points[k] = (trino_point_t){ p.lat, p.lon, 25, 0 }; }
        send_part(r, ME);
        EQ(fly_route(r.id, 2, NULL), TRINO_OUTSIDE);
        CHECK(!C.armed);
        if (i == 2) EQ(fly_route(r.id, 1, NULL), TRINO_ACCEPTED);       /* one lap does not close it */
    }
    world(); no_fly(100, -50, 150, 50); start();
    o = order(TRINO_ORBIT); o.lat_e7 = at(125, 0).lat; o.lon_e7 = at(125, 0).lon; o.alt_m = 20; o.radius_m = 90; o.turns = 1;
    EQ(try_order(o), TRINO_ACCEPTED);                                   /* round it, without touching it */
    world(); no_fly(-20, -20, 20, 20); start();                         /* the nest itself is inside one */
    EQ(try_order(go(at(50, 0), 20)), TRINO_OUTSIDE);
    CHECK(!C.armed);
    /* what is on board can be seen from the tower, before it flies */
    trino_state_t s;
    int k = -1;
    nS = 0; run(60000);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_STATE) k = i;
    CHECK(k >= 0 && trino_state_decode(&s, S[k].data, S[k].len) == TRINO_OK && s.has_no_fly && s.no_fly == 12);
    world(); start(); nS = 0; run(60000);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_STATE) CHECK(trino_state_decode(&s, S[i].data, S[i].len) == TRINO_OK && !s.has_no_fly);
}

/* Goes round the zone by the east. To come home it has to go round it again, on its own */
static void behind(void)
{
    world(); no_fly(100, -80, 150, 80); start();
    EQ(try_order(go(at(125, 100), 30)), TRINO_ACCEPTED); run(40000);
    EQ(try_order(go(at(200, 70), 30)), TRINO_ACCEPTED); run(20000);
    EQ(try_order(go(at(250, 0), 30)), TRINO_ACCEPTED); run(60000);
    CHECK(ave_distance(C.pos, at(250, 0)) < 3);
}

static void test_way_home(void)
{
    for (int why = 0; why < 4; why++) {
        behind();
        entered = false;
        if (why == 0) EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
        if (why == 1) { link_up = false; run_out(96000); }
        if (why == 2) { C.battery = 26; run_out(1500); }
        if (why == 3) EQ(try_order(order(TRINO_LAND)), TRINO_ACCEPTED);
        EQ(ave_mode(&A), TRINO_RETURNING);
        EQ(C.mode, COPTER_GUIDED);
        float alt = C.alt;
        run_out(10000);
        CHECK(fabsf(C.alt - alt) < 1.5f);                               /* at the height that it had */
        run_out(100000);
        CHECK(!C.armed && ave_distance(C.pos, NEST) < 2 && !entered && !A.last_resort);
    }
    /* a corner of the fence that sticks in is also in the middle */
    world();
    base.n_fence = 8;
    const float f[8][2] = { {-50,-50}, {-50,500}, {300,500}, {300,300}, {60,300}, {60,200}, {300,200}, {300,-50} };
    for (int i = 0; i < 8; i++) base.fence[i] = at(f[i][0], f[i][1]);
    start();
    EQ(try_order(go(at(0, 400), 20)), TRINO_ACCEPTED); run(70000);
    EQ(try_order(go(at(250, 400), 20)), TRINO_ACCEPTED); run(60000);
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    for (int i = 0; i < 2400 && C.armed; i++) { run(50); CHECK(ave_inside(base.fence, 8, C.pos)); }
    CHECK(!C.armed && ave_distance(C.pos, NEST) < 2);
    /* the battery is counted along the way, not through the zone */
    world(); no_fly(100, -99, 110, 590); start();
    CHECK(ave_way_home(&A.ways, &base, NEST, at(200, 0), NULL) > 1100); /* by the east: the gap of the west is too narrow */
    /* blown into a zone: out by the nearest corner, and home without entering again */
    behind();
    C.pos = at(148, 60); C.target = C.pos;
    run(1500);
    EQ(ave_mode(&A), TRINO_RETURNING);
    for (int i = 0; i < 400 && ave_no_fly(&base, C.pos); i++) run(50);
    CHECK(!ave_no_fly(&base, C.pos));
    entered = false; run_out(100000);
    CHECK(!C.armed && !entered && ave_distance(C.pos, NEST) < 2);
}

static void test_last_resort(void)
{
    behind();
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    EQ(C.mode, COPTER_GUIDED);
    for (int i = 0; i < 80 && C.mode == COPTER_GUIDED; i++) { C.speed = 0; run(500); }      /* it does not move: after a while, the autopilot alone */
    EQ(C.mode, COPTER_RTL);
    EQ(ave_mode(&A), TRINO_RETURNING);
    behind();                                                           /* without a position Ave cannot take it round */
    A.has_pos = false;
    trino_order_t o = order(TRINO_RETURN);
    uint8_t b[64];
    size_t n = raw(&o, b);
    tell(0, T1, ME, true, TRINO_ORDER, b, n);
    ave_tick(&A, now + 600);
    CHECK(A.last_resort && A.want == COPTER_RTL);
}

/* The position is late for a moment: it does not leave its way, nor turn back to where it was */
static void test_late_position(void)
{
    behind();
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    run(3000);
    for (int i = 0; i < 3; i++) { C.no_pos = true; run(4500); CHECK(!A.last_resort); C.no_pos = false; run(1500); EQ(C.mode, COPTER_GUIDED); }
    C.no_pos = true;                                                    /* and if it does not come back, the autopilot alone */
    run(9000);
    CHECK(A.last_resort);
    EQ(C.mode, COPTER_RTL);

    world(); start(); fly();                                            /* it has to stop while it does not know where it is */
    EQ(try_order(go(at(400, 0), 30)), TRINO_ACCEPTED);
    run(15000);
    C.no_pos = true;
    run(3000);
    trino_order_t o = order(TRINO_HOLD);
    send(&o);
    run(2000);
    C.no_pos = false;
    run(3000);
    ave_place_t here = C.pos;
    float far = 0;
    for (int i = 0; i < 100; i++) { run(100); if (ave_distance(C.pos, here) > far) far = ave_distance(C.pos, here); }
    CHECK(far < 2);
}

/* Off its reserved way it comes home above the obstacles and between two heights of the server */
static float highest, lowest_away;
static bool comes_home(float alt)
{
    highest = 0; lowest_away = 1000;
    ave_place_t from = C.pos;
    for (int i = 0; i < 8000 && C.armed; i++) {
        run(50);
        if (C.alt > highest) highest = C.alt;
        if (ave_distance(C.pos, from) > 8 && ave_distance(C.pos, NEST) > 8 && C.alt < lowest_away) lowest_away = C.alt;
    }
    (void)alt;
    return !C.armed && ave_distance(C.pos, NEST) < 2;
}
static void test_height_home(void)
{
    static const struct { uint16_t home, flies; float want; } H[] = { { 90, 30, 90 }, { 90, 84, 90 }, { 90, 96, 102 }, { 102, 24, 102 }, { 114, 108, 114 }, { 90, 90, 90 }, { 114, 118, 118 }, { 0, 30, 30 } };
    for (size_t i = 0; i < sizeof H / sizeof *H; i++) {
        world(); base.max_alt_m = 120; base.home_alt_m = H[i].home; base.apart_m = 12; start();
        EQ(try_order(go(at(200, 0), H[i].flies)), TRINO_ACCEPTED);
        run(120000);
        link_up = false;                                                /* no reserved way, no radio */
        CHECK(comes_home(H[i].want));
        CHECK(fabsf(highest - H[i].want) < 2 && lowest_away > H[i].want - 3);
        link_up = true;
    }
    /* 10 m from its nest it does not climb 80 m to come down again */
    world(); base.max_alt_m = 120; base.home_alt_m = 90; base.apart_m = 12; start();
    EQ(try_order(go(at(10, 0), 24)), TRINO_ACCEPTED);
    run(60000);
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    CHECK(comes_home(24) && highest < 27);
    /* HOLD on the way, and RETURN again: the same height, not one more */
    world(); base.max_alt_m = 120; base.home_alt_m = 90; base.apart_m = 12; start(); fly();
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    run(45000);
    EQ(try_order(order(TRINO_HOLD)), TRINO_ACCEPTED);
    run(5000);
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED);
    CHECK(comes_home(90) && highest < 92);
    /* the battery counts the climb: the same place, the same charge, and it comes back before */
    float level[2];
    for (int k = 0; k < 2; k++) {
        world(); base.max_alt_m = 120; base.home_alt_m = k ? 114 : 0; base.apart_m = 12; start(); fly();
        for (C.battery = 60; C.battery > 5 && A.goal != AVE_RETURN; C.battery -= 0.5f) run(500);
        level[k] = C.battery;
    }
    CHECK(level[1] > level[0] + 5);
    world(); base.home_alt_m = 101;                                     /* above its limit: it does not start */
    CHECK(!ave_init(&A, &base, &OPS, NULL, now));
}

static void test_climbs_first(void)
{
    for (int what = 0; what < 3; what++) {
        world(); start(); fly();
        EQ(try_order(go(at(200, 0), 6)), TRINO_ACCEPTED);
        run(40000);
        CHECK(fabsf(C.alt - 6) < 1);
        ave_place_t from = C.pos;
        trino_order_t o = go(at(300, 200), 40);
        if (what == 1) { o.op = TRINO_ORBIT; o.radius_m = 40; o.turns = 1; }
        if (what == 2) {
            trino_route_t r = part(30, 0, 1, 3, 300);
            for (int i = 0; i < 3; i++) r.points[i].alt_m = 40;
            send_part(r, ME);
            o = order(TRINO_FLY_ROUTE); o.route_id = 30; o.turns = 1;
        }
        send(&o);
        for (int i = 0; i < 1200 && C.alt < 38.5f; i++) { run(50); CHECK(ave_distance(C.pos, from) < 2); }
        CHECK(C.alt >= 38.5f);
        EQ(result_of(&o, NULL), TRINO_ACCEPTED);
        run(20000);
        CHECK(ave_distance(C.pos, from) > 50);
    }
    /* another order in the middle of the take-off: up over the nest all the same */
    world(); start();
    trino_order_t o = go(at(200, 0), 20);
    send(&o);
    for (int i = 0; i < 400 && C.alt < 5; i++) run(50);
    o = go(at(200, 200), 30);
    send(&o);
    for (int i = 0; i < 1200 && C.alt < 28.5f; i++) { run(50); CHECK(ave_distance(C.pos, NEST) < 2); }
    CHECK(C.alt >= 28.5f);
    run(60000);
    CHECK(ave_distance(C.pos, at(200, 200)) < 3);
    /* and to come home from very low: first to the minimum height */
    base.min_alt_m = A.cfg.min_alt_m = 15;
    C.alt = 3; C.target_alt = 3; A.alt_m = 3; run(1000);
    ave_place_t from = C.pos;
    o = order(TRINO_RETURN); send(&o);
    for (int i = 0; i < 400 && C.alt < 13.9f; i++) { run(50); CHECK(ave_distance(C.pos, from) < 2); }
    CHECK(C.alt >= 13.9f);
    run(90000);
    CHECK(!C.armed && ave_distance(C.pos, NEST) < 2);
}

static void test_who_orders(void)
{
    uint8_t b[200];
    world(); start();
    trino_order_t o = go(at(50, 0), 20);
    size_t n = raw(&o, b);
    nS = 0;
    tell(0, PEER, ME, true, TRINO_ORDER, b, n);                         /* a good order, signed, from another drone */
    run(4000);
    CHECK(!C.armed && !A.has_order && count_replies(o.id, -1) == 0);
    send(&o);                                                           /* and it did not spend the id */
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
    trino_route_t r = part(40, 0, 1, 3, 100);
    n = trino_route_encode(&r, b, sizeof b);
    tell(0, PEER, ME, true, TRINO_ROUTE, b, n);
    EQ(fly_route(40, 1, NULL), TRINO_NO_ROUTE);
    world(); memcpy(base.repeaters[0], PEER, 6); base.n_repeaters = 1; start();     /* a repeater of the list */
    o = go(at(50, 0), 20); n = raw(&o, b);
    tell(0, PEER, ME, true, TRINO_ORDER, b, n);
    EQ(result_of(&o, NULL), TRINO_ACCEPTED);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_REPLY) CHECK(!memcmp(S[i].dest, ARIS_ALL, 6));      /* the repeater would keep it */
    world(); base.gnss = false; base.start = NEST; C.fix = 0; link_up = false; start();         /* the time neither */
    trino_beacon_encode(&(trino_beacon_t){ unix_now(), 1 }, b, 6);
    tell(0, PEER, ARIS_ALL, true, TRINO_BEACON, b, 6);
    CHECK(!A.has_time);
    tell(0, T1, ARIS_ALL, true, TRINO_BEACON, b, 6);
    CHECK(A.has_time);
}

/* Any set of zones: what the path says is true */
static void test_ways(void)
{
    static ave_ways_t w;
    int found = 0, none = 0;
    for (int i = 0; i < 1500; i++) {
        world();
        int zones = 1 + (int)(xs() % 6), k = 0;
        base.no_fly_version = 1;
        for (int z = 0; z < zones; z++) {                               /* stars: convex or not, and they may overlap */
            float n = (float)(xs() % 500), e = (float)(xs() % 500), r = 10.f + (float)(xs() % 90);
            int m = 3 + (int)(xs() % 12);
            for (int v = 0; v < m; v++) { float t = 6.2831853f * (float)v / (float)m, q = r * (0.4f + (float)(xs() % 60) / 100.f); base.no_fly[k++] = at(n + q * cosf(t), e + q * sinf(t)); }
            base.no_fly_end[base.n_no_fly++] = (uint8_t)k;
        }
        if (!ave_no_fly_ok(&base) || ave_no_fly(&base, NEST)) continue;
        w.ready = false;
        for (int j = 0; j < 20; j++) {
            ave_place_t p = at((float)(xs() % 700) - 100, (float)(xs() % 700) - 100), next;
            bool bad = ave_no_fly(&base, p) || !ave_inside(base.fence, 4, p);
            float left = ave_way_home(&w, &base, NEST, p, &next);
            if (left < 0) { none++; continue; }
            found++;
            CHECK(left >= ave_distance(p, NEST) - 1.f);
            if (!bad && ave_leg_free(&base, p, NEST)) CHECK(fabsf(left - ave_distance(p, NEST)) < 0.5f);
            for (int s = 0; s < 200 && (p.lat != NEST.lat || p.lon != NEST.lon); s++) {
                if (!bad) CHECK(ave_leg_free(&base, p, next));
                CHECK(ave_leg_free(&base, next, next));
                p = next;
                bad = false;
                float now_left = ave_way_home(&w, &base, NEST, p, &next);
                CHECK(now_left >= 0 && now_left <= left + 1.f);
                left = now_left;
            }
            CHECK(p.lat == NEST.lat && p.lon == NEST.lon);
        }
    }
    CHECK(found > 10000 && none < found);
    world();                                                            /* the biggest that fits */
    for (int z = 0; z < 12; z++) {
        for (int v = 0; v < 8; v++) { float t = 6.2831853f * (float)v / 8; base.no_fly[8 * z + v] = at(60.f + 120.f * (float)(z / 4) + 20 * cosf(t), 60.f + 120.f * (float)(z % 4) + 20 * sinf(t)); }
        base.no_fly_end[z] = (uint8_t)(8 * z + 8);
    }
    base.n_no_fly = 12; base.no_fly_version = 1;
    start();
    CHECK(ave_way_home(&A.ways, &base, NEST, at(500, 500), NULL) > 700);
    EQ(A.ways.n, 97);
}

static int said(uint8_t net, uint16_t type, uint32_t since) { int k = 0; for (int i = 0; i < nS; i++) k += S[i].net == net && S[i].type == type && (int32_t)(S[i].at - since) >= 0; return k; }

static trino_state_t newest_state(void)
{
    trino_state_t s = { 0 };
    for (int i = nS - 1; i >= 0; i--) if (S[i].type == TRINO_STATE) { EQ(trino_state_decode(&s, S[i].data, S[i].len), TRINO_OK); break; }
    return s;
}

static void with_nest(void) { world(); base.nest_target = base.has_safe = true; base.safe = at(20, 0); beacon_on = true; }
static float top;
static int come_down(void)                                               /* how many times it went up again */
{
    int ups = 0;
    top = 0;
    trino_order_t o = order(TRINO_RETURN);
    EQ(try_order(o), TRINO_ACCEPTED);
    nS = 0;
    for (int i = 0; i < 12000 && C.armed; i++) {
        run(50);
        if (!A.landing) continue;
        if (A.tries > ups) ups = A.tries;
        if (C.alt > top && A.tries) top = C.alt;
    }
    CHECK(!C.armed);
    run(6000);
    int data = -1;
    EQ(result_of(&o, &data), TRINO_FINISHED);
    EQ(data, ave_distance(C.pos, NEST) > 5);                            /* the server knows that the nest is empty */
    return ups;
}
static void test_nest(void)
{
    with_nest(); start(); fly();
    EQ(come_down(), 0);
    CHECK(ave_distance(C.pos, NEST) < 1 && C.targets > 40);
    CHECK(fabsf(A.sight_off - ave_distance(C.pos, NEST)) < 0.05f);      /* its lean does not look like metres */
    /* its nest reads where it stands, and closes the shell only with that. It forgets it when it leaves */
    run(40000);
    CHECK(newest_state().has_off && abs((int)newest_state().off_mm - (int)lroundf(1000 * ave_distance(C.pos, NEST))) < 50);
    start(); run(40000); CHECK(!newest_state().has_off);                /* just switched on, it does not know */
    with_nest(); start(); fly(); EQ(come_down(), 0); fly(); CHECK(!newest_state().has_off);
    with_nest(); no_metres = true; start(); fly();
    EQ(come_down(), 0);
    CHECK(ave_distance(C.pos, NEST) < 1);

    /* the sensor is not in the middle: the nest is under the drone, and not under the sensor */
    with_nest(); base.sensor_ahead_mm = 90; base.sensor_right_mm = -30; beacon = at(0.03f, 0.09f); start(); fly();
    EQ(come_down(), 0);
    CHECK(A.sight_off < 0.05f);
    /* one end of the strips or the other, whichever is nearer to the wind: the pretend copter faces north and leans to the right and a little ahead */
    for (int k = 0; k < 2; k++) {
        with_nest(); base.has_heading = true; base.nest_heading = (uint16_t)(k ? 240 : 60); C.turns = true; start(); fly();
        EQ(come_down(), 0);
        EQ(A.stand, 60);
        CHECK(fabsf(C.heading - 60) < 1 && ave_distance(C.pos, NEST) < 1);
    }

    /* nobody turned the beacon on: three looks, each one from higher, and to the safe place */
    with_nest(); beacon_on = false; start(); fly();
    come_down();
    run(40000); CHECK(!newest_state().has_off);
    CHECK(top > 13 && top < 15);
    CHECK(ave_distance(C.pos, at(20, 0)) < 1 && C.targets == 0);
    /* it only sees it from high: it goes up each time, never blind to the ground of the nest */
    with_nest(); beacon_from = 3; start(); fly();
    EQ(come_down(), 3);
    CHECK(ave_distance(C.pos, at(20, 0)) < 1);
    /* too low to see it any more: it finishes */
    with_nest(); beacon_from = 0.05f; start(); fly();
    EQ(come_down(), 0);
    CHECK(ave_distance(C.pos, NEST) < 1);
    /* half a metre beside the nest at the end */
    with_nest(); beacon = at(0.5f, 0); start(); fly();
    EQ(come_down(), 3);
    CHECK(ave_distance(C.pos, at(20, 0)) < 1);
    /* a LAND on the ground of the site needs no beacon */
    with_nest(); beacon_on = false; start(); fly();
    EQ(try_order(go(at(100, 100), 30)), TRINO_ACCEPTED); run(60000);
    EQ(try_order(order(TRINO_LAND)), TRINO_ACCEPTED); run(60000);
    CHECK(!C.armed && ave_distance(C.pos, at(100, 100)) < 3);

    world(); base.nest_target = true; CHECK(!ave_init(&A, &base, &OPS, NULL, now));                                  /* without a safe place it does not start */
    base.has_safe = true; base.safe = at(5000, 0); CHECK(!ave_init(&A, &base, &OPS, NULL, now));                     /* outside the limits */
    with_nest(); start();
    static const char *bad[] = { "target", "target ", "target 1 2 3", "target 1.3 0 1 0", "target 0 0 1 501", "target 0 0 51 0", "target 0 0 -1 0", "target 0 0 1 0 x", "target nan 0 1 0" };
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) CHECK(!ave_target_line(&A, bad[i]));
}

/* The server lets go of the drone when a person takes the sticks: it has to know it well before 3 s, whenever it happens */
static void test_pilot(void)
{
    for (int i = 0; i < 20; i++) {
        world(); start(); fly();
        CHECK(!newest_state().pilot);
        run(250 * (uint32_t)i);
        uint32_t t = now;
        C.mode = COPTER_LOITER;
        while (now - t < 3000 && !newest_state().pilot) run(50);
        CHECK(now - t < 3000);
        run(20000);
        CHECK(newest_state().pilot);
        t = now;
        C.mode = COPTER_GUIDED;                                         /* and gives it back */
        while (now - t < 3000 && newest_state().pilot) run(50);
        CHECK(now - t < 3000);
        C.mode = COPTER_RTL;                                            /* the autopilot by itself is not a pilot */
        run(8000);
        CHECK(!newest_state().pilot);
    }
}

/* A state says the second when it was made: with two radios the older one may arrive last. Without a clock it says none */
static void test_state_time(void)
{
    world(); start(); run(10000);
    trino_state_t first = newest_state();
    CHECK(first.has_time);
    run(30000);
    trino_state_t s = newest_state();
    uint16_t gone = (uint16_t)(s.time - first.time);
    CHECK(s.has_time && gone >= 15 && gone <= 45);
    world(); C.fix = 0; start(); run(10000);
    CHECK(!newest_state().has_time);
}

/* Mini, Plus and Pro: what the flock layer does not carry goes by the backbone, and not everything twice */
static void test_two_radios(void)
{
    world(); base.two_radios = true; backbone_up = true; start();
    run(1200000);
    int k = said(1, TRINO_STATE, T0);
    CHECK(k >= 4 && k <= 6);                                            /* all is well: only to prove that the radio works */
    CHECK(!ave_flock_bad(&A));

    /* the same order by both: obeyed once, and the second answer says what the first was */
    fly();
    trino_order_t o = order(TRINO_HOLD);
    uint8_t b[64];
    size_t n = raw(&o, b);
    uint32_t t = now;
    tell(0, T1, ME, true, TRINO_ORDER, b, n);
    run(400);
    tell(1, T1, ME, true, TRINO_ORDER, b, n);
    run(3000);
    EQ(count_replies(o.id, TRINO_ACCEPTED), 1);
    EQ(count_replies(o.id, TRINO_REPEATED), 1);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_REPLY && get_u32(S[i].data + 3) == o.id) EQ(S[i].net, S[i].data[7] == TRINO_REPEATED);
    CHECK(!ave_flock_bad(&A));
    /* a GO that comes twice does not begin again */
    o = go(at(300, 0), 30);
    n = raw(&o, b);
    tell(1, T1, ME, true, TRINO_ORDER, b, n);
    run(400);
    tell(0, T1, ME, true, TRINO_ORDER, b, n);
    run(40000);
    EQ(count_replies(o.id, TRINO_ACCEPTED), 1);
    EQ(count_replies(o.id, TRINO_FINISHED), 1);
    CHECK(ave_distance(C.pos, at(300, 0)) < 3);
    CHECK(ave_flock_bad(&A));                                           /* the first copy came by the backbone: the server may not hear our flock */
    run(30000);
    CHECK(!ave_flock_bad(&A));

    /* somebody jams the flock: it goes on with its work, it is heard and it obeys, all by the backbone */
    t = now;
    flock_dead = true;
    run(90000);
    CHECK(ave_flock_bad(&A));
    EQ(ave_mode(&A), TRINO_HOLDING);
    k = said(1, TRINO_STATE, t);
    CHECK(k >= 3 && k <= 5);
    CHECK(said(0, TRINO_STATE, t) >= 15);                               /* it goes on trying: that is how the towers know that it works again */
    CHECK(ave_alert(&A, 1, 90, NEST.lat, NEST.lon, 0, 5));
    run(20000);
    EQ(said(1, TRINO_ALERT, t), 3);
    EQ(said(0, TRINO_ALERT, t), 0);
    o = go(at(200, 100), 30);
    n = raw(&o, b);
    tell(1, T2, ME, true, TRINO_ORDER, b, n);
    run(40000);
    EQ(count_replies(o.id, TRINO_FINISHED), 1);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_REPLY && get_u32(S[i].data + 3) == o.id) CHECK(S[i].net == 1 && !memcmp(S[i].dest, T2, 6));
    /* a new order or mode does not wait for the 20 s */
    o = order(TRINO_RETURN);
    run(6000);
    t = now;
    n = raw(&o, b);
    tell(1, T2, ME, true, TRINO_ORDER, b, n);
    run(2500);
    EQ(said(1, TRINO_STATE, t), 1);
    CHECK(newest_state().last_order == o.id);
    o = order(TRINO_HOLD);
    n = raw(&o, b);
    tell(1, T2, ME, true, TRINO_ORDER, b, n);
    run(2000);
    /* the module of a node with many neighbours on the backbone speaks less */
    A.far_peers = 100;
    flock_dead = false;
    run(80000);
    CHECK(!ave_flock_bad(&A));
    t = now;
    run(100000);
    CHECK(said(1, TRINO_STATE, t) <= 1);

    /* the server does not hear our flock, and we do not know: it calls by the backbone with an order that is already late */
    o = order(TRINO_LOOK);
    o.lat_e7 = NEST.lat; o.lon_e7 = NEST.lon; o.issued_at -= 600; o.validity_s = 60;
    const uint32_t last = A.last_order;
    n = raw(&o, b);
    t = now;
    tell(1, T1, ME, true, TRINO_ORDER, b, n);
    run(8000);
    EQ(count_replies(o.id, TRINO_EXPIRED), 1);
    CHECK(ave_flock_bad(&A) && said(1, TRINO_STATE, t) >= 1 && A.last_order == last && !A.looking);
    run(60000);
    CHECK(!ave_flock_bad(&A));

    /* the tower does not hear anybody, and we hear it */
    tower_deaf = true;
    t = now;
    run(60000);
    CHECK(ave_flock_bad(&A) && said(1, TRINO_STATE, t) >= 2);
    tower_deaf = false;
    run(12000);
    CHECK(!ave_flock_bad(&A));

    /* nothing at all: the link is lost, as with one radio */
    backbone_up = false; link_up = false;
    run(95000);
    EQ(ave_mode(&A), TRINO_RETURNING);

    /* a reply that nobody confirms goes by the other radio, once */
    world(); base.two_radios = true; backbone_up = true; start();
    o = order(TRINO_HOLD);
    n = raw(&o, b);
    flock_dead = true;
    tell(0, T1, ME, true, TRINO_ORDER, b, n);
    run(10000);
    EQ(count_replies(o.id, TRINO_ACCEPTED), 2);
    EQ(said(1, TRINO_REPLY, T0), 1);

    /* with one radio, never */
    world(); start();
    flock_dead = true;
    run(700000);
    CHECK(!ave_flock_bad(&A));
    for (int i = 0; i < nS; i++) EQ(S[i].net, 0);
}

static trino_state_t last_state(void)
{
    trino_state_t s = { .short_id = 0 };
    nS = 0;
    run(6000);
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_STATE) EQ(trino_state_decode(&s, S[i].data, S[i].len), TRINO_OK);
    EQ(s.short_id, 7);
    return s;
}
static int celsius = 20;
static bool charge_says(int state, int why, int pct)
{
    char l[48];
    unsigned x = 0;
    int n = snprintf(l, sizeof l, "$C,%d,%d,25000,24100,%d,%d", state, why, celsius, pct);
    for (int i = 1; i < n; i++) x ^= (unsigned char)l[i];
    snprintf(l + n, sizeof l - (size_t)n, "*%02X\n", x);
    return ave_charge_line(&A, l);
}

static void hot_for(int c, int seconds) { celsius = c; for (int i = 0; i < seconds; i++) { charge_says(4, 0, 0); run(1000); } }
static void test_hot(void)
{
    world(); base.hot_c = 40; start();
    EQ(try_order(go(at(200, 0), 30)), TRINO_LOW_BATTERY);               /* its board says nothing: it does not know */
    hot_for(41, 3); EQ(try_order(go(at(200, 0), 30)), TRINO_LOW_BATTERY);
    hot_for(39, 3); EQ(try_order(go(at(200, 0), 30)), TRINO_LOW_BATTERY);        /* not until it is at 38 */
    hot_for(38, 3); CHECK(!A.hot);
    for (int near = 38; near <= 40; near += 2) {                        /* a reading that jumps 1 C to each side does not make it hot and ready in turns */
        int changes = 0;
        for (int i = 0; i < 60; i++) { const bool was = A.hot; hot_for(near + i % 3 - 1, 1); changes += A.hot != was; }
        CHECK(changes <= 1);
        hot_for(38, 1);
    }
    hot_for(38, 3); EQ(try_order(go(at(200, 0), 30)), TRINO_ACCEPTED);
    hot_for(42, 40);
    CHECK(C.armed && A.goal != AVE_RETURN);                             /* in flight it may be hotter */
    hot_for(43, 2); EQ(ave_mode(&A), TRINO_RETURNING);
    hot_for(43, 120); CHECK(!C.armed);
    celsius = 20;
}
static void test_rest(void)
{
    world(); base.rest_ms = 45000; start();
    run(40000); EQ(rests, 0);
    run(10000); EQ(rests, 1);
    CHECK(newest_state().short_id == 7);                                /* the radio of the orders goes on */
    C.no_pos = true; C.fix = 0; run(10000);                             /* what it switched off was the GNSS */
    trino_order_t o = go(at(200, 0), 30);
    o.validity_s = 120;
    send(&o); EQ(wakes_n, 1);
    int data = -1;
    EQ(result_of(&o, &data), TRINO_NO_CLOCK); EQ(data, 40);
    run(5000); nS = 0; send(&o); EQ(result_of(&o, &data), TRINO_NO_CLOCK);       /* still without a position */
    C.no_pos = false; C.fix = 3; run(30000);
    nS = 0; send(&o); EQ(result_of(&o, NULL), TRINO_ACCEPTED);          /* the same order */
    run(60000); EQ(rests, 1); CHECK(C.armed);
    EQ(try_order(order(TRINO_RETURN)), TRINO_ACCEPTED); run(60000);
    CHECK(!C.armed); run(50000); EQ(rests, 2);
    world(); start(); run(600000); EQ(rests, 0);                        /* the others never sleep */
}

static void test_charge(void)
{
    world(); start();
    uint32_t t = now;
    CHECK(!newest_state().has_charge);
    for (int i = 0; i < 60; i++) { CHECK(charge_says(2, 0, 80)); run(1000); }
    trino_state_t s = newest_state();
    CHECK(s.has_charge && s.charge == TRINO_CHARGING && s.charge_pct == 80);
    CHECK(said(0, TRINO_STATE, t) >= 5);                                /* the nest must hear it every 30 s */
    EQ(nL, 0);
    /* it lands on the feet just after a state: the news waits 3 s, not half a minute */
    for (int i = 0; i < 20; i++) {
        world(); start();
        for (int k = 0; k < 800 && !said(0, TRINO_STATE, now - 100); k++) run(50);
        t = now;
        for (int k = 0; k < 5; k++) { charge_says(2, 0, 80); run(1000); }
        CHECK(said(0, TRINO_STATE, t) >= 1 && newest_state().has_charge);
    }

    /* it opens the board before the motors turn */
    trino_order_t o = go(at(200, 0), 30);
    send(&o);
    for (int i = 0; i < 8; i++) { charge_says(2, 0, 80); run(1000); CHECK(!C.armed); }
    CHECK(nL >= 7 && letters[0] == 'O');
    charge_says(4, 0, 0);
    run(3000);
    CHECK(C.armed);
    for (int i = 0; i < 40; i++) { charge_says(0, 0, 0); run(1000); }
    CHECK(!newest_state().has_charge && letters[nL - 1] == 'O');          /* in the air it does not matter to anybody */
    o = order(TRINO_RETURN);
    send(&o);
    for (int i = 0; i < 120 && C.armed; i++) { charge_says(0, 0, 0); run(1000); }
    CHECK(!C.armed);
    run(1000);
    charge_says(4, 0, 0);
    run(1000);
    EQ(letters[nL - 1], 'G');
    charge_says(5, 1, 0);
    run(33000 / 11);
    EQ(ave_mode(&A), TRINO_IN_NEST);

    /* a board that has died does not keep it on the ground: its watchdog leaves it open */
    world(); start();
    charge_says(2, 0, 100);
    run(4000);
    EQ(try_order(go(at(200, 0), 30)), TRINO_ACCEPTED);
    run(4000);
    CHECK(C.armed);

    /* with a cold battery it comes home sooner: 5 % more in the reserve */
    int home_with[2];
    for (int k = 0; k < 2; k++) {
        world(); start();
        celsius = k ? 4 : 20;
        charge_says(4, 0, 0);
        fly();
        for (C.battery = 60; C.battery > 10 && ave_mode(&A) != TRINO_RETURNING; C.battery--) run(3000);
        home_with[k] = C.battery;
    }
    celsius = 20;
    CHECK(home_with[1] - home_with[0] >= 4 && home_with[1] - home_with[0] <= 6);
    CHECK(home_with[1] >= 29);

    static const char *const bad[] = { "", "$C", "$C,", "$C,2,0,25000,24100,-3,80", "$C,2,0,25000,24100,-3,80*00\n", "$C,2,0,25000,24100,-3*2D", "$C,,,,,,*00", "eyes ready 1 2", "$C,2,0,25000,24100,-3,80*" };
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) CHECK(!ave_charge_line(&A, bad[i]));
    CHECK(!charge_says(6, 0, 0) && !charge_says(5, 0, 0) && !charge_says(5, 6, 0) && !charge_says(2, 0, 101) && !charge_says(-1, 0, 0));
}

static void test_repeater(void)
{
    world(); base.repeat = true; start();
    nS = 0;
    trino_order_t o = order(TRINO_HOLD); o.dest = TRINO_TO_ONE; o.target = 55;      /* for another one */
    uint8_t b[64]; size_t n = raw(&o, b);
    for (int i = 0; i < 3; i++) { tell(1, T1, ARIS_ALL, true, TRINO_ORDER, b, n); run(1000); }
    run(3000);
    int k = 0;
    for (int i = 0; i < nS; i++) if (S[i].type == TRINO_ORDER) { k++; CHECK(S[i].net == 0 && S[i].all && S[i].len == n && !memcmp(S[i].data, b, n)); }
    EQ(k, 1);
    nS = 0;
    tell(0, PEER, ARIS_ALL, true, TRINO_ORDER, b, n);                   /* already on the flock layer */
    o.id = ++next_id; n = raw(&o, b); tell(1, PEER, ARIS_ALL, true, TRINO_ORDER, b, n);     /* not from a tower */
    o.id = ++next_id; n = raw(&o, b); tell(1, T1, ARIS_ALL, false, TRINO_ORDER, b, n);      /* not authenticated */
    o.id = ++next_id; o.issued_at -= 100; n = raw(&o, b); tell(1, T1, ARIS_ALL, true, TRINO_ORDER, b, n);        /* expired */
    run(3000);
    for (int i = 0; i < nS; i++) CHECK(S[i].type != TRINO_ORDER);
}

/* READY comes after a restart, which forgets the queue, and also when a radio that was missing appears */
static void test_module_restarts(void)
{
    const uint8_t ok = 0, none = 2;
    world(); start(); fly();
    nS = 0;
    lose_acks = true;                                                   /* its RESULT is still to come */
    trino_order_t o = order(TRINO_HOLD);
    send(&o);
    run(1200);
    int before = count_replies(o.id, -1);
    lose_acks = false;
    nW = 0; next_handle = 0;                                            /* the module restarts: the RESULT is lost and the handles begin again */
    to_ave(ARIS_READY, &ok, 1);
    CHECK(!A.has_mac);
    run(4000);
    CHECK(A.has_mac && before >= 1 && count_replies(o.id, -1) == before + 1);
    for (int i = 0; i < AVE_QUEUE; i++) CHECK(!A.out[i].used);
    /* twice in a row, with nothing lost: no harm */
    to_ave(ARIS_READY, &ok, 1); to_ave(ARIS_READY, &ok, 1);
    run(3000);
    CHECK(A.has_mac && try_order(order(TRINO_HOLD)) == TRINO_ACCEPTED);
    /* without a radio an alert waits, and goes out when the radio appears */
    module_dead = true;
    to_ave(ARIS_READY, &none, 1);
    nS = 0;
    CHECK(ave_alert_line(&A, "alert 3 88 39.45 -0.32 1 5"));
    run(20000);
    EQ(nS, 0);
    module_dead = false;
    to_ave(ARIS_READY, &ok, 1);
    run(3000);
    int alerts = 0;
    for (int i = 0; i < nS; i++) alerts += S[i].type == TRINO_ALERT;
    CHECK(alerts == 1);
    /* restarts without end do not fill the queue */
    lose_acks = true;
    ave_alert_line(&A, "alert 3 88 39.45 -0.32 1 5");
    for (int i = 0; i < 12; i++) { run(400); nW = 0; to_ave(ARIS_READY, &ok, 1); }
    CHECK(!A.out[0].used);
}

/* The camera program: it gets the pose, and the state says if it sees. The flight does not notice it */
static void test_eyes(void)
{
    world(); start(); fly();
    CHECK(!last_state().has_eyes);                                      /* one without a camera program says nothing */
    world(); base.eyes = true; start(); fly();
    trino_state_t s = last_state();
    CHECK(s.has_eyes && s.eyes == TRINO_BLIND);                         /* it never started */
    static const struct { const char *line; int eyes; } lines[] = { { "eyes ready 5.0 61", TRINO_SEES }, { "eyes hot 2.5 92\n", TRINO_SEES_SLOWLY }, { "eyes starting -1 -1", TRINO_NOT_LOOKING }, { "eyes standby 0 -20", TRINO_NOT_LOOKING }, { "eyes fault 0 40", TRINO_BLIND } };
    for (size_t k = 0; k < sizeof lines / sizeof *lines; k++) { CHECK(ave_eyes_line(&A, lines[k].line)); EQ(ave_eyes(&A), lines[k].eyes); CHECK(ave_eyes_here(&A)); }
    static const char *const wrong[] = { "", "eyes", "eyes ", "eyes ready", "eyes ready 5", "eyes ready 5 61 7", "eyes readyish 5 61", "eyes ready x 61", "alert 1 2", "Eyes ready 5 61" };
    for (size_t k = 0; k < sizeof wrong / sizeof *wrong; k++) CHECK(!ave_eyes_line(&A, wrong[k]));
    ave_eyes_line(&A, "eyes ready 5.0 61");
    run(2900); EQ(ave_eyes(&A), TRINO_SEES);
    run(200);  EQ(ave_eyes(&A), TRINO_BLIND);                           /* silence, whatever it said last */
    EQ(ave_mode(&A), TRINO_HOLDING);
    /* the pose: 10 a second, of now, leaning as the autopilot says */
    poses = 0; run(2000);
    CHECK(poses >= 18 && poses <= 22);
    unsigned long t; double lat, lon, alt, yaw, pitch, roll; int armed;
    EQ(sscanf(pose_line, "pose %lu %lf %lf %lf %lf %lf %lf %d", &t, &lat, &lon, &alt, &yaw, &pitch, &roll, &armed), 8);
    CHECK(now - (uint32_t)t <= 100 && fabs(lat - C.pos.lat / 1e7) < 2e-6 && fabs(lon - C.pos.lon / 1e7) < 2e-6 && fabs(alt - (double)C.alt) < 0.2);
    CHECK(fabs(yaw - 270) < 0.11 && fabs(pitch + 2.9) < 0.11 && fabs(roll - 5.7) < 0.11 && armed == 1);
    /* moving: at the place of now, not that of the last message */
    trino_order_t o = go(at(400, 200), 30);
    send(&o); run(9000);
    CHECK(A.speed_cms > 500);
    for (int i = 0; i < 20; i++) {
        run(50);
        CHECK(sscanf(pose_line, "pose %lu %lf %lf", &t, &lat, &lon) == 3);
        if (now == (uint32_t)t) CHECK(ave_distance((ave_place_t){ (int32_t)lround(lat * 1e7), (int32_t)lround(lon * 1e7) }, C.pos) < 0.8f);
    }
    /* without a fix, nothing */
    C.fix = 1; run(4000); poses = 0; run(2000); EQ(poses, 0);
    CHECK(C.alt > 1);
}

/* The way home of another drone goes on too, before its order */
static void test_repeater_way(void)
{
    world(); base.repeat = true; start();
    trino_home_t h = { .short_id = 55, .id = 4, .parts = 1, .corners = 2, .loop = TRINO_NO_LOOP, .n = 22, .lat_e7 = NEST.lat, .lon_e7 = NEST.lon };
    for (int i = 0; i < 22; i++) h.nodes[i] = (trino_node_t){ NEST.lat + i, NEST.lon - i, TRINO_NEST };
    uint8_t b[TRINO_MAX_LEN], d[64];
    size_t n = trino_home_encode(&h, b, sizeof b);
    EQ(n, TRINO_MAX_LEN);
    nS = 0;
    tell(0, T1, ARIS_ALL, true, TRINO_HOME, b, n);
    tell(1, T1, ARIS_ALL, false, TRINO_HOME, b, n);
    tell(1, PEER, ARIS_ALL, true, TRINO_HOME, b, n);
    run(500);
    for (int i = 0; i < nS; i++) CHECK(S[i].type != TRINO_HOME);
    tell(1, T1, ARIS_ALL, true, TRINO_HOME, b, n);
    trino_order_t o = order(TRINO_HOLD); o.target = 55;
    size_t k = raw(&o, d);
    tell(1, T1, ARIS_ALL, true, TRINO_ORDER, d, k);
    run(3000);
    int way = -1, ord = -1;
    for (int i = 0; i < nS; i++) { if (S[i].type == TRINO_HOME) { CHECK(way < 0 && S[i].net == 0 && S[i].all && S[i].len == n && !memcmp(S[i].data, b, n)); way = i; } if (S[i].type == TRINO_ORDER) ord = i; }
    CHECK(way >= 0 && ord > way);
    EQ(A.way_in.id, 0);
}

/* Milliseconds go round every 49 days. The same tests, across that moment */
static void test_wrap(void)
{
    const uint32_t starts[] = { 0xFFFFFFFFu - 2000, 0xFFFFFFFFu - 30000, 0xFFFFFFFFu - 100000, 0x7FFFFFFFu - 50000 };
    for (int i = 0; i < 4; i++) { T0 = starts[i] / 50 * 50; test_flight(); test_link_loss(); test_time(); test_route(); }
    T0 = 0;
    /* and a drone that waits 60 days in its nest */
    world(); start();
    for (int d = 0; d < 60 * 24 * 4; d++) { now += 15u * 60u * 1000u; C.now += 15u * 60u * 1000u; run(2000); }
    CHECK(!C.armed && ave_mode(&A) == TRINO_IN_NEST);
    nS = 0;
    EQ(try_order(go(at(50, 0), 20)), TRINO_ACCEPTED);
}

static void test_fuzz(void)
{
    world(); no_fly(300, 100, 400, 300); no_fly(-50, 200, 50, 260); start(); fly();
    for (int i = 0; i < 60000; i++) {
        uint8_t b[300];
        size_t n = xs() % 160;
        for (size_t k = 0; k < n; k++) b[k] = (uint8_t)xs();
        switch (xs() % 5) {
        case 0: ave_aris_rx(&A, b, n, now); break;
        case 1: ave_mav_rx(&A, b, n, now); break;
        case 2: to_ave((uint8_t)xs(), b, n); break;                     /* well framed rubbish */
        case 3: {                                                       /* almost good orders */
            trino_order_t o = go(at((float)(xs() % 900) - 200, (float)(xs() % 900) - 200), (uint16_t)(xs() % 130));
            n = raw(&o, b);
            for (int j = xs() % 3; j; j--) b[xs() % n] = (uint8_t)xs();
            tell(xs() % 2, T1, ME, true, xs() % 4 ? TRINO_ORDER : TRINO_ROUTE, b, n - (xs() % 8 ? 0 : xs() % n));
            break;
        }
        default: {                                                      /* a good MAVLink message with rubbish inside */
            static const uint8_t ids[] = { 0, 1, 2, 24, 33, 40, 42, 46, 47, 51, 77, 242 };
            uint8_t f[MAV_FRAME_MAX];
            mav_tx_t t = { .sys = 1, .comp = 1 };
            uint8_t id = ids[xs() % sizeof ids];
            if (id == 0 || id == 33 || id == 242) id = 40;              /* those move the drone: another test */
            ave_mav_rx(&A, f, mav_pack(&t, id, b, (uint8_t)(n ? n : 1), f), now);
        }
        }
        run(50);
        /* whatever comes in, it is never sent out of its limits */
        if (C.mode == COPTER_GUIDED && C.alt > 6) CHECK(ave_inside(base.fence, 4, C.target) && !ave_no_fly(&base, C.target) && C.target_alt <= 100.f);
        if (nS > 3000) nS = 0;
    }
}

static void test_mav_noise(void)
{
    for (int i = 0; i < 20000; i++) {                                   /* also those that say where it is */
        uint8_t b[255], f[MAV_FRAME_MAX];
        static const uint8_t ids[] = { 0, 33, 242, 1, 2 };
        mav_tx_t t = { .sys = 1, .comp = 1 };
        if (i % 100 == 0) { world(); start(); }
        for (size_t k = 0; k < sizeof b; k++) b[k] = (uint8_t)xs();
        if (xs() % 2) b[5] = 3;
        ave_mav_rx(&A, f, mav_pack(&t, ids[xs() % 5], b, (uint8_t)(1 + xs() % 250), f), now);
        trino_order_t o = go(at(50, 0), 20);
        if (xs() % 4 == 0) send(&o);
        run(100);
    }
}

static void test_conf(void)
{
    ave_cfg_t c;
    const char *good = "# a comment\nid = 7\ngroup = 3\nmax_ms = 18\ncruise_ms=9.5 # and another\nreturn_ms = 4\nflight_min = 15\nstate_s = 5\nfinish_without_link = yes\n\n"
                       "tower = 02:00:00:00:00:01\r\nlanding = 39.451, -0.319, 20\nfence = 39.45, -0.32\nfence = 39.46, -0.32\nfence = 39.46,-0.31\n";
    EQ(ave_conf(&c, good), 0);
    CHECK(c.short_id == 7 && c.max_dms == 180 && c.cruise_dms == 95 && c.flight_s == 900 && c.finish && c.gnss && c.state_ms == 5000 && c.towers[0][5] == 1);
    CHECK(c.n_fence == 3 && c.fence[0].lat == 394500000 && c.fence[0].lon == -3200000 && c.zones[0].radius_m == 20 && c.zones[0].at.lon == -3190000);
    CHECK(ave_init(&A, &c, &OPS, NULL, 0));
    static const char *const wrong[] = { "id = 0", "id = 70000", "id", "idd = 7", "id = 7 8", "tower = 01:00:00:00:00:01", "tower = 02:00", "fence = 91, 0", "fence = 1", "gnss = maybe",
                                         "landing = 1, 2", "eyes = maybe", "reserve_pct = 5", "max_ms = 1e3", "state_s = 0.5", "id = -7", "id = 99999999999999999999" };
    for (size_t i = 0; i < sizeof wrong / sizeof *wrong; i++) EQ(ave_conf(&c, wrong[i]), 1);
    EQ(ave_conf(&c, "id = 7\n\nx = 1\n"), 3);
    for (int i = 0; i < 100000; i++) {                                  /* any text */
        char t[128];
        size_t n = strlen(good), at_ = xs() % (n - 100), k = xs() % 100;
        memcpy(t, good + at_, k);
        for (int j = xs() % 5; j && k; j--) t[xs() % k] = (char)xs();
        t[k] = 0;
        ave_conf(&c, t);
    }
    static char big[4000];
    EQ(ave_conf(&c, "no_fly_version = 9\nno_fly = 39.45,-0.32, 39.46,-0.32, 39.46,-0.31\nno_fly = 39.47,-0.32,39.48,-0.32,39.48,-0.31,39.47,-0.31 # tanks\nrepeater = 02:00:00:00:00:63\n"), 0);
    CHECK(c.n_no_fly == 2 && c.no_fly_end[0] == 3 && c.no_fly_end[1] == 7 && c.no_fly[6].lat == 394700000 && c.no_fly_version == 9 && c.n_repeaters == 1 && ave_no_fly_ok(&c));
    c.no_fly_version = 0; CHECK(!ave_no_fly_ok(&c));                    /* zones that nobody can tell if they are the good ones */
    EQ(ave_conf(&c, "no_fly = 39.45"), 1); EQ(ave_conf(&c, "no_fly = 39.45,-0.32,"), 1); EQ(ave_conf(&c, "no_fly_version = 0"), 1);
    strcpy(big, "no_fly = 1,1"); for (int i = 0; i < 95; i++) strcat(big, ",1,1");
    EQ(ave_conf(&c, big), 0); CHECK(!ave_no_fly_ok(&c));
    strcat(big, ",1,1"); EQ(ave_conf(&c, big), 1);                      /* one too many */
    static const char *const lines[] = { "alert 3 88 39.45 -0.32 1", "alert 3 88 39.45 -0.32 1 5 6", "alert 0 88 39.45 -0.32 1 5", "alert 3 88 99 -0.32 1 5", "alert 3 88 39.45 -0.32 1 65536", "alert", "", "alert a b c d e f" };
    world();
    CHECK(ave_init(&A, &base, &OPS, NULL, 0));
    for (size_t i = 0; i < sizeof lines / sizeof *lines; i++) CHECK(!ave_alert_line(&A, lines[i]));
    CHECK(ave_alert_line(&A, "alert 3 88 39.4500001 -0.32 1 65535\n") && A.out[0].len == TRINO_ALERT_LEN && get_u32(A.out[0].data + 9) == 394500001 && get_u16(A.out[0].data + 22) == 65535);
    /* what is not safe does not start */
    c = config(); c.n_no_fly = 1; c.no_fly_end[0] = 2; c.no_fly_version = 1; CHECK(!ave_init(&A, &c, &OPS, NULL, 0));
    c = config(); c.n_towers = 0; CHECK(!ave_init(&A, &c, &OPS, NULL, 0));
    c = config(); c.n_fence = 2; CHECK(!ave_init(&A, &c, &OPS, NULL, 0));
    c = config(); ave_place_t t = c.fence[1]; c.fence[1] = c.fence[2]; c.fence[2] = t; CHECK(!ave_init(&A, &c, &OPS, NULL, 0));      /* it crosses itself */
    c = config(); c.reserve_pct = 0; CHECK(!ave_init(&A, &c, &OPS, NULL, 0));
    c = config(); c.return_dms = 0; CHECK(!ave_init(&A, &c, &OPS, NULL, 0));
}

static void test_geo(void)
{
    ave_cfg_t c = config();
    float d = ave_distance(at(0, 0), at(300, 400));
    CHECK(d > 499 && d < 501);
    for (int i = 0; i < 20000; i++) {
        float n = (float)(xs() % 1000) - 200, e = (float)(xs() % 1000) - 200;
        if (fabsf(n + 100) < 2 || fabsf(n - 600) < 2 || fabsf(e + 100) < 2 || fabsf(e - 600) < 2) continue;
        CHECK(ave_inside(c.fence, 4, at(n, e)) == (n > -100 && n < 600 && e > -100 && e < 600));
    }
    ave_place_t far = { -900000000, 1800000000 };                       /* no overflow */
    CHECK(!ave_inside(c.fence, 4, far) && !ave_leg_inside(c.fence, 4, NEST, far));
}

int main(void)
{
    RUN(test_geo);
    RUN(test_conf);
    RUN(test_flight);
    RUN(test_not_for_me);
    RUN(test_repeated);
    RUN(test_time);
    RUN(test_no_clock);
    RUN(test_nano);
    RUN(test_malformed);
    RUN(test_limits);
    RUN(test_battery);
    RUN(test_leaves_fence);
    RUN(test_land);
    RUN(test_orbit_look_signal);
    RUN(test_route);
    RUN(test_link_loss);
    RUN(test_link_loss_finish);
    RUN(test_module_dies);
    RUN(test_somebody_else);
    RUN(test_autopilot_trouble);
    RUN(test_state);
    RUN(test_queue);
    RUN(test_alerts);
    RUN(test_module_restarts);
    RUN(test_eyes);
    RUN(test_repeater);
    RUN(test_nest);
    RUN(test_hot);
    RUN(test_rest);
    RUN(test_pilot);
    RUN(test_state_time);
    RUN(test_two_radios);
    RUN(test_charge);
    RUN(test_repeater_way);
    RUN(test_no_fly_orders);
    RUN(test_way_home);
    RUN(test_last_resort);
    RUN(test_late_position);
    RUN(test_height_home);
    RUN(test_climbs_first);
    RUN(test_who_orders);
    RUN(test_ways);
    RUN(test_wrap);
    RUN(test_fuzz);
    RUN(test_mav_noise);
    DONE();
}
