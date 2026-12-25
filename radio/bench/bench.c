/*
 * Copyright (C) 2026 - Oroneta
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
/* One run of the experiment of RESULTS.md: a port with six Centinelas and a swarm. Prints one JSON line.
 * Same options, same seed: same numbers. */
#include "../src/air.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define MAX_T 12
#define MAXN (AIR_NODES - MAX_T)
#define TOWERS o.towers
#define ORDERS 4096
#define T_STATE 1
#define T_ORDER 0xFF10
#define T_REPLY 0xFF11
#define T_BEACON 0xFF14
#define WARMUP 120000u

static const int six[6][2] = { {350,300}, {1250,250}, {2150,300}, {350,1200}, {1250,1250}, {2150,1200} };
static const int twelve[12][2] = { {310,250}, {940,250}, {1560,250}, {2190,250}, {310,750}, {940,750}, {1560,750}, {2190,750}, {310,1250}, {940,1250}, {1560,1250}, {2190,1250} };

static struct {
    int towers, n, period_ms, hello_s, secs, copies, reply_ms, order_len, every_ms;
    char state;             /* u: to the best tower. b: to everybody, any tower takes it */
    char relay;             /* 0 nobody, t towers, d towers and Plus/Pro, a all */
    char entry;             /* a: all towers have internet. 1: only one, the order crosses the trunk layer */
    bool repeat;            /* Plus and Pro say again on bandada the orders to everybody that they hear on troncal */
    bool other;             /* a tower that has spent its allowance says so at once: another one that hears the drone sends it */
    bool uni_all;           /* an order for one drone is broadcast three times too, instead of reliable */
    char reply;             /* u: to one tower. b: to everybody */
    float loss;
    int busy;               /* the second half has this many times more orders for one drone, and half as many times more for all */
    bool boot;              /* nodes keep the allowance they are born with: the worst hour for the law */
    int restarts;           /* every module restarts this many times in the second half, and forgets the airtime that it spent */
    int kill;               /* tower to switch off in the middle, -1 none */
    unsigned seed;
} o = { 6, 30, 5000, 30, 600, 3, 3000, 27, 10000, 'b', '0', 'a', true, true, false, 'u', 3.f, 1, false, 0, -1, 1 };

/* Airtime of each node every 10 s, for the worst hour of the law: any 60 minutes in a row, counting from power on */
#define SLOTS 1500
static uint32_t (*sample)[AIR_NODES][LAYERS];
static int n_samples;
static double worst_hour(int node, int layer)
{
    uint32_t most = 0;
    for (int i = 0; i < n_samples; i++) {
        uint32_t used = sample[i][node][layer] - (i >= 360 ? sample[i - 360][node][layer] : 0);
        if (used > most) most = used;
    }
    return most / 3600e6 * 100;
}

typedef struct {
    float x, y, tx, ty;
    bool dual;
    uint32_t next_state, seq, last_rx, reply_at, repeat_at;
    int reply_id, repeat_id, replied;
    uint32_t heard;         /* any message from a tower */
    int seen_by;            /* the tower that last heard it */
    uint32_t seen_at[MAX_T];
    bool have[ORDERS];
} drone_t;
static drone_t D[MAXN];

typedef struct { uint32_t at; int dest; bool counted, got, acked; } order_t;   /* dest -1: everybody */
static order_t O[ORDERS];
static int n_orders;
static bool tower_has[MAX_T][ORDERS][4];               /* copy already passed on */
typedef struct { bool used; uint32_t at; int from, layer, id, copy; } later_t;
static later_t Q[1024];

typedef struct { uint32_t *v; int n, cap; } list_t;
static uint32_t next_beacon[MAX_T];
static list_t silence;              /* of the towers, for a drone */
static list_t lat_b, lat_u, lat_s, gaps, gaps_kill;
static uint32_t rng;
static uint32_t st_sent, st_got, st_skipped, reply_sent, reply_got, uni_busy, uni_fail;
static uint32_t t_start, t_kill;

static uint32_t rnd(uint32_t max) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng % max; }
static void add(list_t *l, uint32_t v)
{
    if (l->n == l->cap) l->v = realloc(l->v, sizeof *l->v * (size_t)(l->cap = l->cap ? 2 * l->cap : 1024));
    l->v[l->n++] = v;
}
static int cmp(const void *a, const void *b) { uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b; return (x > y) - (x < y); }
static double pct(list_t *l, double p)
{
    if (!l->n) return -1;
    qsort(l->v, (size_t)l->n, sizeof *l->v, cmp);
    return l->v[(int)(p * (l->n - 1) + 0.5)];
}
static bool counting(void) { return air_now() >= t_start; }

