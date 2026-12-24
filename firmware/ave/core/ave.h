/* SPDX-License-Identifier: MIT */
/**
 * Ave: the program on board. It obeys Trino orders, checks the limits by itself and decides when nobody talks to it.
 * It never stabilises the aircraft: ArduCopter does, and Ave only gives it targets, missions and flight modes.
 *
 * Portable C99, no dynamic memory, no globals. The caller owns the clock (milliseconds that may wrap around) and the
 * two serial ports. Nothing is reentrant: call everything from the same task.
 */
#ifndef AVE_H
#define AVE_H
#include "../../trino/aris_host.h"
#include "../../trino/trino.h"
#include "mav.h"

#define AVE_FENCE  32
#define AVE_ZONES  8
#define AVE_TOWERS 16
#define AVE_REPEATERS 8
#define AVE_NO_FLY 16                       /* zones, and the points of all of them together */
#define AVE_NO_FLY_POINTS 96
#define AVE_CORNERS (1 + AVE_NO_FLY_POINTS + AVE_FENCE)
#define AVE_GROUPS 4
#define AVE_POINTS (TRINO_PARTS * TRINO_PART_POINTS)
#define AVE_SEEN   32
#define AVE_QUEUE  10

typedef struct { int32_t lat, lon; } ave_place_t;                       /* 1e-7 degrees */
typedef struct { ave_place_t at; uint16_t radius_m; } ave_zone_t;

typedef struct {
    uint16_t short_id;
    uint16_t groups[AVE_GROUPS];
    uint8_t  n_groups, n_fence, n_zones, n_towers, n_repeaters, n_no_fly;
    ave_place_t fence[AVE_FENCE];                                       /* polygon that must not be left */
    ave_zone_t  zones[AVE_ZONES];                                       /* where LAND is allowed */
    uint8_t  towers[AVE_TOWERS][6];                                     /* ARIS addresses of the Centinelas */
    uint8_t  repeaters[AVE_REPEATERS][6];                               /* drones whose orders are also obeyed: they repeat those of the towers */
    ave_place_t no_fly[AVE_NO_FLY_POINTS];                              /* polygons one after the other, at any height. The margin is already inside them */
    uint8_t  no_fly_end[AVE_NO_FLY];                                    /* where each one ends in no_fly[] */
    uint16_t no_fly_version;                                            /* given by the server. 0: nobody has loaded them */
    uint16_t min_alt_m, max_alt_m;                                      /* below the minimum it does not travel: it climbs first */
    uint16_t cruise_dms, max_dms;
    uint16_t return_dms;                                                /* ground speed that is sure on the way back, against the wind */
    uint16_t flight_s;                                                  /* what a full battery lasts */
    uint8_t  reserve_pct;                                               /* never spent on a mission */
    uint8_t  signals;                                                   /* bit 0 has a light, bit 1 has a speaker */
    uint32_t state_ms;                                                  /* between states in flight. In the nest, 6 times more */
    uint32_t link_lost_ms;                                              /* this long without any Centinela: the link is lost */
    uint32_t link_hold_ms;                                              /* then it waits this long before it returns */
    bool     finish;                                                    /* without link, it finishes the lap or the leg first */
    bool     repeat;                                                    /* Plus, Pro: says on the flock layer the orders heard on the backbone */
    bool     gnss;                                                      /* false: the nest gives position and time (Nano) */
    ave_place_t start;                                                  /* of the nest, only without GNSS */
} ave_cfg_t;

/* The ways home: the corners to go round, and the best way from each one. Worked out on board, again only if home moves */
typedef struct {
    bool     ready;
    uint8_t  n, next[AVE_CORNERS];
    float    metres[AVE_CORNERS];                                       /* to home. INFINITY: there is no way */
    ave_place_t at[AVE_CORNERS];                                        /* the first one is home */
} ave_ways_t;

typedef struct {
    void     (*aris_write)(void *ctx, const uint8_t *p, size_t n);
    void     (*mav_write)(void *ctx, const uint8_t *p, size_t n);
    uint32_t (*random)(void *ctx);
    void     (*signal)(void *ctx, uint8_t bits, uint8_t message_id);    /* light and speaker. May be NULL */
    void     (*log)(void *ctx, const char *text);                       /* may be NULL */
} ave_ops_t;

typedef enum { AVE_IDLE, AVE_GO, AVE_HOLD, AVE_ORBIT, AVE_ROUTE, AVE_RETURN, AVE_LAND, AVE_OTHER /* somebody else decided: a pilot or the autopilot */ } ave_goal_t;
typedef enum { AVE_LINK_OK, AVE_LINK_FINISHING, AVE_LINK_HOLDING, AVE_LINK_RETURNING } ave_link_t;

typedef struct {
    bool     used, reliable, sent;
    uint8_t  net, dest[6], len, tries;
    uint16_t type, handle;
    uint32_t at;
    uint8_t  data[32];
} ave_out_t;

