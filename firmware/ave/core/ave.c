/* SPDX-License-Identifier: MIT */
#include "ave.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

#define DUE(a, t)      ((int32_t)((a)->now - (t)) >= 0)
#define SINCE(a, t)    ((uint32_t)((a)->now - (t)))
#define TIME_GOOD_MS   (12u * 3600u * 1000u)
#define UNIX_2025      1735689600u
#define AP_LOST_MS     3000u
#define POS_LOST_MS    2000u
#define TAKEOFF_MAX_MS 45000u
#define NEAR_M         3.0f
#define CLIMB_MAX_MS   30000u
#define OVER_M         1.5f                 /* this close to the middle of its nest, and slow, it comes down */
#define LAST_M         13.f
#define NO_CLIMB_M     20.f                 /* this close to its nest it does not climb to come home */
#define STUCK_MS       30000u               /* on the way home, without coming 5 m closer */
#define VERTICES       12                   /* of an orbit */
#define CLIMB_MS       1.5f                 /* up and down, for the battery sums. ArduCopter comes down at 1.5 */
#define LANDING_S      20.f                 /* more: it waits 5 s over the nest, and does the last 10 m at 0.5 m/s. Seen in SITL */

static void say(ave_t *a, const char *t) { if (a->ops->log) a->ops->log(a->ctx, t); }
static uint32_t rnd(ave_t *a, uint32_t max) { return max ? a->ops->random(a->ctx) % max : 0; }
static bool same(const uint8_t *x, const uint8_t *y) { return memcmp(x, y, 6) == 0; }

/* ---- what we know ---- */

static bool ap_ok(const ave_t *a) { return a->ap_seen && SINCE(a, a->ap_at) < AP_LOST_MS; }
static bool pos_ok(const ave_t *a) { return a->has_pos && SINCE(a, a->pos_at) < POS_LOST_MS; }
static bool airborne(const ave_t *a) { return a->armed && a->alt_mm > 1500; }
/* A person has the sticks: Ave does not take them away */
static bool piloted(const ave_t *a)
{
    return a->armed && a->copter_mode != COPTER_GUIDED && a->copter_mode != COPTER_AUTO && a->copter_mode != COPTER_RTL &&
           a->copter_mode != COPTER_LAND && a->copter_mode != COPTER_BRAKE && a->copter_mode != COPTER_SMART_RTL;
}

static bool clock_now(ave_t *a, uint32_t *t)
{
    if (a->has_time && SINCE(a, a->unix_at) > TIME_GOOD_MS) a->has_time = false;
    *t = a->unix_s + SINCE(a, a->unix_at) / 1000;
    return a->has_time;
}

void ave_set_time(ave_t *a, uint32_t unix_s, uint32_t now)
{
    a->now = now;
    if (unix_s < UNIX_2025) return;
    a->has_time = true;
    a->unix_s = unix_s;
    a->unix_at = now;
}

/* Battery, in %, to fly so many metres and come down */
static float cost(const ave_t *a, float metres, float height)
{
    float s = metres * 10.f / (float)a->cfg.return_dms + fabsf(height) / CLIMB_MS + LANDING_S;
    return s * 100.f / (float)a->cfg.flight_s;
}
static ave_place_t home(const ave_t *a) { return a->has_home ? a->home : a->pos; }
static float way_home(ave_t *a, ave_place_t from, ave_place_t *next) { return ave_way_home(&a->ways, &a->cfg, home(a), from, next); }
static float back(ave_t *a)                 /* metres to home from here, once every half second */
{
    if (SINCE(a, a->back_at) >= 500) {
        int k = a->node >= 0 ? a->node : ave_way_corner(&a->way, a->leg, a->pos);
        a->back_at = a->now;
        a->back_m = k >= 0 ? ave_distance(a->pos, a->way.at[k]) + a->way.metres[k] : way_home(a, a->pos, NULL);
    }
    return a->back_m < 0 ? ave_distance(a->pos, home(a)) : a->back_m;
}
static float alt_now(const ave_t *a) { return (float)a->alt_mm / 1000.f; }
/* Off its reserved way, the height to come home: between two of the server, and never lower than it is. 0: the one it has */
static uint16_t own_height(const ave_t *a, float from)
{
    uint32_t h = a->cfg.home_alt_m;
    while (h && (float)h < from - 2.f) h += a->cfg.apart_m;
    return h > a->cfg.max_alt_m ? 0 : (uint16_t)h;
}
/* What it goes up and down to come home from there, for the battery */
static float up_and_down(const ave_t *a, bool reserved, float from, float metres)
{
    float h = reserved || metres < NO_CLIMB_M ? 0 : (float)own_height(a, from);
    return h > from ? 2.f * h - from : from;
}
static bool enough_back(ave_t *a)
{
    float m = back(a);
    bool reserved = a->node >= 0 || ave_way_corner(&a->way, a->leg, a->pos) >= 0;
    return a->has_battery && (float)a->battery > cost(a, m, up_and_down(a, reserved, alt_now(a), m)) + a->cfg.reserve_pct;
}

/* ---- autopilot ---- */

static void mav_out(ave_t *a, const uint8_t *b, size_t n) { if (n) a->ops->mav_write(a->ctx, b, n); }

static void command(ave_t *a, uint16_t cmd, float p1, float p2, float p3, float p5, float p6, float p7)
{
    uint8_t b[MAV_FRAME_MAX];
    const float p[7] = { p1, p2, p3, 0, p5, p6, p7 };
    mav_out(a, b, mav_command(&a->tx, cmd, p, b));
}

/* Asks for a flight mode until the autopilot is in it. If it was and now it is not, somebody else decided: let them */
static bool in_mode(ave_t *a, uint8_t mode)
{
    if (a->want != mode) { a->want = mode; a->want_seen = false; }
    if (a->copter_mode == mode) { a->want_seen = true; return true; }
    if (a->want_seen) {
        say(a, "somebody else changed the flight mode: it has the control");
        a->goal = AVE_OTHER;
        a->answer = false;
        a->want = -1;
        return false;
    }
    command(a, MAV_CMD_DO_SET_MODE, 1, mode, 0, 0, 0, 0);
    return false;
}

static void fly_to(ave_t *a, ave_place_t p, float alt)
{
    uint8_t b[MAV_FRAME_MAX];
    if (!a->speed_set) {
        command(a, MAV_CMD_DO_CHANGE_SPEED, 1, (float)(a->speed_dms ? a->speed_dms : a->cfg.cruise_dms) / 10.f, -1, 0, 0, 0);
        a->speed_set = true;
    }
    mav_out(a, b, mav_goto(&a->tx, a->now, p.lat, p.lon, alt, b));
}

/* ---- messages to the radio ---- */

static ave_out_t *queue(ave_t *a, uint8_t net, const uint8_t dest[6], bool reliable, uint16_t type, const uint8_t *data, size_t len, uint32_t wait)
{
    ave_out_t *o = NULL;
    if (!len || len > sizeof o->data) return NULL;
    for (int i = 0; i < AVE_QUEUE && !o; i++) if (!a->out[i].used) o = &a->out[i];
    for (int i = 0; i < AVE_QUEUE && !o; i++) if (a->out[i].type != TRINO_ALERT && i != a->asking) o = &a->out[i];    /* an alert is worth more */
    if (!o) return NULL;
    *o = (ave_out_t){ .used = true, .reliable = reliable, .net = net, .type = type, .len = (uint8_t)len, .at = a->now + wait };
    memcpy(o->dest, dest, 6);
    memcpy(o->data, data, len);
    return o;
}

