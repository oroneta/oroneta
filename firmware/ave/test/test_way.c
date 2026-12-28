/* SPDX-License-Identifier: MIT */
/* The reserved way home: against the reservations of the real server (spec/home-vectors.json), and several drones that lose the radio at the same time */
#include "../../test.h"
#include "../../trino/bytes.h"
#include "fake_copter.h"
#include "homes.h"

#define COUNT(a) ((int)(sizeof(a) / sizeof *(a)))
static const uint8_t T1[6] = { 2, 0, 0, 0, 0, 1 };

static ave_cfg_t config(uint16_t short_id)
{
    ave_cfg_t c = { .short_id = short_id, .n_fence = COUNT(FENCE), .n_towers = 1, .n_no_fly = COUNT(NO_FLY_END), .no_fly_version = 1, .min_alt_m = 5, .max_alt_m = 120, .cruise_dms = 100, .max_dms = 200,
                    .return_dms = 80, .flight_s = 6000, .reserve_pct = 20, .state_ms = 5000, .link_lost_ms = 30000, .link_hold_ms = 60000, .gnss = true };
    memcpy(c.fence, FENCE, sizeof FENCE);
    memcpy(c.no_fly, NO_FLY, sizeof NO_FLY);
    memcpy(c.no_fly_end, NO_FLY_END, sizeof NO_FLY_END);
    memcpy(c.towers[0], T1, 6);
    return c;
}

/* ---- the vectors ---- */

static void load(ave_way_t *w, const flight_t *f, bool backwards)
{
    trino_home_t h;
    for (int k = 0; k < f->n_parts; k++) {
        const bytes_t *b = &f->parts[backwards ? f->n_parts - 1 - k : k];
        uint8_t again[TRINO_MAX_LEN];
        CHECK(!w->n || w->id != f->way_id);             /* not good before the last one */
        CHECK(trino_home_decode(&h, b->p, (size_t)b->n) == TRINO_OK);
        CHECK(trino_home_encode(&h, again, sizeof again) == (size_t)b->n && !memcmp(again, b->p, (size_t)b->n));
        ave_way_part(w, &h);
    }
}

static void test_server_ways(void)
{
    static ave_way_t w;
    ave_cfg_t c = config(1);
    int places = 0;
    for (int i = 0; i < COUNT(CASES); i++) {
        const flight_t *f = &CASES[i];
        int before = fails;
        load(&w, f, i % 2);
        CHECK(w.n && ave_way_safe(&w, &c, f->nest, w.at[0]));
        if (f->op != TRINO_ORBIT) {
            CHECK(ave_way_covers(&w, f->points, f->n_points, f->repeats));
            CHECK(!ave_way_covers(&w, f->points, f->n_points, !f->repeats) || f->n_points == 1);
            ave_place_t wrong[AVE_POINTS];
            memcpy(wrong, f->points, sizeof *wrong * (size_t)f->n_points);
            wrong[f->n_points / 2].lat += 1000;         /* 11 m to the north: nobody has reserved that */
            CHECK(!ave_way_covers(&w, wrong, f->n_points, f->repeats));
        }
        for (int k = 0; k < f->n_asked; k++, places++) {
            const asked_t *q = &f->asked[k];
            EQ(ave_way_leg(&w, (uint8_t)q->leg, q->at), q->leg);
            int at = ave_way_corner(&w, (uint8_t)q->leg, q->at), n = 0;
            CHECK(at >= 0);
            for (; at >= 0 && n < q->n; n++, at = w.next[at] == TRINO_NEST ? -1 : w.next[at]) CHECK(ave_distance(w.at[at], q->home[n]) < 0.1f);
            CHECK(at == -1 && n == q->n);
        }
        if (fails != before) printf("    in: %d %s\n", i, f->name);
    }
    CHECK(places > 1000);
}

