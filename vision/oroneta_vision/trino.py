"""The ALERT message of Trino v1 (spec/TRINO.md). Checked against spec/trino-vectors.json."""
import struct

ALERT_TYPE = 0xFF12
VERSION = 1
CLASSES = {"person": 1, "vehicle": 2, "vessel": 3, "fire": 4, "smoke": 5, "intrusion": 6, "object_in_water": 7,
           "hotspot": 8, "tamper": 9, "interference": 10}
SENSORS = {"camera": 0, "thermal": 1, "camera360": 2, "radio": 3, "other": 4}
DIRECTION_ONLY = 65535  # as position error: the distance is not known
_FORMAT = struct.Struct(">BHIBBiiIBH")  # 24 bytes, big endian


def _check(short_id, alert_id, cls, confidence, lat_e7, lon_e7, time, sensor, error_m):
    for name, value, low, high in (
        ("short_id", short_id, 1, 65534), ("alert_id", alert_id, 0, 0xFFFFFFFF), ("class", cls, 1, 10),
        ("confidence", confidence, 0, 100), ("lat_e7", lat_e7, -900_000_000, 900_000_000),
        ("lon_e7", lon_e7, -1_800_000_000, 1_800_000_000), ("time", time, 0, 0xFFFFFFFF), ("sensor", sensor, 0, 4),
        ("error_m", error_m, 0, 65535),
    ):
        if not low <= value <= high:
            raise ValueError(f"{name} is {value}, outside {low}..{high}")


def encode_alert(short_id, alert_id, cls, confidence, lat_e7, lon_e7, time, sensor, error_m) -> bytes:
    _check(short_id, alert_id, cls, confidence, lat_e7, lon_e7, time, sensor, error_m)
    return _FORMAT.pack(VERSION, short_id, alert_id, cls, confidence, lat_e7, lon_e7, time, sensor, error_m)


def decode_alert(data: bytes) -> dict:
    if len(data) != _FORMAT.size:
        raise ValueError(f"an ALERT has {_FORMAT.size} bytes, not {len(data)}")
    version, *fields = _FORMAT.unpack(data)
    if version != VERSION:
        raise ValueError(f"unknown version {version}")
    _check(*fields)
    return dict(zip(("short_id", "alert_id", "class", "confidence", "lat_e7", "lon_e7", "time", "sensor", "error_m"), fields))