static void reply(ave_t *a, uint8_t net, const uint8_t to[6], bool one, uint32_t id, uint8_t result, uint8_t data)
{
    uint8_t b[16];
    size_t n = trino_reply_encode(&(trino_reply_t){ a->cfg.short_id, id, result, data }, b, sizeof b);
    for (int i = 0; i < AVE_QUEUE; i++)     /* the three copies of an order get one answer */
        if (a->out[i].used && !a->out[i].sent && a->out[i].type == TRINO_REPLY && a->out[i].len == n && !memcmp(a->out[i].data, b, n)) return;
    /* To whoever asked, with acknowledgement. An order for many: to any Centinela, and not all at once */
    if (one) queue(a, net, to, true, TRINO_REPLY, b, n, 0);
    else queue(a, 0, ARIS_ALL, false, TRINO_REPLY, b, n, 1 + rnd(a, 3000));
}

bool ave_alert(ave_t *a, uint8_t cls, uint8_t confidence, int32_t lat, int32_t lon, uint8_t sensor, uint16_t error_m)
{
    uint8_t b[32];
    uint32_t t = 0;
    if (!clock_now(a, &t)) t = 0;
    if (!a->alert_id) a->alert_id = a->ops->random(a->ctx) | 1u;
    size_t n = trino_alert_encode(&(trino_alert_t){ .short_id = a->cfg.short_id, .id = a->alert_id, .time = t, .cls = cls, .confidence = confidence,
                                                    .sensor = sensor, .lat_e7 = lat, .lon_e7 = lon, .error_m = error_m }, b, sizeof b);
    bool to_one = a->best_tower >= 0;
    if (!n || !queue(a, 0, to_one ? a->cfg.towers[a->best_tower] : ARIS_ALL, to_one, TRINO_ALERT, b, n, 0)) return false;
    a->alert_id++;
    return true;
}

bool ave_alert_line(ave_t *a, const char *l)
{
    int64_t cls, conf, lat, lon, sensor, error;
    if (strncmp(l, "alert ", 6)) return false;
    l += 6;
    if (!ave_number(&l, 0, 0, 255, &cls) || !ave_number(&l, 0, 0, 255, &conf) || !ave_number(&l, 7, -900000000, 900000000, &lat) || !ave_number(&l, 7, -1800000000, 1800000000, &lon) ||
        !ave_number(&l, 0, 0, 255, &sensor) || !ave_number(&l, 0, 0, 65535, &error) || (*l && *l != '\n')) return false;
    return ave_alert(a, (uint8_t)cls, (uint8_t)conf, (int32_t)lat, (int32_t)lon, (uint8_t)sensor, (uint16_t)error);
}

/* ---- the camera program ---- */

#define EYES_LOST_MS 3000u
#define POSE_OLD_MS  1000u

bool ave_eyes_line(ave_t *a, const char *l)
{
    static const struct { const char *word; uint8_t eyes; } states[] = { { "starting ", TRINO_NOT_LOOKING }, { "ready ", TRINO_SEES }, { "standby ", TRINO_NOT_LOOKING }, { "hot ", TRINO_SEES_SLOWLY }, { "fault ", TRINO_BLIND } };
    int64_t fps, celsius;
    if (strncmp(l, "eyes ", 5)) return false;
    l += 5;
    for (size_t i = 0; i < sizeof states / sizeof *states; i++) {
        size_t n = strlen(states[i].word);
        if (strncmp(l, states[i].word, n)) continue;
        l += n;
        if (!ave_number(&l, 1, -10, 10000, &fps) || !ave_number(&l, 0, -60, 200, &celsius) || (*l && *l != '\n')) return false;
        a->eyes_spoke = true;
        a->eyes_said = states[i].eyes;
        a->eyes_at = a->now;
        return true;
    }
    return false;
}

bool ave_eyes_here(const ave_t *a) { return a->eyes_spoke && SINCE(a, a->eyes_at) < EYES_LOST_MS; }
trino_eyes_t ave_eyes(const ave_t *a) { return ave_eyes_here(a) ? (trino_eyes_t)a->eyes_said : TRINO_BLIND; }

/* Where the drone is and how it leans, for the camera program: "pose T_MS LAT LON ALT_M YAW PITCH ROLL ARMED".
 * Nothing at all is better than an old place: it would put an alert where there is nobody */
static void say_pose(ave_t *a, float roll, float pitch, float yaw)
{
    if (!a->ops->pose || !a->has_pos || SINCE(a, a->pos_at) > POSE_OLD_MS || (a->cfg.gnss && (a->fix < 3 || SINCE(a, a->fix_at) > 3000))) return;
    if (!isfinite(roll) || !isfinite(pitch) || !isfinite(yaw)) return;
    char t[128];
    const float s = (float)SINCE(a, a->pos_at) / 1000.f, deg = 57.29578f;
    const ave_place_t p = ave_offset(a->pos, (float)a->north_cms / 100.f * s, (float)a->east_cms / 100.f * s);
    float y = fmodf(yaw * deg + 360.f, 360.f);
    if (y >= 359.95f) y = 0;                        /* it would be written 360.0 */
    snprintf(t, sizeof t, "pose %lu %.7f %.7f %.1f %.1f %.1f %.1f %d", (unsigned long)a->now, p.lat / 1e7, p.lon / 1e7, (double)((float)a->alt_mm / 1000.f - (float)a->down_cms / 100.f * s),
             (double)y, (double)(pitch * deg), (double)(roll * deg), a->armed);
    a->ops->pose(a->ctx, t);
}

/* ---- goals ---- */

static void set_goal(ave_t *a, ave_goal_t g)
{
    a->goal = g;
    a->paused = AVE_IDLE;
    a->goal_at = a->step_at = a->now;
    a->want = -1;
    a->want_seen = a->speed_set = a->fault = a->answer = false;
    a->climbing = !airborne(a);
    a->stopping = a->lifted = a->landing = a->last_resort = false;
    a->up_from = a->pos;
    a->upload = UPLOAD_NONE;
}

/* A place behind a drone that flies fast is not a place to stay: it would go on, turn round and come back */
static void stop_first(ave_t *a)
{
    a->stopping = airborne(a) && pos_ok(a) && a->speed_cms > 150;
    a->stop_at = a->now;
}

static void stay_here(ave_t *a)
{
    stop_first(a);
    a->target = a->pos;
    a->alt_m = (uint16_t)(alt_now(a) < 2 ? 2 : alt_now(a) > 60000 ? 60000 : alt_now(a) + 0.5f);
    a->climbing = false;
}

/* Lower than where it has to fly: first up, over the place where it is, and then it moves */
static void climb_first(ave_t *a, uint16_t to)
{
    a->up_from = a->pos;
    a->climbing = !airborne(a) || alt_now(a) < (float)to - 2.f;
    if (a->climbing) stop_first(a);
}

static void start_home(ave_t *a)
{
    set_goal(a, AVE_RETURN);
    stay_here(a);
    a->stopping = false;
    if (a->alt_m < a->cfg.min_alt_m) a->alt_m = a->cfg.min_alt_m;
    if (a->alt_m > a->cfg.max_alt_m) a->alt_m = a->cfg.max_alt_m;
    a->speed_dms = 0;
    a->back_best = INFINITY;
    a->back_better = a->now;
    /* By the reserved way. If it was already on it and somebody stopped it, by the same place */
    if (!airborne(a) || !pos_ok(a)) return;
    if (a->node < 0) a->node = ave_way_corner(&a->way, a->leg, a->pos);
    if (a->node >= 0 && !ave_leg_free(&a->cfg, a->pos, a->way.at[a->node])) a->node = -1;
    if (a->node < 0 && a->way.n) say(a, "far from its reserved way: it chooses another");
    /* Any other way may cross that of another drone, or an obstacle. First up to where nobody travels, and then it moves */
    const uint16_t h = own_height(a, alt_now(a));
    if (a->node < 0 && h && ave_distance(a->pos, home(a)) > NO_CLIMB_M) a->alt_m = h;
    a->climbing = alt_now(a) < (float)a->alt_m - 1.f && !ave_no_fly(&a->cfg, a->pos) && ave_inside(a->cfg.fence, a->cfg.n_fence, a->pos);
}