/* A drone that flies its corners, from the first leg to the last, is never thought to be on a leg that it has not reached */
static void test_legs(void)
{
    static ave_way_t w;
    for (int i = 0; i < COUNT(CASES); i++) {
        load(&w, &CASES[i], false);
        uint8_t leg = 0;
        for (int k = 0; k + 1 < w.corners; k++) {
            float len = ave_distance(w.at[k], w.at[k + 1]);
            for (float d = 0; d < len - 3.5f; d += 2) {
                ave_place_t p = { w.at[k].lat + (int32_t)((float)(w.at[k + 1].lat - w.at[k].lat) * d / len), w.at[k].lon + (int32_t)((float)(w.at[k + 1].lon - w.at[k].lon) * d / len) };
                leg = ave_way_leg(&w, leg, p);
                EQ(leg, k);
            }
        }
        leg = ave_way_leg(&w, leg, w.at[w.corners - 1]);
        EQ(leg, w.loop == TRINO_NO_LOOP ? w.corners - 2 : w.loop);
    }
}

static const flight_t *big(void) { for (int i = 0; i < COUNT(CASES); i++) if (CASES[i].n_parts >= 3) return &CASES[i]; return NULL; }

/* The CRC of a whole way, written into each part */
static void seal(trino_home_t *h, int n)
{
    uint16_t crc = trino_home_crc(0xFFFF, h, false);
    for (int i = 0; i < n; i++) crc = trino_home_crc(crc, &h[i], true);
    for (int i = 0; i < n; i++) h[i].crc = crc;
}

static void test_parts(void)
{
    static ave_way_t w;
    static trino_home_t h[TRINO_PARTS], g[TRINO_PARTS];
    const flight_t *f = big();
    CHECK(f);
    const int n = f->n_parts;
    for (int k = 0; k < n; k++) CHECK(trino_home_decode(&h[k], f->parts[k].p, (size_t)f->parts[k].n) == TRINO_OK);
    /* one missing: never good, however many times the others come */
    for (int miss = 0; miss < n; miss++) {
        memset(&w, 0, sizeof w);
        for (int r = 0; r < 3; r++) for (int k = 0; k < n; k++) if (k != miss) ave_way_part(&w, &h[k]);
        CHECK(!w.n);
        ave_way_part(&w, &h[miss]);
        CHECK(w.n);
    }
    /* the server restarted and uses the same id, for a flight that begins in the same place: the old parts do not join the new ones */
    memcpy(g, h, sizeof g);
    g[1].nodes[3].lat_e7 += 500;
    seal(g, n);
    CHECK(g[0].crc != h[0].crc);
    memset(&w, 0, sizeof w);
    for (int k = 0; k < n; k++) if (k != 1) ave_way_part(&w, &h[k]);
    ave_way_part(&w, &g[1]);
    CHECK(!w.n);
    for (int k = 0; k < n; k++) if (k != 1) { CHECK(!w.n); ave_way_part(&w, &g[k]); }
    CHECK(w.n && w.at[TRINO_HOME_NODES + 3].lat == g[1].nodes[3].lat_e7);
    /* the same CRC written on other nodes: the sum does not come out */
    memcpy(g, h, sizeof g);
    g[1].nodes[3].lat_e7 += 500;
    memset(&w, 0, sizeof w);
    for (int k = 0; k < n; k++) ave_way_part(&w, &g[k]);
    CHECK(!w.n && !w.id);
    /* a way that goes round and never arrives, and one that points outside */
    for (int bad = 0; bad < 2; bad++) {
        memcpy(g, h, sizeof g);
        g[0].nodes[0].next = bad ? (uint8_t)(n * 22 - 1) : 1;
        g[0].nodes[1].next = 0;
        seal(g, n);
        memset(&w, 0, sizeof w);
        for (int k = 0; k < n; k++) ave_way_part(&w, &g[k]);
        CHECK(!w.n);
    }
}

