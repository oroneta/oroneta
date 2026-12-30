/* SPDX-License-Identifier: MIT */
#include "trino.h"
#include "bytes.h"
#include <string.h>

static bool place_ok(int32_t lat, int32_t lon) { return lat >= -900000000 && lat <= 900000000 && lon >= -1800000000 && lon <= 1800000000; }

/* ---- State: ARIS Data ---- */

enum { Q_BATTERY = 4, Q_SPEED = 15, Q_DIRECTION = 16, Q_POSITION = 48, Q_ALTITUDE = 49, Q_MODE = 192, Q_SHORT_ID, Q_LAST_ORDER, Q_NO_FLY, Q_EYES, Q_CHARGE, Q_CHARGE_PCT, Q_TIME, Q_PILOT, Q_OFF };

static bool charge_ok(int64_t v) { return (v >= TRINO_OFF_FEET && v <= TRINO_OPENED) || (v >= TRINO_COLD && v <= TRINO_CUT_OFF); }

/* One quantity on channel 0. size 0: as few bytes as it needs, in two's complement */
static size_t put_q(uint8_t *out, size_t cap, size_t at, uint8_t code, int64_t v, unsigned size)
{
    if (!at) return 0;
    if (!size) for (size = 1; size < 8 && (v < -((int64_t)1 << (8 * size - 1)) || v >= (int64_t)1 << (8 * size - 1)); size++) { }
    if (at - 1 + 2 + size > cap) return 0;
    uint8_t *p = out + at - 1;
    p[0] = code;
    p[1] = (uint8_t)((size - 1) << 5);
    for (unsigned i = 0; i < size; i++) p[2 + i] = (uint8_t)((uint64_t)v >> (8 * (size - 1 - i)));
    return at + 2 + size;
}

size_t trino_state_encode(const trino_state_t *s, uint8_t *out, size_t cap)
{
    size_t n = 1;                           /* next byte + 1, so that 0 means that something did not fit */
    if (s->short_id < 1 || s->short_id > 65534 || (s->has_mode && s->mode > TRINO_FAULT) || (s->has_battery && s->battery > 100) ||
        (s->has_direction && s->dir_ddeg > 3599) || (s->has_no_fly && !s->no_fly) || (s->has_eyes && s->eyes > TRINO_NOT_LOOKING) || (s->has_charge && (!charge_ok(s->charge) || s->charge_pct > 100)) || (s->has_position && !place_ok(s->lat_e7, s->lon_e7)) || (s->has_off && s->off_mm > 1000)) return 0;
    if (s->has_position)  n = put_q(out, cap, n, Q_POSITION, (int64_t)((uint64_t)(uint32_t)s->lat_e7 << 32 | (uint32_t)s->lon_e7), 8);
    if (s->has_altitude)  n = put_q(out, cap, n, Q_ALTITUDE, s->alt_cm, 0);
    if (s->has_speed)     n = put_q(out, cap, n, Q_SPEED, s->speed_cms, 0);
    if (s->has_direction) n = put_q(out, cap, n, Q_DIRECTION, s->dir_ddeg, 0);
    if (s->has_battery)   n = put_q(out, cap, n, Q_BATTERY, s->battery, 0);
    if (s->has_mode)      n = put_q(out, cap, n, Q_MODE, s->mode, 0);
    n = put_q(out, cap, n, Q_SHORT_ID, s->short_id, 0);
    if (s->has_order)     n = put_q(out, cap, n, Q_LAST_ORDER, (int64_t)s->last_order, 4);
    if (s->has_no_fly)    n = put_q(out, cap, n, Q_NO_FLY, s->no_fly, 0);
    if (s->has_eyes)      n = put_q(out, cap, n, Q_EYES, s->eyes, 0);
    if (s->has_charge)  { n = put_q(out, cap, n, Q_CHARGE, s->charge, 0); n = put_q(out, cap, n, Q_CHARGE_PCT, s->charge_pct, 0); }
    if (s->has_time)      n = put_q(out, cap, n, Q_TIME, s->time, 2);
    if (s->pilot)         n = put_q(out, cap, n, Q_PILOT, 1, 0);
    if (s->has_off)       n = put_q(out, cap, n, Q_OFF, s->off_mm, 0);
    return n ? n - 1 : 0;
}

