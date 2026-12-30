#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepares the units of a site: serial number, radio settings, keys, and the configuration of Ave and of the Nests.

    provision.py serial QN060                      a unit leaves the workbench: gives it the next serial number
    provision.py init spec/port-llevant.json --no-fly no-fly.txt      a new site: creates its keys, here and only here
    provision.py unit CN-01 --serial 2601-0001 --port /dev/ttyUSB0    first the Centinelas, then the drones, one by one by cable
    provision.py unit mini-1 --serial 2601-0007 --port /dev/ttyUSB0 --dry-run      the same with a pretend module: changes nothing
    provision.py unit NI-06/2 --serial 2601-0003 --server wss://centinela.example:8443 --port /dev/ttyUSB0    a landing place with its token, after its drones
    provision.py conf                              writes the configuration of every drone and nest again
    provision.py rekey --lost mini-1 --port /dev/ttyUSB0             a unit is lost, sold or in repair: new keys for the rest
    provision.py list

The radio is configured with `arisr`, the public command of ARIS, as another program. The keys go to it in its environment, as ARIS asks:
never in the command line, on the screen or in a log. They live in private/, which git ignores, in files that only you can read.
"""
import argparse, contextlib, datetime, json, math, os, pathlib, re, secrets, shlex, shutil, subprocess, sys, tempfile, time, zlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FLEET = {m["code"]: m for m in json.loads((ROOT / "spec/fleet.json").read_text())["models"]}
FLEET |= {m["next"]["code"]: {**m, **m["next"]} for m in list(FLEET.values()) if "next" in m}      # the version that comes next, with its own code
TOWER = "CENTINELA"
NESTS = {"NEST-S": ("QN020", "QN035", "QN060"), "NEST-M": ("QN100",)}      # the controllers of a landing place, and the drones that each one charges
NEST_LEVEL = 90                                         # percent. Once a day it goes to 100 by itself
# Region: limit in dBm with an antenna without gain, as in the public table of ARIS. Only regions: no frequency can be chosen here
REGIONS = {"EU868": 14, "EU433": 10, "US915": 20, "AU915": 20, "AS923": 13, "IN865": 20, "KR920": 10, "EU869": 27}
POWER_DBM = 17                                          # the RFM95W does not stand more for long
HELLO_S = 60                                            # why: radio/RESULTS.md, Two radios in a drone
EYES = ("QN060", "QN100", "QN210")                      # they carry a computer with the camera program
RADIO_FIRMWARE = (2, 4, 2)                              # of the ARIS module. Why not an older one: https://github.com/aris-radio/documentation/blob/main/src/status.md
RADIO_FAULTS = "older ones can hold back orders, report as delivered what was not, or use a counter twice"


class Stop(Exception):
    """Something that the installer has to know. The text is the whole message."""


# ---- files ----

def private_file(path, text):
    """Only for its owner from the first byte, and whole or not at all"""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + ".new")
    tmp.unlink(missing_ok=True)
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def read_key(path):
    if not path.exists():
        raise Stop(f"{path} does not exist. The site has no key: run init, or bring back your copy")
    if path.stat().st_mode & 0o077:
        raise Stop(f"{path} can be read by others. Somebody may have the key: run chmod 600, and think if you need a new one")
    text = path.read_text().strip()
    if not re.fullmatch(r"[0-9a-f]{32}", text):
        raise Stop(f"{path} is not a key")
    return text


class Store:
    """private/units.json: every unit made. private/SITE/: what belongs to one site"""

    def __init__(self, folder):
        self.folder, self.file = folder, folder / "units.json"
        self.units = json.loads(self.file.read_text()) if self.file.exists() else []

    def save(self):
        private_file(self.file, json.dumps(self.units, indent=1) + "\n")

    def site(self, name):
        names = sorted(p.parent.name for p in self.folder.glob("*/site.json"))
        if name is None and len(names) == 1:
            name = names[0]
        if name not in names:
            raise Stop("which site? --site " + " | ".join(names) if names else "there is no site yet: run init")
        return self.folder / name

    def of(self, site):
        return [u for u in self.units if u.get("site") == site.name and not u.get("out")]

    def next_serial(self, model, today):
        year, week, _ = today.isocalendar()
        last = max((int(u["serial"][5:]) for u in self.units if u["model"] == model), default=0)
        if last >= 9999:
            raise Stop(f"{model} has used its 9999 numbers. Another scheme is needed")
        return f"{year % 100:02}{week:02}-{last + 1:04}"


# ---- the radio module, by `arisr` ----

class Radio:
    def __init__(self, command, port):
        self.command, self.port = shlex.split(command), port

    def run(self, *args, keys=None, timeout=60):
        keys = {k: v for k, v in (keys or {}).items() if v}
        env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "VIRTUAL_ENV") if k in os.environ}
        try:
            p = subprocess.run([*self.command, "--port", self.port, *args], env={**env, **keys}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
        except FileNotFoundError:
            raise Stop(f"the program {self.command[0]} is not here. Install the public tool of ARIS, the folder python of github.com/aris-radio/lib-arisr-c, or say where it is with --arisr") from None
        except subprocess.TimeoutExpired:
            raise Stop("arisr does not finish. Is the cable good?") from None
        out = p.stdout + p.stderr
        for k in keys.values():                         # it does not print them. If one day it does, it stops here
            out = re.sub(re.escape(k), "(key)", out, flags=re.I)
        if p.returncode:
            raise Stop("arisr: " + (out.strip().splitlines() or ["it failed and says nothing"])[-1].removeprefix("arisr: "))
        return out

    def info(self):
        d = dict(line.split(None, 1) for line in self.run("info").splitlines() if len(line.split(None, 1)) == 2)
        if not {"mac", "state", "region", "radios", "version"} <= d.keys():
            raise Stop("arisr info does not say what it should. Another version?")
        return {k: v.strip() for k, v in d.items()}


def power(regions, antenna_dbi):
    """One number for both radios. The firmware lowers it to the limit of each region, but it counts on an antenna without gain:
    with gain, the strictest region decides for the two"""
    limits = [REGIONS[r] for r in regions]
    return max(2, min(POWER_DBM, min(limits) - antenna_dbi if antenna_dbi else max(limits)))


# ---- the site ----

def inside(p, poly):
    odd = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[0] > p[0]) != (b[0] > p[0]) and p[1] < (b[1] - a[1]) * (p[0] - a[0]) / (b[0] - a[0]) + a[1]:
            odd = not odd
    return odd


def landing(nest, bay):
    """The landing place of one drone. The bays of a nest are side by side: World.pad() in apps/server/src/site.ts, with the distances of separation.ts"""
    off = (bay - (nest["bays"] - 1) / 2) * (10 if nest.get("indoor") else 22)
    north, east = {"n": (1, 0), "s": (-1, 0), "e": (0, 1), "w": (0, -1)}[nest["exit"]]
    lat, lon = nest["pos"]
    return [lat + east * off / 111319.5, lon - north * off / 111319.5 / math.cos(math.radians(lat))]


# Heights of the server, src/separation.ts: 24 m and every 18 m. And 8 m over an obstacle, src/airspace.ts
LOWEST_M, APART_M, OVER_M = 24, 18, 8


def clear_height(site):
    """Over every obstacle, with the margin of the server"""
    return math.ceil(max([LOWEST_M, *(z["heightM"] + OVER_M for z in site["zones"] if z["kind"] == "building")]))


def home_heights(site):
    """Where a drone comes home when it is not on its reserved way: between two heights of the server, over every obstacle, and under the limit"""
    top = clear_height(site)
    return [h for h in range(LOWEST_M + APART_M // 2, site["maxAltM"] - APART_M // 2 + 1, APART_M) if h >= top]


# Battery of each model, mAh, from its parts list, less 5 % that it loses with age (assumed). HOME_POWER: against hovering, to come home at home_speed() against the wind limit.
# From hardware/calc/calc.py, by test/power.py: calculated, and wrong by 20 % perhaps. Never under 1: that a drone saves power by moving is not to be counted on before somebody measures it
CAPACITY_MAH = {m: round(0.95 * c) for m, c in {"QN020": 850, "QN035": 850, "QN060": 5000, "QN100": 15000, "QN210": 22000}.items()}
HOME_POWER = {"QN020": 1.0, "QN035": 1.61, "QN060": 1.21, "QN100": 1.0, "QN210": 1.28}
LOW_PCT = 23                                            # under the 25 % that Ave keeps: ArduPilot must not take a healthy drone off its way
UP_MS, DOWN_MS, LANDING_S, UP_POWER = 2.5, 1.5, 20, 1.4 # ArduPilot's own speeds; the last 10 m, slow; and more power to climb (assumed)
LEAST_REACH_M = 150
SENSOR_MM = {"QN020": (27, 0), "QN035": (6, 0), "QN060": (0, -78)}        # the sensor that looks down, ahead and to the right of the centre. hardware/INTERFACES.md


def home_speed(m):
    """Over the ground, when ArduPilot comes home alone: what is left of its top speed against the wind limit"""
    return min(10, m["max_ms"] - m["wind_ms"])


def return_speed(model):
    """What Ave counts to come home. Half of the cruise speed, for the wind, or less: its sum must never say less than the wind limit costs.
    Ave spreads 100 % over flight_min, which leaves 20 %: that is the 0.8"""
    m = FLEET[model]
    return math.floor(10 * min(m["cruise_ms"] / 2, home_speed(m) / HOME_POWER[model] / 0.8)) / 10


def battery_levels(model, height):
    """What ArduPilot does alone. Low: it comes home. Critical: it comes down where it is, before it falls.
    reach: how far its nest can be when low arrives, against the wind limit, and still get there"""
    m = FLEET[model]
    full_s = m["flight_min"] * 60 / 0.8                 # flight_min leaves 20 % in the battery
    pct = lambda s: 100 * s / full_s
    critical = math.ceil(pct(height / DOWN_MS + LANDING_S)) + 1
    left = LOW_PCT - pct(height / UP_MS * UP_POWER) - critical
    return {"low": LOW_PCT, "critical": critical, "reach_m": int(max(0, left) / 100 * full_s / HOME_POWER[model] * home_speed(m) // 10 * 10)}


def home_height(site, name):
    """Two of the same nest do not have the same one, if there are enough. And none that its battery cannot climb to"""
    heights, indoor = home_heights(site), {n["id"] for n in site["nests"] if n.get("indoor")}
    if not heights:
        raise Stop(f"no free height to come home: the highest obstacle and {OVER_M} m more do not fit under {site['maxAltM']} m")
    given = {}
    for d in (d for d in site["drones"] if d["nest"] not in indoor):
        can = [h for h in heights if battery_levels(d["model"], h)["reach_m"] >= LEAST_REACH_M]
        if not can:
            raise Stop(f"{d['id']}: a {FLEET[d['model']]['name']} has no battery to climb to {heights[0]} m and come home. This site is not for it")
        near = [h for n, h in given.values() if n == d["nest"]]
        given[d["id"]] = d["nest"], min(can, key=lambda h: (near.count(h), [x for _, x in given.values()].count(h), h))
    return given[name][1]


def check_no_fly(text, site):
    """What `pnpm no-fly` prints in the server: a version, and one line for each zone, with the margin inside"""
    lines = [l.strip() for l in text.splitlines() if l.strip().startswith("no_fly")]
    zones, want = [l for l in lines if re.match(r"no_fly\s*=", l)], sum(z["kind"] == "no_fly" for z in site["zones"])
    if len(zones) != want:
        raise Stop(f"the site has {want} no-fly zones and the file {len(zones)}. Write it again with: pnpm --filter @oroneta/server no-fly")
    if want and sum(bool(re.match(r"no_fly_version\s*=\s*[1-9]", l)) for l in lines) != 1:
        raise Stop("the no-fly zones have no version")
    return "\n".join(lines) + "\n"


def ave_conf(folder, site, spec, unit, units):
    """The text for the drone. No key: they stay in the radio module"""
    m, nest = FLEET[spec["model"]], next(n for n in site["nests"] if n["id"] == spec["nest"])
    towers = [u for u in units if u["model"] == TOWER]
    if not towers:
        raise Stop("no Centinela is prepared yet. Prepare them first: a drone only obeys those of its list")
    if len(towers) > 16:
        raise Stop("a drone takes 16 Centinelas at most")
    at = lambda p: f"{p[0]:.7f}, {p[1]:.7f}"
    indoor, pad = bool(nest.get("indoor")), landing(nest, spec["bay"])
    if indoor:
        room = next((z for z in site["zones"] if z["kind"] == "building" and inside(nest["pos"], z["polygon"])), None)
        if not room:
            raise Stop(f"{nest['id']} is an indoor nest and is in no building")
        fence, low, high = room["polygon"], 2, max(3, int(room["heightM"]) - 2)
    else:
        fence, low, high = next(z["polygon"] for z in site["zones"] if z["kind"] == "geofence"), 5, site["maxAltM"]
    out = [f"# {spec['name']}, {m['name']} {spec['model']}, S/N {unit['serial']}, site {site['name']}", "# Written by tools/provision. Do not edit it: change the site and write it again", f"id = {spec['shortId']}", ""]
    out += ["# The Centinelas. Only they, and the drones that repeat, may give orders"] + [f"tower = {t['address']}" for t in towers]
    out += [f"repeater = {u['address']}" for u in units if u.get("repeats") and u["name"] != unit["name"]]
    out += ["", "# The limit, inside its building" if indoor else "# The limit of the site"] + [f"fence = {at(p)}" for p in fence]
    if not indoor:
        out += ["", "# From the server, with their margin", (folder / "no-fly.txt").read_text().strip()]
    out += ["", f"landing = {at(pad)}, 5", f"min_altitude_m = {low}", f"max_altitude_m = {high}"]
    if not indoor:
        out += ["# Off its reserved way it comes home at this height, over every obstacle. The same as RTL_ALT_M in its .parm", f"home_altitude_m = {home_height(site, spec['id'])}", f"heights_apart_m = {APART_M}",
                "# From here up it clears every obstacle, and stays at the height that it has", f"clear_altitude_m = {clear_height(site)}"]
    out += ["",
            "# From spec/fleet.json: targets, not measured. return_ms is half of the cruise speed or less, for the wind", f"cruise_ms = {m['cruise_ms']}", f"max_ms = {m['max_ms']}", f"return_ms = {return_speed(spec['model']):g}",
            f"flight_min = {m['flight_min']}", "reserve_pct = 25", f"signals = {('light' in m['sensors']) + 2 * ('speaker' in m['sensors'])}", "",
            f"repeat_orders = {'yes' if unit.get('repeats') else 'no'}", f"gnss = {'no' if indoor else 'yes'}", f"eyes = {'yes' if m['code'] in EYES else 'no'}", f"two_radios = {'yes' if m['radios'] == 2 else 'no'}"]
    if indoor:
        out.append(f"start = {at(pad)}")
    if m["code"] in HOT:                                # their cells get too hot in summer. hardware/INTERFACES.md
        out += ["# Cells over 40 C: no take-off, until they are at 38 C. At 43 C it comes home", "hot_cells_c = 40"]
    if m["code"] == "QN035":                            # and its electronics in the sun
        out += ["# On the ground it switches off what heats it", "rest_s = 45"]
    if spec.get("nestSensor") and m["code"] in SENSOR_MM:                          # only when the sensor is mounted and its program is on board: without it, it would never land on its nest
        if "safePlace" not in nest or "headingDeg" not in nest:
            raise Stop(f"{nest['id']} needs its safePlace and its headingDeg in the site: {spec['id']} lands with its sensor")
        out += ["# It only lands on its nest while it sees its beacon. If not, on the safe place", "nest_target = yes", f"safe_place = {at(nest['safePlace'])}", f"nest_heading = {round(nest['headingDeg']) % 360}", *(f"sensor_{k}_mm = {v}" for k, v in zip(("ahead", "right"), SENSOR_MM[m["code"]]))]
    return "\n".join(out) + "\n"


HOT = ("QN020", "QN035")
RINGS = ("QN020",)                                      # open rings, no guard over the propellers: rings.lua watches them inside ArduPilot
RINGS_LUA = HERE / "rings.lua"
TILT_DEG, LEAN_DEG = 40, 20                             # it falls over; the most that ArduPilot may lean it. At 3 m/s against its wind limit it needs 3 degrees, and up to 14 to brake (calculated). Not from its thrust: with 4.3 times its weight it could still turn back from 70, but not between walls
HIT_MS2 = 30                                            # a touch harder than this stops the motors. About 0.5 m/s against a wall. Assumed


def rings_parm(model):
    """The two checksums: without the script, or with another one, ArduPilot does not arm"""
    thrust = FLEET[model]["thrust_to_weight"]
    crc = (zlib.crc32(RINGS_LUA.read_bytes(), 0xFFFFFFFF) ^ 0xFFFFFFFF) & 0xFFFFFF
    return [("SCR_ENABLE", 1), ("SCR_USER1", TILT_DEG), ("SCR_USER2", HIT_MS2), ("SCR_USER3", thrust), ("SCR_LD_CHECKSUM", crc), ("SCR_RUN_CHECKSUM", crc),
            ("FS_CRASH_CHECK", 1), ("ATC_ANGLE_MAX", LEAN_DEG), ("INS_ACCEL_FILTER", 20), ("ARMING_SKIPCHK", 0)]


def copter_parm(site, spec):
    """What ArduPilot has to know of the site and of this drone, for when Ave stops. The rest: firmware/ave/test/copter.parm"""
    indoor = next(n for n in site["nests"] if n["id"] == spec["nest"]).get("indoor")
    height, mah = 0 if indoor else home_height(site, spec["id"]), CAPACITY_MAH[spec["model"]]
    level = battery_levels(spec["model"], height or 10)
    rows = [("RTL_ALT_M", height), ("RTL_CLIMB_MIN_M", 0 if indoor else APART_M // 2), ("RTL_CONE_SLOPE", 0), ("RTL_SPEED_MS", home_speed(FLEET[spec["model"]]))] + [("FENCE_ALT_MAX", site["maxAltM"])] * (not indoor)
    rows += [("BATT_CAPACITY", mah), ("BATT_LOW_MAH", mah * level["low"] // 100), ("BATT_FS_LOW_ACT", 2), ("BATT_CRT_MAH", mah * level["critical"] // 100), ("BATT_FS_CRT_ACT", 1)]
    rows += [("PLND_ENABLED", 1), ("PLND_TYPE", 1), ("PLND_STRICT", 0), ("PLND_LAG", 0.05), ("PLND_CAM_POS_X", 0), ("PLND_CAM_POS_Y", 0)] if spec.get("nestSensor") and spec["model"] in SENSOR_MM else []
    rows += [("MAV_GCS_SYSID", 1), ("FS_GCS_ENABLE", 1), ("FS_GCS_TIMEOUT", 10)]
    if spec["model"] == "QN210":                        # its pack gives 60 A without end and 90 A for 15 s. hardware/qn210/README.md
        rows += [("MOT_BAT_CURR_MAX", 60), ("MOT_SPIN_MAX", 0.95)]
    rows += rings_parm(spec["model"]) if spec["model"] in RINGS else []
    script = "# MOT_BAT_CURR_MAX protects its battery only if the current sensor is calibrated: do it before the first flight, against a meter. MOT_SPIN_MAX may be lower, never higher\n" if spec["model"] == "QN210" else ""
    script += "# Its rings are open: copy rings.lua, next to this file, to APM/scripts in the card of the autopilot. Without it, it does not arm\n" if spec["model"] in RINGS else ""
    return (f"# {spec['name']}, site {site['name']}. Load it after the parameters of its model. Calculated, not measured\n{script}"
            f"# If Ave stops, it comes home after 10 s. If not even that works, at {level['low']} % of battery: enough from {level['reach_m']} m, against the wind limit\n") + "".join(f"{k} {v}\n" for k, v in rows)


def radios(model):
    return 2 if model == TOWER else 1 if model in NESTS else FLEET[model]["radios"]


def places(site):
    """Landing place -> model of its controller, by the drone that lives there. A Pro has no controller yet: None"""
    out = {}
    for n in site["nests"]:
        for bay in range(n["bays"]):
            here = {d["model"] for d in site["drones"] if d["nest"] == n["id"] and d["bay"] == bay}
            out[n["id"] if n["bays"] == 1 else f"{n['id']}/{bay + 1}"] = next((k for k, v in NESTS.items() if here and here <= set(v)), None)
    return out


def nest_conf(folder, site, unit, units):
    """The text for the controller of a landing place. It has its token: this file is as secret as a key"""
    ids, door = {d["id"]: d["shortId"] for d in site["drones"]}, json.loads((folder / "server.json").read_text())
    fit = [u for u in units if u["model"] in NESTS[unit["model"]]]
    if not fit:
        raise Stop(f"no drone for {unit['name']} is prepared yet. A nest only charges those of its list")
    if len(fit) > 64:
        raise Stop("a nest takes 64 drones at most")
    token = json.loads((folder / "nests.json").read_text())[unit["name"]]
    return "\n".join(["# Secret: it has the token of this landing place", f"name = {unit['name']}", f"size = {unit['model'][-1]}", *(["shell = yes"] if unit["model"][-1] == "S" else []), f"level = {NEST_LEVEL}", f"server = {door['url']}", f"token = {token}",
                      *(f"ca = {l}" for l in door["ca"].splitlines() if l.strip()), *(f"drone = {ids[u['name']]}, {u['model']}, {u['address']}" for u in fit)]) + "\n"


def nest_file(folder, name):
    return folder / "conf" / f"{name.replace('/', '-')}.conf"


def set_door(folder, a):
    """Where the server is. It is asked for once"""
    path = folder / "server.json"
    if a.server:
        if not re.fullmatch(r"wss://[A-Za-z0-9.\-]{1,80}(:\d{1,5})?", a.server):
            raise Stop("--server wss://NAME:PORT. Without encryption, the token could be read in the network")
        ca = pathlib.Path(a.ca).read_text() if a.ca else ""
        if "PRIVATE KEY" in ca or (ca and "BEGIN CERTIFICATE" not in ca):
            raise Stop(f"{a.ca} is not a certificate")
        private_file(path, json.dumps({"url": a.server, "ca": ca}) + "\n")
    if not path.exists():
        raise Stop("where is the server? --server wss://NAME:PORT, and --ca FILE if its certificate is your own. Only the first time")


def write_confs(store, folder, ave, nest=None):
    site, units = json.loads((folder / "site.json").read_text()), store.of(folder)
    specs, done = {d["id"]: d for d in site["drones"]}, []
    for u in units:
        if u["model"] == TOWER:
            continue
        if u["model"] in NESTS:
            path = nest_file(folder, u["name"])
            private_file(path, nest_conf(folder, site, u, units))
            if nest:
                p = subprocess.run([nest, "--check", str(path)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
                if p.returncode:
                    raise Stop(f"the Nest refuses {p.stderr.strip()}")
            done.append(path)
            continue
        path = folder / "conf" / f"{u['name']}.conf"
        text = ave_conf(folder, site, specs[u["name"]], u, units)
        private_file(path, text)
        private_file(path.with_suffix(".parm"), copter_parm(site, specs[u["name"]]))
        if u["model"] in RINGS:
            private_file(path.with_name("rings.lua"), RINGS_LUA.read_text())
        if ave:
            p = subprocess.run([ave, "--check", str(path)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if p.returncode:
                raise Stop(f"Ave refuses {p.stderr.strip()}")
        done.append(path)
    return done


# ---- the commands ----

def serial(a, store):
    if a.model not in FLEET and a.model != TOWER and a.model not in NESTS:
        raise Stop("model: " + " | ".join([*FLEET, TOWER, *NESTS]))
    if not re.fullmatch("[A-Z]", a.rev):
        raise Stop("the revision is one capital letter")
    s = store.next_serial(a.model, a.today)
    store.units.append({"serial": s, "model": a.model, "rev": a.rev, "made": a.today.isoformat()})
    store.save()
    print(f"{a.model} rev {a.rev}, S/N {s}\nIts plate: python3 hardware/marking/make.py {s}")


def init(a, store):
    site = json.loads(pathlib.Path(a.file).read_text())
    folder = store.folder / re.sub(r"[^a-z0-9]+", "-", site["name"].lower()).strip("-")
    if (folder / "site.json").exists():
        raise Stop(f"{folder.name} exists. To change its keys: rekey")
    regions = {"flock": a.region or site["radioRegions"]["bandada"], "backbone": a.region_backbone or a.region or site["radioRegions"]["troncal"]}
    if not set(regions.values()) <= REGIONS.keys():
        raise Stop("region: " + " | ".join(REGIONS))
    if any(z["kind"] == "no_fly" for z in site["zones"]) and not a.no_fly:
        raise Stop("the site has no-fly zones. Write them with `pnpm --filter @oroneta/server no-fly > no-fly.txt`, and give that file with --no-fly")
    no_fly = check_no_fly(pathlib.Path(a.no_fly).read_text() if a.no_fly else "", site)
    for layer in ("flock", "backbone"):                 # two keys: a lost Nano does not open the backbone
        private_file(folder / f"{layer}.key", secrets.token_hex(16) + "\n")
    private_file(folder / "no-fly.txt", no_fly)
    private_file(folder / "radio.json", json.dumps({"regions": regions, "networks": {"flock": secrets.token_hex(4), "backbone": secrets.token_hex(4)}}) + "\n")
    private_file(folder / "site.json", json.dumps(site))
    print(f"{site['name']}: two keys created in {folder}. Only you can read them. Make a copy in a safe place, not by mail")
    print(f"Regions: flock {regions['flock']}, backbone {regions['backbone']}. Whoever operates the site checks that they are the lawful ones there")


def unit(a, store):
    folder = store.site(a.site)
    site, radio = json.loads((folder / "site.json").read_text()), json.loads((folder / "radio.json").read_text())
    drone, tower = next((d for d in site["drones"] if d["id"] == a.name), None), next((s for s in site["sentinels"] if s["id"] == a.name), None)
    nest = places(site)
    if not drone and not tower and a.name not in nest:
        raise Stop(f"{a.name} is not in the site. Drones: {', '.join(d['id'] for d in site['drones'])}. Centinelas: {', '.join(s['id'] for s in site['sentinels'])}. Landing places: {', '.join(nest)}")
    if a.name in nest and not nest[a.name]:
        raise Stop(f"{a.name} has no drone that a controller of ours can charge. There are: {', '.join(NESTS)}")
    model = drone["model"] if drone else TOWER if tower else nest[a.name]
    u = next((x for x in store.units if x["serial"] == a.serial and x["model"] == model), None)
    if not u:
        raise Stop(f"no {model} has the number {a.serial}. Give it one with: serial {model}")
    if u.get("site") and not u.get("out") and (u["site"], u["name"]) != (folder.name, a.name):
        raise Stop(f"{model} {a.serial} is already {u['name']} in {u['site']}")
    if any(x["name"] == a.name and x is not u for x in store.of(folder)):
        raise Stop(f"another unit is already {a.name}. If it is lost or in repair: rekey --lost {a.name}")
    if a.repeats and (not drone or FLEET[model]["radios"] < 2):
        raise Stop("only a drone with two radios can repeat")
    if drone and not any(x["model"] == TOWER for x in store.of(folder)):
        raise Stop("no Centinela is prepared yet. Prepare them first: a drone only obeys those of its list")
    if model in NESTS:
        if not any(x["model"] in NESTS[model] for x in store.of(folder)):
            raise Stop(f"no drone for {a.name} is prepared yet. Prepare its drones first: a nest only charges those of its list")
        set_door(folder, a)
    both = radios(model) == 2
    r, before = Radio(a.arisr, a.port), None
    before = r.info()
    if tuple(map(int, re.findall(r"\d+", before["version"])[:3])) < RADIO_FIRMWARE:
        raise Stop(f"this module has the firmware {before['version']}, with known faults. Load {'.'.join(map(str, RADIO_FIRMWARE))} or later: {RADIO_FAULTS}")
    if both and int(before["radios"]) < 2:
        raise Stop(f"{model} needs a module with two radios. This one: {before['radios']}")
    if int(before["mac"][:2], 16) & 1:
        raise Stop(f"{before['mac']} is the address of a group, not of a module: the others would refuse all that it says")
    if any(x.get("address") == before["mac"] and x is not u and not x.get("out") for x in store.units):
        raise Stop(f"that module is already in another unit: {before['mac']}")
    if before["state"] != "unprovisioned" and not a.replace:
        raise Stop("this module already has a network. A new or repaired unit comes without one. To write over it: --replace")
    regions = [radio["regions"]["flock"]] + [radio["regions"]["backbone"]] * bool(both)
    dbm = power(regions, a.antenna_dbi)
    print(f"{a.name}: {model} rev {u['rev']}, S/N {a.serial}, module {before['mac']}\n  flock {regions[0]} FSK50" + (f", backbone {regions[1]} LoRa SF7" if both else "") + f", {dbm} dBm at most")
    if not a.yes and input("Write it into this module? [y/N] ").strip().lower() != "y":
        raise Stop("nothing has changed")

    admin = secrets.token_hex(16)
    args = ["config", "--net-a", radio["networks"]["flock"], "--region", regions[0], "--radio", "fsk50", "--role", "node", "--relay", "0", "--legacy", "0", "--hello-s", str(HELLO_S), "--power", str(dbm), "--admin"]
    keys = {"ARISR_KEY_A": read_key(folder / "flock.key"), "ARISR_ADMIN_KEY": admin}
    if both:
        args += ["--net-b", radio["networks"]["backbone"], "--region-b", regions[1], "--radio-b", "lora", "--sf-b", "7"]
        keys["ARISR_KEY_B"] = read_key(folder / "backbone.key")
    if tower:
        args += ["--position", *(f"{x:.7f}" for x in tower["pos"])]
    # First its administration key: a module with one that nobody has could only be changed by cable
    admins = folder / "admin.txt"
    old = admins.read_text() if admins.exists() else ""
    private_file(admins, "".join(l + "\n" for l in old.splitlines() if not l.startswith(before["mac"])) + f"{before['mac']} {admin}\n")
    r.run(*args, keys=keys)
    after = None
    for _ in range(20):                                 # it restarts
        time.sleep(a.wait)
        with contextlib.suppress(Stop):
            after = r.info()
            break
    if not after or after["state"] != "running" or after["mac"] != before["mac"] or after["region"] != regions[0]:
        raise Stop("the module does not come back with its new settings. It is not recorded: try again with --replace")
    for k in ("out", "repeats"):
        u.pop(k, None)
    u.update(site=folder.name, name=a.name, address=after["mac"], radio=after["version"], installed=a.today.isoformat(), **({"repeats": True} if a.repeats else {}))
    if model in NESTS:                                  # its token. The server reads this same file
        path = folder / "nests.json"
        tokens = json.loads(path.read_text()) if path.exists() else {}
        private_file(path, json.dumps({**tokens, a.name: secrets.token_urlsafe(24)}, indent=1) + "\n")
    store.save()
    print("  written, read back and recorded")
    if model in NESTS:
        print(f"  its token is in {folder / 'nests.json'}. Give that file to the server as ORONETA_NESTS. Load {nest_file(folder, a.name)} in the nest by USB, and do not send either by mail")
    if any(x["model"] == TOWER for x in store.of(folder)):
        files = write_confs(store, folder, a.ave, a.nest)
        if files:
            print(f"  configuration of {len(files)} drones and nests in {files[0].parent}" + ("" if a.ave and a.nest else ". Not checked: Ave or the Nest is not compiled (make -C firmware)") + ". Load it again in those that already had one")
    print("  Now: one signed message with a Centinela, cut the power, and another one. See hardware/PRODUCTION.md")


def conf(a, store):
    for f in write_confs(store, store.site(a.site), a.ave, a.nest):
        print(f)


def rekey(a, store):
    folder = store.site(a.site)
    lost = next((u for u in store.of(folder) if u["name"] == a.lost), None)
    if a.lost and not lost and not any(u.get("site") == folder.name and u.get("name") == a.lost for u in store.units):
        raise Stop(f"no unit is {a.lost}")
    r = Radio(a.arisr, a.port)
    me = r.info()["mac"]
    if lost and me == lost["address"]:
        raise Stop("connect the module of another unit: that is the lost one")
    if lost:                                            # out of the lists even if the radio part has to be repeated
        lost["out"] = a.today.isoformat()
        store.save()
        if lost["model"] in NESTS:                      # and its door is closed
            tokens = json.loads((folder / "nests.json").read_text())
            tokens.pop(lost["name"], None)
            private_file(folder / "nests.json", json.dumps(tokens, indent=1) + "\n")
            nest_file(folder, lost["name"]).unlink(missing_ok=True)
            print(f"Its token is out of {folder / 'nests.json'}. Give that file to the server again, today")
    here = store.of(folder)
    if me not in [u["address"] for u in here]:
        raise Stop("connect the module of a unit of this site")
    admin = dict(l.split() for l in (folder / "admin.txt").read_text().splitlines())
    two = lambda u: radios(u["model"]) == 2
    for net, layer in enumerate(("flock", "backbone")):
        if net and ((lost and not two(lost)) or not two(next(u for u in here if u["address"] == me))):
            print("backbone: " + ("the lost unit never had its key" if lost and not two(lost) else "THIS module is not in it. Repeat with that of a Centinela"))
            continue
        others = [u for u in here if u["address"] != me and (not net or two(u))]
        next_file = folder / f"{layer}.next"
        if not next_file.exists():                      # if it was cut, the same next key goes on
            private_file(next_file, secrets.token_hex(16) + "\n")
        modules = folder / "modules.txt"
        private_file(modules, "".join(f"{u['address']} {admin[u['address']]}\n" for u in others))
        try:
            r.run("rekey", str(modules), "--net", str(net), *(["--leave-out"] if a.leave_out else []), keys={"ARISR_NEXT_KEY": read_key(next_file)}, timeout=120 * (len(others) + 1))
        except Stop as e:
            raise Stop(f"{layer}: {e}\nThe key has NOT changed. Repeat it when all of them are on, or with --leave-out to go on without the silent ones") from None
        finally:
            modules.unlink()
        next_file.replace(folder / f"{layer}.key")
        print(f"{layer}: new key in {len(others) + 1} modules")
    if any(u["model"] == TOWER for u in here):
        write_confs(store, folder, a.ave, a.nest)
        print("Load the configuration again in every drone and nest: the lists have changed")


def show(a, store):
    for u in store.units:
        print(f"{u['model']:<10}{u['rev']}  {u['serial']}  " + (f"{u['name']:<10}{u['site']}  {u['address']}  radio {u['radio']}" + (f"  OUT since {u['out']}" if u.get("out") else "") if u.get("site") else "not installed"))


def rehearse(a, store):
    """Everything the same, against a pretend module, with other keys and in a folder that disappears"""
    import pretend
    with tempfile.TemporaryDirectory() as tmp, pretend.module(radios=2) as m:
        folder = pathlib.Path(tmp, "private")
        if store.folder.exists():
            shutil.copytree(store.folder, folder, ignore=shutil.ignore_patterns("*.key", "*.next", "admin.txt", "nests.json"))
        for s in folder.glob("*/site.json"):
            for layer in ("flock", "backbone"):
                private_file(s.parent / f"{layer}.key", secrets.token_hex(16) + "\n")
            names = [u["name"] for u in Store(folder).of(s.parent) if u["model"] in NESTS]
            if names:
                private_file(s.parent / "nests.json", json.dumps({n: secrets.token_urlsafe(24) for n in names}) + "\n")
        a.port, a.yes = m.port, True
        print("REHEARSAL with a pretend module. Nothing of this stays")
        copy = Store(folder)
        a.do(a, copy)
        u = next(x for x in copy.units if x.get("address") == m.mac_text)
        path = nest_file(folder / u["site"], u["name"])
        if path.exists():
            print("---- its configuration would be\n" + re.sub(r"(?m)^token = .*$", "token = (hidden)", path.read_text()).rstrip())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--private", type=pathlib.Path, default=HERE / "private", help=argparse.SUPPRESS)
    p.add_argument("--arisr", default=os.environ.get("ORONETA_ARISR", "arisr"), help="the command arisr of ARIS, if it is not in the PATH")
    p.add_argument("--ave", default=next((str(x) for x in [ROOT / "firmware/build/ave"] if x.exists()), None), help=argparse.SUPPRESS)
    p.add_argument("--nest", default=next((str(x) for x in [ROOT / "firmware/build/nest"] if x.exists()), None), help=argparse.SUPPRESS)
    p.set_defaults(today=datetime.date.today(), wait=0.5, dry_run=False)
    sub = p.add_subparsers(required=True, metavar="COMMAND")

    def command(name, do, text):
        c = sub.add_parser(name, help=text)
        c.set_defaults(do=do)
        return c
    c = command("serial", serial, "the next serial number of a model")
    c.add_argument("model"), c.add_argument("--rev", default="A")
    c = command("init", init, "a new site, with new keys")
    c.add_argument("file", help="the site, as spec/port-llevant.json"), c.add_argument("--no-fly", metavar="FILE", help="what `pnpm no-fly` prints")
    c.add_argument("--region", choices=REGIONS, help="instead of those of the site"), c.add_argument("--region-backbone", choices=REGIONS)
    c = command("unit", unit, "settings and keys for one module, by cable")
    c.add_argument("name", help="as in the site: mini-1, CN-01, NI-01 or NI-06/2"), c.add_argument("--serial", required=True), c.add_argument("--port"), c.add_argument("--site")
    c.add_argument("--antenna-dbi", type=int, default=0, choices=range(0, 13), metavar="0-12", help="gain of its antenna: the radio lowers its power by the same")
    c.add_argument("--repeats", action="store_true", help="it repeats orders for others, and they obey it. As few as possible")
    c.add_argument("--replace", action="store_true", help="also if the module already has a network"), c.add_argument("--yes", action="store_true")
    c.add_argument("--server", metavar="URL", help="only a nest, the first time: wss://NAME:PORT"), c.add_argument("--ca", metavar="FILE", help="the certificate of that server, if it is your own")
    c.add_argument("--dry-run", action="store_true", help="with a pretend module: changes nothing")
    c = command("conf", conf, "writes the configuration of every drone and nest again")
    c.add_argument("--site")
    c = command("rekey", rekey, "new keys for all, except the lost unit")
    c.add_argument("--lost", metavar="NAME"), c.add_argument("--port", required=True, help="the module of any other unit. If the lost one had two radios, that of a Centinela"), c.add_argument("--site"), c.add_argument("--leave-out", action="store_true")
    command("list", show, "every unit")
    a = p.parse_args(argv)
    if a.do is unit and not a.port and not a.dry_run:
        p.error("--port, or --dry-run")
    try:
        store = Store(a.private)
        (rehearse if a.dry_run else a.do)(a, store)
        return 0
    except Stop as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