/* Any bytes: no crash, and what is good is written again the same */
static void test_noise(void)
{
    static ave_way_t w;
    uint32_t x = 2463534242u;
#define RND() (x = x * 1664525u + 1013904223u, x >> 8)
    for (int i = 0; i < 300000; i++) {
        const flight_t *f = &CASES[RND() % COUNT(CASES)];
        const bytes_t *b = &f->parts[RND() % (uint32_t)f->n_parts];
        uint8_t p[TRINO_MAX_LEN], q[TRINO_MAX_LEN];
        size_t n = (size_t)b->n;
        trino_home_t h;
        memcpy(p, b->p, n);
        for (uint32_t k = RND() % 4; k; k--) { uint32_t where = RND() % n; p[where] = (uint8_t)RND(); }
        if (RND() % 8 == 0) n = RND() % (n + 1);
        if (trino_home_decode(&h, p, n) != TRINO_OK) continue;
        CHECK(trino_home_encode(&h, q, sizeof q) == n && !memcmp(p, q, n));
        if (RND() % 2) { h.crc = 7; h.id = 7; }
        ave_way_part(&w, &h);
        if (w.n) for (int k = 0; k < 5; k++) { uint8_t leg = (uint8_t)(RND() % (uint32_t)(w.corners - 1)); leg = ave_way_leg(&w, leg, w.at[RND() % w.n]); CHECK(leg + 1 < w.corners); ave_way_corner(&w, leg, w.at[RND() % w.n]); }
    }
}

/* ---- drones in the air ---- */

#define DRONES 14
typedef struct { uint8_t b[4000]; size_t n; } pipe_t;
typedef struct { ave_t ave; copter_t copter; ave_cfg_t cfg; aris_rx_t radio; pipe_t up, down; int result; uint32_t answered; float off; const flight_t *f; } drone_t;
static drone_t D[DRONES];
static uint32_t now, order_id;
static bool link_up;

static void w_mav(void *c, const uint8_t *p, size_t n) { drone_t *d = c; if (d->up.n + n <= sizeof d->up.b) { memcpy(d->up.b + d->up.n, p, n); d->up.n += n; } }
static void w_copter(void *c, const uint8_t *p, size_t n) { drone_t *d = c; if (d->down.n + n <= sizeof d->down.b) { memcpy(d->down.b + d->down.n, p, n); d->down.n += n; } }
static uint32_t w_random(void *c) { (void)c; static uint32_t s = 7; return s = s * 1103515245u + 12345u; }
static void w_radio(void *c, const uint8_t *p, size_t n) { drone_t *d = c; aris_rx(&d->radio, p, n, now); }
static void w_log(void *c, const char *t) { (void)c; if (getenv("SAY")) printf("%u %d %s\n", now, (int)((drone_t *)c - D), t); }
static const ave_ops_t OPS = { .log = w_log, .aris_write = w_radio, .mav_write = w_mav, .random = w_random };
static void heard(void *c, uint8_t type, const uint8_t *p, size_t n)
{
    drone_t *d = c;
    if (type == ARIS_SEND && n >= 19 && get_u16(p + 9) == TRINO_REPLY && get_u32(p + 11 + 3) != d->answered) { d->answered = get_u32(p + 11 + 3); d->result = p[11 + 7]; }
}

static void tell(drone_t *d, uint16_t type, const uint8_t *p, size_t n)
{
    uint8_t m[300] = { 0, 1, 0 }, b[320];
    if (!link_up) return;
    memcpy(m + 7, T1, 6);
    m[13] = 2; m[18] = (uint8_t)d->cfg.short_id;
    put_u16(m + 19, type);
    memcpy(m + 21, p, n);
    size_t k = aris_frame(ARIS_TYPED, m, 21 + n, b, sizeof b);
    ave_aris_rx(&d->ave, b, k, now);
}
static void home_part(drone_t *d, const flight_t *f, int k) { tell(d, TRINO_HOME, f->parts[k].p, (size_t)f->parts[k].n); }

