/* SPDX-License-Identifier: MIT */
/**
 * The way home that the server reserved for this drone. Ave does not work it out: another way, even a good one, may belong to another drone.
 * All it chooses is by which end of its leg it goes, and both are reserved.
 */
#include "ave.h"
#include <math.h>
#include <string.h>

#define HERE_M   10.f                       /* the drone and its nest are where the way says */
#define SAME_M   2.f                        /* two places that are the same corner */
#define AT_M     3.f                        /* the corner is reached */
#define LEFT_M   8.f                        /* it is not on this leg any more */
#define CUT_M    15.f                       /* how far from a corner it can be when it cuts it */
#define OFF_M    25.f                       /* farther than this from its leg it is not on the way: a pilot took it, or the wind */

/* The numbers of the parts are not enough: after a restart, the server may use an id again. The CRC of the whole tells old from new */
void ave_way_part(ave_way_t *w, const trino_home_t *h)
{
    if (w->id != h->id || w->crc != h->crc || w->parts != h->parts || w->corners != h->corners || w->loop != h->loop || w->base.lat != h->lat_e7 || w->base.lon != h->lon_e7) {
        memset(w, 0, sizeof *w);
        w->id = h->id;
        w->crc = h->crc;
        w->parts = h->parts;
        w->corners = h->corners;
        w->loop = h->loop;
        w->base = (ave_place_t){ h->lat_e7, h->lon_e7 };
    }
    if (w->n) return;                                                   /* complete: a copy changes nothing */
    const int first = h->part * (int)TRINO_HOME_NODES;
    for (int i = 0; i < h->n; i++) {
        w->at[first + i] = (ave_place_t){ h->nodes[i].lat_e7, h->nodes[i].lon_e7 };
        w->next[first + i] = h->nodes[i].next;
    }
    w->got |= (uint8_t)(1u << h->part);
    if (h->part + 1 == h->parts) w->last = h->n;
    if (w->got != (uint8_t)((1u << w->parts) - 1u)) return;

    const int n = (w->parts - 1) * (int)TRINO_HOME_NODES + w->last;
    trino_home_t one = { .corners = w->corners, .loop = w->loop, .n = 1, .lat_e7 = w->base.lat, .lon_e7 = w->base.lon };
    uint16_t crc = trino_home_crc(0xFFFF, &one, false);
    for (int i = 0; i < n; i++) { one.nodes[0] = (trino_node_t){ w->at[i].lat, w->at[i].lon, w->next[i] }; crc = trino_home_crc(crc, &one, true); }
    bool ok = w->corners <= n && crc == w->crc;
    for (int i = 0; i < n && ok; i++) {
        float m = 0;
        for (int k = i, steps = 0; ok && w->next[k] != TRINO_NEST; k = w->next[k]) {
            ok = w->next[k] < n && ++steps < n;                         /* more steps than nodes: it goes round for ever */
            if (!ok) break;
            m += ave_distance(w->at[k], w->at[w->next[k]]);
        }
        w->metres[i] = m;
    }
    if (ok) w->n = (uint8_t)n; else memset(w, 0, sizeof *w);
}

bool ave_way_safe(const ave_way_t *w, const ave_cfg_t *c, ave_place_t home, ave_place_t from)
{
    if (!w->n || ave_distance(w->at[0], from) > HERE_M || !ave_leg_free(c, from, w->at[0])) return false;
    for (int i = 0; i < w->n; i++) {
        bool nest = w->next[i] == TRINO_NEST;
        if (nest && ave_distance(w->at[i], home) > HERE_M) return false;
        if (!ave_leg_free(c, w->at[i], nest ? home : w->at[w->next[i]])) return false;
        if (i + 1 < w->corners && !ave_leg_free(c, w->at[i], w->at[i + 1])) return false;
    }
    return true;
}

/* From corner k, along the corners, to the one at p. -1 if it is not there, or if the corners on the way leave the straight line that the drone will fly */
static int reach(const ave_way_t *w, int k, ave_place_t p)
{
    const ave_place_t from = w->at[k];
    int to = k;
    while (to < w->corners && ave_distance(w->at[to], p) > SAME_M) to++;
    if (to == w->corners) return -1;
    float before = 0, along;
    for (int i = k + 1; i < to; i++) {
        if (ave_off(from, p, w->at[i], &along) > SAME_M || along < before) return -1;
        before = along;
    }
    return to;
}

bool ave_way_covers(const ave_way_t *w, const ave_place_t *p, int n, bool repeats)
{
    int k = 0, first = 0;
    for (int i = 0; i < n; i++) {
        if ((k = reach(w, k, p[i])) < 0) return false;
        if (!i) first = k;
    }
    if (repeats && n > 1) {                                             /* and back to where it began */
        if (k + 1 >= w->corners) return false;
        int rest = w->corners - 1;
        float before = 0, along;
        for (int i = k + 1; i < rest; i++) {
            if (ave_off(w->at[k], p[0], w->at[i], &along) > SAME_M || along < before) return false;
            before = along;
        }
        return w->loop == first && ave_distance(w->at[rest], p[0]) <= SAME_M;
    }
    return w->loop == TRINO_NO_LOOP && ave_distance(w->at[w->corners - 1], p[n - 1]) <= SAME_M && k + 2 >= w->corners;
}

static int leg_after(const ave_way_t *w, int leg) { return leg + 2 < w->corners ? leg + 1 : w->loop != TRINO_NO_LOOP ? w->loop : -1; }

uint8_t ave_way_leg(const ave_way_t *w, uint8_t leg, ave_place_t p)
{
    for (int tries = 0; tries < w->corners; tries++) {
        float along, len = ave_distance(w->at[leg], w->at[leg + 1]), off = ave_off(w->at[leg], w->at[leg + 1], p, &along), past = 0;
        int next = leg_after(w, leg), to = along >= len - AT_M ? next : -1;
        if (next < 0) return leg;
        /* Or it cuts the corner and is already closer to a leg after it. More than one, because two corners can be together.
         * Only near the corner: the server frees a leg when it hears the drone in a later one */
        for (int k = next, n = 0; to < 0 && along > len - CUT_M && k >= 0 && past < CUT_M && n < w->corners; k = leg_after(w, k), n++) {
            if (ave_off(w->at[k], w->at[k + 1], p, NULL) < off - 1.f) to = k;
            past += ave_distance(w->at[k], w->at[k + 1]);
        }
        /* It turned round before the corner, on a way out and back by the same line, or a gust: the first leg after it that fits. The same rule as Lease.progress in the server */
        for (int k = next, n = 0; to < 0 && off > LEFT_M && k >= 0 && n < w->corners; k = leg_after(w, k), n++) if (ave_off(w->at[k], w->at[k + 1], p, NULL) < LEFT_M) to = k;
        if (to < 0) return leg;
        leg = (uint8_t)to;
    }
    return leg;
}

int ave_way_corner(const ave_way_t *w, uint8_t leg, ave_place_t p)
{
    if (!w->n || ave_off(w->at[leg], w->at[leg + 1], p, NULL) > OFF_M) return -1;
    float a = ave_distance(p, w->at[leg]) + w->metres[leg], b = ave_distance(p, w->at[leg + 1]) + w->metres[leg + 1];
    return b < a ? leg + 1 : leg;
}
