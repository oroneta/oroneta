/* SPDX-License-Identifier: MIT */
/* A pretend ArduCopter: enough of its behaviour to test Ave. It is not ArduPilot and proves nothing about it. */
#ifndef FAKE_COPTER_H
#define FAKE_COPTER_H
#include "../core/ave.h"
#include <math.h>
#include <string.h>

typedef struct {
    void (*write)(void *ctx, const uint8_t *p, size_t n);
    void *ctx;
    mav_rx_t rx;
    mav_tx_t tx;
    uint32_t now, unix0;
    bool armed, dead, refuse_mission, no_arm, deaf, no_pos;
    uint8_t mode, fix;
    float battery, drain;                   /* %, % per second in flight */
    ave_place_t home, pos, target;
    bool turns;                             /* it obeys CONDITION_YAW */
    float alt, target_alt, speed, vn, ve, heading;
    int climb;                              /* 1 taking off */
    struct { uint16_t cmd; float p1, p2, alt; ave_place_t at; } item[120];
    int n_items, expect, seq, jumps;
    uint32_t wait_until;
    int modes_set, looks, uploads, targets;
} copter_t;

static void copter_out(copter_t *c, uint32_t id, const uint8_t *p, uint8_t len)
{
    uint8_t b[MAV_FRAME_MAX];
    size_t n = mav_pack(&c->tx, id, p, len, b);
    if (!c->dead) c->write(c->ctx, b, n);
}
static void le(uint8_t *p, uint64_t v, int n) { for (int i = 0; i < n; i++) p[i] = (uint8_t)(v >> 8 * i); }

static void copter_ask_item(copter_t *c)
{
    uint8_t p[4] = { 0, 0, 1, 191 };
    if (c->expect < c->n_items) { le(p, (uint64_t)c->expect, 2); copter_out(c, c->expect % 2 ? MAV_MISSION_REQUEST : MAV_MISSION_REQUEST_INT, p, 4); }
    else { uint8_t a[3] = { 1, 191, 0 }; copter_out(c, MAV_MISSION_ACK, a, 3); c->uploads++; }
}

static void copter_msg(void *ctx, const mav_msg_t *m)
{
    copter_t *c = ctx;
    if (c->deaf) return;
    if (m->id == MAV_COMMAND_LONG) {
        float p1 = mav_f32(m, 0), p2 = mav_f32(m, 4);
        switch (mav_u16(m, 28)) {
        case MAV_CMD_DO_SET_MODE:
            c->mode = (uint8_t)p2;
            c->modes_set++;
            if (c->mode == COPTER_AUTO) c->wait_until = 0;
            break;
        case MAV_CMD_ARM:
            if (p1 == 1 && c->mode == COPTER_GUIDED && !c->no_arm) { c->armed = true; c->home = c->pos; }
            if (p1 == 0 && c->alt < 0.2f) c->armed = false;
            break;
        case MAV_CMD_TAKEOFF: if (c->armed && c->mode == COPTER_GUIDED && c->alt < 1) { c->climb = 1; c->target_alt = mav_f32(m, 24); c->target = c->pos; } break;
        case MAV_CMD_DO_CHANGE_SPEED: c->speed = p2; break;
        case MAV_CMD_DO_SET_ROI_LOCATION: c->looks++; break;
        case MAV_CMD_CONDITION_YAW: if (c->turns) c->heading = p1; break;
        case 224: c->seq = (int)p1; c->jumps = 0; break;
        default: break;
        }
    } else if (m->id == MAV_SET_POSITION_TARGET_GLOBAL_INT && c->mode == COPTER_GUIDED && c->alt > 0.01f) {
        c->target = (ave_place_t){ mav_i32(m, 4), mav_i32(m, 8) };
        c->target_alt = mav_f32(m, 12);
    } else if (m->id == MAV_LANDING_TARGET) c->targets++;
    else if (m->id == MAV_MISSION_COUNT) {
        if (c->refuse_mission) { uint8_t a[3] = { 1, 191, 4 }; copter_out(c, MAV_MISSION_ACK, a, 3); return; }
        c->n_items = mav_u16(m, 0);
        c->expect = 0;
        copter_ask_item(c);
    } else if (m->id == MAV_MISSION_ITEM_INT && mav_u16(m, 28) == c->expect) {
        c->item[c->expect].cmd = mav_u16(m, 30);
        c->item[c->expect].p1 = mav_f32(m, 0);
        c->item[c->expect].p2 = mav_f32(m, 4);
        c->item[c->expect].at = (ave_place_t){ mav_i32(m, 16), mav_i32(m, 20) };
        c->item[c->expect++].alt = mav_f32(m, 24);
        copter_ask_item(c);
    } else if (m->id == MAV_SET_GPS_GLOBAL_ORIGIN && !c->pos.lat) c->pos = c->home = (ave_place_t){ mav_i32(m, 0), mav_i32(m, 4) };
}

