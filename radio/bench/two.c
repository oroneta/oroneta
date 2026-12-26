/*
 * Copyright (C) 2026 - Oroneta
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
/* Drones with two radios: Mini, Plus and Pro use the backbone when the flock layer does not work for them. The rules are those of
 * firmware/ave, firmware/centinela and the server, written here again in small. Prints one JSON line. Same options, same seed: same numbers. */
#include "../src/air.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { TOWERS = 6, MAXN = AIR_NODES - TOWERS, ORDERS = 4096, WARMUP = 120000, TRIES = 6 };
enum { STATE = 1, REPLY = 0xFF11, ORDER = 0xFF10, BEACON = 0xFF14, FIX = 0xFF16 };
enum { SMALL, MINI, BIG };                               /* Nano and Micro, Mini, Plus and Pro */
static const int at[TOWERS][2] = { {350,300}, {1250,250}, {2150,300}, {350,1200}, {1250,1250}, {2150,1200} };

typedef struct {
    float x, y, tx, ty;
    int   kind, peers;
    bool  two;
    uint32_t near_at, far_at, flock, called, deaf[TOWERS], heard[TOWERS];               /* what the drone knows */
    uint32_t came[12], failed; int came_at;                                             /* its last states by the flock, and the last order that nobody confirmed */
    uint32_t seen[LAYERS][TOWERS], fresh[LAYERS], probe;                                 /* what the server knows */
    bool  was_bad, was_called;
    int   reply_id, reply_net, reply_to;
    uint32_t reply_at;
} drone_t;
typedef struct {
    uint32_t at, next, took;
    int   dest, tries, net;                              /* dest -1: everybody */
    bool  counted, urgent, confirmed, probe, twice, got[MAXN];
} order_t;
static drone_t D[MAXN];
static order_t O[ORDERS];
static int n = 60, n_orders, secs = 1200, every_ms = 5000;
static bool two = true, weak_first;
static uint32_t rng, start, lat[ORDERS], gap[MAXN], tower_flock[TOWERS];
static int n_lat, copies;

/* Landings guided from the ground: a tower sends where the drone is, some times a second. Without receipt: the next one is worth more */
enum { LAND_MS = 30000, FIXES = 200000 };
static int fix_hz, landings = 1, rest_s;
static struct { int k; uint32_t from, next, last; } L[8];
static uint32_t fix_ms[FIXES], fix_gap[FIXES];
static int fix_sent, fix_got, fix_gaps, fix_no;

static uint32_t rnd(uint32_t m) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng % m; }
static int cmp(const void *a, const void *b) { uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b; return (x > y) - (x < y); }
static uint32_t since(uint32_t t) { return t ? air_now() - t : 1u << 30; }

static int nearest(const drone_t *d) { int b = -1; for (int t = 0; t < TOWERS; t++) if (d->heard[t] && since(d->heard[t]) < 40000 && (b < 0 || d->heard[t] > d->heard[b])) b = t; return b; }
static bool flock_bad(const drone_t *d)
{
    const int t = nearest(d);
    return d->two && (since(d->flock) > 25000 || (d->was_called && since(d->called) < 60000) || (t >= 0 && d->deaf[t] && since(d->deaf[t]) < 50000));
}
static int via(const drone_t *d, int net)
{
    int b = -1;
    for (int t = 0; t < TOWERS; t++) if (air_on(t) && d->seen[net][t] && (b < 0 || d->seen[net][t] > d->seen[net][b])) b = t;
    return b;
}
/* Fewer than half of its states in the last minute, or an order that nobody confirmed */
static bool weak(const drone_t *d)
{
    int k = 0;
    for (int i = 0; i < 12; i++) k += since(d->came[i]) < 60000;
    return k < 6 || since(d->failed) < 60000;
}
static void put(uint8_t *b, int id) { b[0] = (uint8_t)(id >> 8); b[1] = (uint8_t)id; }

static bool say(int id, int net)
{
    uint8_t b[27] = { 0 };
    drone_t *d = &D[O[id].dest];
    const int t = via(d, net);
    char s[AIR_TAG];
    put(b, id);
    snprintf(s, sizeof s, "%c%d", net ? 'b' : 'f', id);
    if (t < 0 || (net && !d->two)) return false;
    copies += !O[id].probe;
    return air_send(t, TOWERS + O[id].dest, net, ORDER, b, sizeof b, true, s) >= 0;
}
static void again(order_t *o) { if (D[o->dest].two) o->net = !o->net; o->next = air_now() + 100; }