static void go_home(ave_t *a, const char *why)
{
    if (a->goal == AVE_RETURN || a->goal == AVE_LAND || (a->goal == AVE_OTHER && (a->copter_mode == COPTER_RTL || a->copter_mode == COPTER_LAND || a->copter_mode == COPTER_SMART_RTL))) return;
    say(a, why);
    start_home(a);
}

static void no_way(ave_t *a) { a->way.n = 0; a->node = -1; }

static void finished(ave_t *a)
{
    if (a->answer) reply(a, a->answer_net, a->answer_to, !same(a->answer_to, ARIS_ALL), a->order_id, TRINO_FINISHED, 0);
    a->answer = false;
}

static void arrived(ave_t *a)                /* the goal is done: stay in the air */
{
    finished(a);
    a->goal = AVE_HOLD;
    a->want = -1;
    if (a->link == AVE_LINK_FINISHING) { a->link = AVE_LINK_HOLDING; a->link_since = a->now; }
}

static ave_place_t vertex(const ave_t *a, int k)
{
    float w = 6.2831853f * (float)k / VERTICES;
    return ave_offset(a->centre, (float)a->radius_m * cosf(w), (float)a->radius_m * sinf(w));
}

static void upload_item(ave_t *a, uint16_t seq)
{
    uint8_t b[MAV_FRAME_MAX];
    if (seq == 0) mav_out(a, b, mav_mission_item(&a->tx, 0, MAV_CMD_WAYPOINT, 0, 0, home(a).lat, home(a).lon, 0, b));      /* ArduPilot keeps home here */
    else if (seq <= a->n_route) {
        const trino_point_t *p = &a->route[seq - 1];
        mav_out(a, b, mav_mission_item(&a->tx, seq, MAV_CMD_WAYPOINT, p->wait_s, 0, p->lat_e7, p->lon_e7, p->alt_m, b));
    } else mav_out(a, b, mav_mission_item(&a->tx, seq, MAV_CMD_DO_JUMP, 1, a->laps ? (float)(a->laps - 1) : -1.f, 0, 0, 0, b));
}
static uint16_t mission_len(const ave_t *a) { return (uint16_t)(1 + a->n_route + (a->laps != 1)); }

static void upload_step(ave_t *a)
{
    uint8_t b[MAV_FRAME_MAX];
    if (a->upload == UPLOAD_NONE) { a->upload = UPLOAD_RUNNING; a->upload_at = a->now; a->upload_try = a->now - 5000; }
    if (a->upload != UPLOAD_RUNNING) return;
    if (SINCE(a, a->upload_at) > 30000) { a->upload = UPLOAD_FAILED; return; }
    if (SINCE(a, a->upload_try) < 2000) return;         /* it is asking for items */
    a->upload_try = a->now;
    mav_out(a, b, mav_mission_count(&a->tx, mission_len(a), b));
}

/* From corner to corner until it is over the nest, and down. RTL would first climb: it is only for when Ave cannot do it */
static void come_home(ave_t *a)
{
    ave_place_t next;
    if (a->last_resort) { in_mode(a, COPTER_RTL); return; }
    if (!a->landing && airborne(a)) {
        float left = -1;
        if (a->node >= 0 && pos_ok(a)) {
            const ave_way_t *w = &a->way;
            while (w->next[a->node] != TRINO_NEST && ave_distance(a->pos, w->at[a->node]) < NEAR_M) a->node = w->next[a->node];
            next = w->at[a->node];
            left = ave_distance(a->pos, next) + w->metres[a->node];
            if (w->next[a->node] == TRINO_NEST && ave_distance(a->pos, next) < LAST_M) next = home(a);       /* the way ends 10 m from it, at most */
        } else if (pos_ok(a)) left = way_home(a, a->pos, &next);
        if (alt_now(a) >= (float)a->alt_m - 1.f || left < NEAR_M || SINCE(a, a->goal_at) > CLIMB_MAX_MS + a->alt_m * 600u) a->climbing = false;
        if (a->climbing && left >= 0) { next = a->up_from; a->back_better = a->now; }
        else if (left < a->back_best - 5.f) { a->back_best = left; a->back_better = a->now; }
        if (left < 0 || SINCE(a, a->back_better) > STUCK_MS) {
            say(a, left < 0 ? "no way home that it can see: the autopilot alone" : "it does not come closer: the autopilot alone");
            a->last_resort = true;
            in_mode(a, COPTER_RTL);
            return;
        }
        if (!a->climbing && ave_distance(a->pos, home(a)) < OVER_M && a->speed_cms < 80) a->landing = true;
        else { if (in_mode(a, COPTER_GUIDED)) fly_to(a, next, a->alt_m); return; }
    }
    in_mode(a, COPTER_LAND);
}

/* Once every half second: compares what there is with what is wanted, and asks for the difference.
 * So a command that got lost, or an autopilot that restarted, needs nothing special. */
static void step(ave_t *a)
{
    ave_goal_t g = a->goal;
    if (g == AVE_IDLE || !ap_ok(a)) return;
    if (g == AVE_OTHER) { if (!a->armed) a->goal = AVE_IDLE; return; }
    if (g == AVE_RETURN || g == AVE_LAND) {
        if (!a->armed) { finished(a); a->goal = AVE_IDLE; a->want = -1; no_way(a); }
        else if (g == AVE_LAND) in_mode(a, COPTER_LAND);
        else come_home(a);
        return;
    }
    if (g == AVE_HOLD && !a->armed) { a->goal = AVE_IDLE; return; }
    if (a->stopping) {
        if (pos_ok(a) && a->speed_cms > 80 && SINCE(a, a->stop_at) < 10000) { in_mode(a, COPTER_BRAKE); return; }
        a->stopping = false;
        a->up_from = a->pos;
        if (g == AVE_HOLD || g == AVE_ROUTE) a->target = a->pos;
    }
    if (g == AVE_ROUTE && a->upload != UPLOAD_DONE) {
        upload_step(a);
        if (a->upload == UPLOAD_FAILED) {
            say(a, "the autopilot does not take the route");
            a->fault = true;
            a->answer = false;
            if (airborne(a)) { stay_here(a); a->goal = AVE_HOLD; } else a->goal = AVE_IDLE;
        } else if (airborne(a) && in_mode(a, COPTER_GUIDED)) fly_to(a, a->target, a->alt_m);
        a->goal_at = a->now;                            /* the time to take off counts from here */
        return;
    }
    if (a->climbing) {
        float want = g == AVE_ROUTE ? a->route[0].alt_m : a->alt_m;
        if (airborne(a) && alt_now(a) >= want - 1.f) a->climbing = false;
        else if (SINCE(a, a->goal_at) > TAKEOFF_MAX_MS && !airborne(a)) {
            say(a, "it does not take off");
            command(a, MAV_CMD_ARM, 0, 0, 0, 0, 0, 0);  /* the autopilot refuses if it is flying */
            a->goal = AVE_IDLE;
            a->answer = false;
            a->fault = true;
        } else if (in_mode(a, COPTER_GUIDED)) {
            if (!a->armed) command(a, MAV_CMD_ARM, 1, 0, 0, 0, 0, 0);
            else if (!airborne(a)) { command(a, MAV_CMD_TAKEOFF, 0, 0, 0, 0, 0, want); a->lifted = true; a->up_from = a->pos; }
            else if (!a->lifted || SINCE(a, a->goal_at) > TAKEOFF_MAX_MS) fly_to(a, a->up_from, want);     /* a take-off ends by itself */
        }
        if (a->climbing) return;
    }
    if (!a->armed) { a->goal = AVE_IDLE; a->answer = false; return; }       /* it landed or was switched off without us */
    if (g == AVE_ROUTE) {
        if (!a->mission_started) { command(a, 224, 1, 1, 0, 0, 0, 0); a->mission_started = true; }     /* from the first point, laps to zero */
        in_mode(a, COPTER_AUTO);
        return;
    }
    if (g == AVE_HOLD && !pos_ok(a)) { in_mode(a, COPTER_LOITER); return; }
    if (!in_mode(a, COPTER_GUIDED)) return;
    if (g == AVE_ORBIT) {
        a->target = vertex(a, a->vertex);
        if (pos_ok(a) && ave_distance(a->pos, a->target) < NEAR_M + 0.15f * (float)a->radius_m) {
            a->vertex = (uint8_t)((a->vertex + (a->anticlockwise ? VERTICES - 1 : 1)) % VERTICES);
            if (a->vertices++ == VERTICES) {            /* back where it began */
                a->vertices = 1;
                if (a->link == AVE_LINK_FINISHING || (a->laps && ++a->laps_done >= a->laps)) { arrived(a); return; }
            }
            a->target = vertex(a, a->vertex);
        }
    }
    fly_to(a, a->target, a->alt_m);
    if (g == AVE_GO && pos_ok(a) && ave_distance(a->pos, a->target) < NEAR_M && fabsf(alt_now(a) - (float)a->alt_m) < 2.f) arrived(a);
}

