#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Writes spec/trino-vectors.json. A second, independent implementation of Trino: it shares no code with trino.c."""
import json, pathlib, struct

OUT = pathlib.Path(__file__).resolve().parents[3] / "spec" / "trino-vectors.json"
T_STATE, T_ORDER, T_REPLY, T_ALERT, T_ROUTE, T_BEACON = 0x0001, 0xFF10, 0xFF11, 0xFF12, 0xFF13, 0xFF14
LAT, LON = 394500000, -3200000        # Port of Valencia, more or less


def q(code, value, size=None):
    if size is None:
        size = next(n for n in range(1, 9) if -(1 << (8 * n - 1)) <= value < 1 << (8 * n - 1))
    return bytes([code, (size - 1) << 5]) + (value & ((1 << 8 * size) - 1)).to_bytes(size, "big")


def state(f):
    b = b""
    if "lat_e7" in f:
        b += bytes([48, 0xE0]) + struct.pack(">ii", f["lat_e7"], f["lon_e7"])
    b += q(49, f["alt_cm"]) + q(15, f["speed_cms"]) + q(16, f["dir_ddeg"]) + q(4, f["battery"])
    b += q(192, f["mode"]) + q(193, f["short_id"])
    if "last_order" in f:
        b += q(194, f["last_order"], 4)
    if "no_fly" in f:
        b += q(195, f["no_fly"])
    if "eyes" in f:
        b += q(196, f["eyes"])
    if "charge" in f:
        b += q(197, f["charge"]) + q(198, f["charge_pct"])
    if "time" in f:
        b += q(199, f["time"], 2)
    if f.get("pilot"):
        b += q(200, 1)
    if "off_mm" in f:
        b += q(201, f["off_mm"])
    return b


ARGS = {1: (">iiHH", ["lat_e7", "lon_e7", "alt_m", "speed_dms"]), 2: (">", []), 3: (">", []), 4: (">", []),
        5: (">iiHHB", ["lat_e7", "lon_e7", "alt_m", "radius_m", "turns"]), 6: (">HB", ["route_id", "turns"]),
        7: (">ii", ["lat_e7", "lon_e7"]), 8: (">BB", ["bits", "message_id"])}


def order(f):
    fmt, names = ARGS[f["op"]]
    return struct.pack(">BBIIHBH", 1, f["op"], f["order_id"], f["issued_at"], f["ttl_s"], f["dest"], f["target"]) + \
        struct.pack(fmt, *(f[n] for n in names))


def reply(f):
    return struct.pack(">BHIBB", 1, f["short_id"], f["order_id"], f["result"], f["data"])


def alert(f):
    return struct.pack(">BHIBBiiIBH", 1, f["short_id"], f["alert_id"], f["class"], f["confidence"], f["lat_e7"], f["lon_e7"], f["time"], f["sensor"], f["error_m"])


def route(f):
    b = struct.pack(">BHBBB", 1, f["route_id"], f["part"], f["parts"], len(f["points"]))
    return b + b"".join(struct.pack(">iiHB", p["lat_e7"], p["lon_e7"], p["alt_m"], p["wait_s"]) for p in f["points"])


def beacon(f):
    return struct.pack(">BIB", 1, f["time"], f["flags"])


good, bad = [], []


def ok(name, msg, fn, typ, **f):
    good.append({"name": name, "type": typ, "msg": msg, "hex": fn(f).hex(), "fields": f})


def no(name, msg, typ, b, why):
    bad.append({"name": name, "type": typ, "msg": msg, "hex": b.hex(), "why": why})


