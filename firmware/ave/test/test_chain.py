#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The whole chain with the real programs: server <-> bridge of the Centinela <-> pretend radio <-> Ave <-> pretend copter, with a pretend Nest.
Usage: test_chain.py AVE FAKE_COPTER. Needs node 22 or later and the packages of the server. Passwords and database live only in this run."""
import json, os, pathlib, pty, secrets, select, socket, struct, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

root = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "centinela"))
from centinela import ALL, Frames, frame

site = json.loads((root.parent / "spec/port-llevant.json").read_text())
drone = next(d for d in site["drones"] if d["model"] == "QN035")
sys.path.insert(0, str(root.parent / "tools/provision"))
from provision import landing
nest = landing(next(n for n in site["nests"] if n["id"] == drone["nest"]), drone["bay"])     # its own place in the nest
place = f'{drone["nest"]}/{drone["bay"] + 1}'
# A pretend Nest with its shell: it opens when the server says that a drone leaves or comes, in 6 s, and writes each state
NEST = """import { WebSocket } from "ws";
const ws = new WebSocket(process.env.AT, { headers: { authorization: `Bearer ${process.env.TOKEN}` } });
let shell = "closed";
const say = () => ws.send(JSON.stringify({ t: "nest", state: "empty", reason: 0, shell }));
ws.on("open", () => { say(); setInterval(say, 1000); console.log(shell); });
ws.on("message", (m) => { if (shell !== "closed" || !["leave", "expect"].includes(JSON.parse(m).t)) return; shell = "opening"; console.log(shell); say(); setTimeout(() => { shell = "open"; console.log(shell); say(); }, 6000); });
"""
T, D = bytes([2, 0, 0, 0, 0, 1]), bytes([2, 0, 0, 0, 0, 7])
ends, stop = {}, False


def free_port(kind):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def module(mac):
    m, s = pty.openpty()
    ends[mac] = [m, Frames(), 0, s]
    return os.ttyname(s)


def air():
    """Two ARIS modules that hear each other perfectly."""
    while not stop:
        for fd in select.select([e[0] for e in ends.values()], [], [], .05)[0]:
            me = next(m for m, e in ends.items() if e[0] == fd)
            for typ, p in ends[me][1].feed(os.read(fd, 4096), time.monotonic()):
                other = D if me == T else T
                if typ == 0x01:
                    os.write(fd, frame(0x81, bytes([4, 0, 3, 0]) + me + bytes(11) + struct.pack(">H", 2048)))
                elif typ == 0x20:
                    os.write(fd, frame(0xA0, bytes([0, 7, 0, 1, 10, 0, 0, 0, 0]) + other + other + bytes(8)))
                elif typ == 0x10:
                    ends[me][2] += 1
                    h, to = struct.pack(">H", ends[me][2]), p[3:9]
                    os.write(fd, frame(0x90, h))
                    if to in (ALL, other):
                        os.write(ends[other][0], frame(0xC6, bytes([p[1], 1, 1]) + b"ORNB" + me + to + p[9:]))
                    os.write(fd, frame(0xC1, h + bytes([to in (ALL, other)])))


def call(path, body=None):
    q = urllib.request.Request(f"http://127.0.0.1:{port}/api/{path}", None if body is None else json.dumps(body).encode(), {"content-type": "application/json", "authorization": f"Bearer {session}"})
    with urllib.request.urlopen(q, timeout=5) as r:
        return json.loads(r.read())


def look():
    s = call("snapshot")
    return next(d for d in s["drones"] if d["id"] == drone["id"]), {o["id"]: [r["result"] for r in o["replies"] if r["drone"] == drone["id"]] for o in s["orders"]}


def until(what, test, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if test():
                print("ok  ", what, flush=True)
                return
        except OSError:
            pass
        time.sleep(0.5)
    raise SystemExit(f"FAIL {what}: {look()}\n" + "\n".join(str({k: o.get(k) for k in ("id", "op", "by", "pos", "routeId", "status", "replies")}) for o in call("snapshot")["orders"][-12:]))


port, session, secret, nest_secret, password = free_port(socket.SOCK_STREAM), "", secrets.token_urlsafe(24), secrets.token_urlsafe(24), secrets.token_urlsafe(15)
programs = []
with tempfile.TemporaryDirectory() as d:
    pathlib.Path(d, "token").write_text(secret)
    pathlib.Path(d, "drone.conf").write_text(f"""id = {drone["shortId"]}