/* ---- orders ---- */

static bool alt_ok(const ave_t *a, uint16_t alt) { return alt >= a->cfg.min_alt_m && alt <= a->cfg.max_alt_m; }
static bool leg_ok(const ave_t *a, ave_place_t p, ave_place_t q) { return ave_leg_free(&a->cfg, p, q); }

/* The parts that arrived, as one list. 0 if one is missing */
static int route_build(const ave_t *a, trino_point_t *out)
{
    int n = 0;
    for (int i = 0; i < a->parts; i++) {
        if (!a->part_n[i]) return 0;
        memcpy(out + n, a->part[i], sizeof *out * a->part_n[i]);
        n += a->part_n[i];
    }
    return n;
}

static bool enough(const ave_t *a, float metres, float height) { return a->has_battery && (float)a->battery > cost(a, metres, height) + a->cfg.reserve_pct; }

/* Metres home from the last place of a flight, or < 0 if there is no way. With an order that has a reserved way, only that one counts */
static float from_there(ave_t *a, const trino_order_t *o, ave_place_t last) { return o->way_id ? a->way_in.metres[a->way_in.corners - 1] : way_home(a, last, NULL); }

static uint8_t reserved_way(const ave_t *a, const trino_order_t *o)
{
    if (!o->way_id) return TRINO_ACCEPTED;
    if (a->way_in.id != o->way_id || !a->way_in.n) return TRINO_NO_ROUTE;       /* missing, or a part of it: what it flies now does not change */
    return ave_way_safe(&a->way_in, &a->cfg, home(a), a->pos) ? TRINO_ACCEPTED : TRINO_OUTSIDE;
}
static void take_way(ave_t *a, const trino_order_t *o)
{
    no_way(a);
    a->leg = 0;
    if (o->way_id) a->way = a->way_in;
}

