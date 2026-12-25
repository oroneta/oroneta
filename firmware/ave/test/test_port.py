#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The program `ave` as it would run on a drone: a serial port with a pretend ARIS module, and a pretend ArduCopter by UDP.
Usage: test_port.py AVE FAKE_COPTER"""
import os, pathlib, pty, select, socket, struct, subprocess, sys, tempfile, time

root = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "centinela"))
from centinela import ALERT, BEACON, ORDER, REPLY, STATE, Frames, frame

ME, TOWER = bytes([2, 0, 0, 0, 0, 77]), bytes([2, 0, 0, 0, 0, 1])
LAT, LON = 394500000, -3200000


def say(typ, data):
    os.write(master, frame(0xC6, bytes([0, 1, 1]) + b"ORNB" + TOWER + ME + struct.pack(">H", typ) + data))


def run(seconds, until=None):
    global handle
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        assert ave.poll() is None and copter.poll() is None, "a program died"
        if select.select([master], [], [], 0.05)[0]:
            for typ, p in rx.feed(os.read(master, 4096), time.monotonic()):
                if typ == 0x01:
                    os.write(master, frame(0x81, bytes([4, 0, 3, 0]) + ME + bytes(11) + struct.pack(">H", 2048)))
                elif typ == 0x20:
                    os.write(master, frame(0xA0, bytes([0, 7, 0, 1, 10, 0, 0, 0, 0]) + TOWER + TOWER + bytes(8)))
                elif typ == 0x10:
                    handle += 1
                    os.write(master, frame(0x90, struct.pack(">H", handle)) + frame(0xC1, struct.pack(">HB", handle, 1)))
                    heard.append((int.from_bytes(p[9:11], "big"), p[11:]))
        if until and until():
            return
    assert not until, "it did not happen in time"


def order(op, args=b"", validity=60):
    global oid
    oid += 1
    say(ORDER, struct.pack(">BBIIHBH", 1, op, oid, int(time.time()), validity, 1, 7) + args)
    return oid


def replies(i):
    return [d[7] for t, d in heard if t == REPLY and int.from_bytes(d[3:7], "big") == i]


s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("127.0.0.1", 0))
port = s.getsockname()[1]
eyes = port + 1 if port < 65535 else port - 1
s.close()
pose = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
pose.bind(("127.0.0.1", 0))
pose.settimeout(3)
master, slave = pty.openpty()
rx, heard, handle, oid = Frames(), [], 0, 500
with tempfile.TemporaryDirectory() as d:
    bad = pathlib.Path(d, "bad.conf")
    bad.write_text("id = 7\nfences = 1, 2\n")
    r = subprocess.run([sys.argv[1], "--conf", str(bad), "--aris", "x", "--mav", "y"], capture_output=True, text=True)
    assert r.returncode == 1 and "bad.conf:2" in r.stderr, r
ave = subprocess.Popen([sys.argv[1], "--conf", str(root / "ave/drone.example.conf"), "--aris", os.ttyname(slave), "--mav", f"udp:{port}", "--alerts", str(eyes), "--pose", str(pose.getsockname()[1])], stdin=subprocess.PIPE, text=True)
copter = subprocess.Popen([sys.argv[2], str(port), str(LAT), str(LON), "5"], stdout=subprocess.DEVNULL)
try:
    say(BEACON, struct.pack(">BIB", 1, int(time.time()), 1))
    run(20, lambda: any(t == STATE for t, _ in heard))
    run(2)
    go = order(1, struct.pack(">iiHH", LAT + 9000, LON + 9000, 8, 0))
    run(5, lambda: 0 in replies(go))
    run(30, lambda: 1 in replies(go))
    while True:                                     # they waited in the port: up to that of now
        word, _, lat, lon, alt, yaw, pitch, roll, armed = pose.recv(200).decode().split()
        if abs(float(lat) * 1e7 - LAT - 9000) < 300 and abs(float(lon) * 1e7 - LON - 9000) < 300:
            break
    assert (word, armed) == ("pose", "1") and abs(float(alt) - 8) < 1 and abs(float(yaw) - 270) < 0.2, (word, armed, alt, yaw)
    pose.close()                                    # nobody listens any more: Ave goes on
    vision = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    run(12, lambda: vision.sendto(b"eyes ready 5.0 61", ("127.0.0.1", eyes)) and heard[-1][0] == STATE and heard[-1][1].endswith(b"\xc4\x00\x01"))
    run(12, lambda: heard[-1][0] == STATE and heard[-1][1].endswith(b"\xc4\x00\x00"))      # and it stopped talking
    # the camera computer goes mad, and then dies: the order and the way home do not notice
    order_after = None
    for turn in range(40):
        for junk in (os.urandom(900), b"alert " * 200, b"eyes ready", b"conf\n.\n", b"\n" * 500, b"", b"pose 1 2 3", b"%s%n" * 60):
            vision.sendto(junk, ("127.0.0.1", eyes))
        if turn == 20:
            order_after = order(2)
        run(0.05)
    run(3, lambda: 0 in replies(order_after))
    vision.close()
    out = order(1, struct.pack(">iiHH", LAT + 900000, LON, 8, 0))
    run(5, lambda: 4 in replies(out))
    ave.stdin.write("rubbish\nalert 3 88 39.4501 -0.3199 1 65535\n")
    ave.stdin.flush()
    run(5, lambda: any(t == ALERT and d[7] == 3 and d[8] == 88 for t, d in heard))
    back = order(3)
    run(120, lambda: 1 in replies(back))             # it climbs to its own height, 90 m, and comes down
    print("ok   the program flies an order, refuses another, reports an alert, does not mind a mad camera computer, and comes home")
finally:
    for p in (ave, copter):
        p.terminate()
        p.wait(5)