ok("normal state", "state", state, T_STATE, lat_e7=LAT, lon_e7=LON, alt_cm=4000, speed_cms=1200, dir_ddeg=2705, battery=83, mode=2, short_id=7, last_order=1001)
ok("state without position or order (Nano indoors)", "state", state, T_STATE, alt_cm=-35, speed_cms=0, dir_ddeg=0, battery=100, mode=0, short_id=1)
ok("state with extreme values", "state", state, T_STATE, lat_e7=-900000000, lon_e7=-1800000000, alt_cm=-40000, speed_cms=40000, dir_ddeg=3599, battery=0, mode=8, short_id=65534, last_order=0xFFFFFFFE)
ok("state with the version of the no-fly zones", "state", state, T_STATE, lat_e7=LAT, lon_e7=LON, alt_cm=4000, speed_cms=0, dir_ddeg=0, battery=83, mode=3, short_id=7, last_order=1001, no_fly=12)
ok("state with the highest version of the no-fly zones", "state", state, T_STATE, alt_cm=0, speed_cms=0, dir_ddeg=0, battery=100, mode=0, short_id=7, no_fly=65535)
REST = dict(alt_cm=0, speed_cms=0, dir_ddeg=0, short_id=7)
ok("state of a drone whose camera program is hot", "state", state, T_STATE, **REST, battery=100, mode=3, eyes=2)
ok("state of a drone that charges in its nest", "state", state, T_STATE, **REST, battery=73, mode=0, charge=2, charge_pct=100)
ok("state of a drone whose battery is too cold to charge", "state", state, T_STATE, **REST, battery=73, mode=0, charge=11, charge_pct=0)
FLY = dict(lat_e7=LAT, lon_e7=LON, alt_cm=4000, speed_cms=1200, dir_ddeg=2705, battery=83, mode=2, short_id=7, last_order=1001)
ok("state with the time when it was made", "state", state, T_STATE, **FLY, time=1790000000 & 0xFFFF)
ok("state with a time that would be negative if read signed", "state", state, T_STATE, **FLY, time=65534)
ok("state made at the second when the time goes round to 0", "state", state, T_STATE, **FLY, time=0)
ok("state of a drone that a pilot flies", "state", state, T_STATE, **{**FLY, "mode": 3}, time=1790000000 & 0xFFFF, pilot=1)
ok("state of a drone that stands in the middle of its nest", "state", state, T_STATE, **REST, battery=73, mode=0, charge=2, charge_pct=100, off_mm=0)
ok("state of a drone that stands to one side in its nest", "state", state, T_STATE, **REST, battery=73, mode=0, charge=2, charge_pct=100, off_mm=1000)
H = dict(issued_at=1790000000, ttl_s=60)
ok("GO to one drone", "order", order, T_ORDER, op=1, order_id=1001, dest=1, target=7, lat_e7=LAT, lon_e7=LON, alt_m=40, speed_dms=120, **H)
ok("HOLD for all", "order", order, T_ORDER, op=2, order_id=1002, dest=0, target=0, **H)
ok("RETURN to a group", "order", order, T_ORDER, op=3, order_id=1003, dest=2, target=3, **H)
ok("LAND to one drone", "order", order, T_ORDER, op=4, order_id=0xFFFFFFFF, dest=1, target=65534, issued_at=4294967295, ttl_s=3600)
ok("ORBIT", "order", order, T_ORDER, op=5, order_id=1005, dest=1, target=7, lat_e7=-LAT, lon_e7=1799999999, alt_m=60, radius_m=45, turns=3, **H)
ok("ROUTE", "order", order, T_ORDER, op=6, order_id=1006, dest=1, target=7, route_id=12, turns=0, **H)
ok("LOOK", "order", order, T_ORDER, op=7, order_id=1007, dest=1, target=7, lat_e7=LAT, lon_e7=LON, **H)
ok("SIGNAL light and speaker", "order", order, T_ORDER, op=8, order_id=1008, dest=1, target=7, bits=3, message_id=2, **H)
ok("reply accepted", "reply", reply, T_REPLY, short_id=7, order_id=1001, result=0, data=0)
ok("reply repeated, before it was outside limits", "reply", reply, T_REPLY, short_id=65534, order_id=0xFFFFFFFF, result=3, data=4)
ok("alert of a person by thermal", "alert", alert, T_ALERT, short_id=7, alert_id=501, **{"class": 1}, confidence=87, lat_e7=LAT, lon_e7=LON, time=1790000100, sensor=1, error_m=11)
ok("alert of a vessel by the 360 camera, only the direction is known", "alert", alert, T_ALERT, short_id=7, alert_id=502, **{"class": 3}, confidence=64, lat_e7=LAT + 90000, lon_e7=LON + 40000, time=1790000150, sensor=2, error_m=65535)
ok("alert of interference from a Centinela", "alert", alert, T_ALERT, short_id=60001, alert_id=4000000000, **{"class": 10}, confidence=100, lat_e7=-1, lon_e7=-1, time=1790000200, sensor=3, error_m=65534)
ok("route with one part", "route", route, T_ROUTE, route_id=12, part=0, parts=1, points=[dict(lat_e7=LAT, lon_e7=LON, alt_m=40, wait_s=0), dict(lat_e7=LAT + 9000, lon_e7=LON - 9000, alt_m=45, wait_s=10)])
ok("route, last part of 8 with 12 points", "route", route, T_ROUTE, route_id=65535, part=7, parts=8, points=[dict(lat_e7=LAT + 1000 * i, lon_e7=LON + 700 * i, alt_m=30 + i, wait_s=i) for i in range(12)])
ok("beacon with internet", "beacon", beacon, T_BEACON, time=1790000000, flags=1)