static uint8_t obey(ave_t *a, const trino_order_t *o, uint8_t *data)
{
    ave_place_t p = { o->lat_e7, o->lon_e7 };
    bool moves = o->op == TRINO_GO || o->op == TRINO_ORBIT || o->op == TRINO_FLY_ROUTE;
    float climb = airborne(a) ? alt_now(a) : 0;

    if (o->op == TRINO_SIGNAL) {
        if (o->bits & ~a->cfg.signals || !a->ops->signal) return TRINO_NOT_SUPPORTED;
        a->ops->signal(a->ctx, o->bits, o->message_id);
        return TRINO_ACCEPTED;
    }
    if (!ap_ok(a) || piloted(a)) return TRINO_NOT_SUPPORTED;            /* nobody to give the order to, or a person flies */
    if ((moves || o->op == TRINO_LOOK) && !pos_ok(a)) return TRINO_OUTSIDE;     /* the limits cannot be checked */

    if (moves) {
        uint8_t r = reserved_way(a, o);
        if (r != TRINO_ACCEPTED) return r;
    }

    switch (o->op) {
    case TRINO_GO:
        if (!alt_ok(a, o->alt_m) || o->speed_dms > a->cfg.max_dms || !leg_ok(a, a->pos, p) || (o->way_id && !ave_way_covers(&a->way_in, &p, 1, false)) || from_there(a, o, p) < 0) return TRINO_OUTSIDE;
        if (!enough(a, ave_distance(a->pos, p) + from_there(a, o, p), fabsf(o->alt_m - climb) + up_and_down(a, o->way_id, o->alt_m, from_there(a, o, p)))) return TRINO_LOW_BATTERY;
        set_goal(a, AVE_GO);
        take_way(a, o);
        a->target = p;
        a->alt_m = o->alt_m;
        a->speed_dms = o->speed_dms;
        climb_first(a, a->alt_m);
        return TRINO_ACCEPTED;
    case TRINO_ORBIT: {
        ave_place_t c0 = a->centre;
        uint16_t r0 = a->radius_m;
        int k0 = 0;
        bool anti = false;
        ave_place_t ring[VERTICES];
        const ave_place_t begin = o->way_id && a->way_in.loop != TRINO_NO_LOOP ? a->way_in.at[a->way_in.loop] : a->pos;        /* the reserved one says where */
        bool ok = alt_ok(a, o->alt_m) && o->radius_m >= 5 && o->radius_m <= 1000 && ave_inside(a->cfg.fence, a->cfg.n_fence, p);
        a->centre = p;
        a->radius_m = o->radius_m;
        for (int k = 0; k < VERTICES && ok; k++) {
            ok = leg_ok(a, vertex(a, k), vertex(a, (k + 1) % VERTICES));
            if (ave_distance(begin, vertex(a, k)) < ave_distance(begin, vertex(a, k0))) k0 = k;
        }
        ok = ok && leg_ok(a, a->pos, vertex(a, k0)) && from_there(a, o, vertex(a, k0)) >= 0;
        if (ok && o->way_id) {                          /* and in which direction */
            for (int k = 0; k < VERTICES; k++) ring[k] = vertex(a, (k0 + k) % VERTICES);
            if (!ave_way_covers(&a->way_in, ring, VERTICES, true)) {
                anti = true;
                for (int k = 0; k < VERTICES; k++) ring[k] = vertex(a, (k0 + VERTICES - k) % VERTICES);
                ok = ave_way_covers(&a->way_in, ring, VERTICES, true);
            }
        }
        float way = ave_distance(a->pos, vertex(a, k0)) + 6.2831853f * (float)o->radius_m * (float)(o->turns ? o->turns : 1);
        bool power = ok && enough(a, way + from_there(a, o, vertex(a, k0)), fabsf(o->alt_m - climb) + up_and_down(a, o->way_id, o->alt_m, from_there(a, o, vertex(a, k0))));
        if (!power) { a->centre = c0; a->radius_m = r0; return ok ? TRINO_LOW_BATTERY : TRINO_OUTSIDE; }
        set_goal(a, AVE_ORBIT);
        take_way(a, o);
        a->anticlockwise = anti;
        a->vertex = (uint8_t)k0;
        a->vertices = a->laps_done = 0;
        a->laps = o->turns;
        a->alt_m = o->alt_m;
        a->speed_dms = 0;
        climb_first(a, a->alt_m);
        return TRINO_ACCEPTED;
    }
    case TRINO_FLY_ROUTE: {
        /* Checked where it arrived, copied only when it is good: the one being flown does not change before */
        trino_point_t *r = NULL;
        ave_place_t at = a->pos, first = { 0, 0 }, all[AVE_POINTS];
        float way = 0, top = 0, lap = 0, h = climb, up = 0;
        int n = 0;
        if (!a->parts || a->route_id != o->route_id) return TRINO_NO_ROUTE;
        for (int i = 0; i < a->parts; i++) if (!a->part_n[i]) return TRINO_NO_ROUTE;
        for (int i = 0; i < a->parts; i++) for (int k = 0; k < a->part_n[i]; k++, n++) {
            r = &a->part[i][k];
            ave_place_t q = { r->lat_e7, r->lon_e7 };
            if (!alt_ok(a, r->alt_m) || !leg_ok(a, at, q)) return TRINO_OUTSIDE;
            all[n] = q;
            float d = ave_distance(at, q) + (float)r->wait_s * (float)a->cfg.return_dms / 10.f;     /* waiting also spends */
            if (n) lap += d; else { way = d; first = q; }
            up += fabsf(r->alt_m - h);
            h = r->alt_m;
            if (h > top) top = h;
            at = q;
        }
        if (o->turns != 1) {
            if (!leg_ok(a, at, first)) return TRINO_OUTSIDE;
            lap += ave_distance(at, first);
        }
        if ((o->way_id && !ave_way_covers(&a->way_in, all, n, o->turns != 1)) || from_there(a, o, at) < 0) return TRINO_OUTSIDE;
        if (!enough(a, way + lap * (float)(o->turns ? o->turns : 1) + from_there(a, o, at), up * (float)(o->turns ? o->turns : 1) + up_and_down(a, o->way_id, top, from_there(a, o, at)))) return TRINO_LOW_BATTERY;
        set_goal(a, AVE_ROUTE);
        take_way(a, o);
        a->n_route = (uint8_t)route_build(a, a->route);
        a->laps = o->turns;
        a->laps_done = 0;
        a->mission_started = false;
        a->speed_dms = 0;
        if (airborne(a)) stay_here(a); else a->alt_m = a->route[0].alt_m;
        climb_first(a, a->route[0].alt_m);
        return TRINO_ACCEPTED;
    }
    case TRINO_HOLD:
        if (!a->armed) { a->goal = AVE_IDLE; return TRINO_ACCEPTED; }
        set_goal(a, AVE_HOLD);
        stay_here(a);
        return TRINO_ACCEPTED;
    case TRINO_LAND:
    case TRINO_RETURN: {
        bool here = !a->armed;                          /* already on the ground */
        for (int i = 0; i < a->cfg.n_zones && !here && o->op == TRINO_LAND && pos_ok(a); i++)
            here = ave_distance(a->pos, a->cfg.zones[i].at) < a->cfg.zones[i].radius_m;
        here = here && (!a->armed || !ave_no_fly(&a->cfg, a->pos));
        *data = o->op == TRINO_LAND && !here;
        if (o->op == TRINO_LAND && here) set_goal(a, AVE_LAND); else start_home(a);
        return TRINO_ACCEPTED;
    }
    case TRINO_LOOK:
        if (!ave_inside(a->cfg.fence, a->cfg.n_fence, p) || ave_no_fly(&a->cfg, p)) return TRINO_OUTSIDE;     /* also privacy: it does not look at the neighbours */
        if (airborne(a) && !enough_back(a)) return TRINO_LOW_BATTERY;
        command(a, MAV_CMD_DO_SET_ROI_LOCATION, 0, 0, 0, (float)p.lat * 1e-7f, (float)p.lon * 1e-7f, 0);
        a->looking = true;
        return TRINO_ACCEPTED;
    default:
        return TRINO_NOT_SUPPORTED;
    }
}

static int find(const uint8_t (*list)[6], int n, const uint8_t mac[6])
{
    for (int i = 0; i < n; i++) if (same(list[i], mac)) return i;
    return -1;
}
static int tower(const ave_t *a, const uint8_t mac[6]) { return find(a->cfg.towers, a->cfg.n_towers, mac); }
/* Who may give orders, routes and the time. ARIS signs the address of the origin, but with the key that all the nodes share:
 * this stops a drone that somebody else controls, not whoever takes the key out of one and writes his own messages */
static bool may_order(const ave_t *a, const uint8_t mac[6]) { return tower(a, mac) >= 0 || find(a->cfg.repeaters, a->cfg.n_repeaters, mac) >= 0; }

void ave_order(ave_t *a, uint8_t net, const uint8_t origin[6], bool authenticated, const uint8_t *p, size_t len)
{
    trino_order_t o;
    uint32_t t = 0;
    uint8_t data = 0, result;

    /* The order of the checks is that of TRINO.md */
    if (!authenticated || !may_order(a, origin)) return;
    if (trino_order_head(&o, p, len) != TRINO_OK) return;

    if (a->cfg.repeat && net == 1 && len <= sizeof a->out[0].data) {    /* also those for others */
        bool said = !clock_now(a, &t) || (uint64_t)o.issued_at + o.validity_s < t;
        for (int i = 0; i < a->n_said; i++) said |= a->said[i] == o.id;
        if (!said && queue(a, 0, ARIS_ALL, false, TRINO_ORDER, p, len, 100 + rnd(a, 1500))) {
            a->said[a->said_at] = o.id;
            a->said_at = (uint8_t)((a->said_at + 1) % AVE_SEEN);
            if (a->n_said < AVE_SEEN) a->n_said++;
        }
    }

    bool mine = o.dest == TRINO_TO_ALL || (o.dest == TRINO_TO_ONE && o.target == a->cfg.short_id), one = o.dest == TRINO_TO_ONE;
    for (int i = 0; i < a->cfg.n_groups; i++) mine |= o.dest == TRINO_TO_GROUP && o.target == a->cfg.groups[i];
    if (!mine) return;

    for (int i = 0; i < a->n_seen; i++) if (a->seen[i].id == o.id) {
        if (one) reply(a, net, origin, true, o.id, TRINO_REPEATED, a->seen[i].result);
        return;
    }

    bool clock = clock_now(a, &t);
    /* An order from the future means that our clock is behind, or that it is not good. To stop and to come home are always
     * safe, and ARIS already refuses messages that somebody recorded: those two are obeyed. The rest needs a good clock */
    const bool slow = clock && o.issued_at > (uint64_t)t + 5;
    if ((!clock || slow) && o.op != TRINO_HOLD && o.op != TRINO_RETURN) {
        reply(a, net, origin, one, o.id, TRINO_NO_CLOCK, 0);            /* not remembered: another copy may find a clock */
        return;
    }
    if (clock && t > (uint64_t)o.issued_at + o.validity_s) result = TRINO_EXPIRED;
    else {
        trino_err_t e = trino_order_args(&o, p, len);
        result = e == TRINO_OK ? obey(a, &o, &data) : e == TRINO_ERR_UNSUPPORTED ? TRINO_NOT_SUPPORTED : TRINO_MALFORMED;
    }
    a->seen[a->seen_at].id = o.id;
    a->seen[a->seen_at].result = result;
    a->seen_at = (uint8_t)((a->seen_at + 1) % AVE_SEEN);
    if (a->n_seen < AVE_SEEN) a->n_seen++;
    reply(a, net, origin, one, o.id, result, data);
    if (result != TRINO_ACCEPTED) return;
    a->has_order = true;
    a->last_order = o.id;
    if (o.op == TRINO_LOOK || o.op == TRINO_SIGNAL) return;
    a->order_id = o.id;
    a->answer = o.op != TRINO_HOLD;
    a->answer_net = net;
    memcpy(a->answer_to, one ? origin : ARIS_ALL, 6);
    if (a->link != AVE_LINK_OK) a->link = AVE_LINK_OK;                  /* somebody is there after all */
    a->link_at = a->now;
}