typedef struct {
    ave_cfg_t cfg;
    const ave_ops_t *ops;
    void     *ctx;
    uint32_t now;
    aris_rx_t aris;
    mav_rx_t  mav;
    mav_tx_t  tx;

    /* autopilot */
    bool     ap_seen, armed, has_pos, has_home, has_battery;
    uint8_t  copter_mode, battery, fix;
    uint32_t ap_at, pos_at, ask_at, beat_at, fix_at;
    ave_place_t pos, home;
    int32_t  alt_mm;                                                    /* above the take-off point */
    uint16_t speed_cms, course_cdeg;
    bool     gnss_alert;

    /* clock */
    bool     has_time;
    uint32_t unix_s, unix_at;

    /* goal */
    ave_goal_t goal, paused;
    uint32_t order_id, goal_at, step_at;
    bool     answer;                                                    /* somebody waits to know that it finished */
    uint8_t  answer_to[6], answer_net;
    ave_place_t target, centre, paused_target, up_from;
    uint16_t paused_alt_m, alt_m, speed_dms, radius_m;
    uint8_t  laps, laps_done, vertex, vertices;
    bool     stopping;                                                  /* it was moving: BRAKE first, and it stays where it stops */
    uint32_t stop_at;
    bool     climbing, lifted, looking, fault, speed_set;               /* lifted: this climb is a take-off */
    int16_t  want;                                                      /* flight mode that we ask for, -1 none */
    bool     want_seen;                                                 /* the autopilot has already been in it */

    /* the way home */
    ave_ways_t ways;
    bool     straight, last_resort;                                     /* nothing in the middle; or Ave cannot do it: ArduPilot alone */
    float    back_m, back_best;                                         /* metres to home, -1 no way */
    uint32_t back_at, back_better;

    /* route: the one that arrives and the one that is flown */
    uint16_t route_id;
    uint8_t  parts, part_n[TRINO_PARTS];
    trino_point_t part[TRINO_PARTS][TRINO_PART_POINTS];
    trino_point_t route[AVE_POINTS];
    uint8_t  n_route;
    enum { UPLOAD_NONE, UPLOAD_RUNNING, UPLOAD_DONE, UPLOAD_FAILED } upload;
    uint32_t upload_at, upload_try;
    bool     mission_started;

    /* orders */
    struct { uint32_t id; uint8_t result; } seen[AVE_SEEN];
    uint8_t  n_seen, seen_at;
    uint32_t said[AVE_SEEN];                                            /* orders repeated on the flock layer */
    uint8_t  n_said, said_at;
    bool     has_order;
    uint32_t last_order;

    /* radio */
    bool     has_mac, linked;
    uint8_t  mac[6];
    ave_link_t link;
    uint32_t link_at, link_since, peers_at, info_at, state_at, state_last;
    uint8_t  state_mode;
    int      best_tower;                                                /* index in cfg.towers, -1 none */
    ave_out_t out[AVE_QUEUE];
    int      asking;                                                    /* index in out[] that waits for the module, -1 none, AVE_QUEUE the state */
    uint32_t asked_at, alert_id;
} ave_t;

/** False if the configuration is not safe: without limits, towers or numbers that make sense, Ave does not start. */
bool ave_init(ave_t *a, const ave_cfg_t *cfg, const ave_ops_t *ops, void *ctx, uint32_t now);
void ave_aris_rx(ave_t *a, const uint8_t *p, size_t n, uint32_t now);
void ave_mav_rx(ave_t *a, const uint8_t *p, size_t n, uint32_t now);
/** Every 10 to 100 ms. */
void ave_tick(ave_t *a, uint32_t now);
/** The nest gives the time to a drone without GNSS. Good for 12 hours. */
void ave_set_time(ave_t *a, uint32_t unix_s, uint32_t now);
/** The camera computer has seen something. Reports; it never changes the flight. */
bool ave_alert(ave_t *a, uint8_t cls, uint8_t confidence, int32_t lat_e7, int32_t lon_e7, uint8_t sensor, uint16_t error_m);
/** The same as text: "alert CLASS CONFIDENCE LATITUDE LONGITUDE SENSOR ERROR_M". False if it is not one. */
bool ave_alert_line(ave_t *a, const char *line);

trino_mode_t ave_mode(const ave_t *a);
/** An order as it arrived. Public for the tests. */
void ave_order(ave_t *a, uint8_t net, const uint8_t origin[6], bool authenticated, const uint8_t *p, size_t len);

/* conf.c: "key = value" text. Returns 0, or the number of the line that is wrong */
int  ave_conf(ave_cfg_t *c, const char *text);
bool ave_number(const char **p, int decimals, int64_t lo, int64_t hi, int64_t *out);        /* times 10^decimals */

/* geo.c */
float ave_distance(ave_place_t a, ave_place_t b);                       /* metres */
ave_place_t ave_offset(ave_place_t from, float north_m, float east_m);
bool  ave_fence_ok(const ave_place_t *fence, int n);                    /* a polygon that can be checked */
bool  ave_inside(const ave_place_t *fence, int n, ave_place_t p);
bool  ave_leg_inside(const ave_place_t *fence, int n, ave_place_t a, ave_place_t b);
bool  ave_no_fly_ok(const ave_cfg_t *c);
bool  ave_no_fly(const ave_cfg_t *c, ave_place_t p);                    /* p is inside one */
bool  ave_leg_free(const ave_cfg_t *c, ave_place_t a, ave_place_t b);   /* inside the fence and without touching a no-fly zone */
/** Metres to home from there, and where to go now. -1 if there is no way. From a forbidden place, first the shortest way out. */
float ave_way_home(ave_ways_t *w, const ave_cfg_t *c, ave_place_t home, ave_place_t from, ave_place_t *next);
#endif
