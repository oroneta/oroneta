#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The bridge of a Centinela: between the server (site network) and the ARIS module (serial port).

    centinela.py --module /dev/ttyUSB0 --server wss://server.example.com --token-file /etc/oroneta/token

The camera program of the tower says what it sees with --alerts-port PORT --short-id ID: UDP to 127.0.0.1, one line per datagram, the same
one that Ave takes: alert CLASS CONFIDENCE LATITUDE LONGITUDE SENSOR ERROR_M   (65535: only the direction is known)

Python 3.9 or later, nothing to install. The messages with the server are those of apps/server/src/gateway.ts.
`Bridge` has all the decisions, without clock nor ports of its own: that is how it is tested.
"""
import argparse, asyncio, base64, collections, hashlib, json, os, pathlib, random, ssl, struct, sys, termios, time, tty, urllib.parse

VERSION = 1
FLOCK, BACKBONE = 0, 1
LAYERS = {"bandada": FLOCK, "troncal": BACKBONE}
NEST, HOLD = 0, 3           # modes of the state
DEAF_S = 30                 # no state on the flock for this long: our beacon says so, and a drone with two radios speaks by the backbone
ALONE_S = 30                # nobody has a server for this long: the Centinelas go on by themselves
STATE, ORDER, REPLY, ALERT, ROUTE, BEACON, HOME = 0x0001, 0xFF10, 0xFF11, 0xFF12, 0xFF13, 0xFF14, 0xFF15
ALL = b"\xff" * 6
UNIX_2025 = 1735689600
MAX_FRAME = 8192            # of the module; PEERS with 128 nodes takes 3713


# ---- the ARIS module: from the public page "The host interface, byte by byte" ----

def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = (c << 1 ^ 0x1021) & 0xFFFF if c & 0x8000 else c << 1
    return c


def frame(typ, payload=b""):
    b = struct.pack(">HB", len(payload) + 1, typ) + payload
    return b"\xa5" + b + struct.pack(">H", crc16(b))


class Frames:
    """Takes bytes, gives (type, payload). After a bad frame it moves on by one byte."""

    def __init__(self):
        self.buf, self.last, self.bad = bytearray(), 0.0, 0

    def feed(self, data, now):
        if self.buf and now - self.last > 0.3:
            yield from self._scan(True)
        self.last = now
        self.buf += data
        yield from self._scan(False)

    def idle(self, now):
        if self.buf and now - self.last > 0.3:
            yield from self._scan(True)

    def _scan(self, give_up):
        while True:
            k = self.buf.find(b"\xa5")
            if k < 0:
                self.buf.clear()
                return
            del self.buf[:k]
            n = len(self.buf)
            if n < 3 and not give_up:
                return
            size = int.from_bytes(self.buf[1:3], "big") if n >= 3 else 0
            if 1 <= size <= MAX_FRAME and n < size + 5 and not give_up:
                return
            if not 1 <= size <= MAX_FRAME or n < size + 5 or crc16(self.buf[1:size + 3]) != int.from_bytes(self.buf[size + 3:size + 5], "big"):
                self.bad += 1
                del self.buf[0]
                continue
            typ, payload = self.buf[3], bytes(self.buf[4:size + 3])
            del self.buf[:size + 5]
            yield typ, payload


# ---- the little of Trino that a tower understands. The rest passes through as it is ----

def state(b):
    """(short id, mode, battery, height in metres) of a state, or None."""
    v, i = {}, 0
    while i < len(b):
        size = (b[i + 1] >> 5) + 1 if len(b) - i >= 3 else 99
        if len(b) - i - 2 < size:
            return None
        if b[i + 1] & 31 == 0:
            v[b[i]] = int.from_bytes(b[i + 2:i + 2 + size], "big", signed=True)
        i += 2 + size
    return (v[193], v.get(192), v.get(4, 0), v.get(49, 0) / 100) if 1 <= v.get(193, 0) <= 65534 else None


def alert_fields(text):
    """The numbers of "alert CLASS CONFIDENCE LATITUDE LONGITUDE SENSOR ERROR_M", ready for the message. ValueError if it is not one."""
    word, *v = text.split()
    if word != "alert" or len(v) != 6 or not text.isascii():
        raise ValueError("not an alert")
    out = [int(v[0]), int(v[1]), round(float(v[2]) * 1e7), round(float(v[3]) * 1e7), int(v[4]), int(v[5])]
    if not all(lo <= n <= hi for n, (lo, hi) in zip(out, ((1, 10), (0, 100), (-900000000, 900000000), (-1800000000, 1800000000), (0, 4), (0, 65535)))):
        raise ValueError("out of range")
    return out


Order = collections.namedtuple("Order", "op id issued validity dest target")


def order_head(b):
    if len(b) < 15 or b[0] != VERSION:
        return None
    _, op, oid, issued, validity, dest, target = struct.unpack(">BBIIHBH", b[:15])
    return Order(op, oid, issued, validity, dest, target)


class Bad(Exception):
    """The server asked for something that cannot be done."""


class Bridge:
    """to_module(bytes) and to_server(dict) are given by the caller, and so are the clocks: `now` only goes forward, `unix` is the time of day."""

    def __init__(self, to_module, to_server, rnd=None, short_id=0):
        self.to_module, self.to_server = to_module, to_server
        self.rnd = rnd or random.SystemRandom()
        self.frames = Frames()
        self.short_id, self.alert_id = short_id, self.rnd.getrandbits(32) | 1
        self.mac = None
        self.online = False                 # talking to the server right now
        self.queue = collections.deque()    # [when, layer, dest, type, data, reliable, tag, tries]
        self.asking = None                  # (item, since): the module has not answered yet
        self.waiting = {}                   # handle -> (tag, until)
        self.backlog = collections.deque(maxlen=5000)   # what the server has not seen: alerts and replies
        self.states = {}                    # origin -> last state, while there is no internet
        self.seen_net = None                # last time that somebody had internet: us, or another tower
        self.known = {}                     # short id -> (address, when, mode, battery, height, when on the flock), from the states
        self.names = {}                     # address -> [short id, when]: whose radio it is, from its own states
        self.heard_flock = None             # last state on the flock layer
        self.others = {}                    # address -> when: other Centinelas, from their BEACON
        self.standing, self.standing_at = [], 0
        self.launch = None                  # [parts not yet acknowledged, order, address, until]
        self.air = collections.deque()      # (when, seconds): what we have transmitted on the flock layer
        self.said = collections.OrderedDict()           # order id -> [times on the flock, times on the backbone]
        self.next = {"info": 0, "beacon": 0, "beacon_far": 0, "health": 0}

    # -- server --

    def connected(self, now):
        self.online, self.seen_net, self.launch = True, now, None
        self.next["health"] = now
        while self.backlog:
            self.to_server(self.backlog.popleft())
        for s in self.states.values():
            self.to_server(s)
        self.states.clear()

    def disconnected(self, now):
        if self.online:
            self.online, self.seen_net = False, now

    def report(self, ev, keep=False):
        """To the server, or to the drawer if it matters and there is no internet."""
        if self.online:
            self.to_server(ev)
        elif keep:
            self.backlog.append(ev)

    def command(self, m, now, unix):
        """One message of the server. Raises Bad."""
        if not isinstance(m, dict):
            raise Bad("not an object")
        if m.get("t") == "tx":
            to, typ, tag, reliable = m.get("to"), m.get("type"), m.get("tag"), m.get("reliable")
            try:
                layer, data = LAYERS[m["layer"]], bytes.fromhex(m["hex"])
            except (KeyError, ValueError, TypeError) as e:
                raise Bad(f"tx: {e!r}") from None
            if type(to) is not int or type(typ) is not int or not 0 <= typ <= 0xFFFF or not isinstance(tag, str) or type(reliable) is not bool or len(data) > 188:
                raise Bad("tx: to, type, tag, reliable or hex")
            tag = tag if reliable else None                         # the server waits only for the reliable ones
            if to and to not in self.known or len(self.queue) > 500:
                self.done(tag, False)                               # we have never heard it: another Centinela may have
                return
            if typ == ORDER and order_head(data):
                self._count(order_head(data).id, layer, 3)          # do not say again what comes back by the backbone
            self._push(now, layer, self.known[to][0] if to else ALL, typ, data, reliable and to != 0, tag)
        elif m.get("t") == "standing":
            self.standing = self._check_standing(m.get("list"))
        else:
            raise Bad("t: not known")

    def done(self, tag, ok):
        if self.launch and isinstance(tag, tuple):                  # ours, not of the server
            if not ok:
                self.launch = None
            elif tag[1] in self.launch[0]:
                self.launch[0].discard(tag[1])
        elif isinstance(tag, str) and self.online:
            self.to_server({"t": "done", "tag": tag, "ok": ok})

    @staticmethod
    def _check_standing(rows):
        """The patrols that go on without the server, prepared by it: who may fly each one, its route in Trino, and the way home that is reserved for it (spec/HOME.md)."""
        try:
            out = []
            for s in rows:
                crew = [(c["shortId"], c["radioRouteId"], [bytes.fromhex(p) for p in c["parts"]], c.get("wayId", 0), [bytes.fromhex(p) for p in c.get("home", [])]) for c in s["crew"]]
                if any(type(i) is not int or type(n) is not int or not 1 <= i <= 65534 or not 0 <= n <= 65535 or not 1 <= len(p) <= 8 or type(w) is not int or not 0 <= w <= 65535 or len(h) > 8 or bool(w) != bool(h) for i, n, p, w, h in crew) or not all(type(i) is int for i in s["on"]):
                    raise ValueError("crew")
                if type(s["altM"]) not in (int, float) or not 0 < s["altM"] < 1000:
                    raise ValueError("altM")
                out.append({"on": list(s["on"]), "alt": s["altM"], "crew": crew})
            return out
        except (KeyError, ValueError, TypeError) as e:
            raise Bad(f"standing: {e!r}") from None

    # -- module --

    def received(self, data, now, unix):
        for typ, p in self.frames.feed(data, now):
            self._frame(typ, p, now, unix)

    def _frame(self, typ, p, now, unix):
        if typ == 0xC4:                                             # READY: it restarted, or a radio that was missing appeared. It does not say which
            self.mac = None
            self.next["info"] = now
            if self.asking:                                         # not answered: say it again
                self.asking[0][7] += 1
                self.queue.appendleft(self.asking[0])
                self.asking = None
            old, self.waiting = self.waiting, {}                    # after a restart the handles begin again: the RESULT of another message would confirm these
            for tag, _ in old.values():
                self.done(tag, False)                               # the server says it again. An order has a number: nobody obeys it twice
        elif typ == 0x81 and len(p) >= 23:
            self.mac = p[4:10] if p[1] == 0 else None
        elif typ == 0x90 and len(p) >= 2 and self.asking:
            item, self.asking = self.asking[0], None
            if item[5]:
                self.waiting[int.from_bytes(p[:2], "big")] = (item[6], now + 120)
            else:
                self.done(item[6], True)
        elif typ == 0xF1 and len(p) >= 2 and p[0] == 0x10 and self.asking:
            item, self.asking = self.asking[0], None
            item[7] += 1
            if p[1] == 17 and item[7] < (3 if isinstance(item[6], str) else 50):    # no room: the duty cycle is spent. The server can use another tower; the rest waits
                item[0] = now + 0.1 + self.rnd.random() * 0.2
                self.queue.append(item)
            else:
                self.done(item[6], False)
        elif typ == 0xC1 and len(p) >= 3:
            tag, _ = self.waiting.pop(int.from_bytes(p[:2], "big"), (None, 0))
            self.done(tag, p[2] == 1)
        elif typ == 0xC6 and len(p) >= 21:
            self._message(p[0], p[1] == 1, p[2], p[7:13], int.from_bytes(p[19:21], "big"), p[21:], now, unix)

    def _message(self, net, authenticated, hops, origin, typ, data, now, unix):
        if not authenticated:
            return                                                  # nobody trusts these: neither do we
        if typ == BEACON:
            if len(data) == 6 and data[0] == VERSION:
                self.others[origin] = now
                if data[5] & 1:
                    self.seen_net = now                             # that tower talks to the server: it is in charge
            return
        if typ == ORDER:
            if net == BACKBONE:
                self._pass_on(data, now, unix)
            return
        if typ == HOME:                                             # the way of an order that comes behind it: for drones that only we reach
            if net == BACKBONE and not self.online:
                self._push(now + 0.01, FLOCK, ALL, HOME, data, False, None)
            return
        if typ == STATE and state(data):
            who, mode, battery, height = state(data)
            name = self.names.get(origin)
            if not name or name[0] == who or now - name[1] > 600:   # what a drone says of another one does not change whose radio it is
                name = self.names[origin] = [who, now]
            if name[0] == who:
                near = now if net == FLOCK else self.known[who][5] if who in self.known else -1e9
                self.known[who] = (origin, now, mode, battery, height, near)
            if net == FLOCK:
                self.heard_flock = now
        ev = {"t": "rx", "type": typ, "hex": data.hex(), "hops": min(hops, 15), "snr": 0, "layer": "troncal" if net == BACKBONE else "bandada", "ms": 0, "at": int(unix * 1000), "auth": True}
        if origin in self.names:
            ev["from"] = self.names[origin][0]
        if typ == STATE and not self.online:
            self.states[origin] = ev                                # only the last one is worth something
            if len(self.states) > 1000:
                self.states.pop(next(iter(self.states)))
            return
        self.report(ev, keep=typ in (ALERT, REPLY))
        if typ in (ALERT, REPLY) and net == FLOCK and not self.online:
            self._push(now + self.rnd.random(), BACKBONE, ALL, typ, data, False, None)      # maybe another tower has internet

    def saw(self, text, now, unix):
        """The camera of this tower has seen something. ValueError if the line is not an alert."""
        cls, confidence, lat, lon, sensor, error = alert_fields(text)
        t = int(unix) if unix >= UNIX_2025 else 0
        data = struct.pack(">BHIBBiiIBH", VERSION, self.short_id, self.alert_id, cls, confidence, lat, lon, t, sensor, error)
        self.alert_id = self.alert_id + 1 & 0xFFFFFFFF
        self.report({"t": "rx", "type": ALERT, "hex": data.hex(), "hops": 0, "snr": 0, "layer": "bandada", "ms": 0, "at": int(unix * 1000), "auth": True}, keep=True)
        if not self.online:
            self._push(now + self.rnd.random(), BACKBONE, ALL, ALERT, data, False, None)

    def _count(self, oid, layer, most):
        c = self.said.setdefault(oid, [0, 0])
        self.said.move_to_end(oid)
        while len(self.said) > 500:
            self.said.popitem(last=False)
        if c[layer] >= most:
            return False
        c[layer] = most if most == 3 and layer == BACKBONE else c[layer] + 1
        return True

    def _pass_on(self, data, now, unix):
        """An order from the backbone. With internet we already have it from the server; without, our drones need us."""
        o = order_head(data)
        if self.online or not o or unix > o.issued + o.validity:
            return
        if self._count(o.id, FLOCK, 3):
            self._push(now + 0.02 + self.rnd.random() * 0.15, FLOCK, ALL, ORDER, data, False, None)
        if self._count(o.id, BACKBONE, 1):
            self._push(now + 0.02 + self.rnd.random() * 0.6, BACKBONE, ALL, ORDER, data, False, None)

    def _push(self, when, layer, dest, typ, data, reliable, tag):
        self.queue.append([when, layer, dest, typ, data, reliable, tag, 0])

    # -- time --

    def tick(self, now, unix):
        for typ, p in self.frames.idle(now):
            self._frame(typ, p, now, unix)
        if self.seen_net is None:
            self.seen_net = now
        if self.online:
            self.seen_net = now
        if self.mac is None and now >= self.next["info"]:
            self.next["info"] = now + 2
            self.to_module(frame(0x01))
        if self.online and now >= self.next["health"]:
            self.next["health"] = now + 10
            while self.air and now - self.air[0][0] > 3600:
                self.air.popleft()
            self.to_server({"t": "health", "dutyPct": round(min(100, sum(s for _, s in self.air) / 36), 3)})
        for key, layer, every in (("beacon", FLOCK, 10), ("beacon_far", BACKBONE, 20)):
            if self.mac and now >= self.next[key]:
                self.heard_flock = now if self.heard_flock is None else self.heard_flock
                deaf = now - self.heard_flock > DEAF_S
                self.next[key] = now + every * (0.9 + self.rnd.random() * 0.2)
                t = int(unix) if unix >= UNIX_2025 else 0
                self._push(now, layer, ALL, BEACON, struct.pack(">BIB", VERSION, t, self.online | deaf << 1), False, None)
        self._stand(now, unix)
        for h in [h for h, (_, until) in self.waiting.items() if now > until]:
            tag, _ = self.waiting.pop(h)
            self.done(tag, False)
        if self.asking and now - self.asking[1] > 0.5:              # the module said nothing
            item, self.asking = self.asking[0], None
            item[7] += 1
            if item[7] < 5:
                self.queue.append(item)
            else:
                self.done(item[6], False)
        self._send(now, unix)

    def _layer(self, mac, now):
        """The flock, and the backbone for a drone that we only hear there. In its nest it speaks every 30 s"""
        return FLOCK if any(k[0] == mac and now - k[5] < 45 for k in self.known.values()) else BACKBONE

    def _stand(self, now, unix):
        """Nobody has a server: keep the patrols going, one drone each. Only the Centinela with the lowest address, so that two do not send two drones."""
        if self.launch:
            parts, order, mac, until = self.launch
            if not parts:
                self._push(now, self._layer(mac, now), mac, ORDER, order, True, None)
                self.launch = None
            elif now > until:
                self.launch = None
            return
        if self.online or not self.mac or not self.standing or now - self.seen_net < ALONE_S or unix < UNIX_2025 or now < self.standing_at:
            return
        if any(m < self.mac and now - at < 100 for m, at in self.others.items()):
            return
        self.standing_at = now + 5
        fresh = {i: k for i, k in self.known.items() if now - k[1] < 60}
        taken = {i for s in self.standing for i in s["on"]}
        for s in self.standing:
            if any(i not in fresh for i in s["on"]):
                continue                                            # we do not know where it is: then nobody else goes
            here = [c for c in s["crew"] if c[0] in fresh]
            wrong = next((i for i in s["on"] if fresh[i][2] == HOLD and abs(fresh[i][4] - s["alt"]) >= 5), None)
            if wrong is not None:                                   # it has finished what the server gave it: home, at its own height
                self.standing_at = now + 20
                self._push(now, self._layer(fresh[wrong][0], now), fresh[wrong][0], ORDER, struct.pack(">BBIIHBH", VERSION, 3, self.rnd.getrandbits(32), int(unix), 60, 1, wrong), True, None)
                return
            # Only one at a time in the height that is kept for them: the next leaves when the one before is down
            up = [c for c in here if fresh[c[0]][2] != NEST and (c[0] in s["on"] or abs(fresh[c[0]][4] - s["alt"]) < 5)]
            if len(up) > 1 or any(fresh[c[0]][2] != HOLD or fresh[c[0]][3] <= 45 for c in up) or (not up and any(fresh[i][2] != NEST for i in s["on"])):
                continue
            pick = up[0] if up else max((c for c in here if c[0] not in taken and fresh[c[0]][2] == NEST and fresh[c[0]][3] > 85), key=lambda c: fresh[c[0]][3], default=None)
            if not pick:
                continue
            who, route, parts, way, home = pick
            s["on"] = [who]
            self.standing_at = now + 20                             # one at a time, and time to see it move
            order = struct.pack(">BBIIHBHHB", VERSION, 6, self.rnd.getrandbits(32), int(unix), 60, 1, who, route, 1) + (struct.pack(">H", way) if way else b"")
            parts = [(HOME, b) for b in home] + [(ROUTE, b) for b in parts]
            self.launch = [set(range(len(parts))), order, fresh[who][0], now + 20]
            for n, (typ, b) in enumerate(parts):
                self._push(now, self._layer(fresh[who][0], now), fresh[who][0], typ, b, True, ("standing", n))
            return

    def _send(self, now, unix):
        if self.asking or not self.mac:
            return
        ready = [i for i in self.queue if i[0] <= now]
        for item in sorted(ready, key=lambda i: (i[3] not in (ORDER, HOME), i[0])):       # orders first, each behind its way home
            self.queue.remove(item)
            _, layer, dest, typ, data, reliable, tag, _ = item
            o = order_head(data) if typ == ORDER else None
            if o and unix > o.issued + o.validity:                  # it waited too long: a late order can be dangerous
                self.done(tag, False)
                continue
            self.asking = (item, now)
            if layer == FLOCK:
                self.air.append((now, (len(data) + 70) * 8 / 50000))    # calculated: 70 bytes of ARIS around it, at 50 kbit/s. Without HELLO nor ACK
            self.to_module(frame(0x10, bytes([8 | reliable, layer, 1]) + dest + struct.pack(">H", typ) + data))
            return


# ---- ports ----

def open_serial(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    tty.setraw(fd)
    a = termios.tcgetattr(fd)
    # Without HUPCL: when we close, the lines of the port do not move. In many USB boards that would restart the module, and it forgets the airtime that it spent
    a[2] = (a[2] | termios.CLOCAL | termios.CREAD) & ~(termios.CSTOPB | termios.PARENB | termios.HUPCL)
    a[4] = a[5] = termios.B115200
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


class Socket:
    """The client side of a WebSocket (RFC 6455), only with text: the standard library has none."""

    def __init__(self, r, w):
        self.r, self.w = r, w

    @classmethod
    async def open(cls, url, token, ca):
        u = urllib.parse.urlsplit(url)
        local = u.hostname in ("127.0.0.1", "localhost", "::1")
        if u.scheme != "wss" and not (u.scheme == "ws" and local):
            raise SystemExit("--server: wss://, so that nobody on the network reads the token. ws:// only on this same computer")
        port = u.port or (443 if u.scheme == "wss" else 80)
        tls = ssl.create_default_context(cafile=ca) if u.scheme == "wss" else None
        r, w = await asyncio.open_connection(u.hostname, port, ssl=tls)
        try:
            key = base64.b64encode(os.urandom(16)).decode()
            w.write(f"GET /api/centinela HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer {token}\r\n\r\n".encode())
            head = (await r.readuntil(b"\r\n\r\n")).decode("latin-1").split("\r\n")
            if head[0].split(" ")[1:2] != ["101"]:
                raise OSError(f"the server answers {head[0]!r}")
            want = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
            if want not in [h.split(":", 1)[1].strip() for h in head[1:] if h.lower().startswith("sec-websocket-accept:")]:
                raise OSError("that is not a WebSocket")
        except BaseException:
            w.close()
            raise
        return cls(r, w)

    def send(self, data, op=1):
        n, mask = len(data), os.urandom(4)
        size = bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)
        self.w.write(bytes([0x80 | op]) + size + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))

    async def receive(self):
        """The next text, or "" when it is only a sign of life."""
        text = b""
        while True:
            a, b = await self.r.readexactly(2)
            op, n = a & 15, b & 127
            if n > 125:
                n = int.from_bytes(await self.r.readexactly(2 if n == 126 else 8), "big")
            if b & 0x80 or a & 0x70 or n + len(text) > 4 << 20:
                raise OSError("not understood")
            data = await self.r.readexactly(n)
            if op == 8:
                raise OSError(f"closed by the server {data[2:].decode('utf-8', 'replace')}")
            if op == 9:
                self.send(data, 10)
            if op in (9, 10):
                if not text:
                    return ""
                continue
            text += data
            if a & 0x80:
                return text.decode()


class Runner:
    def __init__(self, args):
        self.args, self.fd, self.ws, self.out = args, None, None, bytearray()
        self.said = {}
        self.bridge = Bridge(self.to_module, self.to_server, short_id=args.short_id)

    def log(self, who, text):
        if self.said.get(who) != text:                              # once, not every second
            self.said[who] = text
            print(f"{who}: {text}", file=sys.stderr, flush=True)

    def to_module(self, b):
        if self.fd is not None:
            self.out += b
            self.flush()

    def flush(self):
        try:
            while self.out:
                del self.out[:os.write(self.fd, self.out)]
        except BlockingIOError:
            pass
        except OSError as e:
            self.lost(e)

    def to_server(self, ev):
        if self.ws and self.ws.w.transport.get_write_buffer_size() < 1 << 20:
            self.ws.send(json.dumps(ev).encode())

    def lost(self, e):
        self.log("module", str(e))
        asyncio.get_running_loop().remove_reader(self.fd)
        os.close(self.fd)
        self.fd, self.bridge.mac = None, None
        self.out.clear()

    def readable(self):
        try:
            b = os.read(self.fd, 4096)
            if not b:
                raise OSError("unplugged")
        except BlockingIOError:
            return
        except OSError as e:
            return self.lost(e)
        self.bridge.received(b, time.monotonic(), time.time())

    async def module(self):
        tried = 0
        while True:
            if self.fd is None and time.monotonic() - tried > 1:
                tried = time.monotonic()
                try:
                    self.fd = open_serial(self.args.module)
                    asyncio.get_running_loop().add_reader(self.fd, self.readable)
                    self.log("module", "open")
                except (OSError, termios.error) as e:
                    self.log("module", str(e))
            if self.fd is not None:
                self.flush()
            self.bridge.tick(time.monotonic(), time.time())
            await asyncio.sleep(0.02)

    async def server(self):
        token, pause = pathlib.Path(self.args.token_file).read_text().strip(), 1
        while True:
            alive = None
            try:
                self.ws = await asyncio.wait_for(Socket.open(self.args.server, token, self.args.ca), 10)
                alive = asyncio.create_task(self.pings(self.ws))
                self.bridge.connected(time.monotonic())
                self.log("server", "connected")
                while True:
                    text = await asyncio.wait_for(self.ws.receive(), 30)    # it answers our pings: this silence is a cut
                    pause = 1
                    try:
                        if text:
                            self.bridge.command(json.loads(text), time.monotonic(), time.time())
                    except (Bad, ValueError, RecursionError) as e:
                        self.log("server", f"not understood: {e}")
            except (OSError, EOFError, asyncio.TimeoutError, asyncio.LimitOverrunError, ValueError) as e:
                self.log("server", str(e) or "silence")
            finally:
                if alive:
                    alive.cancel()
                if self.ws:
                    self.ws.w.close()
                self.ws = None
                self.bridge.disconnected(time.monotonic())
            await asyncio.sleep(pause * (0.5 + random.random()))    # not all the towers at once
            pause = min(pause * 2, 30)

    @staticmethod
    async def pings(ws):
        while True:
            ws.send(b"", 9)
            await asyncio.sleep(10)

    def connection_made(self, transport):
        pass

    def connection_lost(self, e):
        pass

    def error_received(self, e):
        pass

    def datagram_received(self, data, _):
        try:
            self.bridge.saw(data.decode("ascii"), time.monotonic(), time.time())
        except (ValueError, OverflowError) as e:
            self.log("camera", f"not understood: {e}")

    async def run(self):
        if self.args.alerts_port:
            await asyncio.get_running_loop().create_datagram_endpoint(lambda: self, local_addr=("127.0.0.1", self.args.alerts_port))
        await asyncio.gather(self.module(), self.server())


def main():
    p = argparse.ArgumentParser(description="Bridge of a Centinela: server <-> ARIS module")
    p.add_argument("--module", required=True, help="serial port of the ARIS module")
    p.add_argument("--server", required=True, help="wss://HOST[:PORT]")
    p.add_argument("--token-file", required=True, help="file with the secret of this tower")
    p.add_argument("--ca", help="certificate authority of the server, if it is not a public one")
    p.add_argument("--alerts-port", type=int, default=0, help="UDP port of this computer where the camera program says what it sees")
    p.add_argument("--short-id", type=int, default=0, help="short id of this tower, for its own alerts")
    args = p.parse_args()
    if args.alerts_port and not (0 < args.alerts_port < 65536 and 1 <= args.short_id <= 65534):
        p.error("--alerts-port needs --short-id, from 1 to 65534")
    try:
        asyncio.run(Runner(args).run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