trino_err_t trino_state_decode(trino_state_t *s, const uint8_t *in, size_t len)
{
    bool has_id = false;
    memset(s, 0, sizeof *s);
    for (size_t i = 0; i < len;) {
        if (len - i < 3) return TRINO_ERR_MALFORMED;
        unsigned size = (in[i + 1] >> 5) + 1u, channel = in[i + 1] & 31u;
        const uint8_t code = in[i], *p = in + i + 2;
        if (len - i - 2 < size) return TRINO_ERR_MALFORMED;
        i += 2 + size;
        if (channel) continue;                                  /* ours are all on channel 0 */
        uint64_t u = p[0] & 0x80 ? ~(uint64_t)0 : 0;
        for (unsigned k = 0; k < size; k++) u = u << 8 | p[k];
        int64_t v = u >> 63 ? -(int64_t)(~u) - 1 : (int64_t)u;
        switch (code) {
        case Q_POSITION:
            if (size != 8) return TRINO_ERR_MALFORMED;
            s->lat_e7 = get_i32(p);
            s->lon_e7 = get_i32(p + 4);
            if (!place_ok(s->lat_e7, s->lon_e7)) return TRINO_ERR_MALFORMED;
            s->has_position = true;
            break;
        case Q_ALTITUDE:
            if (v < INT32_MIN || v > INT32_MAX) return TRINO_ERR_MALFORMED;
            s->alt_cm = (int32_t)v;
            s->has_altitude = true;
            break;
        case Q_SPEED:
            if (v < 0 || v > UINT32_MAX) return TRINO_ERR_MALFORMED;
            s->speed_cms = (uint32_t)v;
            s->has_speed = true;
            break;
        case Q_DIRECTION:
            if (v < 0 || v > 3600) return TRINO_ERR_MALFORMED;
            s->dir_ddeg = (uint16_t)(v % 3600);
            s->has_direction = true;
            break;
        case Q_BATTERY:
            if (v < 0 || v > 100) return TRINO_ERR_MALFORMED;
            s->battery = (uint8_t)v;
            s->has_battery = true;
            break;
        case Q_MODE:
            if (v < 0 || v > TRINO_FAULT) return TRINO_ERR_MALFORMED;
            s->mode = (uint8_t)v;
            s->has_mode = true;
            break;
        case Q_SHORT_ID:
            v = size == 2 ? v & 0xFFFF : v;                     /* somebody may send it unsigned in 2 bytes */
            if (v < 1 || v > 65534) return TRINO_ERR_MALFORMED;
            s->short_id = (uint16_t)v;
            has_id = true;
            break;
        case Q_LAST_ORDER:
            s->last_order = (uint32_t)u;
            s->has_order = true;
            break;
        case Q_EYES:
            if (v < 0 || v > TRINO_NOT_LOOKING) return TRINO_ERR_MALFORMED;
            s->eyes = (uint8_t)v;
            s->has_eyes = true;
            break;
        case Q_CHARGE:
            if (!charge_ok(v)) return TRINO_ERR_MALFORMED;
            s->charge = (uint8_t)v;
            s->has_charge = true;
            break;
        case Q_CHARGE_PCT:
            if (v < 0 || v > 100) return TRINO_ERR_MALFORMED;
            s->charge_pct = (uint8_t)v;
            break;
        case Q_TIME:
            if (size != 2) return TRINO_ERR_MALFORMED;
            s->time = (uint16_t)u;
            s->has_time = true;
            break;
        case Q_PILOT:
            if (v != 1) return TRINO_ERR_MALFORMED;
            s->pilot = true;
            break;
        case Q_OFF:
            if (v < 0 || v > 1000) return TRINO_ERR_MALFORMED;
            s->off_mm = (uint16_t)v;
            s->has_off = true;
            break;
        case Q_NO_FLY:
            v = size == 2 ? v & 0xFFFF : v;
            if (v < 1 || v > 65535) return TRINO_ERR_MALFORMED;
            s->no_fly = (uint16_t)v;
            s->has_no_fly = true;
            break;
        default: break;                                         /* unknown: skipped, that is how the table grows */
        }
    }
    return has_id ? TRINO_OK : TRINO_ERR_MALFORMED;
}

/* ---- ORDER ---- */

static int args_len(uint8_t op)
{
    static const int8_t n[] = { -1, 12, 0, 0, 0, 13, 3, 8, 2 };
    return op < sizeof n ? n[op] : -1;
}
static bool has_way(uint8_t op) { return op == TRINO_GO || op == TRINO_ORBIT || op == TRINO_FLY_ROUTE; }

