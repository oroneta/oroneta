/* SPDX-License-Identifier: MIT */
/**
 * The few MAVLink messages that Ave needs to talk to ArduCopter. Hand-written: no generated code.
 * Sends version 2, understands 1 and 2. A message fits in a frame of at most 280 bytes.
 */
#ifndef AVE_MAV_H
#define AVE_MAV_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum {
    MAV_HEARTBEAT = 0, MAV_SYS_STATUS = 1, MAV_SYSTEM_TIME = 2, MAV_GPS_RAW_INT = 24, MAV_ATTITUDE = 30, MAV_GLOBAL_POSITION_INT = 33, MAV_MISSION_REQUEST = 40,
    MAV_MISSION_CURRENT = 42, MAV_MISSION_COUNT = 44, MAV_MISSION_CLEAR_ALL = 45, MAV_MISSION_ITEM_REACHED = 46, MAV_MISSION_ACK = 47,
    MAV_SET_GPS_GLOBAL_ORIGIN = 48, MAV_MISSION_REQUEST_INT = 51, MAV_MISSION_ITEM_INT = 73, MAV_COMMAND_LONG = 76, MAV_COMMAND_ACK = 77,
    MAV_SET_POSITION_TARGET_GLOBAL_INT = 86, MAV_LANDING_TARGET = 149, MAV_HOME_POSITION = 242
};
enum { MAV_CMD_WAYPOINT = 16, MAV_CMD_TAKEOFF = 22, MAV_CMD_CONDITION_YAW = 115, MAV_CMD_DO_SET_MODE = 176, MAV_CMD_DO_JUMP = 177, MAV_CMD_DO_CHANGE_SPEED = 178, MAV_CMD_DO_SET_ROI_LOCATION = 195,
       MAV_CMD_ARM = 400, MAV_CMD_SET_MESSAGE_INTERVAL = 511, MAV_CMD_REQUEST_MESSAGE = 512 };
/* ArduCopter flight modes */
enum { COPTER_STABILIZE = 0, COPTER_AUTO = 3, COPTER_GUIDED = 4, COPTER_LOITER = 5, COPTER_RTL = 6, COPTER_LAND = 9, COPTER_BRAKE = 17, COPTER_SMART_RTL = 21 };

#define MAV_FRAME_MAX 280u
#define MAV_FRAME_RELATIVE_INT 6            /* MAV_FRAME_GLOBAL_RELATIVE_ALT_INT */

typedef struct { uint8_t sys, comp; uint32_t id; uint8_t len; uint8_t p[255]; } mav_msg_t;      /* p is filled with zeros beyond len */
typedef void (*mav_fn)(void *ctx, const mav_msg_t *m);
typedef struct { mav_fn on_msg; void *ctx; size_t n; uint32_t bad; uint8_t buf[MAV_FRAME_MAX]; mav_msg_t msg; } mav_rx_t;

void mav_rx_init(mav_rx_t *r, mav_fn fn, void *ctx);
void mav_rx(mav_rx_t *r, const uint8_t *p, size_t n);
/** Extra byte of the CRC of a message, -1 if we do not know it. */
int  mav_crc_extra(uint32_t id);

/* Little endian readers, by offset on the wire */
uint16_t mav_u16(const mav_msg_t *m, unsigned at);
uint32_t mav_u32(const mav_msg_t *m, unsigned at);
int32_t  mav_i32(const mav_msg_t *m, unsigned at);
uint64_t mav_u64(const mav_msg_t *m, unsigned at);
float    mav_f32(const mav_msg_t *m, unsigned at);

/* Writers: each returns the size of a whole frame in out[MAV_FRAME_MAX] */
typedef struct { uint8_t sys, comp, seq, target, target_comp; } mav_tx_t;
size_t mav_pack(mav_tx_t *t, uint32_t id, const uint8_t *payload, uint8_t len, uint8_t *out);
size_t mav_heartbeat(mav_tx_t *t, uint8_t *out);
size_t mav_command(mav_tx_t *t, uint16_t cmd, const float p[7], uint8_t *out);
size_t mav_goto(mav_tx_t *t, uint32_t boot_ms, int32_t lat_e7, int32_t lon_e7, float alt_m, uint8_t *out);
size_t mav_mission_count(mav_tx_t *t, uint16_t n, uint8_t *out);
size_t mav_mission_item(mav_tx_t *t, uint16_t seq, uint16_t cmd, float p1, float p2, int32_t x, int32_t y, float z, uint8_t *out);
/** Where the target is, seen from the drone, in radians: x to the right, y behind. metres: how far */
size_t mav_landing_target(mav_tx_t *t, uint64_t us, float x, float y, float metres, uint8_t *out);
size_t mav_set_origin(mav_tx_t *t, int32_t lat_e7, int32_t lon_e7, int32_t alt_mm, uint8_t *out);
#endif
