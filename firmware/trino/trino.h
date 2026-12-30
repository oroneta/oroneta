/* SPDX-License-Identifier: MIT */
/**
 * Trino v1: Oroneta's messages over ARIS. The contract is spec/TRINO.md.
 * Portable C99, no dynamic memory, no globals. Encoders return the bytes written, 0 if the values are not valid
 * or do not fit. Buffers hold the data of an ARIS typed message, without the 2 bytes of its type.
 */
#ifndef TRINO_H
#define TRINO_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Range for experiments. It must not ship in a product: ask ARIS for a block and change this line. */
#define TRINO_BASE    0xFF00u
#define TRINO_STATE   0x0001u               /* ARIS Data, measurements */
#define TRINO_ORDER   (TRINO_BASE + 0x10u)
#define TRINO_REPLY   (TRINO_BASE + 0x11u)
#define TRINO_ALERT   (TRINO_BASE + 0x12u)
#define TRINO_ROUTE   (TRINO_BASE + 0x13u)
#define TRINO_BEACON  (TRINO_BASE + 0x14u)
#define TRINO_HOME    (TRINO_BASE + 0x15u)               /* spec/HOME.md */
#define TRINO_VERSION 1u

#define TRINO_PART_POINTS 12u
#define TRINO_PARTS       8u
#define TRINO_MAX_VALIDITY 3600u
#define TRINO_ORDER_HEAD  15u
#define TRINO_HOME_HEAD   20u
#define TRINO_HOME_NODES  22u               /* in a part of HOME */
#define TRINO_MAX_LEN     (TRINO_HOME_HEAD + TRINO_HOME_NODES * 7u)     /* the longest message */

typedef enum {
    TRINO_OK = 0,
    TRINO_ERR_SHORT,                        /* not even its fixed part: nobody to answer to */
    TRINO_ERR_VERSION,
    TRINO_ERR_MALFORMED,
    TRINO_ERR_UNSUPPORTED                   /* unknown operation */
} trino_err_t;

typedef enum { TRINO_IN_NEST, TRINO_TAKING_OFF, TRINO_EN_ROUTE, TRINO_HOLDING, TRINO_OBSERVING, TRINO_RETURNING, TRINO_LANDING, TRINO_NO_LINK, TRINO_FAULT } trino_mode_t;

typedef enum { TRINO_BLIND, TRINO_SEES, TRINO_SEES_SLOWLY, TRINO_NOT_LOOKING } trino_eyes_t;

/* The charge board, in the nest. From 11 on, it does not charge, and why */
typedef enum { TRINO_OFF_FEET, TRINO_CHARGE_WAITS, TRINO_CHARGING, TRINO_FULL, TRINO_OPENED, TRINO_COLD = 11, TRINO_HOT, TRINO_BAD_BATTERY, TRINO_BAD_FEET, TRINO_CUT_OFF } trino_charge_t;

typedef struct {
    bool     has_position, has_altitude, has_speed, has_direction, has_battery, has_mode, has_order, has_no_fly, has_eyes, has_charge, has_time;
    int32_t  lat_e7, lon_e7, alt_cm;
    uint32_t speed_cms;
    uint16_t dir_ddeg;                      /* tenths of a degree, 0-3599 */
    uint8_t  battery, mode;
    uint16_t short_id;                      /* always there: a state without it is malformed */
    uint32_t last_order;
    uint16_t no_fly;                        /* version of the no-fly zones on board, 1-65535 */
    uint8_t  eyes;                          /* trino_eyes_t: only those that have a camera program */
    uint8_t  charge, charge_pct;            /* trino_charge_t, and the part of the full current that the battery takes now. Both or none */
    uint16_t time;                          /* low 16 bits of the Unix second when the state was made. 0 is a time like any other */
    bool     has_off;
    uint16_t off_mm;                        /* in its nest: how far from the middle it stands, by its own landing sensor. 0-1000 */
    bool     pilot;                         /* a person flies it with a hand controller */
} trino_state_t;

typedef enum { TRINO_GO = 1, TRINO_HOLD, TRINO_RETURN, TRINO_LAND, TRINO_ORBIT, TRINO_FLY_ROUTE, TRINO_LOOK, TRINO_SIGNAL } trino_op_t;
enum { TRINO_TO_ALL, TRINO_TO_ONE, TRINO_TO_GROUP };

typedef struct {
    uint8_t  op, dest;
    uint16_t target, validity_s;
    uint32_t id, issued_at;
    /* arguments: only those of the operation */
    int32_t  lat_e7, lon_e7;
    uint16_t alt_m, speed_dms, radius_m, route_id;
    uint16_t way_id;                        /* GO, ORBIT, ROUTE: the HOME that goes with it. 0: none, and then it is not in the message */
    uint8_t  turns, bits, message_id;
} trino_order_t;