static void on_route(ave_t *a, const aris_msg_t *m)
{
    trino_route_t r;
    if (!m->authenticated || !may_order(a, m->origin) || !a->has_mac || !same(m->dest, a->mac)) return;         /* a route is always for one drone */
    if (trino_route_decode(&r, m->data, m->len) != TRINO_OK) return;
    if (!a->parts || r.id != a->route_id || r.parts != a->parts) {
        memset(a->part_n, 0, sizeof a->part_n);
        a->route_id = r.id;
        a->parts = r.parts;
    }
    a->part_n[r.part] = r.n;
    memcpy(a->part[r.part], r.points, sizeof r.points);
}

static void on_home(ave_t *a, const aris_msg_t *m)
{
    trino_home_t h;
    if (!m->authenticated || !may_order(a, m->origin) || trino_home_decode(&h, m->data, m->len) != TRINO_OK) return;
    if (h.short_id == a->cfg.short_id) ave_way_part(&a->way_in, &h);
    else if (a->cfg.repeat && m->net == 1) queue(a, 0, ARIS_ALL, false, TRINO_HOME, m->data, m->len, rnd(a, 100));     /* before its order, which waits longer */
}

/* ---- radio ---- */

static void link_alive(ave_t *a) { a->linked = true; a->link_at = a->now; }

static void aris_out(ave_t *a, uint8_t type) { uint8_t b[8]; a->ops->aris_write(a->ctx, b, aris_frame(type, NULL, 0, b, sizeof b)); }

static void sent_or_not(ave_t *a, ave_out_t *o, bool ok)               /* the end of a message with acknowledgement */
{
    if (ok || o->type != TRINO_ALERT || ++o->tries > 3) { o->used = false; return; }
    memcpy(o->dest, ARIS_ALL, 6);                                      /* that Centinela does not answer: let any of them hear it */
    o->reliable = o->sent = false;
    o->at = a->now + 1000;
}

static void on_aris(void *ctx, uint8_t type, const uint8_t *p, size_t len)
{
    ave_t *a = ctx;
    aris_msg_t m;
    aris_info_t info;
    if (aris_message(type, p, len, &m)) {
        if (m.authenticated && tower(a, m.origin) >= 0) link_alive(a);
        if (m.typed && m.type == TRINO_ORDER) ave_order(a, m.net, m.origin, m.authenticated, m.data, m.len);
        else if (m.typed && m.type == TRINO_ROUTE) on_route(a, &m);
        else if (m.typed && m.type == TRINO_HOME) on_home(a, &m);
        else if (m.typed && m.type == TRINO_BEACON && m.authenticated && tower(a, m.origin) >= 0 && !a->cfg.gnss) {
            trino_beacon_t b;                                           /* one with GNSS has a better clock */
            if (trino_beacon_decode(&b, m.data, m.len) == TRINO_OK) ave_set_time(a, b.time, a->now);
        }
    } else if (type == ARIS_READY) {
        /* It restarted, or a radio that was missing appeared: the same report. After a restart its queue is lost and its handles begin again,
         * so an old one could be confirmed by the RESULT of another message. Ask who it is, and say again what was not confirmed */
        a->has_mac = false;
        a->info_at = a->now;
        a->asking = -1;
        for (int i = 0; i < AVE_QUEUE; i++) {
            ave_out_t *o = &a->out[i];
            if (!o->used || !o->sent) continue;
            o->sent = false;
            o->at = a->now;
            if (++o->tries > 5) o->used = false;
        }
    } else if (type == ARIS_IS_INFO && aris_info(p, len, &info)) {
        a->has_mac = info.state == 0;
        memcpy(a->mac, info.mac, 6);
    } else if (type == ARIS_IS_PEERS) {
        aris_peer_t q, best = { .metric = 255 };
        a->best_tower = -1;
        for (size_t i = 0; i < aris_peers(len); i++) {
            aris_peer(p, i, &q);
            int t = q.route && q.authenticated && q.net == 0 ? tower(a, q.mac) : -1;
            if (t < 0) continue;
            if (q.metric < best.metric || (q.metric == best.metric && q.snr > best.snr)) { best = q; a->best_tower = t; }
        }
    } else if (type == ARIS_IS_SENT && len >= 2 && a->asking >= 0) {
        if (a->asking < AVE_QUEUE) {
            ave_out_t *o = &a->out[a->asking];
            o->handle = (uint16_t)(p[0] << 8 | p[1]);
            o->sent = true;
            o->at = a->now + 60000;                                     /* time for its RESULT */
            if (!o->reliable) {
                bool again = o->type == TRINO_ALERT && ++o->tries < 6;  /* nobody confirms these: say it three times */
                o->used = again;
                o->sent = false;
                o->at = a->now + 5000;
            }
        }
        a->asking = -1;
    } else if (type == ARIS_ERROR && len >= 2 && p[0] == ARIS_SEND && a->asking >= 0) {
        if (a->asking < AVE_QUEUE) {
            ave_out_t *o = &a->out[a->asking];
            if (p[1] == ARIS_ERR_NO_RESOURCES && ++o->tries < 20) o->at = a->now + 100 + rnd(a, 200);
            else o->used = false;
        }
        a->asking = -1;
    } else if (type == ARIS_RESULT && len >= 3) {
        for (int i = 0; i < AVE_QUEUE; i++)
            if (a->out[i].used && a->out[i].sent && a->out[i].handle == (p[0] << 8 | p[1])) { sent_or_not(a, &a->out[i], p[2] == 1); break; }
    }
}

trino_mode_t ave_mode(const ave_t *a)
{
    if (!ap_ok(a) || a->fault) return TRINO_FAULT;
    if (!airborne(a)) return a->armed && (a->copter_mode == COPTER_RTL || a->copter_mode == COPTER_LAND) ? TRINO_LANDING :
                             a->goal == AVE_GO || a->goal == AVE_ORBIT || a->goal == AVE_ROUTE ? TRINO_TAKING_OFF : TRINO_IN_NEST;
    if (a->copter_mode == COPTER_LAND) return TRINO_LANDING;
    if (a->copter_mode == COPTER_RTL || a->copter_mode == COPTER_SMART_RTL || a->goal == AVE_RETURN) return TRINO_RETURNING;
    if (a->link != AVE_LINK_OK) return TRINO_NO_LINK;
    if (a->climbing && a->lifted && a->goal != AVE_OTHER) return TRINO_TAKING_OFF;
    if (a->goal == AVE_GO || a->goal == AVE_ROUTE) return TRINO_EN_ROUTE;
    return a->goal == AVE_ORBIT || (a->goal == AVE_HOLD && a->looking) ? TRINO_OBSERVING : TRINO_HOLDING;
}

