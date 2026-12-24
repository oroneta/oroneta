/* SPDX-License-Identifier: MIT */
#include "ave.h"
#include <math.h>

#define M_PER_E7 0.0111319f                 /* metres in 1e-7 degrees of latitude */
#define SPAN_MAX 20000000                   /* 2 degrees: so that the products below fit in 64 bits */

static float cos_lat(int32_t lat) { return cosf((float)lat * 1.7453293e-9f); }

float ave_distance(ave_place_t a, ave_place_t b)
{
    float n = (float)((int64_t)b.lat - a.lat) * M_PER_E7, e = (float)((int64_t)b.lon - a.lon) * M_PER_E7 * cos_lat(a.lat);
    return sqrtf(n * n + e * e);
}

ave_place_t ave_offset(ave_place_t p, float north_m, float east_m)
{
    p.lat += (int32_t)(north_m / M_PER_E7);
    p.lon += (int32_t)(east_m / (M_PER_E7 * cos_lat(p.lat)));
    return p;
}

float ave_off(ave_place_t a, ave_place_t b, ave_place_t p, float *along)
{
    float k = M_PER_E7 * cos_lat(a.lat);
    float bx = (float)((int64_t)b.lon - a.lon) * k, by = (float)((int64_t)b.lat - a.lat) * M_PER_E7, px = (float)((int64_t)p.lon - a.lon) * k, py = (float)((int64_t)p.lat - a.lat) * M_PER_E7;
    float l = sqrtf(bx * bx + by * by), t = l > 0 ? (px * bx + py * by) / l : 0;
    if (along) *along = t;
    t = t < 0 ? 0 : t > l ? l : t;
    float dx = px - (l > 0 ? bx * t / l : 0), dy = py - (l > 0 ? by * t / l : 0);
    return sqrtf(dx * dx + dy * dy);
}

/* > 0 if c is to the left of a->b. Exact */
static int64_t side(ave_place_t a, ave_place_t b, ave_place_t c)
{
    return ((int64_t)b.lon - a.lon) * ((int64_t)c.lat - a.lat) - ((int64_t)b.lat - a.lat) * ((int64_t)c.lon - a.lon);
}
static int sign(int64_t v) { return (v > 0) - (v < 0); }
static bool between(int32_t a, int32_t b, int32_t x) { return a < b ? a <= x && x <= b : b <= x && x <= a; }
static bool apart(int32_t a, int32_t b, int32_t c, int32_t d) { return (a > c && a > d && b > c && b > d) || (a < c && a < d && b < c && b < d); }
static bool cross(ave_place_t a, ave_place_t b, ave_place_t c, ave_place_t d)       /* touching counts */
{
    if (apart(a.lat, b.lat, c.lat, d.lat) || apart(a.lon, b.lon, c.lon, d.lon)) return false;       /* most of them, and quick */
    int s1 = sign(side(a, b, c)), s2 = sign(side(a, b, d)), s3 = sign(side(c, d, a)), s4 = sign(side(c, d, b));
    if (s1 != s2 && s3 != s4) return true;
    return (!s1 && between(a.lat, b.lat, c.lat) && between(a.lon, b.lon, c.lon)) || (!s2 && between(a.lat, b.lat, d.lat) && between(a.lon, b.lon, d.lon)) ||
           (!s3 && between(c.lat, d.lat, a.lat) && between(c.lon, d.lon, a.lon)) || (!s4 && between(c.lat, d.lat, b.lat) && between(c.lon, d.lon, b.lon));
}

bool ave_fence_ok(const ave_place_t *f, int n)
{
    if (n < 3) return false;
    int64_t area = 0;
    for (int i = 0; i < n; i++) {
        if (f[i].lat < -890000000 || f[i].lat > 890000000 || f[i].lon < -1800000000 || f[i].lon > 1800000000) return false;
        int64_t dlat = (int64_t)f[i].lat - f[0].lat, dlon = (int64_t)f[i].lon - f[0].lon;
        if (dlat > SPAN_MAX || dlat < -SPAN_MAX || dlon > SPAN_MAX || dlon < -SPAN_MAX) return false;
        if (i > 1) area += side(f[0], f[i - 1], f[i]);
        for (int k = i + 2; k < n; k++)                                 /* sides that are not neighbours must not touch */
            if ((k + 1) % n != i && cross(f[i], f[(i + 1) % n], f[k], f[(k + 1) % n])) return false;
    }
    return area != 0;
}