static void put_drone(drone_t *d, const flight_t *f)
{
    memset(d, 0, sizeof *d);
    d->f = f;
    d->cfg = config((uint16_t)f->short_id);
    aris_rx_init(&d->radio, heard, d);
    copter_init(&d->copter, f->nest, w_copter, d);
    d->copter.battery = 100;
    d->copter.drain = 0.01f;
    CHECK(ave_init(&d->ave, &d->cfg, &OPS, d, now));
    uint8_t i[28] = { 4, 0, 3, 0, 2 }, b[64];
    i[9] = (uint8_t)d->cfg.short_id;
    size_t n = aris_frame(ARIS_IS_INFO, i, sizeof i, b, sizeof b);
    ave_aris_rx(&d->ave, b, n, now);
}

/* Metres from the closest of its reserved lines */
static float off_lines(const flight_t *f, ave_place_t p)
{
    float m = INFINITY;
    for (int i = 0; i < f->n_lines; i++) m = fminf(m, ave_off(f->lines[2 * i], f->lines[2 * i + 1], p, NULL));
    return m;
}

static float closest, truly;                /* sideways, between two at the same height; and the true distance */
static void run(int n, uint32_t ms)
{
    for (uint32_t end = now + ms; now != end;) {
        now += 50;
        for (int i = 0; i < n; i++) {
            drone_t *d = &D[i];
            if (now % 10000 == 0) { uint8_t b[6]; trino_beacon_encode(&(trino_beacon_t){ 1790000000u, 1 }, b, 6); tell(d, TRINO_BEACON, b, 6); }
            copter_step(&d->copter, 50);
            pipe_t x = d->up; d->up.n = 0;
            mav_rx(&d->copter.rx, x.b, x.n);
            x = d->down; d->down.n = 0;
            ave_mav_rx(&d->ave, x.b, x.n, now);
            ave_tick(&d->ave, now);
            if (d->copter.alt > 2 && d->f->n_lines) { float m = off_lines(d->f, d->copter.pos); if (getenv("SAY") && m > 5 && now % 1000 == 0) printf("%u %d off %.0f goal %d mode %d leg %d/%d node %d seq %d alt %.0f\n", now, i, (double)m, d->ave.goal, d->copter.mode, d->ave.leg, d->ave.way.corners, d->ave.node, d->copter.seq, (double)d->copter.alt); d->off = fmaxf(d->off, m); }
        }
        for (int i = 0; i < n; i++) for (int k = i + 1; k < n; k++) {
            const copter_t *a = &D[i].copter, *b = &D[k].copter;
            if (a->alt > 0.5f && b->alt > 0.5f) truly = fminf(truly, hypotf(ave_distance(a->pos, b->pos), a->alt - b->alt));
            if (a->alt > 0.5f && b->alt > 0.5f && fabsf(a->alt - b->alt) < 9) closest = fminf(closest, ave_distance(a->pos, b->pos));
        }
    }
}

static int fly(drone_t *d, int n, const flight_t *f, uint16_t way_id)
{
    order_id++;
    trino_order_t o = { .op = TRINO_FLY_ROUTE, .dest = TRINO_TO_ONE, .target = d->cfg.short_id, .id = order_id, .issued_at = d->copter.unix0 + d->copter.now / 1000, .validity_s = 60, .route_id = (uint16_t)(order_id % 60000), .turns = 1, .way_id = way_id };
    uint8_t b[TRINO_MAX_LEN];
    trino_route_t r = { .id = o.route_id, .parts = (uint8_t)((f->n_points + 11) / 12) };
    for (r.part = 0; r.part < r.parts; r.part++) {
        r.n = (uint8_t)(f->n_points - r.part * 12 > 12 ? 12 : f->n_points - r.part * 12);
        for (int i = 0; i < r.n; i++) r.points[i] = (trino_point_t){ f->points[r.part * 12 + i].lat, f->points[r.part * 12 + i].lon, (uint16_t)f->alt, 0 };
        size_t k = trino_route_encode(&r, b, sizeof b);
        CHECK(k);
        tell(d, TRINO_ROUTE, b, k);
    }
    size_t k = trino_order_encode(&o, b, sizeof b);
    CHECK(k == (way_id ? 20u : 18u));
    d->result = -1;
    tell(d, TRINO_ORDER, b, k);
    run(n, 2000);
    return d->result;
}