typedef enum {
    TRINO_ACCEPTED, TRINO_FINISHED, TRINO_EXPIRED, TRINO_REPEATED, TRINO_OUTSIDE, TRINO_LOW_BATTERY,
    TRINO_NOT_SUPPORTED, TRINO_NO_CLOCK, TRINO_MALFORMED, TRINO_NO_ROUTE
} trino_result_t;

typedef struct { uint16_t short_id; uint32_t order_id; uint8_t result, data; } trino_reply_t;

typedef struct {
    uint16_t short_id;
    uint32_t id, time;
    uint8_t  cls, confidence, sensor;       /* 1-10, 0-100, 0-4 */
    int32_t  lat_e7, lon_e7;
    uint16_t error_m;                       /* how far from there it can be. TRINO_NO_DISTANCE: only the direction is known */
} trino_alert_t;
#define TRINO_ALERT_LEN   24
#define TRINO_NO_DISTANCE 65535

typedef struct { int32_t lat_e7, lon_e7; uint16_t alt_m; uint8_t wait_s; } trino_point_t;
typedef struct { uint16_t id; uint8_t part, parts, n; trino_point_t points[TRINO_PART_POINTS]; } trino_route_t;
/* The reserved ways home. Of all the nodes, the first `corners` are the flight, in order; the rest are the turns on the ways home */
typedef struct { int32_t lat_e7, lon_e7; uint8_t next; } trino_node_t;  /* next: the one after it on the way home, or TRINO_NEST */
typedef struct {
    uint16_t short_id, id, crc;                                         /* crc: of the whole way, the same in every part. trino_home_crc() */
    uint8_t  part, parts, corners, loop, n;                             /* loop: the corner where what repeats begins, or TRINO_NO_LOOP */
    int32_t  lat_e7, lon_e7;                                            /* the nodes travel as differences from here, up to 0.8 degrees */
    trino_node_t nodes[TRINO_HOME_NODES];
} trino_home_t;
#define TRINO_NEST    255                   /* it is the landing place */
#define TRINO_NO_LOOP 255

typedef struct { uint32_t time; uint8_t flags; } trino_beacon_t;         /* time 0: no clock. Bit 0: with internet */

size_t      trino_state_encode(const trino_state_t *s, uint8_t *out, size_t cap);
trino_err_t trino_state_decode(trino_state_t *s, const uint8_t *in, size_t len);

size_t      trino_order_encode(const trino_order_t *o, uint8_t *out, size_t cap);
/** Fixed part only, so that the receiver can apply its rules in order before it looks at the arguments.
 *  SHORT and VERSION: nothing to answer. */
trino_err_t trino_order_head(trino_order_t *o, const uint8_t *in, size_t len);
/** After trino_order_head(), with the same bytes: checks everything else and reads the arguments. */
trino_err_t trino_order_args(trino_order_t *o, const uint8_t *in, size_t len);
/** Both at once. */
trino_err_t trino_order_decode(trino_order_t *o, const uint8_t *in, size_t len);

size_t      trino_reply_encode(const trino_reply_t *r, uint8_t *out, size_t cap);
trino_err_t trino_reply_decode(trino_reply_t *r, const uint8_t *in, size_t len);
size_t      trino_alert_encode(const trino_alert_t *a, uint8_t *out, size_t cap);
trino_err_t trino_alert_decode(trino_alert_t *a, const uint8_t *in, size_t len);
size_t      trino_route_encode(const trino_route_t *r, uint8_t *out, size_t cap);
trino_err_t trino_route_decode(trino_route_t *r, const uint8_t *in, size_t len);
size_t      trino_home_encode(const trino_home_t *h, uint8_t *out, size_t cap);
/** One part. Only with all of them can be known if every way ends in the nest. */
trino_err_t trino_home_decode(trino_home_t *h, const uint8_t *in, size_t len);
/** CRC-16/CCITT-FALSE of corners, loop, base and every node as it travels. Begin with trino_home_crc(0xFFFF, h, false) and add the nodes in order with true. */
uint16_t    trino_home_crc(uint16_t crc, const trino_home_t *h, bool nodes);
size_t      trino_beacon_encode(const trino_beacon_t *b, uint8_t *out, size_t cap);
trino_err_t trino_beacon_decode(trino_beacon_t *b, const uint8_t *in, size_t len);

#ifdef __cplusplus
}
#endif
#endif