g = {v["name"]: bytes.fromhex(v["hex"]) for v in good}
go, rt = g["GO to one drone"], g["route with one part"]
no("empty order", "order", T_ORDER, b"", "everything is missing")
no("order cut in the header", "order", T_ORDER, go[:14], "incomplete header")
no("GO without its last byte", "order", T_ORDER, go[:-1], "arguments missing")
no("GO with one byte too many", "order", T_ORDER, go + b"\0", "too many bytes")
no("version 2", "order", T_ORDER, b"\2" + go[1:], "unknown version")
no("operation 9", "order", T_ORDER, go[:1] + b"\x09" + go[2:15], "unknown operation")
no("validity 0", "order", T_ORDER, go[:10] + b"\0\0" + go[12:], "validity outside 1-3600")
no("validity 3601", "order", T_ORDER, go[:10] + b"\x0e\x11" + go[12:], "validity outside 1-3600")
no("addressed to 3", "order", T_ORDER, go[:12] + b"\3" + go[13:], "unknown kind of address")
no("GO with an impossible latitude", "order", T_ORDER, go[:15] + struct.pack(">i", 900000001) + go[19:], "latitude out of range")
no("short reply", "reply", T_REPLY, g["reply accepted"][:-1], "bytes missing")
no("reply with result 10", "reply", T_REPLY, g["reply accepted"][:7] + b"\x0a\0", "unknown result")
no("alert with confidence 101", "alert", T_ALERT, g["alert of a person by thermal"][:8] + b"\x65" + g["alert of a person by thermal"][9:], "confidence above 100")
no("alert without its position error (22 bytes)", "alert", T_ALERT, g["alert of a person by thermal"][:-2], "bytes missing")
no("alert with one byte too many", "alert", T_ALERT, g["alert of a person by thermal"] + b"\0", "too many bytes")
no("state with version 0 of the no-fly zones", "state", T_STATE, q(193, 7) + q(195, 0), "without zones it is left out")
no("state with 101 % of the charging current", "state", T_STATE, q(193, 7) + q(197, 2) + q(198, 101), "0 to 100")
no("state with a charge that does not exist", "state", T_STATE, q(193, 7) + q(197, 5), "unknown charge")
no("state with a time of one byte", "state", T_STATE, q(193, 7) + q(199, 5), "time always has 2 bytes")
no("state with a time of four bytes", "state", T_STATE, q(193, 7) + q(199, 1790000000, 4), "time always has 2 bytes")
no("state with pilot 0", "state", T_STATE, q(193, 7) + q(200, 0), "without a pilot it is left out")
no("state with pilot 2", "state", T_STATE, q(193, 7) + q(200, 2), "only 1 exists")
no("state that stands more than a metre off", "state", T_STATE, q(193, 7) + q(201, 1001), "0 to 1000")
no("state that stands less than nothing off", "state", T_STATE, q(193, 7) + q(201, -1), "0 to 1000")
no("alert of class 0", "alert", T_ALERT, g["alert of a person by thermal"][:7] + b"\0" + g["alert of a person by thermal"][8:], "unknown class")
no("route without points", "route", T_ROUTE, rt[:5] + b"\0", "zero points")
no("route with 13 points", "route", T_ROUTE, rt[:5] + b"\x0d" + rt[6:17] * 13, "more than 12 points")
no("route with part 1 of 1", "route", T_ROUTE, rt[:3] + b"\1" + rt[4:], "part beyond the total")
no("route of 9 parts", "route", T_ROUTE, rt[:4] + b"\x09" + rt[5:], "more than 8 parts")
no("cut route", "route", T_ROUTE, rt[:-1], "bytes missing")
no("cut state", "state", T_STATE, g["normal state"][:-1], "last quantity is cut")
no("state without short_id", "state", T_STATE, q(4, 80), "short_id missing")
no("state with a 4 byte position", "state", T_STATE, q(48, 1, 4) + q(193, 7), "position always has 8 bytes")
no("short beacon", "beacon", T_BEACON, b"\1\0\0\0\0", "bytes missing")

# Valid, but not what our encoder writes: other sizes, other order, quantities that we do not know
lenient = [{"name": "state of another maker: spare bytes and unknown quantities", "type": T_STATE, "msg": "state",
            "hex": (q(230, 5) + q(193, 7, 4) + q(4, 80, 8) + q(1, 2150) + q(192, 3, 2)).hex(),
            "fields": {"battery": 80, "mode": 3, "short_id": 7}}]

doc = {"_": "Trino v1 vectors, written by firmware/trino/vectors/gen.py. Do not edit by hand.",
       "how": {"good": "decoding hex gives fields, and encoding fields gives the same hex", "bad": "decoding must fail",
               "lenient": "decoding hex gives at least fields; encoding may give another hex", "hex": "the data of the typed message, without the 2 bytes of its type",
               "result": "0 accepted ... 9 route missing, as in TRINO.md"},
       "good": good, "bad": bad, "lenient": lenient}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
print(f"{OUT}: {len(good)} good, {len(bad)} bad, {len(lenient)} lenient")
