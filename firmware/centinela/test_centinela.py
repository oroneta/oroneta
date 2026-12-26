#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Tests of the bridge of the Centinela: its decisions with a pretend clock, and the whole program with a pretend module and server."""
import base64, hashlib, json, os, pathlib, pty, random, select, socket, struct, subprocess, sys, tempfile, threading, time, unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from centinela import ALERT, ALL, BEACON, HOME, ORDER, REPLY, ROUTE, STATE, Bad, Bridge, Frames, frame, order_head, state

ME, DRONE, OTHER, FIRST = (bytes([2, 0, 0, 0, 0, n]) for n in (5, 77, 6, 1))
UNIX = 1790000000


def order(op=2, oid=1, issued=UNIX, validity=60, dest=0, target=0, args=b""):
    return struct.pack(">BBIIHBH", 1, op, oid, issued, validity, dest, target) + args


def of(who, mode, battery, height=50):
    return struct.pack(">BBh", 49, 0x20, height * 100) + bytes([4, 0, battery, 192, 0, mode, 193, 0x20]) + struct.pack(">H", who)


def typed(net, origin, typ, data, auth=1):
    return frame(0xC6, bytes([net, auth, 1]) + b"ORNB" + origin + ALL + struct.pack(">H", typ) + data)


class Module:
    """Answers like an ARIS module and remembers what it was told to send."""

    def __init__(self):
        self.rx, self.sent, self.handle, self.busy, self.dead, self.ack = Frames(), [], 0, False, False, True

    def take(self, data, now=0.0):
        out = b""
        for typ, p in self.rx.feed(data, now):
            if self.dead:
                continue
            if typ == 0x01:
                out += frame(0x81, bytes([4, 0, 3, 0]) + ME + bytes(11) + struct.pack(">H", 2048) + b"2.4.2")
            elif typ == 0x20:
                out += frame(0xA0, bytes([0, 7, 0, 1, 0xF6, 0xFF, 0x9C, 0, 0]) + DRONE + DRONE + bytes(8))
            elif typ == 0x10:
                if self.busy:
                    out += frame(0xF1, bytes([0x10, 17]))
                    continue
                self.handle += 1
                n = p[2]
                self.sent.append({"net": p[1], "reliable": p[0] & 1, "dest": p[3:9], "type": int.from_bytes(p[9:11], "big"), "data": p[11:]})
                assert n == 1 and p[0] & 8
                out += frame(0x90, struct.pack(">H", self.handle)) + frame(0xC1, struct.pack(">HB", self.handle, self.ack))
        return out


class World:
    def __init__(self, online=True, seed=1):
        self.now, self.unix, self.module, self.up, self.pending = 100.0, UNIX, Module(), [], b""
        self.b = Bridge(self.to_module, self.up.append, random.Random(seed))
        if online:
            self.b.connected(self.now)
        self.run(1)

    def to_module(self, b):
        self.pending += self.module.take(b, self.now)

    def run(self, s):
        for _ in range(int(s / 0.05)):
            self.now += 0.05
            self.unix += 0.05
            p, self.pending = self.pending, b""
            if p:
                self.b.received(p, self.now, self.unix)
            self.b.tick(self.now, self.unix)

    def hear(self, *a, **k):
        self.b.received(typed(*a, **k), self.now, self.unix)

    def tx(self, to=0, typ=ORDER, data=b"", reliable=False, layer="bandada", tag="t"):
        self.b.command({"t": "tx", "to": to, "type": typ, "hex": data.hex(), "layer": layer, "reliable": reliable, "tag": tag}, self.now, self.unix)

    def cmd(self, **m):
        self.b.command(m, self.now, self.unix)

    def said(self, typ, net=None):
        return [m for m in self.module.sent if m["type"] == typ and (net is None or m["net"] == net)]

    def got(self, ev):
        return [m for m in self.up if m["t"] == ev]