static void later(uint32_t at, int from, int layer, int id, int copy)
{
    for (int i = 0; i < 1024; i++) if (!Q[i].used) { Q[i] = (later_t){ true, at, from, layer, id, copy }; return; }
}

static void say_order(int from, int layer, int id, int copy, int to, bool reliable)
{
    uint8_t b[64] = { (uint8_t)(id >> 8), (uint8_t)id, (uint8_t)copy };
    int r = air_send(from, to, layer, T_ORDER, b, o.order_len, reliable, "");
    if (r < 0 && reliable) uni_busy++;
    if (r == AIR_BUSY && !reliable) later(air_now() + 50, from, layer, id, copy);
}

static void on_message(const air_msg_t *m)
{
    if (m->from < TOWERS && m->to >= TOWERS) {
        drone_t *d = &D[m->to - TOWERS];
        if (d->heard >= t_start) add(&silence, air_now() - d->heard);
        d->heard = air_now();
    }
    if (m->type == T_STATE && m->to < TOWERS) {
        drone_t *d = &D[m->from - TOWERS];
        uint32_t seq = (uint32_t)m->data[0] << 24 | (uint32_t)m->data[1] << 16 | (uint32_t)m->data[2] << 8 | m->data[3];
        bool count = m->data[4];
        d->seen_by = m->to;
        d->seen_at[m->to] = air_now();
        if (seq <= d->seq && d->last_rx) return;        /* another tower already had it */
        d->seq = seq;
        if (count) { st_got++; add(&lat_s, m->latency); }
        if (counting() && d->last_rx >= t_start) {
            add(&gaps, air_now() - d->last_rx);
            if (t_kill && d->last_rx <= t_kill && air_now() >= t_kill) add(&gaps_kill, air_now() - d->last_rx);
        }
        d->last_rx = air_now();
    } else if (m->type == T_ORDER) {
        int id = m->data[0] << 8 | m->data[1], copy = m->data[2];
        if (m->to < TOWERS) {                           /* a tower without internet: pass it on, once per copy */
            if (o.entry != '1' || m->layer != TRONCAL || tower_has[m->to][id][copy]) return;
            tower_has[m->to][id][copy] = true;
            later(air_now() + 20 + rnd(150), m->to, BANDADA, id, copy);
            if (o.relay == '0') later(air_now() + 20 + rnd(600), m->to, TRONCAL, id, copy);
            return;
        }
        drone_t *d = &D[m->to - TOWERS];
        if (d->have[id] || (O[id].dest >= 0 && O[id].dest != m->to)) return;
        d->have[id] = true;
        if (O[id].dest < 0) {
            if (O[id].counted) add(&lat_b, air_now() - O[id].at);
            if (o.reply_ms) { d->reply_at = air_now() + 1 + rnd((uint32_t)o.reply_ms); d->reply_id = id; }
            if (o.repeat && d->dual && m->layer == TRONCAL) { d->repeat_at = air_now() + 100 + rnd(1500); d->repeat_id = id; }
        } else if (O[id].counted) { O[id].got = true; add(&lat_u, air_now() - O[id].at); }
    } else if (m->type == T_REPLY && m->to < TOWERS) {
        drone_t *d = &D[m->from - TOWERS];
        int id = m->data[0] << 8 | m->data[1];
        if (d->replied != id + 1) { d->replied = id + 1; reply_got += counting(); }
    }
}

static void on_done(const air_done_t *e) { if (!e->ok) uni_fail++; }

static int state_msg(uint8_t *b, uint32_t seq, bool count)
{
    memset(b, 0, 40);
    b[0] = (uint8_t)(seq >> 24); b[1] = (uint8_t)(seq >> 16); b[2] = (uint8_t)(seq >> 8); b[3] = (uint8_t)seq; b[4] = count;
    return 40;                                          /* what the full state of Trino takes, more or less */
}