size_t trino_order_encode(const trino_order_t *o, uint8_t *out, size_t cap)
{
    int n = args_len(o->op);
    if (n < 0) return 0;
    if (has_way(o->op) && o->way_id) n += 2;
    if (cap < TRINO_ORDER_HEAD + (size_t)n) return 0;
    out[0] = TRINO_VERSION;
    out[1] = o->op;
    put_u32(out + 2, o->id);
    put_u32(out + 6, o->issued_at);
    put_u16(out + 10, o->validity_s);
    out[12] = o->dest;
    put_u16(out + 13, o->target);
    uint8_t *p = out + TRINO_ORDER_HEAD;
    if (o->op == TRINO_GO || o->op == TRINO_ORBIT || o->op == TRINO_LOOK) {
        put_u32(p, (uint32_t)o->lat_e7);
        put_u32(p + 4, (uint32_t)o->lon_e7);
    }
    if (o->op == TRINO_GO) { put_u16(p + 8, o->alt_m); put_u16(p + 10, o->speed_dms); }
    if (o->op == TRINO_ORBIT) { put_u16(p + 8, o->alt_m); put_u16(p + 10, o->radius_m); p[12] = o->turns; }
    if (o->op == TRINO_FLY_ROUTE) { put_u16(p, o->route_id); p[2] = o->turns; }
    if (o->op == TRINO_SIGNAL) { p[0] = o->bits; p[1] = o->message_id; }
    if (has_way(o->op) && o->way_id) put_u16(p + n - 2, o->way_id);
    trino_order_t check;
    return trino_order_decode(&check, out, TRINO_ORDER_HEAD + (size_t)n) == TRINO_OK ? TRINO_ORDER_HEAD + (size_t)n : 0;
}

trino_err_t trino_order_head(trino_order_t *o, const uint8_t *in, size_t len)
{
    memset(o, 0, sizeof *o);
    if (len && in[0] != TRINO_VERSION) return TRINO_ERR_VERSION;
    if (len < TRINO_ORDER_HEAD) return TRINO_ERR_SHORT;
    o->op = in[1];
    o->id = get_u32(in + 2);
    o->issued_at = get_u32(in + 6);
    o->validity_s = get_u16(in + 10);
    o->dest = in[12];
    o->target = get_u16(in + 13);
    return TRINO_OK;
}

trino_err_t trino_order_args(trino_order_t *o, const uint8_t *in, size_t len)
{
    int n = args_len(o->op);
    if (o->validity_s < 1 || o->validity_s > TRINO_MAX_VALIDITY || o->dest > TRINO_TO_GROUP) return TRINO_ERR_MALFORMED;
    if (n < 0) return TRINO_ERR_UNSUPPORTED;
    if (has_way(o->op) && len == TRINO_ORDER_HEAD + (size_t)n + 2) {
        o->way_id = get_u16(in + len - 2);
        if (!o->way_id) return TRINO_ERR_MALFORMED;
    } else if (len != TRINO_ORDER_HEAD + (size_t)n) return TRINO_ERR_MALFORMED;
    const uint8_t *p = in + TRINO_ORDER_HEAD;
    if (o->op == TRINO_GO || o->op == TRINO_ORBIT || o->op == TRINO_LOOK) {
        o->lat_e7 = get_i32(p);
        o->lon_e7 = get_i32(p + 4);
        if (!place_ok(o->lat_e7, o->lon_e7)) return TRINO_ERR_MALFORMED;
    }
    if (o->op == TRINO_GO) { o->alt_m = get_u16(p + 8); o->speed_dms = get_u16(p + 10); }
    if (o->op == TRINO_ORBIT) { o->alt_m = get_u16(p + 8); o->radius_m = get_u16(p + 10); o->turns = p[12]; }
    if (o->op == TRINO_FLY_ROUTE) { o->route_id = get_u16(p); o->turns = p[2]; }
    if (o->op == TRINO_SIGNAL) { o->bits = p[0]; o->message_id = p[1]; }
    return TRINO_OK;
}

trino_err_t trino_order_decode(trino_order_t *o, const uint8_t *in, size_t len)
{
    trino_err_t e = trino_order_head(o, in, len);
    return e ? e : trino_order_args(o, in, len);
}

/* ---- REPLY, ALERT ---- */

size_t trino_reply_encode(const trino_reply_t *r, uint8_t *out, size_t cap)
{
    if (cap < 9 || r->result > TRINO_NO_ROUTE) return 0;
    out[0] = TRINO_VERSION;
    put_u16(out + 1, r->short_id);
    put_u32(out + 3, r->order_id);
    out[7] = r->result;
    out[8] = r->data;
    return 9;
}

trino_err_t trino_reply_decode(trino_reply_t *r, const uint8_t *in, size_t len)
{
    memset(r, 0, sizeof *r);
    if (len && in[0] != TRINO_VERSION) return TRINO_ERR_VERSION;
    if (len != 9 || in[7] > TRINO_NO_ROUTE) return TRINO_ERR_MALFORMED;
    *r = (trino_reply_t){ get_u16(in + 1), get_u32(in + 3), in[7], in[8] };
    return TRINO_OK;
}