/* Everybody flies, and at some moment nobody hears anything any more.
 * With astray, `astray` of them, from number `first`, are not on their reserved way either: they come home on their own at 87 or 105 m if the height they have does not clear the cranes (80 m), or always at the height they have */
static int astray, first_astray;
static bool own_heights;
static float all_lost(uint32_t after_ms, bool reserved, float *off)
{
    const int n = COUNT(FLEET) < DRONES ? COUNT(FLEET) : DRONES;
    now = 1000000;
    link_up = true;
    closest = truly = INFINITY;
    for (int i = 0; i < n; i++) {
        put_drone(&D[i], &FLEET[i]);
        if (own_heights) { D[i].ave.cfg.max_alt_m = 120; D[i].ave.cfg.apart_m = 18; D[i].ave.cfg.home_alt_m = (uint16_t)(87 + 18 * (i % 2)); D[i].ave.cfg.clear_alt_m = 80; }
    }
    run(n, 3000);
    for (int i = 0; i < n; i++) {
        if (reserved) for (int k = 0; k < FLEET[i].n_parts; k++) home_part(&D[i], &FLEET[i], k);
        EQ(fly(&D[i], n, &FLEET[i], reserved ? (uint16_t)FLEET[i].way_id : 0), TRINO_ACCEPTED);
    }
    run(n, after_ms);
    link_up = false;
    for (int i = 0; i < astray; i++) memset(&D[(first_astray + i) % n].ave.way, 0, sizeof D[0].ave.way);
    run(n, 900000);
    *off = 0;
    for (int i = 0; i < n; i++) {
        *off = fmaxf(*off, D[i].off);
        CHECK(!D[i].copter.armed && ave_distance(D[i].copter.pos, FLEET[i].nest) < 2);
        CHECK(D[i].copter.battery > 60);
    }
    return closest;
}

static void test_all_lose_the_radio(void)
{
    float worst = INFINITY, alone = INFINITY, off, far = 0;
    CHECK(COUNT(FLEET) >= 10);
    for (uint32_t s = 0; s <= 300; s += 10) {
        worst = fminf(worst, all_lost(s * 1000, true, &off));
        far = fmaxf(far, off);
        alone = fminf(alone, all_lost(s * 1000, false, &off));
    }
    printf("     %d drones, radio lost at 31 moments: never closer than %.1f m, never more than %.1f m from their lines. Without the reserved way: %.1f m\n", COUNT(FLEET), (double)worst, (double)far, (double)alone);
    CHECK(worst >= 10 && far < 5);
}

static void astray_some(int k)
{
    float worst[2] = { INFINITY, INFINITY }, off;
    int close[2] = { 0, 0 };
    for (int i = 0; i < 28; i++) for (int own = 0; own < 2; own++) {
        astray = k; first_astray = i % DRONES; own_heights = own;
        all_lost((uint32_t)(20 + 11 * i) * 1000, true, &off);
        worst[own] = fminf(worst[own], truly);
        close[own] += truly < 5;
    }
    printf("     %d of %d off their way, 28 flights. Closest, true distance: %.1f m at the height that they have (%d flights under 5 m); %.1f m with their own heights (%d under 5 m)\n", k, DRONES, (double)worst[0], close[0], (double)worst[1], close[1]);
    if (k <= 2) CHECK(close[0] == 0 && close[1] == 0);                  /* all of them astray at once: spec/HOME.md says what happens */
    astray = 0; own_heights = false;
}
static void test_one_astray(void) { astray_some(1); }
static void test_two_astray(void) { astray_some(2); }
static void test_all_astray(void) { astray_some(DRONES); }