static size_t state_frame(ave_t *a, uint8_t *out, size_t cap)
{
    uint8_t b[64];
    trino_state_t s = { .has_position = pos_ok(a), .has_altitude = pos_ok(a), .has_speed = pos_ok(a), .has_direction = pos_ok(a), .has_battery = a->has_battery,
                        .has_mode = true, .has_order = a->has_order, .lat_e7 = a->pos.lat, .lon_e7 = a->pos.lon, .alt_cm = a->alt_mm / 10, .speed_cms = a->speed_cms,
                        .dir_ddeg = (uint16_t)(a->course_cdeg / 10 % 3600), .battery = a->battery, .mode = (uint8_t)ave_mode(a), .short_id = a->cfg.short_id,
                        .last_order = a->last_order };
    s.has_no_fly = s.mode == TRINO_IN_NEST && a->cfg.no_fly_version;    /* it is loaded on the ground: in flight it does not change */
    s.no_fly = a->cfg.no_fly_version;
    s.has_eyes = a->cfg.eyes;
    s.eyes = (uint8_t)ave_eyes(a);
    size_t n = trino_state_encode(&s, b, sizeof b);
    return n ? aris_send_typed(0, ARIS_ALL, false, TRINO_STATE, b, n, out, cap) : 0;
}

static void radio(ave_t *a)
{
    uint8_t b[TRINO_MAX_LEN + 32];
    if (!a->has_mac && DUE(a, a->info_at)) { a->info_at = a->now + 2000; aris_out(a, ARIS_INFO); }
    if (DUE(a, a->peers_at)) { a->peers_at = a->now + 5000; aris_out(a, ARIS_PEERS); }

    if (a->asking >= 0 && SINCE(a, a->asked_at) > 500) {                /* the module said nothing */
        if (a->asking < AVE_QUEUE && ++a->out[a->asking].tries > 5) a->out[a->asking].used = false;
        a->asking = -1;
    }
    uint8_t mode = (uint8_t)ave_mode(a);
    if (mode != a->state_mode) {                                        /* news: do not wait for its turn */
        a->state_mode = mode;
        uint32_t soon = a->now + rnd(a, 500);
        if (SINCE(a, a->state_last) > 1000 && (int32_t)(a->state_at - soon) > 0) a->state_at = soon;
    }
    for (int i = 0; i < AVE_QUEUE; i++) if (a->out[i].used && a->out[i].sent && DUE(a, a->out[i].at)) sent_or_not(a, &a->out[i], false);
    if (a->asking >= 0 || !a->has_mac) return;                          /* without a radio or a network it would refuse, and the message would be lost */
    int k = -1;
    for (int i = 0; i < AVE_QUEUE; i++) {
        const ave_out_t *o = &a->out[i];
        if (o->used && !o->sent && DUE(a, o->at) && (k < 0 || (o->type == TRINO_ALERT && a->out[k].type != TRINO_ALERT))) k = i;
    }
    size_t n = 0;
    if (k >= 0) n = aris_send_typed(a->out[k].net, a->out[k].dest, a->out[k].reliable, a->out[k].type, a->out[k].data, a->out[k].len, b, sizeof b);
    else if (DUE(a, a->state_at)) {
        /* Not all at the same time: 10 % sooner or later */
        uint32_t every = a->cfg.state_ms * (mode == TRINO_IN_NEST ? 6 : 1);
        a->state_last = a->now;
        a->state_at = a->now + every - every / 10 + rnd(a, every / 5 + 1);
        k = AVE_QUEUE;
        n = state_frame(a, b, sizeof b);
    }
    if (!n) return;
    a->asking = k;
    a->asked_at = a->now;
    a->ops->aris_write(a->ctx, b, n);
}

/* ---- autopilot messages ---- */

static bool a_place(ave_place_t p) { return (p.lat || p.lon) && p.lat >= -900000000 && p.lat <= 900000000 && p.lon >= -1800000000 && p.lon <= 1800000000; }

static void on_mav(void *ctx, const mav_msg_t *m)
{
    ave_t *a = ctx;
    if (m->id == MAV_HEARTBEAT) {
        if (m->p[5] != 3) return;                       /* autopilot 3 = ArduPilot. Not a camera nor a ground station */
        if (a->ap_seen && m->sys != a->tx.target) return;
        if (!ap_ok(a)) a->ask_at = a->now;
        a->ap_seen = true;
        a->ap_at = a->now;
        a->tx.sys = a->tx.target = m->sys;
        a->tx.target_comp = m->comp;
        a->armed = m->p[6] & 0x80;
        a->copter_mode = m->p[0];
        return;
    }
    if (!a->ap_seen || m->sys != a->tx.target) return;
    switch (m->id) {
    case MAV_SYS_STATUS:
        a->has_battery = m->p[30] <= 100;               /* -1: it does not know */
        a->battery = m->p[30];
        break;
    case MAV_SYSTEM_TIME: {
        uint64_t s = mav_u64(m, 0) / 1000000u;
        if (a->cfg.gnss && s >= UNIX_2025 && s < UINT32_MAX) ave_set_time(a, (uint32_t)s, a->now);
        break;
    }
    case MAV_GPS_RAW_INT:
        a->fix = m->p[28];
        if (a->fix >= 3) { a->fix_at = a->now; a->gnss_alert = false; }
        break;
    case MAV_GLOBAL_POSITION_INT: {
        ave_place_t p = { mav_i32(m, 4), mav_i32(m, 8) };
        if (!a_place(p)) break;
        int16_t vx = (int16_t)mav_u16(m, 20), vy = (int16_t)mav_u16(m, 22);
        float v = sqrtf((float)vx * vx + (float)vy * vy), w = atan2f(vy, vx) * 57.29578f;
        a->pos = p;
        a->alt_mm = mav_i32(m, 16);
        a->speed_cms = (uint16_t)v;
        a->north_cms = vx;
        a->east_cms = vy;
        a->down_cms = (int16_t)mav_u16(m, 24);
        if (v > 50) a->course_cdeg = (uint16_t)((w < 0 ? w + 360.f : w) * 100.f);
        a->has_pos = true;
        a->pos_at = a->now;
        if (!a->armed) { a->home = p; a->has_home = true; }
        break;
    }
    case MAV_ATTITUDE: say_pose(a, mav_f32(m, 4), mav_f32(m, 8), mav_f32(m, 12)); break;
    case MAV_HOME_POSITION:
        if (!a_place((ave_place_t){ mav_i32(m, 0), mav_i32(m, 4) })) break;
        a->home = (ave_place_t){ mav_i32(m, 0), mav_i32(m, 4) };
        a->has_home = true;
        break;
    case MAV_MISSION_REQUEST:
    case MAV_MISSION_REQUEST_INT:
        if (a->goal != AVE_ROUTE || a->upload != UPLOAD_RUNNING || mav_u16(m, 0) >= mission_len(a)) break;
        a->upload_try = a->now;
        upload_item(a, mav_u16(m, 0));
        break;
    case MAV_MISSION_ACK:
        if (a->upload == UPLOAD_RUNNING) a->upload = m->p[2] ? UPLOAD_FAILED : UPLOAD_DONE;
        break;
    case MAV_MISSION_ITEM_REACHED:
        if (a->goal != AVE_ROUTE || a->upload != UPLOAD_DONE || !a->mission_started || mav_u16(m, 0) != a->n_route) break;
        if (a->laps_done < 255) a->laps_done++;
        if ((a->laps && a->laps_done >= a->laps) || a->link == AVE_LINK_FINISHING) {
            const trino_point_t *p = &a->route[a->n_route - 1];
            a->target = (ave_place_t){ p->lat_e7, p->lon_e7 };
            a->alt_m = p->alt_m;
            arrived(a);
        }
        break;
    default: break;
    }
}