bool ave_inside(const ave_place_t *f, int n, ave_place_t p)
{
    bool in = false;
    if (n < 3) return false;
    int64_t dlat = (int64_t)p.lat - f[0].lat, dlon = (int64_t)p.lon - f[0].lon;
    if (dlat > 2 * SPAN_MAX || dlat < -2 * SPAN_MAX || dlon > 2 * SPAN_MAX || dlon < -2 * SPAN_MAX) return false;
    for (int i = 0, j = n - 1; i < n; j = i++) {
        if ((f[i].lat > p.lat) == (f[j].lat > p.lat)) continue;
        int64_t s = side(f[j], f[i], p);
        if (f[i].lat > f[j].lat ? s > 0 : s < 0) in = !in;              /* the side is to the right of p */
    }
    return in;
}

bool ave_leg_inside(const ave_place_t *f, int n, ave_place_t a, ave_place_t b)
{
    if (!ave_inside(f, n, a) || !ave_inside(f, n, b)) return false;
    for (int i = 0; i < n; i++) if (cross(a, b, f[i], f[(i + 1) % n])) return false;
    return true;
}

/* ---- no-fly zones and the way home ---- */

#define CLEAR_M 2.0f                        /* a corner is passed at this distance from the zone, which already has its margin */

static const ave_place_t *zone(const ave_cfg_t *c, int z, int *n)
{
    int from = z ? c->no_fly_end[z - 1] : 0;
    *n = c->no_fly_end[z] - from;
    return c->no_fly + from;
}

bool ave_no_fly_ok(const ave_cfg_t *c)
{
    if (c->n_no_fly > AVE_NO_FLY || (c->n_no_fly && !c->no_fly_version)) return false;
    for (int z = 0; z < c->n_no_fly; z++) {
        int n;
        if (c->no_fly_end[z] > AVE_NO_FLY_POINTS || (z && c->no_fly_end[z] < c->no_fly_end[z - 1])) return false;
        const ave_place_t *f = zone(c, z, &n);
        if (!ave_fence_ok(f, n)) return false;
    }
    return true;
}

/* The zones where p is, one bit each */
static uint32_t zones_at(const ave_cfg_t *c, ave_place_t p)
{
    uint32_t in = 0;
    for (int z = 0, n; z < c->n_no_fly; z++) { const ave_place_t *f = zone(c, z, &n); if (ave_inside(f, n, p)) in |= 1u << z; }
    return in;
}
bool ave_no_fly(const ave_cfg_t *c, ave_place_t p) { return zones_at(c, p) != 0; }

static bool misses(const ave_cfg_t *c, ave_place_t a, ave_place_t b, uint32_t except)
{
    for (int z = 0, n; z < c->n_no_fly; z++) {
        const ave_place_t *f = zone(c, z, &n);
        if (except >> z & 1) continue;
        for (int i = 0; i < n; i++) if (cross(a, b, f[i], f[(i + 1) % n])) return false;
        if (ave_inside(f, n, a)) return false;
    }
    return true;
}
bool ave_leg_free(const ave_cfg_t *c, ave_place_t a, ave_place_t b) { return ave_leg_inside(c->fence, c->n_fence, a, b) && misses(c, a, b, 0); }

