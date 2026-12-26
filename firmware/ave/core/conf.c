/* SPDX-License-Identifier: MIT */
/* The configuration of a drone, as text: the same file for the computer, the simulator and the board. */
#include "ave.h"
#include <string.h>

static const char *blank(const char *p) { while (*p == ' ' || *p == '\t' || *p == '\r') p++; return p; }

/* A number with up to `dec` decimals, multiplied by 10^dec. Without floating point: a coordinate must not be rounded */
bool ave_number(const char **pp, int dec, int64_t lo, int64_t hi, int64_t *out)
{
    const char *p = blank(*pp);
    bool minus = *p == '-', any = false;
    int64_t v = 0;
    if (minus) p++;
    for (; *p >= '0' && *p <= '9'; p++, any = true) { v = v * 10 + (*p - '0'); if (v > 100000000000) return false; }
    if (dec && *p == '.') for (p++; *p >= '0' && *p <= '9'; p++) if (dec) { v = v * 10 + (*p - '0'); dec--; }
    while (dec--) v *= 10;
    if (minus) v = -v;
    if (!any || v < lo || v > hi) return false;
    *out = v;
    *pp = blank(p);
    return true;
}

static bool comma(const char **p) { if (**p != ',') return false; ++*p; return true; }
static bool place(const char **p, ave_place_t *o)
{
    int64_t a, b;
    if (!ave_number(p, 7, -900000000, 900000000, &a) || !comma(p) || !ave_number(p, 7, -1800000000, 1800000000, &b)) return false;
    *o = (ave_place_t){ (int32_t)a, (int32_t)b };
    return true;
}
static int hex(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }
static bool mac(const char **pp, uint8_t *m)
{
    const char *p = blank(*pp);
    for (int i = 0; i < 6; i++, p += 2) {
        if (i && *p++ != ':') return false;
        if (hex(p[0]) < 0 || hex(p[1]) < 0) return false;
        m[i] = (uint8_t)(hex(p[0]) << 4 | hex(p[1]));
    }
    *pp = blank(p);
    return !(m[0] & 1);
}
static bool word(const char *key, size_t n, const char *w) { return strlen(w) == n && !memcmp(key, w, n); }
static bool yes_no(const char **p, bool *out)
{
    *p = blank(*p);
    size_t n = strcspn(*p, " \t\r\n#");
    if (!word(*p, n, "yes") && !word(*p, n, "no")) return false;
    *out = n == 3;
    *p = blank(*p + n);
    return true;
}