static void drones(uint32_t now)
{
    uint8_t b[64];
    for (int i = 0; i < o.n; i++) {
        drone_t *d = &D[i];
        int me = TOWERS + i;
        if (now >= d->next_state) {
            bool count = counting() && now < t_start + (uint32_t)o.secs * 1000;
            static uint32_t seq = 1;
            d->next_state = now + (uint32_t)o.period_ms * 9 / 10 + rnd((uint32_t)o.period_ms / 5 + 1);
            int to = o.state == 'u' ? air_best_tower(me, BANDADA) : AIR_ALL;
            st_sent += count;
            if ((o.state == 'u' && to < 0) || air_send(me, to, BANDADA, T_STATE, b, state_msg(b, ++seq, count), false, "") < 0) st_skipped += count;
        }
        if (d->reply_at && now >= d->reply_at) {
            int to = o.reply == 'b' ? AIR_ALL : o.state == 'u' ? air_best_tower(me, BANDADA) : d->seen_by;
            d->reply_at = 0;
            b[0] = (uint8_t)(d->reply_id >> 8); b[1] = (uint8_t)d->reply_id;
            if (counting()) reply_sent++;
            if (to >= 0 || o.reply == 'b') air_send(me, to, BANDADA, T_REPLY, b, 9, false, "");
        }
        if (d->repeat_at && now >= d->repeat_at) { d->repeat_at = 0; say_order(me, BANDADA, d->repeat_id, 3, AIR_ALL, false); }
    }
}

static void fly(int step_ms)
{
    for (int i = 0; i < o.n; i++) {
        drone_t *d = &D[i];
        float dx = d->tx - d->x, dy = d->ty - d->y, r = __builtin_sqrtf(dx * dx + dy * dy), v = 10.f * (float)step_ms / 1000.f;
        if (r <= v) { d->tx = (float)rnd(2500); d->ty = (float)rnd(1500); }
        else { d->x += dx / r * v; d->y += dy / r * v; }
        air_move(TOWERS + i, (int)d->x, (int)d->y);
    }
}

static void new_order(uint32_t now, int dest)
{
    if (n_orders == ORDERS) return;
    int id = n_orders++;
    O[id] = (order_t){ .at = now, .dest = dest, .counted = counting() };
    if (dest >= 0 && !o.uni_all) {
        const drone_t *d = &D[dest - TOWERS];
        const uint8_t b[64] = { (uint8_t)(id >> 8), (uint8_t)id };
        int via = d->seen_by;
        bool tried[MAX_T] = { false }, sent = false;
        while (via >= 0 && !sent) {
            tried[via] = true;
            sent = air_on(via) && air_send(via, dest, BANDADA, T_ORDER, b, o.order_len, true, "") >= 0;
            via = -1;
            for (int t = 0; t < TOWERS && o.other; t++)
                if (!tried[t] && d->seen_at[t] && now - d->seen_at[t] < 15000 && (via < 0 || d->seen_at[t] > d->seen_at[via])) via = t;
        }
        uni_busy += !sent;
        return;
    }
    for (int c = 0; c < o.copies; c++) {
        uint32_t at = now + (uint32_t)c * 1000;
        for (int t = 0; t < TOWERS && o.entry == 'a'; t++) if (air_on(t)) later(at + (uint32_t)t * 25, t, BANDADA, id, c);
        if (o.entry == '1') later(at, 0, BANDADA, id, c);
        later(at + 5, 0, TRONCAL, id, c);
        tower_has[0][id][c] = true;
    }
}

