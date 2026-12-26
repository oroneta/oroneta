/* SPDX-License-Identifier: MIT */
#include "mav.h"
#include <string.h>

int mav_crc_extra(uint32_t id)
{
    /* Each value is the CRC of the name and the fields of the message: test/mav_check.py calculates them again */
    static const struct { uint8_t id, x; } t[] = {
        { MAV_HEARTBEAT, 50 }, { MAV_SYS_STATUS, 124 }, { MAV_SYSTEM_TIME, 137 }, { MAV_GPS_RAW_INT, 24 }, { MAV_ATTITUDE, 39 }, { MAV_GLOBAL_POSITION_INT, 104 },
        { MAV_MISSION_REQUEST, 230 }, { MAV_MISSION_CURRENT, 28 }, { MAV_MISSION_COUNT, 221 }, { MAV_MISSION_CLEAR_ALL, 232 },
        { MAV_MISSION_ITEM_REACHED, 11 }, { MAV_MISSION_ACK, 153 }, { MAV_SET_GPS_GLOBAL_ORIGIN, 41 }, { MAV_MISSION_REQUEST_INT, 196 },
        { MAV_MISSION_ITEM_INT, 38 }, { MAV_COMMAND_LONG, 152 }, { MAV_COMMAND_ACK, 143 }, { MAV_SET_POSITION_TARGET_GLOBAL_INT, 5 }, { MAV_LANDING_TARGET, 200 }, { MAV_HOME_POSITION, 104 } };
    for (size_t i = 0; i < sizeof t / sizeof *t; i++) if (t[i].id == id) return t[i].x;
    return -1;
}

/* CRC-16/MCRF4XX, that of X.25 without the final inversion */
static uint16_t crc(uint16_t c, const uint8_t *p, size_t n)
{
    while (n--) {
        c ^= *p++;
        for (int i = 0; i < 8; i++) c = (uint16_t)(c & 1 ? c >> 1 ^ 0x8408 : c >> 1);
    }
    return c;
}

/* ---- receive ---- */

void mav_rx_init(mav_rx_t *r, mav_fn fn, void *ctx) { memset(r, 0, sizeof *r); r->on_msg = fn; r->ctx = ctx; }

static void drop(mav_rx_t *r, size_t k) { r->n -= k; memmove(r->buf, r->buf + k, r->n); }

static void scan(mav_rx_t *r)
{
    for (;;) {
        size_t k = 0;
        while (k < r->n && r->buf[k] != 0xFD && r->buf[k] != 0xFE) k++;
        if (k) drop(r, k);
        if (r->n < 3) return;
        const uint8_t *b = r->buf;
        bool v2 = b[0] == 0xFD;
        size_t head = v2 ? 10 : 6, total = head + b[1] + 2 + (v2 && b[2] & 1 ? 13 : 0);     /* 13: signature */
        if (v2 && b[2] & ~1u) { r->bad++; drop(r, 1); continue; }                           /* unknown and not optional */
        if (r->n < total) return;
        uint32_t id = v2 ? b[7] | (uint32_t)b[8] << 8 | (uint32_t)b[9] << 16 : b[5];
        int extra = mav_crc_extra(id);
        if (extra >= 0) {
            uint8_t x = (uint8_t)extra;
            uint16_t c = crc(crc(0xFFFF, b + 1, head - 1 + b[1]), &x, 1);
            if (b[head + b[1]] != (c & 0xFF) || b[head + b[1] + 1] != c >> 8) { r->bad++; drop(r, 1); continue; }
            mav_msg_t *m = &r->msg;
            m->sys = b[v2 ? 5 : 3];
            m->comp = b[v2 ? 6 : 4];
            m->id = id;
            m->len = b[1];
            memset(m->p, 0, sizeof m->p);
            memcpy(m->p, b + head, b[1]);
            r->on_msg(r->ctx, m);
            drop(r, total);
        } else {
            /* A message that we do not know: its CRC cannot be checked, so its length is not to be trusted
             * either. Skip it whole only if something that looks like a start follows, or nothing yet. */
            bool fits = r->n == total || r->buf[total] == 0xFD || r->buf[total] == 0xFE;
            drop(r, fits ? total : 1);
        }
    }
}

void mav_rx(mav_rx_t *r, const uint8_t *p, size_t n)
{
    while (n--) {
        if (r->n == sizeof r->buf) drop(r, 1);          /* cannot happen: the longest frame fits */
        r->buf[r->n++] = *p++;
        scan(r);
    }
}

uint16_t mav_u16(const mav_msg_t *m, unsigned a) { return (uint16_t)(m->p[a] | m->p[a + 1] << 8); }
uint32_t mav_u32(const mav_msg_t *m, unsigned a) { return mav_u16(m, a) | (uint32_t)mav_u16(m, a + 2) << 16; }
uint64_t mav_u64(const mav_msg_t *m, unsigned a) { return mav_u32(m, a) | (uint64_t)mav_u32(m, a + 4) << 32; }
int32_t mav_i32(const mav_msg_t *m, unsigned a) { uint32_t u = mav_u32(m, a); int32_t v; memcpy(&v, &u, 4); return v; }
float mav_f32(const mav_msg_t *m, unsigned a) { uint32_t u = mav_u32(m, a); float v; memcpy(&v, &u, 4); return v; }