static bool value(ave_cfg_t *c, const char *k, size_t n, const char **p)
{
    int64_t v;
#define NUM(name, field, type, dec, lo, hi) if (word(k, n, name)) { if (!ave_number(p, dec, lo, hi, &v)) return false; c->field = (type)v; return true; }
    NUM("id", short_id, uint16_t, 0, 1, 65534)
    NUM("min_altitude_m", min_alt_m, uint16_t, 0, 2, 1000)
    NUM("max_altitude_m", max_alt_m, uint16_t, 0, 2, 1000)
    NUM("home_altitude_m", home_alt_m, uint16_t, 0, 2, 1000)
    NUM("clear_altitude_m", clear_alt_m, uint16_t, 0, 2, 1000)
    NUM("heights_apart_m", apart_m, uint16_t, 0, 2, 100)
    NUM("cruise_ms", cruise_dms, uint16_t, 1, 1, 1000)
    NUM("max_ms", max_dms, uint16_t, 1, 1, 1000)
    NUM("return_ms", return_dms, uint16_t, 1, 1, 1000)
    NUM("flight_min", flight_s, uint16_t, 0, 1, 600)
    NUM("reserve_pct", reserve_pct, uint8_t, 0, 10, 90)
    NUM("signals", signals, uint8_t, 0, 0, 3)
    NUM("state_s", state_ms, uint32_t, 3, 1000, 600000)
    NUM("link_lost_s", link_lost_ms, uint32_t, 3, 5000, 600000)
    NUM("link_hold_s", link_hold_ms, uint32_t, 3, 0, 600000)
#undef NUM
    if (word(k, n, "finish_without_link")) return yes_no(p, &c->finish);
    if (word(k, n, "repeat_orders")) return yes_no(p, &c->repeat);
    if (word(k, n, "gnss")) return yes_no(p, &c->gnss);
    if (word(k, n, "eyes")) return yes_no(p, &c->eyes);
    if (word(k, n, "two_radios")) return yes_no(p, &c->two_radios);
    if (word(k, n, "start")) return place(p, &c->start);
    if (word(k, n, "hot_cells_c")) { if (!ave_number(p, 0, 20, 70, &v)) return false; c->hot_c = (uint8_t)v; return true; }
    if (word(k, n, "rest_s")) { if (!ave_number(p, 0, 10, 3600, &v)) return false; c->rest_ms = (uint32_t)v * 1000; return true; }
    if (word(k, n, "nest_target")) return yes_no(p, &c->nest_target);
    if (word(k, n, "sensor_ahead_mm")) { if (!ave_number(p, 0, -500, 500, &v)) return false; c->sensor_ahead_mm = (int16_t)v; return true; }
    if (word(k, n, "sensor_right_mm")) { if (!ave_number(p, 0, -500, 500, &v)) return false; c->sensor_right_mm = (int16_t)v; return true; }
    if (word(k, n, "safe_place")) return c->has_safe = place(p, &c->safe);
    if (word(k, n, "nest_heading")) { if (!ave_number(p, 0, 0, 359, &v)) return false; c->nest_heading = (uint16_t)v; return c->has_heading = true; }
    if (word(k, n, "no_fly_version")) { if (!ave_number(p, 0, 1, 65535, &v)) return false; c->no_fly_version = (uint16_t)v; return true; }
    if (word(k, n, "no_fly")) {             /* one zone per line, with all its points */
        int at = c->n_no_fly ? c->no_fly_end[c->n_no_fly - 1] : 0;
        if (c->n_no_fly == AVE_NO_FLY) return false;
        do if (at == AVE_NO_FLY_POINTS || !place(p, &c->no_fly[at++])) return false; while (comma(p));
        c->no_fly_end[c->n_no_fly++] = (uint8_t)at;
        return true;
    }
    if (word(k, n, "repeater")) return c->n_repeaters < AVE_REPEATERS && mac(p, c->repeaters[c->n_repeaters++]);
    if (word(k, n, "tower")) return c->n_towers < AVE_TOWERS && mac(p, c->towers[c->n_towers++]);
    if (word(k, n, "fence")) return c->n_fence < AVE_FENCE && place(p, &c->fence[c->n_fence++]);
    if (word(k, n, "group")) {
        if (c->n_groups == AVE_GROUPS || !ave_number(p, 0, 1, 65534, &v)) return false;
        c->groups[c->n_groups++] = (uint16_t)v;
        return true;
    }
    if (word(k, n, "landing")) {
        if (c->n_zones == AVE_ZONES || !place(p, &c->zones[c->n_zones].at) || !comma(p) || !ave_number(p, 0, 1, 500, &v)) return false;
        c->zones[c->n_zones++].radius_m = (uint16_t)v;
        return true;
    }
    return false;                           /* a name with a mistake must not go unnoticed */
}

int ave_conf(ave_cfg_t *c, const char *p)
{
    memset(c, 0, sizeof *c);
    *c = (ave_cfg_t){ .min_alt_m = 5, .max_alt_m = 100, .apart_m = 18, .reserve_pct = 25, .state_ms = 5000, .link_lost_ms = 30000, .link_hold_ms = 60000, .gnss = true };
    for (int line = 1; *p; line++) {
        p = blank(p);
        if (*p != '#' && *p != '\n' && *p) {
            const char *k = p;
            size_t n = strcspn(p, " \t\r\n=#");
            p = blank(p + n);
            if (*p != '=') return line;
            p++;
            if (!value(c, k, n, &p)) return line;
            /* flight_min is written in minutes and kept in seconds */
            if (word(k, n, "flight_min")) c->flight_s = (uint16_t)(c->flight_s * 60);
        }
        if (*p == '#') p += strcspn(p, "\n");
        if (*p == '\n') p++;
        else if (*p) return line;
    }
    return 0;
}