static void message(const air_msg_t *m)
{
    const uint32_t now = air_now();
    if (m->from < TOWERS && m->to >= TOWERS) {
        const int k = m->to - TOWERS;
        drone_t *d = &D[k];
        if (m->type == FIX) {
            for (int i = 0; i < landings; i++) if (L[i].k == k && fix_got < FIXES) {
                fix_ms[fix_got++] = now - ((uint32_t)m->data[0] << 24 | (uint32_t)m->data[1] << 16 | (uint32_t)m->data[2] << 8 | m->data[3]);
                fix_gap[fix_gaps++] = now - L[i].last;
                L[i].last = now;
            }
            return;
        }
        if (m->layer == BANDADA) d->flock = now;
        d->heard[m->from] = now;
        if (m->type == BEACON) d->deaf[m->from] = m->data[5] & 2 ? now : 0;
        if (m->type != ORDER) return;
        const int id = m->data[0] << 8 | m->data[1];
        order_t *o = &O[id];
        if (o->dest >= 0 && o->dest != k) return;
        if (o->got[k]) { o->twice = true; return; }
        o->got[k] = true;
        d->reply_id = id;
        if (o->dest < 0) { d->reply_at = now + 1 + rnd(3000); d->reply_to = AIR_ALL; d->reply_net = flock_bad(d); }
        else {
            if (m->layer == TRONCAL) { d->called = now; d->was_called = true; }
            o->took = now - o->at;
            d->reply_at = now + 1; d->reply_to = m->from; d->reply_net = m->layer;
        }
    } else if (m->from >= TOWERS && m->to < TOWERS) {
        const int k = m->from - TOWERS;
        drone_t *d = &D[k];
        const uint32_t last = d->fresh[0] > d->fresh[1] ? d->fresh[0] : d->fresh[1];
        if (m->type != STATE) return;
        if (m->layer == BANDADA) tower_flock[m->to] = now;
        if (start && now >= start) { const uint32_t g = now - (last > start ? last : start); if (g > gap[k]) gap[k] = g; }
        if (m->layer == BANDADA && since(d->fresh[BANDADA]) > 2000) { d->came[d->came_at] = now; d->came_at = (d->came_at + 1) % 12; }     /* not the copies of other towers */
        d->seen[m->layer][m->to] = now;
        d->fresh[m->layer] = now;
    }
}
static void done(const air_done_t *e)
{
    if (e->from >= TOWERS) {                             /* a reply that nobody confirmed: once by the other radio */
        uint8_t b[9] = { 0 };
        if (e->ok || *e->tag != 'r' || e->to < 0 || !D[e->from - TOWERS].two) return;
        put(b, atoi(e->tag + 1));
        air_send(e->from, e->to, !e->layer, REPLY, b, 9, true, "t");
        return;
    }
    if (*e->tag != 'f' && *e->tag != 'b') return;
    order_t *o = &O[atoi(e->tag + 1)];
    if (!e->ok && *e->tag == 'f') D[o->dest].failed = air_now();
    if (e->ok) o->confirmed = true;
    else if (!o->confirmed && !o->next && !o->probe) again(o);
}
static void order(int dest, bool urgent, bool probe)
{
    if (n_orders == ORDERS) return;
    order_t *o = &O[n_orders];
    *o = (order_t){ .at = air_now(), .next = air_now(), .dest = dest, .urgent = urgent, .probe = probe, .counted = start && air_now() >= start };
    if (probe) { o->next = 0; say(n_orders, TRONCAL); }
    else if (dest >= 0) o->net = D[dest].two && (since(D[dest].fresh[BANDADA]) > 30000 || (weak_first && weak(&D[dest]))) && since(D[dest].fresh[TRONCAL]) < 660000;
    n_orders++;
}