tower = 02:00:00:00:00:01
fence = 39.7407, -0.1851
fence = 39.7407, -0.1546
fence = 39.7553, -0.1546
fence = 39.7553, -0.1851
min_altitude_m = 5
max_altitude_m = 120
cruise_ms = 12
max_ms = 20
return_ms = 5
flight_min = 20
reserve_pct = 25
""" + subprocess.run(["node", "--disable-warning=ExperimentalWarning", str(root.parent / "apps/server/scripts/no-fly.ts")], check=True, capture_output=True, text=True).stdout)     # without them the server does not let it take off
    env = {**os.environ, "ORONETA_ENV": f"{d}/none.env", "ORONETA_DB": ":memory:", "ORONETA_PORT": str(port), "ORONETA_HOST": "127.0.0.1", "ORONETA_SEAL_KEY": secrets.token_urlsafe(32),
           "ORONETA_CENTINELAS": json.dumps({site["sentinels"][0]["id"]: secret}), "ORONETA_NESTS": json.dumps({place: nest_secret}), "ORONETA_ADMIN_PASSWORD": password + "a", "ORONETA_OPERATOR_PASSWORD": password, "ORONETA_VIEWER_PASSWORD": password + "v"}
    tower, mine, mav = module(T), module(D), free_port(socket.SOCK_DGRAM)
    threading.Thread(target=air, daemon=True).start()
    try:
        programs.append(subprocess.Popen(["node", "--disable-warning=ExperimentalWarning", str(root.parent / "apps/server/src/main.ts")], env=env, stdout=subprocess.DEVNULL))
        until("the server starts", lambda: call("health")["ok"], 30)
        session = call("session", {"email": "operator@llevant.example", "password": password})["token"]
        programs.append(subprocess.Popen([sys.executable, str(root / "centinela/centinela.py"), "--module", tower, "--server", f"ws://127.0.0.1:{port}", "--token-file", f"{d}/token"], stderr=subprocess.DEVNULL))
        programs.append(subprocess.Popen([sys.argv[2], str(mav), str(round(nest[0] * 1e7)), str(round(nest[1] * 1e7)), "2"], stdout=subprocess.DEVNULL))
        programs.append(subprocess.Popen([sys.argv[1], "--conf", f"{d}/drone.conf", "--aris", mine, "--mav", f"udp:{mav}"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        until("the server sees the drone", lambda: look()[0]["link"]["lastHeard"] > 0, 30)
        time.sleep(3)
        fly = {"op": "GO", "to": {"drones": [drone["id"]]}, "pos": [nest[0] + .0008, nest[1]]}
        try:
            call("orders", fly)
            raise SystemExit("FAIL it leaves without knowing how its shell is")
        except urllib.error.HTTPError as e:
            assert e.code == 422 and b"shell" in e.read()
            print("ok   nobody says how the shell is: it does not leave", flush=True)
        said = pathlib.Path(d, "shell")
        with open(said, "w") as out:
            programs.append(subprocess.Popen(["node", "--input-type=module", "-e", NEST], cwd=root.parent / "apps/server", env={**os.environ, "AT": f"ws://127.0.0.1:{port}/api/nest", "TOKEN": nest_secret}, stdout=out))
        until("the nest says that its shell is closed", lambda: said.read_text().split() == ["closed"], 20)
        time.sleep(1)
        go = call("orders", fly)["id"]
        until("the shell opens for it", lambda: said.read_text().split()[-1] == "opening", 10)
        while said.read_text().split()[-1] == "opening":
            assert look()[0]["mode"] == "nest", "it left under a shell that was not open"
            time.sleep(.2)
        print("ok   it waits until the shell is open", flush=True)
        until("GO: the drone says that it arrived", lambda: "Done" in look()[1].get(go, []), 90)
        back = call("orders", {"op": "RETURN", "to": {"all": True}})["id"]
        until("RETURN for all: accepted", lambda: "Accepted" in look()[1].get(back, []), 20)
        until("it is in its nest", lambda: look()[0]["mode"] == "nest", 120)
    finally:
        stop = True
        for p in programs:
            p.terminate()
        for p in programs:
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()
                print("a program did not stop by itself:", p.args[:2])