static void ask_autopilot(ave_t *a)
{
    static const struct { uint16_t id; uint32_t us; } want[] = { { MAV_GLOBAL_POSITION_INT, 250000 }, { MAV_SYS_STATUS, 1000000 }, { MAV_SYSTEM_TIME, 1000000 }, { MAV_GPS_RAW_INT, 1000000 } };
    uint8_t b[MAV_FRAME_MAX];
    if (DUE(a, a->beat_at)) { a->beat_at = a->now + 1000; mav_out(a, b, mav_heartbeat(&a->tx, b)); }
    if (!ap_ok(a) || !DUE(a, a->ask_at)) return;
    a->ask_at = a->now + (pos_ok(a) ? 30000 : 5000);
    for (size_t i = 0; i < sizeof want / sizeof *want; i++) command(a, MAV_CMD_SET_MESSAGE_INTERVAL, want[i].id, (float)want[i].us, 0, 0, 0, 0);
    if (a->ops->pose) command(a, MAV_CMD_SET_MESSAGE_INTERVAL, MAV_ATTITUDE, 100000, 0, 0, 0, 0);
    if (a->armed) command(a, MAV_CMD_REQUEST_MESSAGE, MAV_HOME_POSITION, 0, 0, 0, 0, 0);
    if (!a->cfg.gnss && !a->armed && !pos_ok(a)) mav_out(a, b, mav_set_origin(&a->tx, a->cfg.start.lat, a->cfg.start.lon, 0, b));
}

/* ---- the rules that need no order ---- */

static void watch(ave_t *a)
{
    bool lost = a->linked && SINCE(a, a->link_at) > a->cfg.link_lost_ms;

    if (!airborne(a)) { a->link = AVE_LINK_OK; if (lost) a->best_tower = -1; return; }
    if (lost) a->best_tower = -1;
    if (a->cfg.gnss && !a->gnss_alert && a->fix < 3 && a->fix_at && SINCE(a, a->fix_at) > 3000)
        a->gnss_alert = ave_alert(a, 10, 100, a->pos.lat, a->pos.lon, 4, (uint16_t)(10 + a->speed_cms / 25));       /* what it knew, and 4 s of flight */
    if (piloted(a)) return;

    if (pos_ok(a) && a->way.n && a->node < 0 && a->goal != AVE_OTHER) a->leg = ave_way_leg(&a->way, a->leg, a->pos);
    if (pos_ok(a)) {
        if (a->has_battery && !enough_back(a)) go_home(a, "battery: it returns");
        if (ave_no_fly(&a->cfg, a->pos)) go_home(a, "inside a no-fly zone: it returns");
        if (!ave_inside(a->cfg.fence, a->cfg.n_fence, a->pos) || a->alt_mm > (a->cfg.max_alt_m + 5) * 1000) go_home(a, "outside the limits: it returns");
    }

    bool going = a->goal == AVE_GO || a->goal == AVE_ORBIT || a->goal == AVE_ROUTE;
    if (a->goal == AVE_RETURN || a->goal == AVE_LAND) { if (lost) a->link = AVE_LINK_RETURNING; else a->link = AVE_LINK_OK; return; }
    switch (a->link) {
    case AVE_LINK_OK:
    case AVE_LINK_RETURNING:
        if (!lost) { a->link = AVE_LINK_OK; break; }
        a->link_since = a->now;
        if (going && a->cfg.finish) { say(a, "no link: it finishes and returns"); a->link = AVE_LINK_FINISHING; break; }
        say(a, "no link: it waits");
        a->link = AVE_LINK_HOLDING;
        if (going) {
            a->paused = a->goal;
            a->paused_target = a->target;
            a->paused_alt_m = a->alt_m;
            a->goal = AVE_HOLD;
            a->want = -1;
            stay_here(a);
        }
        break;
    case AVE_LINK_FINISHING:
        if (!lost) a->link = AVE_LINK_OK;
        break;
    case AVE_LINK_HOLDING:
        if (!lost) {
            say(a, "link again: it goes on");
            a->link = AVE_LINK_OK;
            if (a->paused == AVE_IDLE) break;
            a->goal = a->paused;
            a->want = -1;
            a->paused = AVE_IDLE;
            a->stopping = false;
            a->target = a->paused_target;
            a->alt_m = a->paused_alt_m;
            if (a->goal != AVE_ROUTE) climb_first(a, a->alt_m);
            else if (!a->mission_started) climb_first(a, a->route[0].alt_m);
        } else if (SINCE(a, a->link_since) > a->cfg.link_hold_ms) {
            go_home(a, "no link: it returns");
            a->link = AVE_LINK_RETURNING;
        }
        break;
    }
}

/* ---- public ---- */

bool ave_init(ave_t *a, const ave_cfg_t *c, const ave_ops_t *ops, void *ctx, uint32_t now)
{
    if (c->short_id < 1 || c->short_id > 65534 || c->n_groups > AVE_GROUPS || c->n_fence > AVE_FENCE || c->n_zones > AVE_ZONES || !c->n_towers ||
        c->n_towers > AVE_TOWERS || c->n_repeaters > AVE_REPEATERS || !ave_no_fly_ok(c) || !ave_fence_ok(c->fence, c->n_fence) || c->min_alt_m < 2 || c->max_alt_m < c->min_alt_m || c->max_alt_m > 1000 ||
        (c->home_alt_m && (c->home_alt_m < c->min_alt_m || c->home_alt_m > c->max_alt_m || !c->apart_m)) ||
        !c->return_dms || !c->cruise_dms || c->cruise_dms > c->max_dms || c->flight_s < 60 || c->reserve_pct < 10 || c->reserve_pct > 90 || c->state_ms < 1000 ||
        c->state_ms > 600000 || c->link_lost_ms < 5000 || c->link_lost_ms > 600000 || c->link_hold_ms > 600000 || !ops->aris_write || !ops->mav_write || !ops->random) return false;
    memset(a, 0, sizeof *a);
    a->cfg = *c;
    a->ops = ops;
    a->ctx = ctx;
    a->now = now;
    a->tx = (mav_tx_t){ .sys = 1, .comp = 191, .target = 1, .target_comp = 1 };        /* 191: onboard computer */
    a->want = -1;
    a->asking = a->best_tower = a->node = -1;
    a->state_mode = TRINO_FAULT;
    a->info_at = a->peers_at = a->beat_at = a->ask_at = a->step_at = now;
    a->state_at = now + 1000 + rnd(a, c->state_ms);
    a->state_last = now;
    a->back_at = now - 1000;
    aris_rx_init(&a->aris, on_aris, a);
    mav_rx_init(&a->mav, on_mav, a);
    return true;
}

void ave_aris_rx(ave_t *a, const uint8_t *p, size_t n, uint32_t now) { a->now = now; aris_rx(&a->aris, p, n, now); }
void ave_mav_rx(ave_t *a, const uint8_t *p, size_t n, uint32_t now) { a->now = now; mav_rx(&a->mav, p, n); }

void ave_tick(ave_t *a, uint32_t now)
{
    uint32_t t;
    a->now = now;
    aris_rx_idle(&a->aris, now);
    clock_now(a, &t);                       /* forgets an old clock before the milliseconds go round */
    if (a->has_pos && SINCE(a, a->pos_at) > 3600000u) a->has_pos = false;
    if (a->ap_seen && SINCE(a, a->ap_at) > 3600000u) a->ap_at = now - 3600000u;
    if (a->linked && SINCE(a, a->link_at) > 3600000u) a->link_at = now - 3600000u;
    ask_autopilot(a);
    watch(a);
    if (DUE(a, a->step_at)) { a->step_at = now + 500; step(a); }
    radio(a);
}