static void test_no_complete_way(void)
{
    const flight_t *f = &FLEET[0];
    for (int i = 0; i < COUNT(FLEET); i++) if (FLEET[i].n_parts > 1) f = &FLEET[i];
    CHECK(f->n_parts > 1);
    drone_t *d = &D[0];
    now = 1000000; link_up = true;
    put_drone(d, f);
    run(1, 3000);
    EQ(fly(d, 1, f, 1), TRINO_NO_ROUTE);                /* nothing arrived */
    home_part(d, f, 0);
    EQ(fly(d, 1, f, 1), TRINO_NO_ROUTE);                /* half */
    link_up = false;
    run(1, 200000);
    CHECK(!d->copter.armed);                            /* in its nest without a whole way: it stays */
    link_up = true;
    for (int k = 1; k < f->n_parts; k++) home_part(d, f, k);
    EQ(fly(d, 1, f, 2), TRINO_NO_ROUTE);                /* another one */
    EQ(fly(d, 1, f, 1), TRINO_ACCEPTED);
    run(1, 60000);
    CHECK(d->ave.goal == AVE_ROUTE);

    /* In the air, half of a new way arrives and then the radio dies: it comes home by the old one, which is still reserved */
    static trino_home_t h[TRINO_PARTS];
    uint8_t b[TRINO_MAX_LEN];
    for (int k = 0; k < f->n_parts; k++) { trino_home_decode(&h[k], f->parts[k].p, (size_t)f->parts[k].n); h[k].id = 9; h[k].nodes[1].lat_e7 += 9000; }
    seal(h, f->n_parts);
    size_t n = trino_home_encode(&h[0], b, sizeof b);
    CHECK(n);
    tell(d, TRINO_HOME, b, n);
    EQ(d->ave.way.id, 1);
    EQ(d->ave.way_in.id, 9);
    EQ(fly(d, 1, f, 9), TRINO_NO_ROUTE);
    CHECK(d->ave.goal == AVE_ROUTE);                    /* a refused order changes nothing */
    link_up = false;
    run(1, 900000);
    CHECK(!d->copter.armed && ave_distance(d->copter.pos, f->nest) < 2 && d->off < 5);
}

/* HOLD on the way home, and then alone again */
static void test_stopped_on_the_way(void)
{
    const flight_t *f = &FLEET[0];
    for (int i = 0; i < COUNT(FLEET); i++) if (FLEET[i].n_lines > f->n_lines) f = &FLEET[i];
    for (uint32_t s = 5; s < 80; s += 5) {
        drone_t *d = &D[0];
        uint8_t b[64];
        now = 1000000; link_up = true;
        put_drone(d, f);
        run(1, 3000);
        for (int k = 0; k < f->n_parts; k++) home_part(d, f, k);
        EQ(fly(d, 1, f, 1), TRINO_ACCEPTED);
        run(1, 150000);
        for (int op = TRINO_RETURN; op >= TRINO_HOLD; op--) {
            trino_order_t o = { .op = (uint8_t)op, .dest = TRINO_TO_ONE, .target = d->cfg.short_id, .id = ++order_id, .issued_at = d->copter.unix0 + d->copter.now / 1000, .validity_s = 60 };
            tell(d, TRINO_ORDER, b, trino_order_encode(&o, b, sizeof b));
            run(1, s * 1000);
        }
        link_up = false;
        run(1, 900000);
        CHECK(!d->copter.armed && ave_distance(d->copter.pos, f->nest) < 2 && d->off < 5);
    }
}