class Decisions(unittest.TestCase):
    def test_send(self):
        w = World()
        w.tx(data=order())
        w.tx(to=7, data=order(oid=2, dest=1, target=7), reliable=True, tag="far")
        w.run(1)
        self.assertEqual(w.got("done"), [{"t": "done", "tag": "far", "ok": False}])     # it has never heard number 7
        self.assertEqual([(m["dest"], m["reliable"], m["net"]) for m in w.said(ORDER)], [(ALL, 0, 0)])
        w.hear(0, DRONE, STATE, of(7, 2, 80))
        w.tx(to=7, data=order(oid=3, dest=1, target=7), reliable=True, tag="near", layer="troncal")
        w.run(1)
        m = w.said(ORDER)[-1]
        self.assertEqual((m["net"], m["reliable"], m["dest"]), (1, 1, DRONE))
        w.module.ack = False
        w.tx(to=7, data=order(oid=4, dest=1, target=7), reliable=True, tag="lost")
        w.run(1)
        self.assertEqual([(m["tag"], m["ok"]) for m in w.got("done")], [("far", False), ("near", True), ("lost", False)])

    def test_send_refuses(self):
        w = World()
        good = dict(t="tx", to=0, type=1, hex="00", layer="bandada", reliable=False, tag="a")
        for bad in (dict(to="x"), dict(to=None), dict(type=-1), dict(type=70000), dict(type="1"), dict(type=True), dict(hex="0"), dict(hex=5), dict(hex="00" * 189),
                    dict(layer="wifi"), dict(layer=[]), dict(reliable=1), dict(tag=5), dict(t="dance"), dict(t="standing", list=5), dict(t="standing", list=[{}]),
                    dict(t="standing", list=[{"on": [], "altM": 9, "crew": [{"shortId": 1, "radioRouteId": 1, "parts": []}]}])):
            with self.assertRaises(Bad, msg=bad):
                w.cmd(**{**good, **bad})
        for m in (None, [], 5, {}, {"t": "tx"}):
            with self.assertRaises(Bad):
                w.b.command(m, w.now, w.unix)

    def test_busy_and_late(self):
        w = World()
        w.hear(0, DRONE, STATE, of(7, 2, 80))
        w.module.busy = True                        # its 1 % is spent
        w.tx(to=7, data=order(oid=1, validity=5), reliable=True, tag="late")
        w.tx(to=7, data=order(oid=2), reliable=True, tag="good")
        w.tx(data=order(oid=3, validity=5))
        w.tx(data=order(oid=4))
        w.run(2)                                    # soon the server knows, and it can use another tower
        self.assertEqual({m["tag"]: m["ok"] for m in w.got("done")}, {"late": False, "good": False})
        w.run(5)
        self.assertEqual(w.said(ORDER), [])
        w.module.busy = False
        w.run(3)                                    # the orders for all wait, but a late one is not said
        self.assertEqual([order_head(m["data"]).id for m in w.said(ORDER)], [4])

    def test_beacon(self):
        w = World()
        w.run(100)
        near, far = w.said(BEACON, 0), w.said(BEACON, 1)
        self.assertTrue(9 <= len(near) <= 12 and 4 <= len(far) <= 6, (len(near), len(far)))
        v, t, flags = struct.unpack(">BIB", near[-1]["data"])
        self.assertTrue(v == 1 and abs(t - w.unix) < 15 and flags == 3)         # with internet, and it has heard nobody on the flock for 30 s
        w.hear(1, DRONE, STATE, of(7, 3, 90))
        w.run(12)
        self.assertEqual(w.said(BEACON, 0)[-1]["data"][5], 3)      # by the backbone does not count
        w.hear(0, DRONE, STATE, of(7, 3, 90))
        w.run(22)
        self.assertEqual([w.said(BEACON, n)[-1]["data"][5] for n in (0, 1)], [1, 1])
        w.b.disconnected(w.now)
        w.run(15)
        self.assertEqual(w.said(BEACON, 0)[-1]["data"][5] & 1, 0)
        w.unix = 5                                  # a computer that has lost its clock does not teach it to the drones
        w.run(15)
        self.assertEqual(w.said(BEACON, 0)[-1]["data"][1:5], bytes(4))

    def test_up(self):
        w = World()
        w.hear(0, DRONE, STATE, of(7, 0, 90))
        w.hear(0, DRONE, ALERT, b"\x02", auth=0)
        m = w.got("rx")
        self.assertEqual(len(m), 1)
        self.assertEqual(m[0], {"t": "rx", "type": 1, "hex": of(7, 0, 90).hex(), "hops": 1, "snr": 0, "layer": "bandada", "ms": 0, "at": int(w.unix * 1000), "auth": True, "from": 7})
        w.run(60)
        duty = w.got("health")[-1]["dutyPct"]
        self.assertTrue(0 < duty < 0.05, duty)      # six BEACONs, over an hour

    def test_whose_radio(self):
        w = World()
        w.hear(0, OTHER, STATE, of(9, 3, 90))
        w.hear(0, DRONE, STATE, of(7, 3, 90))
        w.hear(1, OTHER, STATE, of(7, 3, 90))       # a Plus says what it heard from 7: the radio is still that of 9, and 7 keeps its address
        w.hear(1, OTHER, ALERT, b"\xaa")
        w.hear(1, FIRST, ALERT, b"\xaa")            # never heard before
        self.assertEqual([m.get("from") for m in w.up if m["t"] == "rx"], [9, 7, 9, 9, None])
        self.assertEqual((w.b.known[7][0], w.b.known[9][0]), (DRONE, OTHER))
        self.assertEqual(w.b._layer(DRONE, w.now), 0)
        w.run(50)
        w.hear(1, DRONE, STATE, of(7, 3, 90))
        self.assertEqual(w.b._layer(DRONE, w.now), 1)       # only by the backbone
        w.run(601)
        w.hear(0, OTHER, STATE, of(12, 0, 90))      # that module is now in another drone
        self.assertEqual(w.b.known[12][0], OTHER)

    def test_without_internet_it_keeps(self):
        w = World()
        w.b.disconnected(w.now)
        n = len(w.up)
        for i in range(10):
            w.hear(0, DRONE, STATE, bytes([i]))
        w.hear(0, DRONE, ALERT, b"\xaa")
        w.run(3)
        self.assertEqual(len(w.up), n)
        self.assertEqual([m["data"] for m in w.said(ALERT, 1)], [b"\xaa"])      # by the backbone, in case another one has internet
        w.b.connected(w.now)
        self.assertEqual([m["hex"] for m in w.up[n:] if m["t"] == "rx"], ["aa", "09"])
        for i in range(6000):
            w.b.disconnected(w.now)
            w.hear(0, DRONE, REPLY, i.to_bytes(2, "big"))
        self.assertEqual(len(w.b.backlog), 5000)

    def test_camera(self):
        good = {v["name"]: v for v in json.loads((pathlib.Path(__file__).parents[2] / "spec/trino-vectors.json").read_text())["good"]}
        for name in ("alert of a person by thermal", "alert of a vessel by the 360 camera, only the direction is known"):
            v = good[name]
            f = v["fields"]
            w = World()
            w.b.short_id, w.b.alert_id = f["short_id"], f["alert_id"]
            line = f"alert {f['class']} {f['confidence']} {f['lat_e7'] / 1e7:.7f} {f['lon_e7'] / 1e7:.7f} {f['sensor']} {f['error_m']}"
            w.b.saw(line + "\n", w.now, f["time"] + 0.4)
            self.assertEqual((w.got("rx")[0]["hex"], w.got("rx")[0]["type"]), (v["hex"], ALERT))
            w.b.disconnected(w.now)
            w.b.saw(line, w.now, w.unix)            # without server: kept, and over the backbone
            w.run(2)
            self.assertEqual(len(w.said(ALERT, 1)), 1)
            self.assertEqual(int.from_bytes(w.said(ALERT, 1)[0]["data"][3:7], "big"), f["alert_id"] + 1)
            w.b.connected(w.now)
            self.assertEqual(len(w.got("rx")), 2)
        for bad in ("", "alert", "alert 1 87 39.7 -0.17 2", "alert 0 87 39.7 -0.17 2 5", "alert 1 101 39.7 -0.17 2 5", "alert 1 87 99 -0.17 2 5", "alert 1 87 nan -0.17 2 5",
                    "alert 1 87 39.7 inf 2 5", "alert 1 87 39.7 -0.17 5 5", "alert 1 87 39.7 -0.17 2 65536", "alert 1 87 39.7 -0.17 2 5 6", "order 1 87 39.7 -0.17 2 5"):
            with self.assertRaises((ValueError, OverflowError), msg=bad):
                w.b.saw(bad, w.now, w.unix)

    def test_backbone(self):
        w = World()
        for _ in range(3):
            w.hear(1, OTHER, ORDER, order())
        w.run(3)
        self.assertEqual(w.said(ORDER), [])         # with internet it has them from the server
        w.b.disconnected(w.now)
        for _ in range(5):
            w.hear(1, OTHER, ORDER, order())
        w.run(5)
        self.assertEqual((len(w.said(ORDER, 0)), len(w.said(ORDER, 1))), (3, 1))
        w.module.sent.clear()
        w.hear(1, OTHER, ORDER, order(oid=5, issued=int(w.unix) - 100))         # expired
        w.hear(1, OTHER, ORDER, order(oid=6), auth=0)
        w.hear(0, OTHER, ORDER, order(oid=7))       # already on the flock layer
        w.hear(1, OTHER, ORDER, b"\x01\x02")
        w.run(5)
        self.assertEqual(w.said(ORDER), [])
        w = World()                                 # what it said itself on the backbone does not come back
        w.tx(data=order(oid=9), layer="troncal")
        w.run(1)
        w.b.disconnected(w.now)
        w.hear(1, OTHER, ORDER, order(oid=9))
        w.run(3)
        self.assertEqual(len(w.said(ORDER, 1)), 1)

    def test_way_home(self):
        """HOME comes from the backbone before its order, and goes on in the same order. With internet, not at all"""
        w = World()
        w.hear(1, OTHER, HOME, b"\x01" + bytes(26))
        w.run(2)
        self.assertEqual(w.said(HOME), [])
        w.b.disconnected(w.now)
        w.hear(1, OTHER, HOME, b"\x01" + bytes(26), auth=0)
        w.hear(0, OTHER, HOME, b"\x01" + bytes(26))
        w.run(2)
        self.assertEqual(w.said(HOME), [])
        w.hear(1, OTHER, HOME, b"\x01" + bytes(26))
        w.hear(1, OTHER, ORDER, order(oid=77))
        w.run(3)
        self.assertEqual(len(w.said(HOME, 0)), 1)
        self.assertLess(w.module.sent.index(w.said(HOME)[0]), w.module.sent.index(w.said(ORDER)[0]))
        # and the patrols that go on without the server
        way, part = [b"\x01home0", b"\x01home1"], b"\x01\x00\x09\x00\x01" + bytes(12)
        plan = [{"routeId": "R", "altM": 50, "on": [7], "crew": [{"shortId": 7, "radioRouteId": 60000, "parts": [part.hex()], "wayId": 300, "home": [h.hex() for h in way]}]}]
        w = World()
        w.cmd(t="standing", list=plan)
        w.b.disconnected(w.now)
        for _ in range(12):
            w.hear(0, DRONE, STATE, of(7, 3, 80))
            w.run(5)
        self.assertEqual([m["data"] for m in w.said(HOME)][:2], way)
        o = w.said(ORDER)[0]
        self.assertEqual(o["data"][12:], struct.pack(">BHHBH", 1, 7, 60000, 1, 300))
        self.assertGreater(w.module.sent.index(o), w.module.sent.index(w.said(HOME)[1]))
        for wrong in ({"wayId": 0}, {"home": []}, {"wayId": "3"}, {"home": ["zz"]}):
            with self.assertRaises(Bad):
                w.b.command({"t": "standing", "list": [{**plan[0], "crew": [{**plan[0]["crew"][0], **wrong}]}]}, w.now, w.unix)

    def test_standing(self):
        parts = [b"\x01\x00\x09\x00\x02" + bytes(12), b"\x01\x00\x09\x01\x02" + bytes(12)]
        plan = [{"routeId": "R", "altM": 50, "on": [7], "crew": [{"shortId": i, "radioRouteId": 60000, "parts": [p.hex() for p in parts]} for i in (7, 8, 9)]}]

        def world(mode, battery=80, beacons=(), height=50):
            """Twenty minutes without a server. Drone 7 was on the patrol; 8 and 9 are in their nests."""
            w = World()
            w.cmd(t="standing", list=json.loads(json.dumps(plan)))
            w.b.disconnected(w.now)
            for _ in range(12):
                if mode is not None:
                    w.hear(0, DRONE, STATE, of(7, mode, battery, height))
                w.hear(0, bytes([2, 0, 0, 0, 0, 78]), STATE, of(8, 0, 90))
                w.hear(0, bytes([2, 0, 0, 0, 0, 79]), STATE, of(9, 0, 99))
                for origin, net in beacons:
                    w.hear(1, origin, BEACON, struct.pack(">BIB", 1, int(w.unix), net))
                w.run(5)
            return w

        w = world(3)                                # it finished its lap and waits: another one
        self.assertEqual([(m["dest"], m["reliable"], m["data"]) for m in w.said(ROUTE)][:2], [(DRONE, 1, p) for p in parts])
        o = w.said(ORDER)[0]
        self.assertEqual((o["dest"], o["data"][1], o["data"][12:]), (DRONE, 6, struct.pack(">BHHB", 1, 7, 60000, 1)))
        self.assertGreater(w.module.sent.index(o), w.module.sent.index(w.said(ROUTE)[1]))
        self.assertEqual(world(0, 20).said(ORDER)[0]["dest"][5], 79)                # it is charging: goes the one with the most battery
        self.assertEqual(world(5).said(ORDER), [])                                  # coming home: the next waits until it lands
        self.assertEqual(world(3, 30).said(ORDER), [])                              # it holds without battery to go on: it will come home alone
        self.assertEqual({(m["dest"], m["data"][1]) for m in world(3, height=80).said(ORDER)}, {(DRONE, 3)})    # another height: home
        self.assertEqual(world(2).said(ORDER), [])                                  # it is flying
        self.assertEqual(world(None).said(ORDER), [])                               # nobody knows where it is
        self.assertEqual(world(3, beacons=[(OTHER, 1)]).said(ORDER), [])            # another tower has the server
        self.assertEqual(world(3, beacons=[(FIRST, 0)]).said(ORDER), [])            # another tower is in charge
        self.assertTrue(world(3, beacons=[(OTHER, 0)]).said(ORDER))                 # this one is
        w = World()
        w.cmd(t="standing", list=plan)
        for _ in range(12):
            w.hear(0, DRONE, STATE, of(7, 3, 80))
            w.run(5)
        self.assertEqual(w.said(ORDER), [])                                         # the server is there

    def test_module_restarts(self):
        w = World()
        w.module.dead = True
        w.b.received(frame(0xC4, b"\0"), w.now, w.unix)
        w.tx(typ=1, data=b"\0")
        w.run(5)
        self.assertIsNone(w.b.mac)
        w.module.dead = False
        w.run(3)
        self.assertEqual(w.b.mac, ME)
        self.assertEqual(len(w.said(1)), 1)

    def test_module_forgets(self):
        """READY with messages on their way: not answered, it is said again; not confirmed, the server knows, and an old handle confirms nothing."""
        w = World()
        w.b.received(typed(0, DRONE, STATE, of(7, 3, 90)), w.now, w.unix)
        w.tx(to=7, typ=1, data=b"a", reliable=True, tag="confirmed?")
        w.b.tick(w.now, w.unix)
        w.b.received(frame(0x90, b"\0\0"), w.now, w.unix)                            # handle 0, and its RESULT does not come
        w.pending = b""
        w.tx(to=7, typ=1, data=b"b", reliable=True, tag="answered?")
        w.b.tick(w.now, w.unix)
        w.pending, w.module.handle, w.module.sent = b"", -1, []                       # it restarts: the handles begin again
        w.b.received(frame(0xC4, b"\0") + frame(0xC4, b"\0"), w.now, w.unix)          # twice, as when its second radio appears
        self.assertEqual(w.got("done"), [{"t": "done", "tag": "confirmed?", "ok": False}])
        w.run(3)
        self.assertEqual([m["data"] for m in w.said(1)], [b"b"])
        self.assertEqual(w.got("done")[1:], [{"t": "done", "tag": "answered?", "ok": True}])

    def test_rubbish(self):
        r = random.Random(3)
        w = World()
        for i in range(20000):
            b = r.randbytes(r.randrange(60))
            w.b.received(r.choice((b, frame(r.randrange(256), b), typed(r.randrange(2), DRONE, r.choice((ORDER, BEACON, STATE, ALERT)), b))), w.now, w.unix)
            if i % 20 == 0:
                w.now += 1
                w.b.tick(w.now, w.unix)
            if i % 500 == 0:
                (w.b.disconnected if w.b.online else w.b.connected)(w.now)
        for m in w.up:
            json.dumps(m)

    def test_state(self):
        good = json.loads((pathlib.Path(__file__).parents[2] / "spec/trino-vectors.json").read_text())["good"]
        good = [v for v in good if v["msg"] == "state"]
        self.assertGreater(len(good), 2)
        for v in good:
            self.assertEqual(state(bytes.fromhex(v["hex"])), (*(v["fields"].get(k) for k in ("short_id", "mode", "battery")), v["fields"].get("alt_cm", 0) / 100), v["name"])
        self.assertIsNone(state(b""))
        self.assertIsNone(state(of(7, 0, 90)[:-1]))

    def test_frame_cut_in_half(self):
        """The module restarts in the middle of its answer: READY, that comes behind, must not be lost."""
        long, ready = frame(0xA0, bytes([0xA5, 1, 2]) * 1237), frame(0xC4, b"\0")
        for cut in [*range(1, 40), *range(40, len(long), 97)]:
            f = Frames()
            self.assertEqual(list(f.feed(long[:cut], 0)), [])
            self.assertEqual(list(f.feed(ready, 0.31))[-1:], [(0xC4, b"\0")], cut)     # after a silence: at once
            f = Frames()
            out = list(f.feed(long[:cut], 0)) + list(f.feed(ready, 0.2)) + list(f.idle(0.51))
            self.assertEqual(out[-1:], [(0xC4, b"\0")], cut)                          # without one: at the next

    def test_frames(self):
        f = Frames()
        self.assertEqual(frame(1).hex(), "a5000101ef8c")    # the example of the documentation of ARIS
        ok = b"".join(frame(i, bytes([0xA5] * i)) for i in range(50))
        out = []
        for i in range(0, len(ok), 7):
            out += f.feed(ok[i:i + 7], 0)
        self.assertEqual(out, [(i, bytes([0xA5] * i)) for i in range(50)])
        self.assertEqual(list(f.feed(b"\xa5\x00\x50" + frame(9, b"x"), 0)), [])     # a false start takes its place...
        self.assertEqual(list(f.idle(1)), [(9, b"x")])                              # ...until it is clear that it was not one


