#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Ave against the real ArduCopter, in its simulator (SITL). The gate before any flight.

    sitl.py AVE --bin ARDUCOPTER       the SITL program of ArduCopter for Linux x86-64, in a container without network
    sitl.py AVE --fake FAKE_COPTER     the pretend copter. It only tests this script: it proves nothing about ArduPilot
    --only GROUP                       one group of cases, or some with commas

It downloads nothing. The groups run at the same time, each one with its own drone, all in one container that is removed at the end.
Every time is of the clock of the simulator. What the autopilot did goes to build/sitl-GROUP.log.
"""
import argparse, collections, math, os, pathlib, pty, random, select, signal, socket, struct, subprocess, sys, tempfile, threading, time

root = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "centinela"))
from centinela import BEACON, HOME, ORDER, REPLY, ROUTE, Frames, crc16, frame, state

ME, TOWER = bytes([2, 0, 0, 0, 0, 77]), bytes([2, 0, 0, 0, 0, 1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "tools/provision"))
from provision import CAPACITY_MAH, FLEET, RINGS_LUA, battery_levels, home_speed, return_speed, rings_parm
NEW = "QN060"                                                   # the Mini of mini.json: the new one, with its code of today
LAT, LON = 394500000, -3200000
MODES = {0: "STABILIZE", 3: "AUTO", 4: "GUIDED", 5: "LOITER", 6: "RTL", 9: "LAND", 17: "BRAKE", 21: "SMART_RTL"}
CRC = {0: 50, 1: 124, 2: 137, 22: 220, 23: 168, 24: 24, 33: 104, 132: 85, 40: 230, 44: 221, 46: 11, 47: 153, 51: 196, 73: 38, 76: 152, 77: 143, 20: 214, 253: 83, 108: 32}
ACK = {0: "accepted", 1: "refused for now", 2: "denied", 3: "not supported", 4: "failed", 5: "in progress"}
IMAGE, CONTAINER = "oroneta/debian12-amd64:sitl", "oroneta-sitl"
copter, log_file = None, None


def log(text):
    line = f"{copter.boot if copter else 0:6.1f}  {text}"
    print(line, flush=True)
    print(line, file=log_file, flush=True)


def x25(data, extra):
    c = 0xFFFF
    for b in (*data, extra):
        b = (b ^ c) & 0xFF
        b = (b ^ b << 4) & 0xFF
        c = c >> 8 ^ b << 8 ^ b << 3 ^ b >> 4
    return c


class Copter:
    """Reads what the autopilot says, on its own: it does not trust the reader of Ave."""

    def __init__(self):
        self.buf, self.mode, self.armed, self.lat, self.lon, self.alt, self.battery, self.amps = bytearray(), None, False, 0, 0, 0.0, None, 0.0
        self.heard = None
        self.reached, self.trail, self.said, self.seq = [], [], [], 0
        self.sensor = None
        self.boot, self.unix, self.params, self.fence, self.fence_ok, self.first = 0.0, 0, {}, [], None, None      # boot: its clock, in seconds

    def feed(self, data):
        self.buf += data
        while self.buf:
            v2, v1 = self.buf[0] == 0xFD, self.buf[0] == 0xFE
            if not v1 and not v2:
                del self.buf[0]
                continue
            head = 10 if v2 else 6
            if len(self.buf) < head:
                return
            size = head + self.buf[1] + 2 + (13 if v2 and self.buf[2] & 1 else 0)
            if len(self.buf) < size:
                return
            n, mid = self.buf[1], int.from_bytes(self.buf[7:10], "little") if v2 else self.buf[5]
            if mid not in CRC:
                del self.buf[:size]
            elif x25(self.buf[1:head + n], CRC[mid]) != int.from_bytes(self.buf[head + n:head + n + 2], "little"):
                del self.buf[0]
            else:
                p = bytes(self.buf[head:head + n]) + bytes(255 - n)
                del self.buf[:size]
                self.message(mid, p)

    def message(self, mid, p):
        if mid == 0 and p[5] == 3:
            mode, armed = struct.unpack("<I", p[:4])[0], bool(p[6] & 128)
            if (mode, armed) != (self.mode, self.armed):
                log(f"ArduCopter  {MODES.get(mode, mode)}, {'armed' if armed else 'disarmed'}, {self.alt:.1f} m, {self.away():.0f} m from its nest")
            self.mode, self.armed = mode, armed
        elif mid == 1:
            self.battery, self.amps = struct.unpack("b", p[30:31])[0], struct.unpack("<h", p[16:18])[0] / 100
        elif mid == 2:
            unix, boot = struct.unpack("<QI", p[:12])
            self.unix = unix / 1e6
            self.tick(boot)
        elif mid == 22:
            self.params[p[8:24].split(b"\0")[0].decode()] = struct.unpack("<f", p[:4])[0]
        elif mid in (40, 51) and p[4] == 1:
            self.write(self.fence_item(struct.unpack("<H", p[:2])[0]))
        elif mid == 33:
            boot, self.lat, self.lon, _, alt = struct.unpack("<Iiiii", p[:20])
            wall = time.monotonic()
            if self.heard and wall - self.heard > 1:
                log(f"no position for {wall - self.heard:.1f} s: this computer stopped, or ArduCopter did")
            self.heard = wall
            self.tick(boot)
            self.alt = alt / 1000
            self.trail.append((self.lat, self.lon, self.alt))
        elif mid == 108 and self.sensor:
            self.sensor.see(struct.unpack("<3f", p[16:28]), *struct.unpack("<f", p[60:64]), *struct.unpack("<ii", p[84:92]))
        elif mid == 46:
            self.reached.append(struct.unpack("<H", p[:2])[0])
            log(f"ArduCopter  reached point {self.reached[-1]} of the route")
        elif mid == 47 and p[3] == 1:
            self.fence_ok = p[2] == 0
            log(f"ArduCopter  answers the upload of its fence: {p[2]} {'(accepted)' if p[2] == 0 else ''}")
        elif mid == 47:
            log(f"ArduCopter  answers the upload of the route: {p[2]} {'(accepted)' if p[2] == 0 else ''}")
        elif mid == 77:
            cmd = struct.unpack("<H", p[:2])[0]
            if p[2] or cmd not in (511, 176, 115):
                log(f"ArduCopter  command {cmd}: {ACK.get(p[2], p[2])}")
        elif mid == 253:
            self.said.append(p[1:51].split(b"\0")[0].decode("ascii", "replace"))
            log(f"ArduCopter  says: {self.said[-1]}")

    def tick(self, boot_ms):
        self.boot = max(self.boot, boot_ms / 1000)
        self.first = self.first or (time.monotonic(), self.boot)

    def pace(self):
        """How fast its clock goes compared with a real one. Ave uses a real one."""
        wall = time.monotonic() - self.first[0]
        return (self.boot - self.first[1]) / wall if wall > 1 else 1

    def pack(self, mid, p):
        self.seq = (self.seq + 1) & 255
        h = bytes([len(p), 0, 0, self.seq, 255, 190, mid, 0, 0]) + p
        return b"\xfd" + h + struct.pack("<H", x25(h, CRC[mid]))

    def set_param(self, name, value):
        self.write(self.pack(23, struct.pack("<fBB16sB", value, 1, 1, name.encode(), 9)))

    def ask_param(self, name):
        self.write(self.pack(20, struct.pack("<hBB16s", -1, 1, 1, name.encode())))

    def set_battery(self, percent):
        """It believes that this much is left, of the same battery"""
        self.write(self.pack(76, struct.pack("<7fHBBB", 1, percent, 0, 0, 0, 0, 0, 42651, 1, 1, 0)))

    def load_fence(self, polygons):
        """[(inside, points)]: the fence of ArduPilot itself, the second barrier."""
        self.fence = [(5001 if inside else 5002, len(pts), p) for inside, pts in polygons for p in pts]
        self.write(self.pack(44, struct.pack("<HBBB", len(self.fence), 1, 1, 1)))

    def fence_item(self, k):
        cmd, n, (lat, lon) = self.fence[k]
        return self.pack(73, struct.pack("<ffffiifHHBBBBBB", n, 0, 0, 0, lat, lon, 0, k, cmd, 1, 1, 0, 0, 1, 1))

    def away(self, lat=LAT, lon=LON):
        return metres((self.lat, self.lon), (lat, lon))


def metres(a, b):
    return (((a[0] - b[0]) * 0.0111319) ** 2 + ((a[1] - b[1]) * 0.0111319 * 0.7722) ** 2) ** 0.5


class Rig:
    def __init__(self, a, folder, extra, number):
        global copter
        self.a, self.copter, self.stop, self.beacons = a, Copter(), False, True
        copter = self.copter
        self.number, self.procs, self.answers, self.states = number, [], {}, []
        self.killed = False
        self.oid, self.handle, self.rx, self.next_beacon = 100, 0, Frames(), 0
        self.master, self.slave = pty.openpty()
        self.server = socket.create_server(("127.0.0.1", 0))
        self.link = self.open_copter()
        self.lock = threading.Lock()
        self.copter.write = self.write
        conf = pathlib.Path(folder, "drone.conf")
        conf.write_text((root / "ave/drone.example.conf").read_text() + extra)
        self.ave = subprocess.Popen([a.ave, "--conf", str(conf), "--aris", os.ttyname(self.slave), "--mav", f"tcp:127.0.0.1:{self.server.getsockname()[1]}"], stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(self.ave)
        threading.Thread(target=lambda: [self.heard(l.strip()) for l in self.ave.stderr], daemon=True).start()
        self.cable, _ = self.server.accept()
        threading.Thread(target=self.down, daemon=True).start()
        threading.Thread(target=self.up, daemon=True).start()

    def heard(self, line):
        self.tries = getattr(self, "tries", 0) + ("up again" in line or "does not see" in line)
        log(f"Ave         {line}")

    # -- the autopilot: (read, write) --

    def open_copter(self):
        a = self.a
        if a.fake:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.bind(("127.0.0.1", 0))
            self.procs.append(subprocess.Popen([a.fake, str(s.getsockname()[1]), str(LAT), str(LON)], stdout=subprocess.DEVNULL))
            _, peer = s.recvfrom(1)
            return lambda: s.recv(4096), lambda b: s.sendto(b, peer)
        simulator(self.number)
        # The container has no network: its port comes out by the standard input and output of a process inside
        p = subprocess.Popen(["docker", "exec", "-i", CONTAINER, "bash", "-c", f"exec 3<>/dev/tcp/127.0.0.1/{5760 + 10 * self.number} || exit 1; cat <&3 & cat >&3"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.procs.append(p)

        def write(b):
            p.stdin.write(b)
            p.stdin.flush()
        return lambda: os.read(p.stdout.fileno(), 4096), write

    def down(self):
        while not self.stop:
            b = self.link[0]()
            if not b:
                log("the autopilot has gone")
                return
            self.copter.feed(b)
            try:
                self.cable.sendall(b)
            except OSError:
                pass                                                # Ave is dead

    def up(self):
        while not self.stop:
            try:
                b = self.cable.recv(4096)
            except OSError:
                return
            if not b:
                return
            self.write(b)

    def write(self, b):
        with self.lock:
            self.link[1](b)

    # -- the tower --

    def say(self, typ, data):
        os.write(self.master, frame(0xC6, bytes([0, 1, 1]) + b"ORNB" + TOWER + ME + struct.pack(">H", typ) + data))

    def order(self, op, args=b""):
        self.oid += 1
        log(f"tower       order {self.oid}, operation {op}")
        self.say(ORDER, struct.pack(">BBIIHBH", 1, op, self.oid, int(self.copter.unix), 60, 1, 7) + args)
        return self.oid

    def go(self, dlat, dlon, alt):
        return self.order(1, struct.pack(">iiHH", LAT + dlat, LON + dlon, alt, 0))

    def run(self, seconds, until=None):
        c = self.copter
        end, seen, moved = c.boot + seconds, c.boot, time.monotonic()
        while c.boot < end:
            if c.boot > seen:
                seen, moved = c.boot, time.monotonic()
            assert time.monotonic() - moved < 60, "the clock of the simulator does not move"
            if not self.killed and self.ave.poll() is not None:
                raise AssertionError("Ave has stopped")
            if self.beacons and c.boot > self.next_beacon:
                self.next_beacon = c.boot + 10
                self.say(BEACON, struct.pack(">BIB", 1, int(self.copter.unix), 1))
            if select.select([self.master], [], [], 0.05)[0]:
                for typ, p in self.rx.feed(os.read(self.master, 4096), time.monotonic()):
                    if typ == 0x01:
                        os.write(self.master, frame(0x81, bytes([4, 0, 3, 0]) + ME + bytes(11) + struct.pack(">H", 2048)))
                    elif typ == 0x20:
                        os.write(self.master, frame(0xA0, bytes([0, 7, 0, 1, 10, 0, 0, 0, 0]) + TOWER + TOWER + bytes(8) if self.beacons else b""))
                    elif typ == 0x10:
                        self.handle += 1
                        os.write(self.master, frame(0x90, struct.pack(">H", self.handle)) + frame(0xC1, struct.pack(">HB", self.handle, 1)))
                        t, d = int.from_bytes(p[9:11], "big"), p[11:]
                        if t == REPLY:
                            self.answers.setdefault(int.from_bytes(d[3:7], "big"), []).append(d[7])
                            log(f"Ave         answers order {int.from_bytes(d[3:7], 'big')}: {d[7]}, {d[8]}")
                        elif t == 1 and state(d):
                            self.states.append(state(d))
            if until and until():
                return
        assert not until, "it did not happen in time"

    def answer(self, oid, what, seconds, why):
        try:
            self.run(seconds, lambda: what in self.answers.get(oid, []))
        except AssertionError:
            raise AssertionError(f"{why}: answers {self.answers.get(oid)}, not {what}") from None

    def home(self, seconds=300):
        self.run(seconds, lambda: not self.copter.armed)
        assert self.copter.away() < 5, f"it landed {self.copter.away():.0f} m from its nest"
        self.run(5)

    def close(self):
        self.stop = True
        for p in self.procs:
            p.terminate()
            p.wait()


# ---- what is tried, in order ----

def ready(r):
    """GNSS, clock and pre-arm checks. The real one needs about a minute"""
    r.run(120, lambda: r.copter.battery is not None and r.copter.lat != 0 and r.states)
    r.run(1 if r.a.fake else 45)


def takeoff_go(r):
    """Arms, takes off, goes 100 m north at 20 m"""
    o = r.go(9000, 0, 20)
    r.answer(o, 0, 5, "GO")
    r.answer(o, 1, 90, "arrival")
    assert r.copter.away(LAT + 9000) < 5 and abs(r.copter.alt - 20) < 3, (r.copter.away(LAT + 9000), r.copter.alt)


def fence(r):
    """A GO beyond the fence is refused and changes nothing"""
    o, mode = r.go(900000, 0, 20), r.copter.mode
    r.answer(o, 4, 5, "GO beyond the fence")
    r.run(5)
    assert r.copter.mode == mode and r.copter.away(LAT + 9000) < 5


def hold(r):
    """HOLD in the middle of a GO: it stops"""
    r.answer(r.go(9000, 25000, 20), 0, 5, "GO")
    r.run(8)
    r.answer(r.order(2), 0, 5, "HOLD")
    r.run(6)
    at = (r.copter.lat, r.copter.lon)
    r.run(5)
    assert metres(at, (r.copter.lat, r.copter.lon)) < 3 and r.copter.armed, "it does not stop"


def look(r):
    """LOOK turns the camera and does not move the drone"""
    at = (r.copter.lat, r.copter.lon)
    r.answer(r.order(7, struct.pack(">ii", LAT, LON)), 0, 5, "LOOK")
    r.run(5)
    assert metres(at, (r.copter.lat, r.copter.lon)) < 5


POINTS = [(9000, 9000, 20), (15000, 9000, 25), (15000, 0, 25), (9000, 0, 20)]


def send_route(r):
    body = b"".join(struct.pack(">iiHB", LAT + a, LON + b, h, 0) for a, b, h in POINTS)
    r.say(ROUTE, struct.pack(">BHBBB", 1, 9, 0, 1, len(POINTS)) + body)
    r.run(1)


def route(r):
    """ROUTE of 4 points, one lap: uploads the mission and passes by all of them"""
    send_route(r)
    r.copter.trail.clear()
    o = r.order(6, struct.pack(">HB", 9, 1))
    r.answer(o, 0, 5, "ROUTE")
    r.answer(o, 1, 180, "end of the route")
    for a, b, h in POINTS:
        near = min(((metres((x, y), (LAT + a, LON + b)) ** 2 + (z - h) ** 2) ** 0.5 for x, y, z in r.copter.trail))
        assert near < 6, f"it passed {near:.0f} m from a point"


def went_high(r):
    """Without a reserved way: first up to its height, 90 m, and then home at that height"""
    seen = [p for p in r.copter.trail if p[2] > 1]
    travel = [p[2] for p in seen if metres(p, seen[0]) > 10 and metres(p, (LAT, LON)) > 10]
    log(f"it travelled home between {min(travel):.1f} and {max(travel):.1f} m high")
    assert min(travel) > 87 and max(p[2] for p in seen) < 93, "not at its height"


def back(r):
    """RETURN without a reserved way: climbs to its own height, comes home, lands, disarms"""
    r.copter.trail.clear()
    o = r.order(3)
    r.answer(o, 0, 5, "RETURN")
    r.home()
    r.run(10, lambda: 1 in r.answers[o])
    went_high(r)


def link_loss(r):
    """The towers go silent in the middle of a route without end: holds at 30 s, comes home 60 s later"""
    send_route(r)
    r.answer(r.order(6, struct.pack(">HB", 9, 0)), 0, 5, "ROUTE")
    r.run(60, lambda: r.copter.mode == 3)
    r.run(10)
    r.beacons = False
    r.run(45, lambda: r.states[-1][1] == 7)
    log("the drone says: no link")
    path = []
    for _ in range(5):
        r.run(1)
        path.append((r.copter.lat, r.copter.lon))
    at = (r.copter.lat, r.copter.lon)
    for _ in range(5):
        r.run(1)
        path.append((r.copter.lat, r.copter.lon))
    log("metres in each second since it lost the link: " + ", ".join(f"{metres(p, q):.1f}" for p, q in zip(path, path[1:])))
    moved = metres(at, (r.copter.lat, r.copter.lon))
    log(f"moved {moved:.1f} m in 5 s")
    assert moved < 3, f"without link it does not hold: it moved {moved:.1f} m in 5 s"
    r.run(75, lambda: r.states[-1][1] == 5)
    r.copter.trail.clear()
    r.home()
    went_high(r)
    r.beacons, r.next_beacon = True, 0
    r.run(3)


def link_often(r):
    """The link is lost at six moments of a route, between two corners and near them. Each time it stops soon and stays"""
    send_route(r)
    r.answer(r.order(6, struct.pack(">HB", 9, 0)), 0, 5, "ROUTE")
    r.run(60, lambda: r.copter.mode == 3)
    r.run(5)
    bad = []
    for k in range(6):                                                                          # its battery is not good for more
        r.next_beacon = 0
        r.run(3 + 3.6 * k)
        r.beacons = False
        r.run(45, lambda: r.states[-1][1] == 7)
        path = [(r.copter.lat, r.copter.lon)]
        for _ in range(12):
            r.run(1)
            path.append((r.copter.lat, r.copter.lon))
        steps = [metres(p, q) for p, q in zip(path, path[1:])]
        log(f"{r.copter.away():.0f} m from its nest. Metres in each second: " + ", ".join(f"{m:.1f}" for m in steps))
        if sum(steps[7:]) > 3:
            bad.append(k)
        r.beacons, r.next_beacon = True, 0
        r.run(20, lambda: r.copter.mode == 3)
    assert not bad, f"it did not hold in {len(bad)} of 6"


def low_battery(r):
    """The battery falls in flight: it comes home without anybody asking"""
    o = r.go(9000, 0, 20)
    r.answer(o, 0, 5, "GO")
    r.answer(o, 1, 90, "arrival")
    r.copter.set_param("BATT_CAPACITY", CAPACITY)
    log(f"the battery is made smaller: {CAPACITY} mAh")
    r.run(400, lambda: r.states[-1][1] == 5)
    level = r.copter.battery
    log(f"it comes back with {level} %, from {r.copter.away():.0f} m")
    assert level > 25, "it waits too much"
    r.home()
    log(f"it lands with {r.copter.battery} %")
    assert r.copter.battery >= 20, "it has eaten its reserve"


# The simulated drone spends about 8.2 mAh a second: this lasts 5 minutes, and that is what Ave is told
CAPACITY = 2500
BATTERY_CONF = "flight_min = 5\n"
# In front of the nest: 100 to 150 m north, 80 m to each side. What Ave knows has 10 m more than what ArduPilot knows
ZONE = [(9000, -9300), (9000, 9300), (13500, 9300), (13500, -9300)]
REAL = [(9900, -8140), (9900, 8140), (12600, 8140), (12600, -8140)]
ZONE_CONF = "no_fly_version = 12\nno_fly = " + ", ".join(f"{(LAT + a) / 1e7:.7f}, {(LON + b) / 1e7:.7f}" for a, b in ZONE) + "\n"
FENCE = [(394490000, -3215000), (394490000, -3130000), (394560000, -3130000), (394560000, -3215000)]


def inside(points, box):
    lats, lons = [a for a, _ in box], [b for _, b in box]
    return [p for p in points if min(lats) < p[0] - LAT < max(lats) and min(lons) < p[1] - LON < max(lons) and p[2] > 1]


def load_fence(r):
    """ArduPilot takes the same outer fence and the no-fly zone, as its own barrier"""
    if r.a.fake:
        return
    r.copter.load_fence([(True, FENCE), (False, [(LAT + a, LON + b) for a, b in REAL])])
    r.run(20, lambda: r.copter.fence_ok)
    r.run(5)


def zone_refused(r):
    """A GO behind a no-fly zone, or into it, is refused. The state says which zones it has"""
    r.answer(r.go(22000, 0, 20), 4, 5, "GO across the zone")
    r.answer(r.go(11000, 0, 20), 4, 5, "GO into the zone")
    assert not r.copter.armed


def behind(r):
    """Goes to the other side in three legs, without touching the zone"""
    r.copter.trail.clear()
    for to in ((11000, 14000), (18000, 9000), (22000, 0)):
        o = r.go(*to, 20)
        r.answer(o, 0, 5, "GO")
        r.answer(o, 1, 90, "arrival")
    assert not inside(r.copter.trail, ZONE), "it entered the zone"


def around(r):
    """RETURN with the zone in the middle: goes up, round it, and lands"""
    r.copter.trail.clear()
    o = r.order(3)
    r.answer(o, 0, 5, "RETURN")
    r.home()
    seen = [p for p in r.copter.trail if p[2] > 1]
    log(f"flew {sum(metres(p, q) for p, q in zip(seen, seen[1:])):.0f} m to come home from {metres(seen[0], (LAT, LON)):.0f} m")
    assert not inside(r.copter.trail, ZONE), "it entered the zone"
    went_high(r)


def around_battery(r):
    """The same, but because the battery falls"""
    behind(r)
    r.copter.trail.clear()
    r.copter.set_param("BATT_CAPACITY", 4000)
    r.run(400, lambda: r.states[-1][1] == 5)
    log(f"it comes back with {r.copter.battery} %")
    r.home()
    assert not inside(r.copter.trail, ZONE), "it entered the zone"
    assert r.copter.battery >= 20, "it has eaten its reserve"


def ave_dies(r):
    """Ave stops behind the zone. ArduPilot misses it, comes home alone, and goes round the zone too"""
    r.killed = True
    r.ave.kill()
    r.copter.trail.clear()
    log("Ave has been killed")
    since = r.copter.boot
    r.run(20, lambda: r.copter.mode == 6)
    log(f"it comes home {r.copter.boot - since:.0f} s after Ave stopped")
    r.home(300)
    went_high(r)
    wrong = inside(r.copter.trail, REAL)
    log(f"{len(wrong)} positions inside the real zone, {len(inside(r.copter.trail, ZONE))} inside the one with the margin")
    assert not wrong, "ArduPilot crossed the zone"


def last_barrier(r):
    """The levels of a Mini, from 730 m, with 12 m/s against: Ave stops, ArduPilot does not notice, and the battery is all there is"""
    o = r.go(51000, 54000, 24)
    r.answer(o, 0, 5, "GO")
    r.answer(o, 1, 200, "arrival")
    m, x, full = FLEET[NEW], battery_levels(NEW, 90), CAPACITY_MAH[NEW]                               # mAh. The drone is that of mini.json: the simulator's own one is not strong enough for this wind
    low, critical = full * x["low"] / 100, full * x["critical"] / 100
    amps = []
    for _ in range(20):
        r.run(1)
        amps.append(r.copter.amps)
    still = sum(amps) / len(amps)
    log(f"holding still it takes {still:.1f} A: {full * 0.8 / still * 60 / 1000:.0f} min to 20 %. fleet.json says {m['flight_min']}")
    for name, value in (("FS_GCS_ENABLE", 0), ("RTL_SPEED_MS", home_speed(m)), ("SIM_WIND_DIR", 219), ("SIM_WIND_SPD", m["wind_ms"]), ("BATT_LOW_MAH", low), ("BATT_CRT_MAH", critical)):
        r.copter.set_param(name, value)
    r.run(15)                                                                                   # the wind takes a few seconds to come
    r.killed = True
    r.ave.kill()
    log(f"Ave has been killed, {r.copter.away():.0f} m from the nest. Low {low:.0f} mAh, critical {critical:.0f}: enough from {x['reach_m']} m, says the calculation")
    r.run(15)
    assert r.copter.mode == 4, "something else brought it back"
    used = (100 - r.copter.battery) / 100 * 5000                                                # what copter.parm says
    capacity = used + low + 120
    r.copter.set_param("BATT_CAPACITY", capacity)
    r.run(120, lambda: r.copter.mode == 6)                                                      # 120 mAh, and up to 50 of rounding, at 9 A
    r.copter.trail.clear()
    start, modes = r.copter.battery * capacity / 100, set()
    amps.clear()
    r.run(400, lambda: modes.add(r.copter.mode) or amps.append(r.copter.amps) or not r.copter.armed)
    log(f"most current on the way home: {max(amps):.1f} A")
    left = r.copter.battery * capacity / 100
    log(f"it came home with {start:.0f} mAh, and lands with {left:.0f}, {r.copter.away():.1f} m from its nest. {(start - left) / full * 100:.0f} % of the battery; the calculation says {x['low'] - 1} % from {x['reach_m']} m")
    assert r.copter.away() < 5, "it did not get home"
    went_high(r)
    assert left > 0, "it would have fallen"


def tired(r):
    """A Mini 730 m away, 12 m/s against, waits there until Ave says that it is time to come home"""
    o = r.go(51000, 54000, 24)
    r.answer(o, 0, 5, "GO")
    r.answer(o, 1, 200, "arrival")
    x, full = battery_levels(NEW, 90), CAPACITY_MAH[NEW]
    for name, value in (("RTL_SPEED_MS", home_speed(FLEET[NEW])), ("SIM_WIND_DIR", 219), ("SIM_WIND_SPD", FLEET[NEW]["wind_ms"]), ("BATT_CAPACITY", full), ("BATT_LOW_MAH", full * x["low"] // 100), ("BATT_CRT_MAH", full * x["critical"] // 100)):
        r.copter.set_param(name, value)
    r.run(2)
    r.copter.set_battery(55)
    r.run(5)
    assert 50 <= r.copter.battery <= 55, f"the battery was not set: {r.copter.battery} %"
    r.run(500, lambda: r.states[-1][1] == 5)
    r.level = r.copter.battery
    log(f"Ave comes back with {r.level} %, from {r.copter.away():.0f} m")


def windy_home(r):
    """The normal return: the battery sum of Ave, against the wind limit"""
    tired(r)
    r.home(400)
    log(f"it lands with {r.copter.battery} %. The way home took {r.level - r.copter.battery} %")
    assert r.copter.battery >= 15, "a normal return has to leave 15 %"


def windy_alone(r):
    """The worst that is allowed: Ave stops just when it was time to come home"""
    tired(r)
    r.killed = True
    r.ave.kill()
    log("Ave has been killed")
    r.run(30, lambda: r.copter.mode == 6)
    r.home(400)
    log(f"it lands with {r.copter.battery} %. The way home took {r.level - r.copter.battery} %")
    assert r.copter.battery >= 10, "the worst allowed has to leave 10 %"


def reserved(r):
    """The radio dies, and it comes home by the way that the server reserved, not by the straight one, which was free"""
    way = [(0, 0, 255), (10000, 0, 3), (10000, 14000, 4), (0, 0, 255), (1500, 16000, 3)]        # three corners of the flight and the turns home
    nodes = b"".join(a.to_bytes(3, "big", signed=True) + b.to_bytes(3, "big", signed=True) + bytes([n]) for a, b, n in way)
    head = bytes([3, 255]) + struct.pack(">ii", LAT, LON)
    r.say(HOME, struct.pack(">BHHHBBBBBii", 1, 7, 21, crc16(head + nodes), 0, 1, 3, 255, len(way), LAT, LON) + nodes)
    r.say(ROUTE, struct.pack(">BHBBB", 1, 12, 0, 1, 2) + b"".join(struct.pack(">iiHB", LAT + a, LON + b, 25, 0) for a, b, _ in way[1:3]))
    r.run(1)
    r.answer(r.order(6, struct.pack(">HBH", 12, 1, 22)), 9, 5, "ROUTE with a way that it does not have")
    r.copter.trail.clear()
    o = r.order(6, struct.pack(">HBH", 12, 1, 21))
    r.answer(o, 0, 5, "ROUTE")
    r.answer(o, 1, 150, "end of the route")
    r.beacons = False
    r.run(150, lambda: r.states[-1][1] == 5)
    r.home(200)
    r.beacons = True
    lines = [(way[0], way[1]), (way[1], way[2]), (way[2], way[4]), (way[4], way[0])]
    off = [(min(beside(p, *l) for l in lines), p) for p in r.copter.trail if p[2] > 3]
    log(f"never more than {max(off)[0]:.1f} m from the reserved lines, {len(off)} positions. The straight way home is up to {beside((LAT + 1500, LON + 16000), way[2], way[0]):.0f} m from them")
    assert max(off)[0] < 8, "it left its lines"
    top = max(p[2] for p in r.copter.trail)
    log(f"never higher than {top:.1f} m: the way is at 25")
    assert top < 28, "it left its height"


class Sensor:
    """The infrared sensor that looks down and the beacon of the Nest. It uses where the drone really is, that only the simulator knows, and not where it believes that it is.
    Figures of the design, not measured: hardware/INTERFACES.md. 50 Hz, 40 ms late, 50 degrees to each side of straight down (the body hides the rest), 0.3 degrees of noise, 1 degree crooked, 78 mm left of the centre, 30 mm over the deck when it stands. The beacon is off for 0.1 s in every second"""

    HZ, LATE, HALF, NOISE, BIAS, FAR, UP = 50, 0.04, math.radians(50), math.radians(0.3), math.radians(1), 15, 0.03
    AHEAD, RIGHT = 0, -0.078

    def __init__(self, r):
        self.gap, self.last = 0, time.monotonic()
        self.write, self.on, self.true, self.wait, self.bias, self.seen, self.n, self.leans = r.ave.stdin, True, None, collections.deque(), (0, 0), 0, 0, []

    def crooked(self):
        a = random.uniform(0, 2 * math.pi)
        self.bias = self.BIAS * math.cos(a), self.BIAS * math.sin(a)

    def see(self, lean, amsl, lat, lon):
        self.gap, self.last = max(self.gap, time.monotonic() - self.last), time.monotonic()
        roll, pitch, yaw = lean
        if 0.5 < amsl - 5 < 3:
            self.leans.append(math.degrees(math.hypot(roll, pitch)))
        self.true = ((lat - LAT) * 0.0111319, (lon - LON) * 0.0111319 * math.cos(math.radians(LAT / 1e7)), amsl - 5, math.degrees(yaw))
        n, e, z = -self.true[0], -self.true[1], self.true[2] + self.UP
        x, y = n * math.cos(yaw) + e * math.sin(yaw), -n * math.sin(yaw) + e * math.cos(yaw)
        x, z = x * math.cos(pitch) - z * math.sin(pitch), x * math.sin(pitch) + z * math.cos(pitch)
        y, z = y * math.cos(roll) + z * math.sin(roll), -y * math.sin(roll) + z * math.cos(roll)
        x, y = x - self.AHEAD, y - self.RIGHT
        far = math.sqrt(x * x + y * y + z * z)
        line, self.n = None, self.n + 1
        if self.on and self.n % self.HZ >= self.HZ // 10 and z > 0.03 and far < self.FAR and math.atan2(math.hypot(x, y), z) < self.HALF:
            ax, ay = (v + b + random.gauss(0, self.NOISE) for v, b in zip((math.atan2(y, z), -math.atan2(x, z)), self.bias))
            line = f"target {ax:.4f} {ay:.4f} {far * random.gauss(1, 0.02) if far < 2.5 else 0:.2f} {self.LATE * 1000:.0f}\n"        # further away the five points look like one
        self.wait.append(line)
        if len(self.wait) > self.LATE * self.HZ:
            line = self.wait.popleft()
            if line:
                self.seen += 1
                try:
                    self.write.write(line)
                    self.write.flush()
                except (OSError, ValueError):
                    pass


LANDINGS = int(os.environ.get("LANDINGS", 30))
STALL_S = 0.3                                                   # Ave uses a real clock: for it, a computer that stops for longer is a lost beacon. That landing does not count, for good or for bad
CAPTURE_MM, TURN = 160, 15                                      # of the feet on the strips of Nest S. hardware/INTERFACES.md


def landings(wind, gnss):
    """Many returns to the Nest, each with another GNSS error, and a little crooked sensor"""
    def many(r):
        c, rows = r.copter, []
        random.seed(int(os.environ.get("SEED", 20261226)))
        c.sensor = s = Sensor(r)
        c.write(c.pack(76, struct.pack("<7fHBBB", 108, 1e6 / s.HZ, 0, 0, 0, 0, 0, 511, 1, 1, 0)))
        for name, value in (("SIM_BATT_CAP_AH", 500), ("SIM_WIND_SPD", 0), ("SIM_WIND_TURB", wind / 5), ("SIM_WIND_DIR", 219), ("SIM_WIND_T", 1)):          # 1: all the wind down to the ground. Without it, at 6 m there is a third
            c.set_param(name, value)
        r.run(3)
        assert s.true, "the simulator does not say where the drone is"
        here = (0.0, 0.0)
        for k in range(2 * LANDINGS):
            if sum(gap <= STALL_S for *_, gap in rows) == LANDINGS:
                break
            s.crooked()
            c.set_battery(95)
            a = random.uniform(0, 2 * math.pi)
            r.answer(r.go(int(1500 * math.cos(a)), int(1900 * math.sin(a)), 12), 1, 60, "arrival 17 m away")
            c.set_param("SIM_WIND_SPD", wind)
            a, far = random.uniform(0, 2 * math.pi), gnss * math.sqrt(random.random())          # the error changes slowly, as the real one: a jump would be thrown away
            there = far * math.cos(a), far * math.sin(a)
            for i in range(1, 21 if gnss else 1):
                now = [p + (q - p) * i / 20 for p, q in zip(here, there)]
                c.set_param("SIM_GPS1_GLTCH_X", now[0] / 111319)
                c.set_param("SIM_GPS1_GLTCH_Y", now[1] / 111319 / 0.7722)
                r.run(1)
            here, t0 = there, c.boot
            r.tries, seen, s.leans, s.gap = 0, s.seen, [], 0
            r.order(3)
            r.run(300, lambda: not c.armed)
            r.run(2)
            miss, turn = math.hypot(*s.true[:2]) * 1000, abs((s.true[3] - 20 + 90) % 180 - 90)
            rows.append((miss, turn, r.tries, s.gap))
            y = math.radians(s.true[3])
            ahead, right = 1000 * (s.true[0] * math.cos(y) + s.true[1] * math.sin(y)), 1000 * (s.true[1] * math.cos(y) - s.true[0] * math.sin(y))
            log(f"landing {k + 1}: {miss:.0f} mm from the centre ({ahead:.0f} ahead, {right:.0f} right), {turn:.1f} degrees, {r.tries} times up again, {c.boot - t0:.0f} s, {s.seen - seen} sightings, leans {sum(s.leans) / max(1, len(s.leans)):.1f} degrees against the wind in the last 3 m, longest stop of the computer {s.gap:.2f} s{' DOES NOT COUNT' if s.gap > STALL_S else ''}")
        c.set_param("SIM_WIND_SPD", 0)
        def result(name, rows):
            good = [m <= CAPTURE_MM and t <= TURN for m, t, *_ in rows]
            safe = [m > 5000 for m, *_ in rows]                 # the safe place is 10 m away
            d = sorted(m for (m, *_), g in zip(rows, good) if g) or [0]
            log(f"{name:12}{len(rows)} landings: {sum(good)} inside {CAPTURE_MM} mm and {TURN} degrees, {sum(safe)} in the safe place, {len(rows) - sum(good) - sum(safe)} beside the nest. On the nest: half within {d[len(d) // 2]:.0f} mm, all within {d[-1]:.0f}. "
                f"{sum(g and not n for g, (_, _, n, _) in zip(good, rows))} on the nest at the first try, {sum(n for _, _, n, _ in rows)} times up again in all. Turned {max((t for (_, t, *_), g in zip(rows, good) if g), default=0):.1f} degrees at most")
            return all(g or s for g, s in zip(good, safe))
        fair = [x for x in rows if x[3] <= STALL_S]
        well = result("ALL", rows), result("RESULT", fair)
        assert all(well), "it landed beside its nest"
        assert len(fair) == LANDINGS, f"only {len(fair)} landings count: the computer was too busy"
    many.__doc__, many.__name__ = f"{LANDINGS} landings on the Nest: wind {wind} m/s with gusts, GNSS up to {gnss} m wrong", f"landings_{wind}_{gnss:g}".replace(".", "_")
    return many


def no_beacon(r):
    """The beacon of the Nest is off: three looks and to the safe place. And off in the middle of the way down"""
    r.copter.sensor = s = Sensor(r)
    r.copter.write(r.copter.pack(76, struct.pack("<7fHBBB", 108, 1e6 / s.HZ, 0, 0, 0, 0, 0, 511, 1, 1, 0)))
    for off_at in (99, 2):
        s.on, r.tries = off_at < 50, 0
        r.answer(r.go(1000, 0, 12), 1, 60, "arrival")
        r.order(3)
        r.run(200, lambda: r.copter.mode == 9 or not s.on)
        r.run(60, lambda: s.true[2] < off_at)
        s.on, low = False, 99
        while r.copter.armed:
            r.run(1)
            low = min(low, s.true[2]) if math.hypot(*s.true[:2]) < 5 else low
        log(f"beacon off at {off_at if off_at < 50 else 'all times'}: {r.tries} times up, never lower than {low:.1f} m over the nest, and it landed {math.hypot(*s.true[:2]):.1f} m from it")
        assert abs(math.hypot(*s.true[:2]) - 10) < 3 and low > 0.8, "it did not go to the safe place"
        r.run(3)


# ---- open rings: tools/provision/rings.lua, inside ArduCopter ----

class Lidar:
    """The sensor that looks down, by MAVLink. held: this much higher than its feet say, because somebody has it in the hand"""
    def __init__(self, r):
        self.c, self.held, self.tilt, self.high, self.floor = r.copter, 0, 0, 0, None
        r.copter.sensor = self
        r.copter.write(r.copter.pack(76, struct.pack("<7fHBBB", 108, 20000, 0, 0, 0, 0, 0, 511, 1, 1, 0)))

    def see(self, lean, amsl, lat, lon):
        self.floor = amsl if self.floor is None else self.floor           # it starts on its feet
        self.tilt, self.high = math.degrees(math.acos(math.cos(lean[0]) * math.cos(lean[1]))), amsl - self.floor
        cm = round(100 * (max(0, self.high) + 0.01 + self.held))
        self.c.write(self.c.pack(132, struct.pack("<IHHHBBBB", int(self.c.boot * 1000), 2, 600, min(cm, 601), 0, 0, 25, 0)))


def arm(r):
    """Orders the motors as any ground station does, without Ave. True if they turn"""
    r.copter.write(r.copter.pack(76, struct.pack("<7fHBBB", 1, 0, 0, 0, 0, 0, 0, 400, 1, 1, 0)))
    r.run(2)
    return r.copter.armed


def hurt(r, what, seconds=8, **params):
    """Pushes or turns the drone, and says after how long the motors stop. None: they do not"""
    c = r.copter
    tilt, stop = [0], lambda: tilt.append(c.sensor.tilt) or not c.armed or any("motors off" in s for s in c.said[was:])
    for name, v in params.items():
        c.set_param("SIM_" + name, v)
    t0, was = time.monotonic(), len(c.said)
    try:
        r.run(seconds, stop)
        t, high = time.monotonic() - t0, c.sensor.high
        r.run(3, lambda: not c.armed)                           # its heartbeat comes once a second
    except AssertionError:
        t, high = None, c.sensor.high
    log(f"{what}: {'the motors go on' if t is None else f'motors off after {t:.2f} s, from the order to the simulator until the autopilot says it'}, {max(tilt):.0f} degrees at most, {high:.1f} m high. {[s for s in c.said[was:] if 'Rings' in s or 'Crash' in s]}")
    return t


def stays_off(r):
    """After that, Ave and any other cannot switch the motors on again"""
    r.run(25)
    assert not r.copter.armed and not arm(r) and any("Check, restart" in s for s in r.copter.said), "the motors can turn again"


def held(r):
    """In a hand, trembling, or lifted with the motors on: no take-off. On the floor, still: it flies"""
    r.copter.sensor = s = Lidar(r)
    s.held = 0.8
    r.run(5)
    r.go(1000, 0, 5)
    for _ in range(50):                                         # Ave asks for 45 s
        r.run(1)
        assert not r.copter.armed, "motors on in a hand"
    assert not arm(r), "motors on in a hand"
    assert any("not on the ground" in t for t in r.copter.said)
    s.held = 0
    r.run(5)
    s.held = 0.3                                                # and up again before it was on the floor for 10 s
    r.run(3)
    s.held = 0
    r.run(2)
    assert not arm(r), "motors on when it was just put down"
    r.run(12)
    for name in ("SIM_GYR1_BIAS_X", "SIM_GYR2_BIAS_X"):         # the simulator does not let a drone on the floor tremble: its gyroscopes say 6 degrees a second
        r.copter.set_param(name, 0.1)
    r.run(1)
    r.copter.said.clear()
    assert not arm(r) and any("somebody moves it" in t for t in r.copter.said), "motors on while somebody moves it"
    for name in ("SIM_GYR1_BIAS_X", "SIM_GYR2_BIAS_X"):
        r.copter.set_param(name, 0)
    r.run(20)
    assert arm(r), "it does not arm on the floor"
    s.held = 0.5
    t0 = time.monotonic()
    r.run(5, lambda: not r.copter.armed)
    log(f"lifted with the motors turning slowly: off after {time.monotonic() - t0:.2f} s")
    s.held = 0
    r.run(12)
    r.answer(r.go(1000, 0, 5), 1, 60, "arrival")
    r.order(3)
    r.home()
    r.run(12)
    r.answer(r.go(1000, 0, 5), 1, 60, "a second flight: a normal landing counts as a hit")


def up5(r):
    Lidar(r)
    r.run(12)
    r.answer(r.go(1000, 0, 5), 1, 60, "arrival")


def hit(r):
    """A soft touch does nothing. A hard one, 1 m/s against a wall, stops the motors"""
    up5(r)
    assert hurt(r, "touch of 0.2 m/s", SHOVE_X=10, SHOVE_TIME=20) is None, "a soft touch stops it"
    t = hurt(r, "touch of 1 m/s", SHOVE_X=50, SHOVE_TIME=20)
    assert t is not None and t < 0.5, t
    stays_off(r)


def flies(r):
    """A Nano flies at 3 m/s with 3 m/s of wind and gusts, brakes, comes home and lands: its script does not touch the motors"""
    r.copter.sensor = s = Lidar(r)
    for name, v in (("SIM_WIND_T", 1), ("SIM_WIND_DIR", 0), ("SIM_WIND_SPD", 3), ("SIM_WIND_TURB", 1)):
        r.copter.set_param(name, v)
    r.run(12)
    most, watch = [0], lambda f: (lambda: most.append(s.tilt) or f())
    for north, east in ((5000, 0), (0, 5000), (5000, 5000)):
        o = r.go(north, east, 5)
        r.run(90, watch(lambda: 1 in r.answers.get(o, [])))
    for _ in range(3):                                          # brakes in the middle of a leg
        r.go(-5000, 0, 5)
        r.run(8)
        r.order(2)
        t = r.copter.boot + 5
        r.run(20, watch(lambda: r.copter.boot > t))
        r.go(5000, 0, 5)
        r.run(8)
    log(f"it leans {max(most):.0f} degrees at most")
    r.answer(r.go(1000, 0, 5), 1, 90, "arrival")                # so near, it does not climb to come home
    r.order(3)
    r.run(120, watch(lambda: not r.copter.armed))
    r.run(2)
    assert not any("motors off" in t for t in r.copter.said) and r.copter.away() < 5, "the script stops a normal flight"
    log(f"with the landing, {max(most):.0f} degrees at most")
    assert max(most) < 30, "too near the limit of 40"


def climbing_hit(r):
    """A hard touch while Ave takes off: Ave orders the motors again, and they stay off"""
    Lidar(r)
    r.run(12)
    r.go(1000, 0, 5)
    r.run(40, lambda: r.copter.sensor.high > 0.8)
    t = hurt(r, "touch of 1 m/s in the take-off", SHOVE_Y=50, SHOVE_TIME=20)
    assert t is not None and t < 0.5, t
    stays_off(r)


def tilt(r):
    """A motor fails: it goes over, and the motors stop"""
    up5(r)
    t = hurt(r, "a motor fails", ENGINE_MUL=0, ENGINE_FAIL=1)
    assert t is not None and t < 2, t
    stays_off(r)


def bare(r):
    """The same without the script: what ArduCopter does by itself"""
    up5(r)
    hurt(r, "touch of 1 m/s", SHOVE_X=50, SHOVE_TIME=20)
    hurt(r, "a motor fails", 40, ENGINE_MUL=0, ENGINE_FAIL=1)


def no_script(r):
    """The script is not in the card: it does not arm"""
    Lidar(r)
    r.run(12)
    assert not arm(r) and any("CRC" in t for t in r.copter.said), r.copter.said[-5:]


def beside(p, a, b):
    """Metres from p to the line a-b, whose ends are differences from the nest"""
    x, y = lambda q: q[1] * 0.0111319 * 0.7722, lambda q: q[0] * 0.0111319
    q = (p[0] - LAT, p[1] - LON)
    bx, by, px, py = x(b) - x(a), y(b) - y(a), x(q) - x(a), y(q) - y(a)
    t = max(0, min(1, (px * bx + py * by) / (bx * bx + by * by or 1)))
    return ((px - t * bx) ** 2 + (py - t * by) ** 2) ** 0.5


def climb_first(r):
    """From 6 m to 40 m and 150 m away: up first, and then it moves. Also with ORBIT, and with ROUTE"""
    r.answer(r.go(5000, 0, 6), 1, 90, "arrival")
    for name in ("GO", "ORBIT", "ROUTE"):
        r.answer(r.go(5000, 0, 6), 1, 90, "arrival at 6 m")
        r.run(3)
        at = (r.copter.lat, r.copter.lon)
        assert abs(r.copter.alt - 6) < 1.5, r.copter.alt
        if name == "ROUTE":
            r.say(ROUTE, struct.pack(">BHBBB", 1, 11, 0, 1, 2) + b"".join(struct.pack(">iiHB", LAT + a, LON + b, 40, 0) for a, b in ((15000, 12000), (18000, 12000))))
            r.run(1)
        r.copter.trail.clear()
        o = r.go(15000, 12000, 40) if name == "GO" else r.order(5, struct.pack(">iiHHB", LAT + 15000, LON + 12000, 40, 20, 1)) if name == "ORBIT" else r.order(6, struct.pack(">HB", 11, 1))
        r.answer(o, 0, 5, name)
        r.run(60, lambda: r.copter.alt > 38.8)
        far = max(metres(p, at) for p in r.copter.trail if p[2] < 38.5)
        log(f"{name}: up to 38.5 m it moved {far:.1f} m sideways")
        assert far < 3, f"{name}: it moved {far:.0f} m before it was up"
        r.answer(o, 1, 150, "the end of " + name)


MINI_CONF = "".join(f"{k} = {v:g}\n" for k, v in (("flight_min", FLEET[NEW]["flight_min"]), ("cruise_ms", FLEET[NEW]["cruise_ms"]), ("max_ms", FLEET[NEW]["max_ms"]), ("return_ms", return_speed(NEW))))     # as the installer writes it
NEST_CONF = MINI_CONF + f"nest_target = yes\nnest_heading = 20\nsensor_ahead_mm = 0\nsensor_right_mm = -78\nsafe_place = {(LAT + 900) / 1e7:.7f}, {LON / 1e7:.7f}\n"
NANO_CONF = "".join(f"{k} = {v:g}\n" for k, v in (("cruise_ms", FLEET["QN020"]["cruise_ms"]), ("max_ms", FLEET["QN020"]["max_ms"]), ("return_ms", return_speed("QN020"))))
GROUPS = {"land-calm": (NEST_CONF, (landings(0, 0),)), "land-wind": (NEST_CONF, (landings(8, 0),)), "land-gnss": (NEST_CONF, (landings(8, 1.5),)), "land-worst": (NEST_CONF, (landings(12, 2.5),)), "land-blind": (NEST_CONF, (no_beacon,)),
          "flight": ("", (takeoff_go, fence, hold, look, route, back)), "link": ("", (link_loss,)), "link-often": ("", (link_often,)), "battery": (BATTERY_CONF, (low_battery,)),
          "zone": (ZONE_CONF, (load_fence, zone_refused, behind, around)), "zone-battery": (ZONE_CONF + "flight_min = 8\n", (load_fence, around_battery)), "alone": (ZONE_CONF, (load_fence, behind, ave_dies)), "climb": ("", (climb_first, back)), "level": ("", (last_barrier,)), "reserved": ("", (reserved,)),
          "wind": (MINI_CONF, (windy_home,)), "wind-alone": (MINI_CONF, (windy_alone,)),
          "rings-fly": (NANO_CONF, (flies,)), "rings-held": ("", (held,)), "rings-hit": ("", (hit,)), "rings-climb": ("", (climbing_hit,)), "rings-tilt": ("", (tilt,)), "rings-bare": ("", (bare,)), "rings-lost": ("", (no_script,))}
MINI = ("land-calm", "land-wind", "land-gnss", "land-worst", "land-blind", "level", "wind", "wind-alone")                              # with the drone of mini.json
NEEDS_REAL = (*(f for g in GROUPS if g.startswith("land-") for f in GROUPS[g][1]), last_barrier, windy_home, windy_alone, low_battery, around_battery, ave_dies, flies, held, hit, climbing_hit, tilt, bare, no_script)


def params_exist(r):
    """Every parameter of copter.parm exists in this ArduPilot, with that value"""
    if r.a.fake:
        return
    want = [l.split()[:2] for l in pathlib.Path(__file__).with_name("copter.parm").read_text().splitlines() if l.strip() and l[0] != "#"]
    for _ in range(3):
        for name, _v in want:
            if name not in r.copter.params:
                r.copter.ask_param(name)
        r.run(3)
    wrong = [f"{n} {v}: {r.copter.params.get(n, 'does not exist')}" for n, v in want if abs(r.copter.params.get(n, 1e9) - float(v)) > 1e-3]
    assert not wrong, "; ".join(wrong)


def group(a):
    global log_file
    log_file = open(root / f"build/sitl-{a.only}.log", "w")
    extra, cases = GROUPS[a.only]
    failed, r = 0, None
    with tempfile.TemporaryDirectory() as folder:
        try:
            r = Rig(a, folder, extra, list(GROUPS).index(a.only))
            for case in (ready, params_exist, *(c for c in cases if not (a.fake and c in NEEDS_REAL))):
                log(f"----        {case.__doc__}")
                try:
                    case(r)
                    log(f"ok          {case.__name__}")
                except AssertionError as e:
                    failed += 1
                    log(f"FAIL        {case.__name__}: {e}")
                    r.beacons = True
                    if case is ready:
                        break
            pace = r.copter.pace()
            log(f"the clock of the simulator went at {pace:.3f} of a real one")
            if pace < 0.95:                                     # then the times of Ave are not those of the drone, and nothing here is worth much
                failed += 1
                log("INVALID     this computer is too slow: the run does not count, for good or for bad")
        finally:
            if r:
                r.close()
                if a.bin:
                    subprocess.run(["docker", "exec", CONTAINER, "bash", "-c", f"for p in /proc/[0-9]*; do [ \"$(readlink $p/cwd)\" = /run/sitl/{r.number} ] && kill ${{p#/proc/}}; done"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return failed


def container(binary):
    here = pathlib.Path(__file__)
    start = "cp /arducopter ac && chmod 700 ac && sleep 7200"
    subprocess.run(["docker", "run", "-d", "--rm", "--pull", "never", "--platform", "linux/amd64", "--name", CONTAINER, "--network", "none", "--memory", "1500m", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                    "--read-only", "--tmpfs", "/run/sitl:uid=1000,exec", "--user", "1000", "-w", "/run/sitl", "-v", f"{pathlib.Path(binary).resolve()}:/arducopter:ro", "-v", f"{here.with_name('copter.parm')}:/copter.parm:ro", "-v", f"{here.with_name('sitl.parm')}:/sitl.parm:ro",
                    "-v", f"{here.with_name('mini.json')}:/mini.json:ro", "-v", f"{here.with_name('mini.parm')}:/mini.parm:ro", "-v", f"{RINGS_LUA}:/rings.lua:ro",
                    IMAGE, "bash", "-c", start], check=True, stdout=subprocess.DEVNULL)
    time.sleep(3)


def simulator(i):
    name = list(GROUPS)[i]
    mini, rings = name in MINI, name.startswith("rings-")
    # The parameters that the installer writes for a Nano, and its sensor that looks down. Without the script, only in the case that wants it
    parm = "".join(f"{k} {v}\n" for k, v in [("RNGFND1_TYPE", 10), ("RNGFND1_ORIENT", 25), ("RNGFND1_MIN", 0.02), ("RNGFND1_MAX", 6), *(rings_parm("QN020") if name != "rings-bare" else [])]) if rings else ""
    script = "mkdir scripts; cp /rings.lua scripts/;" if rings and name not in ("rings-bare", "rings-lost") else ""
    subprocess.run(["docker", "exec", "-d", CONTAINER, "bash", "-c", f"mkdir {i}; cd {i}; cp /mini.json .; printf '{parm}' >rings.parm; {script} exec ../ac --model +{':mini.json' if mini else ''} --speedup 1 --defaults /copter.parm,/sitl.parm{',/mini.parm' if mini else ''}{',rings.parm' if rings else ''} --home {LAT / 1e7},{LON / 1e7},5,0 -I{i} >log 2>&1"], check=True)
    time.sleep(5)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ave")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--bin")
    g.add_argument("--fake")
    p.add_argument("--only")
    p.add_argument("--jobs", type=int, default=2, help="groups at the same time. More of them, and the emulated processor falls behind")
    p.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)     # the container is already there
    a = p.parse_args()
    if wrong := [g for g in (a.only or "").split(",") if g and g not in GROUPS]:
        p.error(f"no such group: {', '.join(wrong)}")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))         # so that every "finally" runs: an Ave left behind would open the next terminal
    if a.inside:
        return group(a) > 0
    names = a.only.split(",") if a.only else [g for g in GROUPS if not a.fake or any(c not in NEEDS_REAL for c in GROUPS[g][1])]
    kids = {}
    try:
        if a.bin:
            container(a.bin)
        for n in names:
            while sum(k.poll() is None for k in kids.values()) >= a.jobs:
                time.sleep(0.5)
            kids[n] = subprocess.Popen([sys.executable, __file__, a.ave, *(("--bin", a.bin) if a.bin else ("--fake", a.fake)), "--only", n, "--inside"], stdout=subprocess.DEVNULL)
        bad = [n for n, k in kids.items() if k.wait()]
    finally:
        for k in kids.values():
            k.terminate()
            k.wait()
        if a.bin:
            subprocess.run(["docker", "rm", "-f", CONTAINER], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for n in names:
        print(f"== {n}")
        print("".join(l for l in open(root / f"build/sitl-{n}.log") if l[8:].startswith(("ok ", "FAIL ", "the clock"))), end="")
    print("PRETEND copter: this proves nothing about ArduPilot" if a.fake else f"failed: {', '.join(bad)}" if bad else "against the real ArduCopter code, simulated")
    return bool(bad)


sys.exit(main())