int main(int argc, char **argv)
{
    int jam = 0, kill = -1, hello = 60;
    float loss = 3;
    unsigned seed = 1;
    for (int c; (c = getopt(argc, argv, "n:T:s:d:j:k:L:e:H:w:g:G:P:")) != -1;) switch (c) {
        case 'n': n = atoi(optarg); break;
        case 'T': secs = atoi(optarg); break;
        case 's': seed = (unsigned)atoi(optarg); break;
        case 'd': two = atoi(optarg); break;             /* 0: Mini has one radio, and the backbone is only for orders to all */
        case 'j': jam = atoi(optarg); break;             /* bit 0 the flock is jammed, bit 1 the backbone */
        case 'k': kill = atoi(optarg); break;
        case 'L': loss = (float)atof(optarg); break;
        case 'e': every_ms = atoi(optarg) * 1000; break;
        case 'g': fix_hz = atoi(optarg); break;          /* corrections a second to a drone that lands */
        case 'G': landings = atoi(optarg); break;        /* landings at the same time, all by the same tower */
        case 'P': rest_s = atoi(optarg); break;          /* seconds without landings between one and the next */
        case 'w': weak_first = atoi(optarg); break;      /* the backbone first for a drone whose flock is weak */
        case 'H': hello = atoi(optarg); break;
        default: fprintf(stderr, "see bench/run.py\n"); return 2;
    }
    if (n < 8 || n > MAXN || landings < 1 || landings > 8) return 2;
    air_cfg_t q;
    air_default(&q);
    q.seed = seed; q.loss[0] = q.loss[1] = loss; q.hello_ms = (uint32_t)hello * 1000;
    air_reset(&q, &(air_ops_t){ message, done, NULL });
    rng = seed * 7919 + 13;
    for (int i = 0; i < TOWERS; i++) air_add(at[i][0], at[i][1], AIR_TOWER, 3, false);
    for (int i = 0; i < n; i++) {
        drone_t *d = &D[i];
        const int k = i % 18;                            /* the port of the demo: 7 small, 5 Mini, 6 Plus and Pro */
        d->kind = k < 6 ? BIG : k < 11 ? MINI : SMALL;
        d->two = two && d->kind != SMALL;
        d->x = (float)rnd(2500); d->y = (float)rnd(1500); d->tx = (float)rnd(2500); d->ty = (float)rnd(1500);
        d->near_at = 20000 + rnd(5000); d->far_at = 20000 + rnd(60000); d->flock = 1;
        air_add((int)d->x, (int)d->y, AIR_DRONE, d->kind == BIG || d->two ? 3 : 1, false);
    }
    const uint32_t mid = WARMUP + (uint32_t)secs * 500, end = WARMUP + (uint32_t)secs * 1000;
    uint32_t next_one = WARMUP + 1000, next_all = WARMUP + 5000, bt[TOWERS] = { 0 }, bf[TOWERS] = { 0 }, move = 0, look = 0;
    static struct { uint32_t at; int id, net, from; } Q[ORDERS];
    int nq = 0, copies0 = 0;
    static uint64_t used[AIR_NODES][LAYERS];
    uint64_t busy[LAYERS] = { 0 };
    air_step(1);
    for (int i = 0; i < air_count(); i++) air_drain(i);
    for (uint32_t now = air_now(); now < end + 30000; now = air_now()) {
        if (!start && now >= mid) {                       /* the trouble begins, and with it what is counted */
            start = now;
            copies0 = copies;
            for (int l = 0; l < LAYERS; l++) { busy[l] = air_layer_stats(l)->busy_ms; if (jam >> l & 1) air_jam(l, 60); }
            for (int i = 0; i < air_count(); i++) for (int l = 0; l < LAYERS; l++) used[i][l] = air_airtime_us(i, l);
            if (kill >= 0) air_power(kill, false);
        }
        if (now >= move) {
            move = now + 1000;
            for (int i = 0; i < n; i++) {
                drone_t *d = &D[i];
                bool down = false;
                for (int l = 0; fix_hz && start && l < landings; l++) down |= L[l].from && L[l].k == i;
                if (down) { d->x = 700; d->y = 500; air_move(TOWERS + i, 700, 500); continue; }        /* its nest, 400 m from the first tower */
                const float dx = d->tx - d->x, dy = d->ty - d->y, r = __builtin_sqrtf(dx * dx + dy * dy);
                if (r <= 10) { d->tx = (float)rnd(2500); d->ty = (float)rnd(1500); } else { d->x += dx / r * 10; d->y += dy / r * 10; }
                air_move(TOWERS + i, (int)d->x, (int)d->y);
            }
        }
        if (now >= look) {                                 /* PEERS: how many it hears on the backbone */
            look = now + 30000;
            const float range = (float)air_range_m(TRONCAL);
            for (int i = 0; i < n; i++) {
                D[i].peers = TOWERS;
                for (int k = 0; k < n; k++) { const float ex = D[k].x - D[i].x, ey = D[k].y - D[i].y; D[i].peers += k != i && air_has(TOWERS + k, TRONCAL) && ex * ex + ey * ey < range * range; }
            }
        }
        for (int t = 0; t < TOWERS; t++) if (now > 20000 && air_on(t)) {
            const uint8_t b[6] = { 1, 0, 0, 0, 0, (uint8_t)(1 | (since(tower_flock[t]) > 30000 && now > 60000) << 1) };
            if (now >= bt[t]) { bt[t] = now + 9000 + rnd(2000); air_send(t, AIR_ALL, BANDADA, BEACON, b, 6, false, ""); }
            if (now >= bf[t]) { bf[t] = now + 18000 + rnd(4000); air_send(t, AIR_ALL, TRONCAL, BEACON, b, 6, false, ""); }
        }
        for (int l = 0; fix_hz && start && now < end && l < landings; l++) {
            if (L[l].from && now - L[l].from > LAND_MS && L[l].k >= 0) { fix_gap[fix_gaps++] = now - L[l].last; L[l].k = -1; }
            if (L[l].from && now - L[l].from > LAND_MS && now - L[l].from <= LAND_MS + (uint32_t)rest_s * 1000) continue;
            if (!L[l].from || L[l].k < 0) {
                do L[l].k = (int)rnd((uint32_t)n); while (D[L[l].k].kind == BIG);
                L[l].from = L[l].next = now; L[l].last = now;
            }
            if (now < L[l].next) continue;
            uint8_t b[14] = { (uint8_t)(now >> 24), (uint8_t)(now >> 16), (uint8_t)(now >> 8), (uint8_t)now };
            L[l].next += 1000 / (uint32_t)fix_hz;
            fix_sent++;
            if (air_send(0, TOWERS + L[l].k, BANDADA, FIX, b, sizeof b, false, "g") < 0) fix_no++;
        }
        for (int i = 0; i < n; i++) {
            drone_t *d = &D[i];
            const uint8_t b[40] = { 0 };
            const bool bad = now > 60000 && flock_bad(d);
            if (now >= d->near_at) { d->near_at = now + 4500 + rnd(1001); air_send(TOWERS + i, AIR_ALL, BANDADA, STATE, b, 40, false, ""); }
            if (bad != d->was_bad) { d->was_bad = bad; const uint32_t soon = now + rnd(5000); if (!bad) d->far_at = now + 150000 + rnd(300000); else if (d->far_at > soon) d->far_at = soon; }
            if (d->two && now >= d->far_at) {
                const uint32_t many = (uint32_t)d->peers * 700, p = !bad ? 300000 : many > 20000 ? many : 20000;
                d->far_at = now + p * 9 / 10 + rnd(p / 5);
                air_send(TOWERS + i, AIR_ALL, TRONCAL, STATE, b, 40, false, "");
            }
            if (d->reply_at && now >= d->reply_at) {
                uint8_t r[9] = { 0 };
                char tag[AIR_TAG];
                d->reply_at = 0;
                put(r, d->reply_id);
                snprintf(tag, sizeof tag, "r%d", d->reply_id);
                air_send(TOWERS + i, d->reply_to, d->reply_net, REPLY, r, 9, d->reply_to != AIR_ALL, tag);
            }
            /* the server calls one that the flock does not bring */
            if (d->two && now > WARMUP && since(d->fresh[BANDADA]) > 30000 && since(d->probe) > 50000) { d->probe = now; order(i, false, true); }
        }
        if (now < end) {
            if (now >= next_one) { int k; do k = (int)rnd((uint32_t)n); while (D[k].kind != MINI); next_one += (uint32_t)every_ms; order(k, rnd(5) == 0, false); }
            if (now >= next_all) {
                next_all += 30000;
                order(-1, false, false);
                for (int c = 0; c < 3; c++) for (int t = 0; t <= TOWERS && nq < ORDERS; t++) { Q[nq].at = now + (uint32_t)(c * 1000 + t * 25); Q[nq].id = n_orders - 1; Q[nq].net = t == TOWERS ? TRONCAL : BANDADA; Q[nq++].from = t % TOWERS; }
            }
        }
        for (int i = 0; i < nq; i++) if (now >= Q[i].at) {
            uint8_t b[27] = { 0 };
            put(b, Q[i].id);
            if (air_on(Q[i].from)) air_send(Q[i].from, AIR_ALL, Q[i].net, ORDER, b, sizeof b, false, "");
            Q[i--] = Q[--nq];
        }
        for (int i = n_orders > 200 ? n_orders - 200 : 0; i < n_orders; i++) {
            order_t *o = &O[i];
            if (o->dest < 0 || o->confirmed || !o->next || now < o->next) continue;
            o->next = 0;
            if (o->tries++ >= TRIES || now - o->at > 60000) continue;
            const bool both = o->urgent && o->tries == 1 && D[o->dest].two, a = say(i, o->net), b = both && say(i, !o->net);
            if (!a && !b) again(o);
        }
        air_step(5);
    }
    int one = 0, got = 0, all[3] = { 0 }, all_got[3] = { 0 }, dup = 0;
    for (int i = 0; i < n_orders; i++) {
        const order_t *o = &O[i];
        if (!o->counted || o->probe) continue;
        if (o->dest >= 0) { one++; dup += o->twice; if (o->got[o->dest]) { got++; lat[n_lat++] = o->took; } }
        else for (int k = 0; k < n; k++) { all[D[k].kind]++; all_got[D[k].kind] += o->got[k]; }
    }
    qsort(lat, (size_t)n_lat, sizeof *lat, cmp);
    const double span = (double)(air_now() - start);
    double most[2][LAYERS] = { { 0 } }, worst[3] = { 0 };
    for (int i = 0; i < air_count(); i++) for (int l = 0; l < LAYERS; l++) { const double a = (double)(air_airtime_us(i, l) - used[i][l]) / 10 / span; if (a > most[i < TOWERS][l]) most[i < TOWERS][l] = a; }
    for (int k = 0; k < n; k++) {
        const uint32_t last = D[k].fresh[0] > D[k].fresh[1] ? D[k].fresh[0] : D[k].fresh[1], from = last > start ? last : start, g = end > from && end - from > gap[k] ? end - from : gap[k];
        if (g / 1000. > worst[D[k].kind]) worst[D[k].kind] = g / 1000.;
    }
    printf("{\"n\":%d,\"one_n\":%d,\"one_pct\":%.2f,\"one_p50\":%g,\"one_p95\":%g,\"copies\":%.2f,\"dup_pct\":%.1f,\"all_small\":%.2f,\"all_mini\":%.2f,\"all_big\":%.2f,"
           "\"gap_small_max\":%.0f,\"gap_mini_max\":%.0f,\"gap_big_max\":%.0f,\"flock_pct\":%.1f,\"backbone_pct\":%.1f,\"air_drone_max\":%.2f,\"air_tower_max\":%.2f,\"far_drone_max\":%.2f,\"far_tower_max\":%.2f}\n",
           n, one, 100. * got / (one ? one : 1), n_lat ? lat[n_lat / 2] : -1., n_lat ? lat[(int)(.95 * (n_lat - 1))] : -1., (double)(copies - copies0) / (one ? one : 1), 100. * dup / (one ? one : 1),
           100. * all_got[0] / (all[0] ? all[0] : 1), 100. * all_got[1] / (all[1] ? all[1] : 1), 100. * all_got[2] / (all[2] ? all[2] : 1), worst[0], worst[1], worst[2],
           100. * (double)(air_layer_stats(0)->busy_ms - busy[0]) / span, 100. * (double)(air_layer_stats(1)->busy_ms - busy[1]) / span, most[0][0], most[1][0], most[0][1], most[1][1]);
    if (fix_hz) {
        qsort(fix_ms, (size_t)fix_got, sizeof *fix_ms, cmp);
        qsort(fix_gap, (size_t)fix_gaps, sizeof *fix_gap, cmp);
        if (fix_got) printf("{\"hz\":%d,\"landings\":%d,\"sent\":%d,\"refused\":%d,\"arrive_pct\":%.1f,\"ms_p50\":%u,\"ms_p95\":%u,\"ms_max\":%u,\"gap_p99\":%u,\"gap_max\":%u,\"tower0_pct\":%.2f}\n", fix_hz, landings, fix_sent, fix_no, 100. * fix_got / fix_sent,
               fix_ms[fix_got / 2], fix_ms[(int)(.95 * (fix_got - 1))], fix_ms[fix_got - 1], fix_gap[(int)(.99 * (fix_gaps - 1))], fix_gap[fix_gaps - 1], (double)(air_airtime_us(0, 0) - used[0][0]) / 10 / span);
    }
    return 0;
}
