#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Calculates the CRC_EXTRA of our MAVLink messages from the name and the fields of each one, and compares them with mav.c."""
import pathlib, re

# Fields in wire order (the largest types first). Extensions are not part of the CRC.
MSG = {
    "HEARTBEAT": "uint32_t custom_mode;uint8_t type;uint8_t autopilot;uint8_t base_mode;uint8_t system_status;uint8_t mavlink_version",
    "SYS_STATUS": "uint32_t onboard_control_sensors_present;uint32_t onboard_control_sensors_enabled;uint32_t onboard_control_sensors_health;uint16_t load;"
                  "uint16_t voltage_battery;int16_t current_battery;uint16_t drop_rate_comm;uint16_t errors_comm;uint16_t errors_count1;uint16_t errors_count2;"
                  "uint16_t errors_count3;uint16_t errors_count4;int8_t battery_remaining",
    "SYSTEM_TIME": "uint64_t time_unix_usec;uint32_t time_boot_ms",
    "GPS_RAW_INT": "uint64_t time_usec;int32_t lat;int32_t lon;int32_t alt;uint16_t eph;uint16_t epv;uint16_t vel;uint16_t cog;uint8_t fix_type;uint8_t satellites_visible",
    "ATTITUDE": "uint32_t time_boot_ms;float roll;float pitch;float yaw;float rollspeed;float pitchspeed;float yawspeed",
    "GLOBAL_POSITION_INT": "uint32_t time_boot_ms;int32_t lat;int32_t lon;int32_t alt;int32_t relative_alt;int16_t vx;int16_t vy;int16_t vz;uint16_t hdg",
    "MISSION_REQUEST": "uint16_t seq;uint8_t target_system;uint8_t target_component",
    "MISSION_CURRENT": "uint16_t seq",
    "MISSION_COUNT": "uint16_t count;uint8_t target_system;uint8_t target_component",
    "MISSION_CLEAR_ALL": "uint8_t target_system;uint8_t target_component",
    "MISSION_ITEM_REACHED": "uint16_t seq",
    "MISSION_ACK": "uint8_t target_system;uint8_t target_component;uint8_t type",
    "SET_GPS_GLOBAL_ORIGIN": "int32_t latitude;int32_t longitude;int32_t altitude;uint8_t target_system",
    "MISSION_REQUEST_INT": "uint16_t seq;uint8_t target_system;uint8_t target_component",
    "MISSION_ITEM_INT": "float param1;float param2;float param3;float param4;int32_t x;int32_t y;float z;uint16_t seq;uint16_t command;uint8_t target_system;"
                        "uint8_t target_component;uint8_t frame;uint8_t current;uint8_t autocontinue",
    "COMMAND_LONG": "float param1;float param2;float param3;float param4;float param5;float param6;float param7;uint16_t command;uint8_t target_system;"
                    "uint8_t target_component;uint8_t confirmation",
    "COMMAND_ACK": "uint16_t command;uint8_t result",
    "SET_POSITION_TARGET_GLOBAL_INT": "uint32_t time_boot_ms;int32_t lat_int;int32_t lon_int;float alt;float vx;float vy;float vz;float afx;float afy;float afz;"
                                      "float yaw;float yaw_rate;uint16_t type_mask;uint8_t target_system;uint8_t target_component;uint8_t coordinate_frame",
    "LANDING_TARGET": "uint64_t time_usec;float angle_x;float angle_y;float distance;float size_x;float size_y;uint8_t target_num;uint8_t frame",
    "HOME_POSITION": "int32_t latitude;int32_t longitude;int32_t altitude;float x;float y;float z;float q[4];float approach_x;float approach_y;float approach_z",
}


def crc(data, c=0xFFFF):
    for b in data:
        c ^= b
        for _ in range(8):
            c = c >> 1 ^ 0x8408 if c & 1 else c >> 1
    return c


def extra(name, fields):
    c = crc((name + " ").encode())
    for f in fields.split(";"):
        t, n = f.split()
        size = re.search(r"\[(\d+)\]", n)
        c = crc((t + " " + n.split("[")[0] + " ").encode(), c)
        if size:
            c = crc([int(size[1])], c)
    return (c & 0xFF) ^ (c >> 8)


src = (pathlib.Path(__file__).parent.parent / "core" / "mav.c").read_text()
have = {n: int(x) for n, x in re.findall(r"\{ MAV_(\w+), (\d+) \}", src)}
want = {n: extra(n, f) for n, f in MSG.items()}
assert have == want, {n: (have.get(n), want.get(n)) for n in have.keys() | want.keys() if have.get(n) != want.get(n)}
print(f"ok   CRC_EXTRA of {len(want)} MAVLink messages")