int main(int argc, char **argv)
{
    for (int c; (c = getopt(argc, argv, "n:t:p:H:T:c:w:l:e:m:r:i:a:u:q:L:k:s:b:Bo:R:")) != -1;) switch (c) {
        case 'n': o.n = atoi(optarg); break;
        case 't': o.towers = atoi(optarg) == 12 ? 12 : 6; break;
        case 'p': o.period_ms = (int)(atof(optarg) * 1000); break;
        case 'H': o.hello_s = atoi(optarg); break;
        case 'T': o.secs = atoi(optarg); break;
        case 'c': o.copies = atoi(optarg); break;
        case 'w': o.reply_ms = atoi(optarg); break;
        case 'e': o.every_ms = atoi(optarg) * 1000; break;
        case 'm': o.state = *optarg; break;
        case 'r': o.relay = *optarg; break;
        case 'i': o.entry = *optarg; break;
        case 'a': o.repeat = atoi(optarg); break;
        case 'u': o.uni_all = atoi(optarg); break;
        case 'q': o.reply = *optarg; break;
        case 'L': o.loss = (float)atof(optarg); break;
        case 'b': o.busy = atoi(optarg); break;
        case 'o': o.other = atoi(optarg); break;
        case 'B': o.boot = true; break;
        case 'R': o.restarts = atoi(optarg); break;
        case 'k': o.kill = atoi(optarg); break;
        case 's': o.seed = (unsigned)atoi(optarg); break;
        default: fprintf(stderr, "see bench/run.py\n"); return 2;
    }
    if (o.n < 1 || o.n > MAXN || o.copies > 3 || o.busy < 1 || (sample = calloc(SLOTS, sizeof *sample)) == NULL) return 2;
    air_cfg_t c;
    air_default(&c);
    c.seed = o.seed;
    c.hello_ms = (uint32_t)o.hello_s * 1000;
    c.loss[BANDADA] = c.loss[TRONCAL] = o.loss;
    air_reset(&c, &(air_ops_t){ on_message, on_done, NULL });
    rng = o.seed * 7919 + 13;
    for (int i = 0; i < TOWERS; i++) air_add((o.towers == 6 ? six : twelve)[i][0], (o.towers == 6 ? six : twelve)[i][1], AIR_TOWER, 3, o.relay != '0');
    for (int i = 0; i < o.n; i++) {
        drone_t *d = &D[i];
        d->x = (float)rnd(2500); d->y = (float)rnd(1500); d->tx = (float)rnd(2500); d->ty = (float)rnd(1500);
        d->dual = i % 5 == 0;                           /* one in five is a Plus or a Pro */
        d->seen_by = -1;
        d->next_state = 20000 + rnd((uint32_t)o.period_ms);
        air_add((int)d->x, (int)d->y, AIR_DRONE, d->dual ? 3 : 1, o.relay == 'a' || (o.relay == 'd' && d->dual));
    }
    t_start = WARMUP;
    uint32_t end = WARMUP + (uint32_t)o.secs * 1000, next_b = WARMUP + 5000, next_u = WARMUP + 1000;
    uint64_t air0[AIR_NODES] = { 0 }, busy0 = 0, busyT0 = 0;
    uint32_t col0 = 0, heard0 = 0;
    if (o.kill >= 0) t_kill = WARMUP + (uint32_t)o.secs * 500;
    /* A node starts with 6 minutes of its hourly allowance unspent: that would hide a network that cannot last */
    air_step(1);
    for (int i = 0; i < air_count() && !o.boot; i++) air_drain(i);
    for (uint32_t now = air_now(); now < end + 10000; now = air_now()) {
        if (now == t_start || (now > t_start && !busy0)) {
            for (int i = 0; i < air_count(); i++) air0[i] = air_airtime_us(i, BANDADA);
            busy0 = air_layer_stats(BANDADA)->busy_ms; busyT0 = air_layer_stats(TRONCAL)->busy_ms;
            col0 = air_layer_stats(BANDADA)->collisions; heard0 = air_layer_stats(BANDADA)->heard;
        }
        if (now / 10000 > (uint32_t)n_samples && n_samples < SLOTS) {
            for (int i = 0; i < air_count(); i++) for (int l = 0; l < LAYERS; l++) sample[n_samples][i][l] = (uint32_t)air_airtime_us(i, l);
            n_samples++;
        }
        const uint32_t many = now > WARMUP + (uint32_t)o.secs * 500 ? (uint32_t)o.busy : 1;
        if (now % 1000 < 5) fly(1000);
        if (t_kill && now >= t_kill && air_on(o.kill)) air_power(o.kill, false);
        if (o.restarts && now >= WARMUP + (uint32_t)o.secs * 500 && now < end) {
            /* spread over the half: each one at its own time */
            const uint32_t every = (uint32_t)o.secs * 500 / (uint32_t)o.restarts;
            for (int i = 0; i < air_count(); i++)
                if ((now + (uint32_t)i * 7919u) / every != (now - 5 + (uint32_t)i * 7919u) / every && air_on(i)) { air_power(i, false); air_power(i, true); }
        }
        if (now < end) {
            for (int i = 0; i < TOWERS && now > 20000; i++) if (now >= next_beacon[i]) {
                const uint8_t b[6] = { 1 };
                next_beacon[i] = now + 9000 + rnd(2000);
                if (air_on(i)) air_send(i, AIR_ALL, BANDADA, T_BEACON, b, 6, false, "");
            }
            if (now >= next_b) { new_order(now, -1); next_b += (uint32_t)o.every_ms * 3 / (many > 1 ? many / 2 : 1); }
            if (now >= next_u) { new_order(now, TOWERS + (int)rnd((uint32_t)o.n)); next_u += (uint32_t)o.every_ms / many; }
            drones(now);
        }
        for (int i = 0; i < 1024; i++) if (Q[i].used && now >= Q[i].at) {
            later_t q = Q[i];
            Q[i].used = false;
            if (air_on(q.from)) say_order(q.from, q.layer, q.id, q.copy, AIR_ALL, false);
        }
        air_step(5);
    }
    int nb = 0, nu = 0, gu = 0, all = 0;
    for (int i = 0; i < n_orders; i++) {
        if (!O[i].counted) continue;
        if (O[i].dest >= 0) { nu++; gu += O[i].got; continue; }
        int k = 0;
        for (int d = 0; d < o.n; d++) k += D[d].have[i];
        nb++;
        all += k == o.n;
    }
    double span = (double)(air_now() - t_start), air_d = 0, air_t = 0, sum_d = 0;
    for (int i = 0; i < air_count(); i++) {
        double a = (double)(air_airtime_us(i, BANDADA) - air0[i]) / 10 / span;
        if (i < TOWERS) { if (a > air_t) air_t = a; } else { sum_d += a; if (a > air_d) air_d = a; }
    }
    uint32_t col = air_layer_stats(BANDADA)->collisions - col0, heard = air_layer_stats(BANDADA)->heard - heard0;
    int late = 0;
    for (int i = 0; i < gaps.n; i++) late += gaps.v[i] > 15000;
    double hour[2][LAYERS] = { { 0 } };
    for (int i = 0; i < air_count(); i++) for (int l = 0; l < LAYERS; l++) {
        double h = worst_hour(i, l);
        if (h > hour[i < TOWERS][l]) hour[i < TOWERS][l] = h;
    }
    printf("{\"towers\":%d,\"n\":%d,\"period_s\":%g,\"hello_s\":%d,\"state\":\"%c\",\"relay\":\"%c\",\"entry\":\"%c\",\"loss\":%g,\"kill\":%d,\"seed\":%u,\"reply_ms\":%d,\"reply\":\"%c\",\"repeat\":%d,\"uni_all\":%d,\"peers\":%d,\"copies\":%d,"
           "\"state_pct\":%.2f,\"state_skipped\":%u,\"state_p95_ms\":%g,\"gap_p95_s\":%.1f,\"gap_max_s\":%.1f,\"gap_over15_pct\":%.2f,"
           "\"bcast_pct\":%.2f,\"bcast_all_pct\":%.1f,\"bcast_p50\":%g,\"bcast_p95\":%g,\"bcast_max\":%g,"
           "\"uni_pct\":%.2f,\"uni_p50\":%g,\"uni_p95\":%g,\"uni_n\":%d,\"uni_noway\":%u,\"uni_noack\":%u,\"reply_pct\":%.1f,"
           "\"channel_pct\":%.2f,\"troncal_pct\":%.2f,\"collision_pct\":%.1f,\"air_drone_max\":%.3f,\"air_drone_mean\":%.3f,\"air_tower_max\":%.3f,"
           "\"kill_gap_p50_s\":%.1f,\"kill_gap_p95_s\":%.1f,\"kill_gap_max_s\":%.1f,\"silence_p999_s\":%.1f,\"silence_max_s\":%.1f,\"busy\":%d,\"hour_drone_flock_max\":%.3f,\"hour_tower_flock_max\":%.3f,\"hour_drone_backbone_max\":%.3f,\"hour_tower_backbone_max\":%.3f}\n",
           o.towers, o.n, o.period_ms / 1000., o.hello_s, o.state, o.relay, o.entry, (double)o.loss, o.kill, o.seed, o.reply_ms, o.reply, o.repeat, o.uni_all, ARISR_MAX_PEERS, o.copies,
           100. * st_got / (st_sent ? st_sent : 1), st_skipped, pct(&lat_s, .95), pct(&gaps, .95) / 1000, pct(&gaps, 1) / 1000, 100. * late / (gaps.n ? gaps.n : 1),
           100. * lat_b.n / (nb * o.n ? nb * o.n : 1), 100. * all / (nb ? nb : 1), pct(&lat_b, .5), pct(&lat_b, .95), pct(&lat_b, 1),
           100. * gu / (nu ? nu : 1), pct(&lat_u, .5), pct(&lat_u, .95), nu, uni_busy, uni_fail, 100. * reply_got / (reply_sent ? reply_sent : 1),
           100. * (double)(air_layer_stats(BANDADA)->busy_ms - busy0) / span, 100. * (double)(air_layer_stats(TRONCAL)->busy_ms - busyT0) / span,
           100. * col / (col + heard ? col + heard : 1), air_d, sum_d / o.n, air_t,
           pct(&gaps_kill, .5) / 1000, pct(&gaps_kill, .95) / 1000, pct(&gaps_kill, 1) / 1000, pct(&silence, .999) / 1000, pct(&silence, 1) / 1000, o.busy, hour[0][BANDADA], hour[1][BANDADA], hour[0][TRONCAL], hour[1][TRONCAL]);
    return 0;
}