/* ---- send ---- */

size_t mav_pack(mav_tx_t *t, uint32_t id, const uint8_t *payload, uint8_t len, uint8_t *out)
{
    int extra = mav_crc_extra(id);
    if (extra < 0) return 0;
    while (len > 1 && !payload[len - 1]) len--;         /* version 2 leaves out the zeros at the end */
    const uint8_t head[10] = { 0xFD, len, 0, 0, t->seq++, t->sys, t->comp, (uint8_t)id, (uint8_t)(id >> 8), (uint8_t)(id >> 16) };
    memcpy(out, head, 10);
    memcpy(out + 10, payload, len);
    uint8_t x = (uint8_t)extra;
    uint16_t c = crc(crc(0xFFFF, out + 1, 9u + len), &x, 1);
    out[10 + len] = (uint8_t)c;
    out[11 + len] = (uint8_t)(c >> 8);
    return 12u + len;
}

static void w16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void w32(uint8_t *p, uint32_t v) { w16(p, (uint16_t)v); w16(p + 2, (uint16_t)(v >> 16)); }
static void wf(uint8_t *p, float f) { uint32_t u; memcpy(&u, &f, 4); w32(p, u); }

size_t mav_heartbeat(mav_tx_t *t, uint8_t *out)
{
    /* custom_mode 4, type 18 = onboard controller, autopilot 8 = none, base_mode, state 4 = active, version 3 */
    const uint8_t p[9] = { 0, 0, 0, 0, 18, 8, 0, 4, 3 };
    return mav_pack(t, MAV_HEARTBEAT, p, 9, out);
}

size_t mav_command(mav_tx_t *t, uint16_t cmd, const float v[7], uint8_t *out)
{
    uint8_t p[33] = { 0 };
    for (int i = 0; i < 7; i++) wf(p + 4 * i, v[i]);
    w16(p + 28, cmd);
    p[30] = t->target;
    p[31] = t->target_comp;
    return mav_pack(t, MAV_COMMAND_LONG, p, 33, out);
}

size_t mav_goto(mav_tx_t *t, uint32_t boot_ms, int32_t lat, int32_t lon, float alt, uint8_t *out)
{
    uint8_t p[53] = { 0 };
    w32(p, boot_ms);
    w32(p + 4, (uint32_t)lat);
    w32(p + 8, (uint32_t)lon);
    wf(p + 12, alt);
    w16(p + 48, 0x0DF8);                                /* only the position: ignore speed, acceleration and yaw */
    p[50] = t->target;
    p[51] = t->target_comp;
    p[52] = MAV_FRAME_RELATIVE_INT;
    return mav_pack(t, MAV_SET_POSITION_TARGET_GLOBAL_INT, p, 53, out);
}

size_t mav_mission_count(mav_tx_t *t, uint16_t n, uint8_t *out)
{
    uint8_t p[5] = { 0, 0, t->target, t->target_comp, 0 };
    w16(p, n);
    return mav_pack(t, MAV_MISSION_COUNT, p, 5, out);
}

size_t mav_mission_item(mav_tx_t *t, uint16_t seq, uint16_t cmd, float p1, float p2, int32_t x, int32_t y, float z, uint8_t *out)
{
    uint8_t p[38] = { 0 };
    wf(p, p1);
    wf(p + 4, p2);
    w32(p + 16, (uint32_t)x);
    w32(p + 20, (uint32_t)y);
    wf(p + 24, z);
    w16(p + 28, seq);
    w16(p + 30, cmd);
    p[32] = t->target;
    p[33] = t->target_comp;
    p[34] = MAV_FRAME_RELATIVE_INT;
    p[36] = 1;                                          /* go on to the next one */
    return mav_pack(t, MAV_MISSION_ITEM_INT, p, 38, out);
}

size_t mav_landing_target(mav_tx_t *t, uint64_t us, float x, float y, float metres, uint8_t *out)
{
    uint8_t p[30] = { 0 };
    w32(p, (uint32_t)us);
    w32(p + 4, (uint32_t)(us >> 32));
    wf(p + 8, x);
    wf(p + 12, y);
    wf(p + 16, metres);
    p[29] = 12;                                         /* MAV_FRAME_BODY_FRD */
    return mav_pack(t, MAV_LANDING_TARGET, p, 30, out);
}

size_t mav_set_origin(mav_tx_t *t, int32_t lat, int32_t lon, int32_t alt_mm, uint8_t *out)
{
    uint8_t p[13];
    w32(p, (uint32_t)lat);
    w32(p + 4, (uint32_t)lon);
    w32(p + 8, (uint32_t)alt_mm);
    p[12] = t->target;
    return mav_pack(t, MAV_SET_GPS_GLOBAL_ORIGIN, p, 13, out);
}