/* The points where a shortest way can turn: the corners of a zone that stick out, and those of the fence that stick in */
static void corners(ave_ways_t *w, const ave_cfg_t *c, const ave_place_t *f, int n, bool fence)
{
    int64_t area = 0;
    for (int i = 2; i < n; i++) area += side(f[0], f[i - 1], f[i]);
    for (int i = 0; i < n; i++) {
        ave_place_t p = f[(i + n - 1) % n], v = f[i], q = f[(i + 1) % n];
        float k = M_PER_E7 * cos_lat(v.lat);
        float x1 = (float)(v.lon - p.lon) * k, y1 = (float)(v.lat - p.lat) * M_PER_E7, x2 = (float)(q.lon - v.lon) * k, y2 = (float)(q.lat - v.lat) * M_PER_E7;
        float l1 = sqrtf(x1 * x1 + y1 * y1), l2 = sqrtf(x2 * x2 + y2 * y2);
        if (l1 < 0.01f || l2 < 0.01f) continue;
        bool turns_as_area = sign(side(p, v, q)) == sign(area);
        if (!side(p, v, q) || turns_as_area == fence) continue;
        float out = (area > 0) == !fence ? 1.f : -1.f;                  /* the flyable side */
        float nx1 = out * y1 / l1, ny1 = -out * x1 / l1, nx2 = out * y2 / l2, ny2 = -out * x2 / l2;
        float m = 1.f + nx1 * nx2 + ny1 * ny2;
        m = CLEAR_M / (m < 0.2f ? 0.2f : m);
        ave_place_t at = ave_offset(v, m * (ny1 + ny2), m * (nx1 + nx2));
        if (w->n < AVE_CORNERS && ave_leg_free(c, at, at)) w->at[w->n++] = at;
    }
}

/* Dijkstra from home. Each pair of corners is looked at once at most */
static void plan(ave_ways_t *w, const ave_cfg_t *c, ave_place_t home)
{
    bool done[AVE_CORNERS] = { false };
    int n;
    w->n = 1;
    w->at[0] = home;
    for (int z = 0; z < c->n_no_fly; z++) { const ave_place_t *f = zone(c, z, &n); corners(w, c, f, n, false); }
    corners(w, c, c->fence, c->n_fence, true);
    for (int i = 0; i < w->n; i++) { w->metres[i] = INFINITY; w->next[i] = 0; }
    w->metres[0] = 0;
    for (;;) {
        int k = -1;
        for (int i = 0; i < w->n; i++) if (!done[i] && w->metres[i] < INFINITY && (k < 0 || w->metres[i] < w->metres[k])) k = i;
        if (k < 0) break;
        done[k] = true;
        for (int i = 0; i < w->n; i++) {
            if (done[i]) continue;
            float d = w->metres[k] + ave_distance(w->at[k], w->at[i]);
            if (d < w->metres[i] && ave_leg_free(c, w->at[k], w->at[i])) { w->metres[i] = d; w->next[i] = (uint8_t)k; }
        }
    }
    w->ready = true;
}

float ave_way_home(ave_ways_t *w, const ave_cfg_t *c, ave_place_t home, ave_place_t from, ave_place_t *next)
{
    if (!w->ready || w->at[0].lat != home.lat || w->at[0].lon != home.lon) plan(w, c, home);
    uint32_t in = zones_at(c, from);
    bool out = !ave_inside(c->fence, c->n_fence, from);
    float best = INFINITY;
    int k = -1;
    for (int i = 0; i < w->n; i++) {
        float d = ave_distance(from, w->at[i]);
        if (!(w->metres[i] < INFINITY)) continue;
        float price = in || out ? 10.f * d + w->metres[i] : d + w->metres[i];           /* where it must not be: out of there before anything else */
        if (price < best && (out || ave_leg_inside(c->fence, c->n_fence, from, w->at[i])) && misses(c, from, w->at[i], in)) { best = price; k = i; }
    }
    if (k < 0) return -1;
    float left = ave_distance(from, w->at[k]) + w->metres[k];
    if (!in && !out && ave_distance(from, w->at[k]) < 1.f && ave_leg_free(c, from, w->at[w->next[k]])) k = w->next[k];       /* already at that corner: the next one */
    if (next) *next = w->at[k];
    return left;
}