/* The circles of the server go the other way round than those of Ave, and begin where the server says */
static void test_orbits(void)
{
    int n = 0;
    for (int i = 0; i < COUNT(CASES); i++) {
        const flight_t *f = &CASES[i];
        if (f->op != TRINO_ORBIT) continue;
        for (int wrong = 0; wrong < 2; wrong++, n++) {
            drone_t *d = &D[0];
            uint8_t b[64];
            float off = 0;
            int before = fails;
            now = 1000000; link_up = true;
            put_drone(d, f);
            run(1, 3000);
            for (int k = 0; k < f->n_parts; k++) home_part(d, f, k);
            d->copter.armed = true;                     /* its nest is where it is armed. Then, it is already there in the air */
            d->copter.mode = COPTER_GUIDED;
            run(1, 1500);
            d->copter.pos = d->copter.target = d->ave.way_in.at[0];
            d->copter.alt = d->copter.target_alt = (float)f->alt;
            run(1, 1000);
            trino_order_t o = { .op = TRINO_ORBIT, .dest = TRINO_TO_ONE, .target = d->cfg.short_id, .id = ++order_id, .issued_at = d->copter.unix0 + d->copter.now / 1000, .validity_s = 60,
                                .lat_e7 = f->centre.lat, .lon_e7 = f->centre.lon, .alt_m = (uint16_t)f->alt, .radius_m = (uint16_t)(f->radius + 4 * wrong), .way_id = (uint16_t)f->way_id };
            tell(d, TRINO_ORDER, b, trino_order_encode(&o, b, sizeof b));
            for (int s = 0; s < 900; s++) {
                if (s == 1) EQ(d->result, wrong ? TRINO_OUTSIDE : TRINO_ACCEPTED);
                if (s == 1 && wrong) break;
                if (s == 40 + i) link_up = false;
                run(1, 1000);
                const ave_way_t *w = &d->ave.way;
                float m = INFINITY;
                for (int k = 0; k < w->n; k++) {
                    m = fminf(m, ave_off(w->at[k], w->next[k] == TRINO_NEST ? f->nest : w->at[w->next[k]], d->copter.pos, NULL));
                    if (k + 1 < w->corners) m = fminf(m, ave_off(w->at[k], w->at[k + 1], d->copter.pos, NULL));
                }
                if (w->n && d->copter.alt > 2) off = fmaxf(off, m);
            }
            if (!wrong) CHECK(!d->copter.armed && ave_distance(d->copter.pos, f->nest) < 2 && off < 5);
            if (fails != before) printf("    in: %d %s, radius %d, off %.1f\n", i, f->name, f->radius, (double)off);
        }
    }
    CHECK(n > 10);
}

/* A way that does not begin where the drone is, or does not end in its nest, or touches a limit */
static void test_wrong_way(void)
{
    static ave_way_t w;
    const flight_t *f = big();
    ave_cfg_t c = config(1);
    load(&w, f, false);
    CHECK(ave_way_safe(&w, &c, f->nest, w.at[0]));
    CHECK(ave_way_safe(&w, &c, ave_offset(f->nest, 8, 0), ave_offset(w.at[0], 0, 8)));
    CHECK(!ave_way_safe(&w, &c, ave_offset(f->nest, 12, 0), w.at[0]));
    CHECK(!ave_way_safe(&w, &c, f->nest, ave_offset(w.at[0], 0, 12)));
    ave_place_t keep = w.at[w.n / 2];
    w.at[w.n / 2] = NO_FLY[0];
    CHECK(!ave_way_safe(&w, &c, f->nest, w.at[0]));
    w.at[w.n / 2] = ave_offset(keep, 9000, 0);
    CHECK(!ave_way_safe(&w, &c, f->nest, w.at[0]));
}

/* Alone it runs them all. The Makefile runs one of each at once: test_way 1, test_way 2... */
int main(int argc, char **argv)
{
    static void (*const T[])(void) = { test_server_ways, test_legs, test_parts, test_noise, test_wrong_way, test_no_complete_way, test_orbits, test_stopped_on_the_way, test_all_lose_the_radio, test_one_astray, test_two_astray, test_all_astray };
    static const char *const NAME[] = { "server_ways", "legs", "parts", "noise", "wrong_way", "no_complete_way", "orbits", "stopped_on_the_way", "all_lose_the_radio", "one_astray", "two_astray", "all_astray" };
    const int all = (int)(sizeof T / sizeof *T), one = argc > 1 ? atoi(argv[1]) : 0;
    if (one < 0 || one > all) return 2;
    for (int i = 0; i < all; i++) if (!one || one == i + 1) { const int was = fails; T[i](); printf("%s test_%s\n", fails == was ? "ok  " : "FAIL", NAME[i]); }
    DONE();
}