def server(srv):
    """The other side of the WebSocket: what the library `ws` does in the real server."""
    c, _ = srv.accept()
    c.settimeout(10)
    f = c.makefile("rwb")
    head = b""
    while not head.endswith(b"\r\n\r\n"):
        head += f.read(1)
    h = dict(x.split(": ", 1) for x in head.decode().split("\r\n")[1:-2])
    ok = base64.b64encode(hashlib.sha1((h["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
    f.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {ok}\r\n\r\n".encode())
    f.flush()

    def say(m):
        b = json.dumps(m).encode()
        f.write((bytes([0x81, len(b)]) if len(b) < 126 else b"\x81\x7e" + struct.pack(">H", len(b))) + b)
        f.flush()

    def until(t):
        while True:
            a, n = f.read(2)
            assert n & 0x80, "a client always masks"
            n &= 127
            n = int.from_bytes(f.read(2), "big") if n == 126 else n
            mask = f.read(4)
            b = bytes(x ^ mask[i & 3] for i, x in enumerate(f.read(n)))
            if a & 15 == 9:
                f.write(bytes([0x8A, len(b)]) + b)
                f.flush()
            elif a & 15 == 1 and json.loads(b)["t"] == t:
                return json.loads(b)

    def cut():
        f.close()
        c.close()
    return h, say, until, cut


class Program(unittest.TestCase):
    def test_whole(self):
        master, slave = pty.openpty()
        module, stop = Module(), threading.Event()
        srv = socket.create_server(("127.0.0.1", 0))
        srv.settimeout(10)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind(("127.0.0.1", 0))
            eyes = s.getsockname()[1]

        def cable():
            while not stop.is_set():
                if select.select([master], [], [], 0.05)[0]:
                    out = module.take(os.read(master, 4096), time.monotonic())
                    if out:
                        os.write(master, out)

        t = threading.Thread(target=cable, daemon=True)
        t.start()
        with tempfile.TemporaryDirectory() as d:
            token = pathlib.Path(d, "token")
            token.write_text("only-for-this-test\n")
            p = subprocess.Popen([sys.executable, str(pathlib.Path(__file__).with_name("centinela.py")), "--module", os.ttyname(slave),
                                  "--server", f"ws://127.0.0.1:{srv.getsockname()[1]}", "--token-file", str(token), "--alerts-port", str(eyes), "--short-id", "60001"], stderr=subprocess.DEVNULL)
            try:
                h, say, until, cut = server(srv)
                self.assertEqual(h["Authorization"], "Bearer only-for-this-test")
                until("health")
                say(["rubbish"])
                os.write(master, typed(0, DRONE, STATE, of(7, 2, 80)))
                self.assertEqual(until("rx")["hex"], of(7, 2, 80).hex())
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    for line in (b"\xff\xfe", b"rubbish", b"alert 1 87 39.7480245 -0.1703139 2 11"):
                        s.sendto(line, ("127.0.0.1", eyes))
                v, who, _, cls, conf, lat, lon, _, sensor, error = struct.unpack(">BHIBBiiIBH", bytes.fromhex(until("rx")["hex"]))
                self.assertEqual((v, who, cls, conf, lat, lon, sensor, error), (1, 60001, 1, 87, 397480245, -1703139, 2, 11))
                data = order(issued=int(time.time()), dest=1, target=7)
                say({"t": "tx", "to": 7, "type": ORDER, "hex": data.hex(), "layer": "bandada", "reliable": True, "tag": "1/7:o"})
                self.assertEqual(until("done"), {"t": "done", "tag": "1/7:o", "ok": True})
                self.assertEqual([m["data"] for m in module.sent if m["type"] == ORDER], [data])
                cut()                               # the network falls, and comes back
                time.sleep(0.3)
                os.write(master, typed(0, DRONE, ALERT, b"\x08"))
                h, say, until, cut = server(srv)
                self.assertEqual(until("rx")["hex"], "08")
                cut()
            finally:
                stop.set()
                p.terminate()
                p.wait(5)
                t.join(2)
                srv.close()
                os.close(master)
                os.close(slave)


if __name__ == "__main__":
    unittest.main()