static void copter_init(copter_t *c, ave_place_t at, void (*write)(void *, const uint8_t *, size_t), void *ctx)
{
    memset(c, 0, sizeof *c);
    c->write = write;
    c->ctx = ctx;
    c->pos = c->home = at;
    c->battery = 95;
    c->drain = 0.05f;
    c->speed = 10;
    c->fix = 3;
    c->unix0 = 1790000000u;
    c->tx = (mav_tx_t){ .sys = 1, .comp = 1, .target = 1, .target_comp = 191 };
    mav_rx_init(&c->rx, copter_msg, c);
}

static void copter_step(copter_t *c, uint32_t dt)
{
    uint32_t before = c->now;
    float s = (float)dt / 1000.f;
    c->now += dt;
    c->vn = c->ve = 0;
    if (c->armed) {
        float climb = 0;
        c->battery -= c->drain * s;
        if (c->mode == COPTER_RTL) { c->target = c->home; if (ave_distance(c->pos, c->home) < 1) climb = -2; }
        if (c->mode == COPTER_BRAKE) { c->target = c->pos; c->target_alt = c->alt; }
        if (c->mode == COPTER_LAND) { c->target = c->pos; climb = -2; }
        if (c->mode == COPTER_AUTO && c->seq > 0 && c->seq < c->n_items) {
            if (c->item[c->seq].cmd == MAV_CMD_DO_JUMP) {
                if (c->item[c->seq].p2 < 0 || c->jumps < (int)c->item[c->seq].p2) { c->jumps++; c->seq = (int)c->item[c->seq].p1; } else c->seq = 200;
            } else {
                c->target = c->item[c->seq].at;
                c->target_alt = c->item[c->seq].alt;
                if (ave_distance(c->pos, c->target) < 1 && fabsf(c->alt - c->target_alt) < 1) {
                    if (!c->wait_until) c->wait_until = c->now + (uint32_t)(c->item[c->seq].p1 * 1000) + 1;
                    if ((int32_t)(c->now - c->wait_until) >= 0) { uint8_t p[2]; le(p, (uint64_t)c->seq, 2); copter_out(c, MAV_MISSION_ITEM_REACHED, p, 2); c->seq++; c->wait_until = 0; }
                }
            }
        }
        if (climb == 0 && (c->climb || c->alt > 0.01f)) climb = c->target_alt - c->alt > 0.01f ? 2.5f : c->target_alt - c->alt < -0.1f ? -2 : 0;
        if (c->climb && c->alt >= c->target_alt - 0.2f) c->climb = 0;
        c->alt += climb * s;
        if (c->alt <= 0) { c->alt = 0; if (climb < 0) c->armed = false; }
        float d = ave_distance(c->pos, c->target);
        if (c->alt > 1 && d > 0.05f) {
            float v = c->speed * s < d ? c->speed : d / s, k = v * s / d;
            float dn = (float)(c->target.lat - c->pos.lat), de = (float)(c->target.lon - c->pos.lon);
            c->pos.lat += (int32_t)lroundf(dn * k);
            c->pos.lon += (int32_t)lroundf(de * k);
            c->vn = dn * k * 0.0111319f / s;
            c->ve = de * k * 0.0111319f / s;
        }
    }
    if (before / 250 != c->now / 250) {
        uint8_t p[28] = { 0 };
        le(p, c->now, 4); le(p + 4, (uint32_t)c->pos.lat, 4); le(p + 8, (uint32_t)c->pos.lon, 4);
        le(p + 16, (uint32_t)(int32_t)(c->alt * 1000), 4); le(p + 20, (uint16_t)(int16_t)(c->vn * 100), 2); le(p + 22, (uint16_t)(int16_t)(c->ve * 100), 2); le(p + 26, (uint16_t)(c->heading * 100), 2);
        if (!c->no_pos) copter_out(c, MAV_GLOBAL_POSITION_INT, p, 28);
    }
    if (before / 100 != c->now / 100) {
        uint8_t p[28] = { 0 };
        float lean[3] = { 0.1f, -0.05f, -1.5707963f };                  /* roll, pitch, yaw: to the west */
        le(p, c->now, 4);
        memcpy(p + 4, lean, 12);
        copter_out(c, MAV_ATTITUDE, p, 28);
    }
    if (before / 1000 != c->now / 1000) {
        uint8_t h[9] = { c->mode, 0, 0, 0, 2, 3, (uint8_t)(c->armed ? 0x81 : 1), 4, 3 }, s2[31] = { 0 }, t[12] = { 0 }, g[30] = { 0 };
        copter_out(c, MAV_HEARTBEAT, h, 9);
        s2[30] = (uint8_t)(c->battery < 0 ? 0 : c->battery);
        copter_out(c, MAV_SYS_STATUS, s2, 31);
        if (c->fix >= 3) { le(t, (c->unix0 + c->now / 1000) * 1000000ull, 8); copter_out(c, MAV_SYSTEM_TIME, t, 12); }
        g[28] = c->fix;
        copter_out(c, MAV_GPS_RAW_INT, g, 30);
    }
}
#endif