size_t trino_alert_encode(const trino_alert_t *a, uint8_t *out, size_t cap)
{
    trino_alert_t check;
    if (cap < TRINO_ALERT_LEN) return 0;
    out[0] = TRINO_VERSION;
    put_u16(out + 1, a->short_id);
    put_u32(out + 3, a->id);
    out[7] = a->cls;
    out[8] = a->confidence;
    put_u32(out + 9, (uint32_t)a->lat_e7);
    put_u32(out + 13, (uint32_t)a->lon_e7);
    put_u32(out + 17, a->time);
    out[21] = a->sensor;
    put_u16(out + 22, a->error_m);
    return trino_alert_decode(&check, out, TRINO_ALERT_LEN) == TRINO_OK ? TRINO_ALERT_LEN : 0;
}

trino_err_t trino_alert_decode(trino_alert_t *a, const uint8_t *in, size_t len)
{
    memset(a, 0, sizeof *a);
    if (len && in[0] != TRINO_VERSION) return TRINO_ERR_VERSION;
    if (len != TRINO_ALERT_LEN) return TRINO_ERR_MALFORMED;
    a->short_id = get_u16(in + 1);
    a->id = get_u32(in + 3);
    a->cls = in[7];
    a->confidence = in[8];
    a->lat_e7 = get_i32(in + 9);
    a->lon_e7 = get_i32(in + 13);
    a->time = get_u32(in + 17);
    a->sensor = in[21];
    a->error_m = get_u16(in + 22);
    return a->cls < 1 || a->cls > 10 || a->confidence > 100 || a->sensor > 4 || !place_ok(a->lat_e7, a->lon_e7) ? TRINO_ERR_MALFORMED : TRINO_OK;
}

/* ---- ROUTE ---- */

size_t trino_route_encode(const trino_route_t *r, uint8_t *out, size_t cap)
{
    size_t len = 6 + 11u * r->n;
    trino_route_t check;
    if (r->n > TRINO_PART_POINTS || cap < len) return 0;
    out[0] = TRINO_VERSION;
    put_u16(out + 1, r->id);
    out[3] = r->part;
    out[4] = r->parts;
    out[5] = r->n;
    for (unsigned i = 0; i < r->n; i++) {
        uint8_t *p = out + 6 + 11 * i;
        put_u32(p, (uint32_t)r->points[i].lat_e7);
        put_u32(p + 4, (uint32_t)r->points[i].lon_e7);
        put_u16(p + 8, r->points[i].alt_m);
        p[10] = r->points[i].wait_s;
    }
    return trino_route_decode(&check, out, len) == TRINO_OK ? len : 0;
}

trino_err_t trino_route_decode(trino_route_t *r, const uint8_t *in, size_t len)
{
    memset(r, 0, sizeof *r);
    if (len && in[0] != TRINO_VERSION) return TRINO_ERR_VERSION;
    if (len < 6) return TRINO_ERR_SHORT;
    r->id = get_u16(in + 1);
    r->part = in[3];
    r->parts = in[4];
    if (!r->parts || r->parts > TRINO_PARTS || r->part >= r->parts || !in[5] || in[5] > TRINO_PART_POINTS || len != 6 + 11u * in[5]) return TRINO_ERR_MALFORMED;
    r->n = in[5];
    for (unsigned i = 0; i < r->n; i++) {
        const uint8_t *p = in + 6 + 11 * i;
        r->points[i] = (trino_point_t){ get_i32(p), get_i32(p + 4), get_u16(p + 8), p[10] };
        if (!place_ok(r->points[i].lat_e7, r->points[i].lon_e7)) return TRINO_ERR_MALFORMED;
    }
    return TRINO_OK;
}

/* ---- HOME ---- */

