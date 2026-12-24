#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of aris-air through its own protocol. Usage: test_air.py PATH_OF_ARIS_AIR"""
import json, random, subprocess, sys

checks = 0


def check(c, what=""):
    global checks
    checks += 1
    if not c:
        raise SystemExit(f"FAIL {what}")


class Air:
    def __init__(self):
        self.p = subprocess.Popen([sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def raw(self, line):
        self.p.stdin.write(line if isinstance(line, bytes) else line.encode())
        self.p.stdin.write(b"\n")
        self.p.stdin.flush()
        ev = []
        while True:
            l = self.p.stdout.readline()
            check(l, f"it died with {line[:200]!r}")
            m = json.loads(l)
            if m["ev"] in ("ok", "error"):
                return m, ev
            ev.append(m)

    def __call__(self, cmd, **f):
        if "frm" in f:
            f["from"] = f.pop("frm")
        return self.raw(json.dumps({"cmd": cmd, **f}))

    def ok(self, cmd, **f):
        m, ev = self(cmd, **f)
        check(m["ev"] == "ok" and m["cmd"] == cmd, m)
        return m, ev

    def bad(self, code, cmd, **f):
        m, _ = self(cmd, **f)
        check(m["ev"] == "error" and m["code"] == code, (code, m))


def scene(a, **cfg):
    a.ok("reset", **cfg)
    a.ok("add", id="C1", x=0, y=0, role="centinela")
    a.ok("add", id="C2", x=1500, y=0, role="centinela")
    for i in range(6):
        a.ok("add", id=f"D{i}", x=100 + 250 * i, y=50, role="drone")
    a.ok("step", ms=20000)


def test_messages(a):
    scene(a)
    m, _ = a.ok("send", frm="C1", to="D0", type=65296, hex="0a0b", tag="o\\\"1", reliable=True, req="r-1")
    check(m["req"] == "r-1" and m["to"] == "D0")
    _, ev = a.ok("step", ms=2000)
    d = [e for e in ev if e["ev"] == "delivered"]
    check(len(d) == 1 and d[0]["to"] == "D0" and d[0]["hex"] == "0a0b" and d[0]["type"] == 65296 and d[0]["tag"] == "o\\\"1" and d[0]["hops"] == 1, d)
    check([e["to"] for e in ev if e["ev"] == "sent"] == ["D0"])
    check(any(e["ev"] == "hop" and e["kind"] == "ack" for e in ev))
    check([e["t"] for e in ev] == sorted(e["t"] for e in ev))
    a.ok("send", frm="C1", to="*", type=65296, hex="01", tag="b")
    _, ev = a.ok("step", ms=1000)
    check({"D0", "D1", "D2"} <= {e["to"] for e in ev if e["ev"] == "delivered"})
    check(a.ok("send", frm="D0", to="tower", type=1, hex="")[0]["to"] == "C1")
    check(a.ok("send", frm="D5", to="tower", type=1, hex="")[0]["to"] == "C2")
    a.ok("send", frm="C1", to="C2", type=65296, hex="ff" * 250, layer="troncal", reliable=True, tag="long")
    _, ev = a.ok("step", ms=5000)
    check([e["hex"] for e in ev if e["ev"] == "delivered" and e["layer"] == "troncal"] == ["ff" * 250])


def test_power_and_moves(a):
    scene(a)
    a.ok("power", id="D0", on=False)
    a.ok("send", frm="C1", to="D0", type=1, hex="00", reliable=True, tag="x")
    _, ev = a.ok("step", ms=30000)
    check([e["tag"] for e in ev if e["ev"] == "failed"] == ["x"] and not any(e["ev"] == "delivered" for e in ev))
    a.bad("off", "send", frm="D0", to="*", type=1, hex="00")
    a.ok("power", id="D0", on=True)
    a.ok("step", ms=5000)
    a.ok("send", frm="C1", to="D0", type=1, hex="00", reliable=True, tag="y")
    _, ev = a.ok("step", ms=5000)
    check(any(e["ev"] == "delivered" and e["tag"] == "y" for e in ev))
    a.ok("move", nodes=[["D0", 100000, 100000], ["D1", 0, 1]])
    a.ok("send", frm="C1", to="*", type=1, hex="00")
    _, ev = a.ok("step", ms=1000)
    to = {e["to"] for e in ev if e["ev"] == "delivered"}
    check("D0" not in to and "D1" in to)
    check(a.ok("route", **{"from": "C1", "to": "D1"})[0]["next"] == "D1")
    s, _ = a.ok("stats")
    check(set(s["layers"]) == {"bandada", "troncal"} and len(s["nodes"]) == 8 and "troncal" not in s["nodes"][3])


def test_repeatable(a):
    def one():
        scene(a, seed=5)
        out = []
        for i in range(20):
            a.ok("send", frm=f"D{i % 6}", to="*", type=1, hex=f"{i:02x}")
            out += a.ok("step", ms=500)[1]
        return out
    x = one()
    check(len(x) > 50 and x == one(), "same seed, another result")


def test_errors(a):
    scene(a)
    a.bad("unknown_cmd", "dance")
    a.bad("unknown_node", "send", frm="C9", to="*", type=1, hex="00")
    a.bad("unknown_node", "send", frm="C1", to="D99", type=1, hex="00")
    a.bad("bad_value", "send", frm="C1", to="*", type=1, hex="0")
    a.bad("bad_value", "send", frm="C1", to="*", type=1, hex="zz")
    a.bad("bad_value", "send", frm="C1", to="*", type=70000, hex="00")
    a.bad("bad_value", "send", frm="C1", to="*", type=1, hex="00", reliable=True)
    a.bad("bad_value", "send", frm="C1", to="*", type=1, hex="00" * 251)
    a.bad("no_layer", "send", frm="D1", to="*", type=1, hex="00", layer="troncal")
    a.bad("exists", "add", id="C1", x=0, y=0, role="drone")
    a.bad("bad_value", "add", id='a"b', x=0, y=0, role="drone")
    a.bad("bad_value", "add", id="", x=0, y=0, role="drone")
    a.bad("bad_value", "step", ms=0)
    a.bad("bad_value", "step", ms="7")
    a.bad("unknown_node", "move", nodes=[["D0", 1, 2], ["nobody", 1, 2]])
    a.bad("bad_value", "move", nodes=[["D0", 1]])
    for _ in range(4):
        a.ok("send", frm="D0", to="*", type=1, hex="00")
    a.bad("busy", "send", frm="D0", to="*", type=1, hex="00")
    for l in ("{", "[]", "{}x", '{"cmd"}', '{"cmd":}', '{"cmd":"step","ms":1e999}', "nul", '{"cmd":"stats"', "x" * 70000):
        check(a.raw(l)[0]["ev"] == "error", l[:50])
    a.ok("reset")
    for i in range(256):
        a.ok("add", id=f"n{i}", x=i, y=0, role="drone")
    a.bad("full", "add", id="more", x=0, y=0, role="drone")


def test_garbage(a):
    r = random.Random(1)
    good = [b'{"cmd":"add","id":"Q%d","x":1,"y":2,"role":"drone","layers":["bandada"]}', b'{"cmd":"move","nodes":[["D1",10,20],["D2",30,40]]}',
            b'{"cmd":"send","from":"C1","to":"*","type":1,"hex":"0011","tag":"a"}', b'{"cmd":"step","ms":20}', b'{"cmd":"stats","req":3}']
    scene(a)
    for _ in range(4000):
        b = bytearray(r.choice(good))
        for _ in range(r.randint(1, 4)):
            k = r.randrange(len(b))
            r.choice((lambda: b.__setitem__(k, r.randrange(32, 127)), lambda: b.pop(k), lambda: b.insert(k, r.choice(b'{}[]",:\\0-e'))))()
        if b"quit" in b or not bytes(b).strip():
            continue
        try:
            a.raw(bytes(b))
        except UnicodeDecodeError:
            check(False, bytes(b))
    a.ok("stats")


for f in (test_messages, test_power_and_moves, test_repeatable, test_errors, test_garbage):
    a = Air()
    f(a)
    a.ok("quit")
    check(a.p.wait(5) == 0)
    print("ok  ", f.__name__)
print(checks, "checks")