static int32_t get_i24(const uint8_t *p) { return (int32_t)((uint32_t)p[0] << 16 | (uint32_t)p[1] << 8 | p[2]) - (p[0] & 0x80 ? 0x1000000 : 0); }
static bool put_i24(uint8_t *p, int64_t v)
{
    p[0] = (uint8_t)((uint64_t)v >> 16);
    p[1] = (uint8_t)((uint64_t)v >> 8);
    p[2] = (uint8_t)v;
    return v >= -0x800000 && v <= 0x7FFFFF;
}
static bool put_node(uint8_t *p, const trino_home_t *h, unsigned i)
{
    bool ok = put_i24(p, (int64_t)h->nodes[i].lat_e7 - h->lat_e7) && put_i24(p + 3, (int64_t)h->nodes[i].lon_e7 - h->lon_e7);
    p[6] = h->nodes[i].next;
    return ok;
}
static uint16_t crc16(uint16_t crc, const uint8_t *p, size_t n)
{
    while (n--) { crc ^= (uint16_t)(*p++ << 8); for (int i = 0; i < 8; i++) crc = (uint16_t)(crc & 0x8000 ? crc << 1 ^ 0x1021 : crc << 1); }
    return crc;
}
uint16_t trino_home_crc(uint16_t crc, const trino_home_t *h, bool nodes)
{
    uint8_t b[10] = { h->corners, h->loop };
    if (!nodes) { put_u32(b + 2, (uint32_t)h->lat_e7); put_u32(b + 6, (uint32_t)h->lon_e7); return crc16(crc, b, 10); }
    for (unsigned i = 0; i < h->n && i < TRINO_HOME_NODES; i++) { put_node(b, h, i); crc = crc16(crc, b, 7); }
    return crc;
}

size_t trino_home_encode(const trino_home_t *h, uint8_t *out, size_t cap)
{
    size_t len = TRINO_HOME_HEAD + 7u * h->n;
    trino_home_t check;
    if (h->n > TRINO_HOME_NODES || cap < len) return 0;
    out[0] = TRINO_VERSION;
    put_u16(out + 1, h->short_id);
    put_u16(out + 3, h->id);
    put_u16(out + 5, h->crc);
    out[7] = h->part;
    out[8] = h->parts;
    out[9] = h->corners;
    out[10] = h->loop;
    out[11] = h->n;
    put_u32(out + 12, (uint32_t)h->lat_e7);
    put_u32(out + 16, (uint32_t)h->lon_e7);
    for (unsigned i = 0; i < h->n; i++) if (!put_node(out + TRINO_HOME_HEAD + 7 * i, h, i)) return 0;
    return trino_home_decode(&check, out, len) == TRINO_OK ? len : 0;
}

trino_err_t trino_home_decode(trino_home_t *h, const uint8_t *in, size_t len)
{
    memset(h, 0, sizeof *h);
    if (len && in[0] != TRINO_VERSION) return TRINO_ERR_VERSION;
    if (len < TRINO_HOME_HEAD) return TRINO_ERR_SHORT;
    h->short_id = get_u16(in + 1);
    h->id = get_u16(in + 3);
    h->crc = get_u16(in + 5);
    h->part = in[7];
    h->parts = in[8];
    h->corners = in[9];
    h->loop = in[10];
    h->lat_e7 = get_i32(in + 12);
    h->lon_e7 = get_i32(in + 16);
    const unsigned n = in[11], most = h->parts * TRINO_HOME_NODES;
    if (h->short_id < 1 || h->short_id > 65534 || !h->id || !h->parts || h->parts > TRINO_PARTS || h->part >= h->parts || !n || n > TRINO_HOME_NODES ||
        len != TRINO_HOME_HEAD + 7u * n || (h->part + 1 < h->parts && n != TRINO_HOME_NODES) || h->corners < 2 || h->corners > most ||
        (h->loop != TRINO_NO_LOOP && h->loop + 1 >= h->corners) || !place_ok(h->lat_e7, h->lon_e7)) return TRINO_ERR_MALFORMED;
    h->n = (uint8_t)n;
    for (unsigned i = 0; i < n; i++) {
        const uint8_t *p = in + TRINO_HOME_HEAD + 7 * i;
        h->nodes[i] = (trino_node_t){ h->lat_e7 + get_i24(p), h->lon_e7 + get_i24(p + 3), p[6] };
        if (!place_ok(h->nodes[i].lat_e7, h->nodes[i].lon_e7) || (p[6] != TRINO_NEST && p[6] >= most)) return TRINO_ERR_MALFORMED;
    }
    return TRINO_OK;
}

/* ---- BEACON ---- */

size_t trino_beacon_encode(const trino_beacon_t *b, uint8_t *out, size_t cap)
{
    if (cap < 6) return 0;
    out[0] = TRINO_VERSION;
    put_u32(out + 1, b->time);
    out[5] = b->flags;
    return 6;
}

trino_err_t trino_beacon_decode(trino_beacon_t *b, const uint8_t *in, size_t len)
{
    memset(b, 0, sizeof *b);
    if (len && in[0] != TRINO_VERSION) return TRINO_ERR_VERSION;
    if (len != 6) return TRINO_ERR_MALFORMED;
    b->time = get_u32(in + 1);
    b->flags = in[5];
    return TRINO_OK;
}
