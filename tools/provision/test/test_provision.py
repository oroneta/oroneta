#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""With the real `arisr` of ARIS against a pretend module. ARISR_PYTHON: where its python folder is (~/aris/lib-arisr-c/python). It is only read."""
import contextlib, datetime, io, json, os, pathlib, re, shutil, stat, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import pretend, provision

ROOT = HERE.parents[2]
ARISR = pathlib.Path(os.environ.get("ARISR_PYTHON", pathlib.Path.home() / "aris/lib-arisr-c/python"))
SITE = ROOT / "spec/port-llevant.json"
AVE = ROOT / "firmware/build/ave"
DAY = datetime.date(2026, 1, 5)
NO_FLY = "no_fly_version = 9\n" + "no_fly = 39.7450000, -0.1700000, 39.7450000, -0.1690000, 39.7460000, -0.1690000\n" * 3


def mac(n):
    return bytes([2, 0, 0, 0, 0, n])


@unittest.skipUnless((ARISR / "arisr/__init__.py").exists(), "arisr is not here: set ARISR_PYTHON")
class Provision(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name, "private")
        self.no_fly = pathlib.Path(self.tmp.name, "no-fly.txt")
        self.no_fly.write_text(NO_FLY)
        self.said = ""
        os.environ.update(PYTHONPATH=f"{HERE / 'shim'}:{ARISR}", PYTHONDONTWRITEBYTECODE="1")

    def tearDown(self):
        self.no_secret_was_said()
        self.tmp.cleanup()

    def run_(self, *args, ok=True):
        out = io.StringIO()
        real = provision.datetime.date
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                class Day(datetime.date):
                    today = classmethod(lambda c: c(2026, 1, 5))
                provision.datetime.date = Day
                code = provision.main(["--private", str(self.dir), "--arisr", f"{sys.executable} -m arisr", *(["--ave", str(AVE)] if AVE.exists() else []), *args])
            finally:
                provision.datetime.date = real
        self.said += out.getvalue()
        self.assertEqual(code, 0 if ok else 1, out.getvalue())
        return out.getvalue()

    def no_secret_was_said(self):
        for f in [*self.dir.rglob("*.key"), *self.dir.rglob("*.next")]:
            self.assertNotIn(f.read_text().strip(), self.said.lower())
        for f in self.dir.rglob("nests.json"):
            for token in json.loads(f.read_text()).values():
                self.assertNotIn(token, self.said)
        self.assertIsNone(re.search(r"[0-9a-f]{32}", self.said.lower()))

    def init(self):
        self.run_("init", str(SITE), "--no-fly", str(self.no_fly))
        return next(self.dir.glob("*/site.json")).parent

    def give(self, name, model, n, *extra, radios=2, **kw):
        s = re.search(r"S/N (\S+)", self.run_("serial", model)).group(1)
        with pretend.module(mac=mac(n), radios=radios) as m:
            self.run_("unit", name, "--serial", s, "--port", m.port, "--yes", *extra, **kw)
            return m, s

    def test_serials(self):
        for want, model in (("2602-0001", "QN060"), ("2602-0002", "QN060"), ("2602-0001", "QN100")):
            self.assertIn(f"S/N {want}\n", self.run_("serial", model))
        s = provision.Store(self.dir)
        self.assertEqual(s.next_serial("QN060", datetime.date(2027, 1, 1)), "2653-0003")       # the week belongs to the year before, and the count goes on
        s.units.append({"model": "QN060", "serial": "2701-9999"})
        with self.assertRaises(provision.Stop):
            s.next_serial("QN060", DAY)
        self.run_("serial", "QN051", ok=False)
        self.run_("serial", "QN060", "--rev", "a", ok=False)

    def test_keys_are_private(self):
        f = self.init()
        self.give("CN-01", "CENTINELA", 1)
        for p in self.dir.rglob("*"):
            self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o700 if p.is_dir() else 0o600, p)
        self.assertNotEqual((f / "flock.key").read_text(), (f / "backbone.key").read_text())
        self.assertFalse(any((f / "flock.key").read_text().strip() in p.read_text() for p in self.dir.rglob("*") if p.is_file() and p.name != "flock.key"))
        ignored = subprocess.run(["git", "check-ignore", "tools/provision/private/x/flock.key"], cwd=ROOT, capture_output=True)
        self.assertIn(ignored.returncode, (0, 128))
        self.assertIn("tools/provision/private", (ROOT / ".gitignore").read_text().split())
        (f / "flock.key").chmod(0o644)
        self.assertIn("can be read by others", self.give("CN-02", "CENTINELA", 2, ok=False) and self.said)
        self.run_("init", str(SITE), "--no-fly", str(self.no_fly), ok=False)                     # never writes over the keys of a site

    def test_units(self):
        f = self.init()
        key = lambda n: (f / n).read_text().strip()
        s = re.search(r"S/N (\S+)", self.run_("serial", "QN060")).group(1)
        with pretend.module(mac=mac(7), radios=2) as m:
            self.assertIn("Prepare them first", self.run_("unit", "mini-1", "--serial", s, "--port", m.port, "--yes", ok=False))
            self.assertEqual(m.saved, {})
        t, _ = self.give("CN-01", "CENTINELA", 1)
        self.assertEqual((t.key(0), t.key(1)), (key("flock.key"), key("backbone.key")))
        self.assertEqual((t.saved[2], t.saved[1], t.saved[4], t.saved[16], t.saved[17], t.saved[18], t.saved[19], t.saved[7]), (b"\0", b"\0", b"\0", b"\1", b"\0", b"\7", b"\7", b"\0\x3c"))
        self.assertNotIn(12, t.saved)                                                            # no frequency of its own
        with pretend.module(mac=mac(7), radios=2) as m:
            self.run_("unit", "mini-1", "--serial", s, "--port", m.port, "--yes")
            self.assertEqual((m.key(0), m.key(1), len(m.saved[15])), (key("flock.key"), key("backbone.key"), 16))
            self.assertEqual(m.saved[6], b"\x11")                                                 # 17 dBm: the firmware leaves the flock at its 14
            self.assertNotEqual(m.saved[15], t.saved[15])
            self.assertIn("already has a network", self.run_("unit", "mini-1", "--serial", s, "--port", m.port, "--yes", ok=False))
            self.run_("unit", "mini-1", "--serial", s, "--port", m.port, "--yes", "--replace")
        self.give("plus-1", "QN100", 9, "--repeats")
        n, _ = self.give("nano-1", "QN020", 11, radios=1)
        self.assertEqual((n.key(0), n.key(1), n.saved[6]), (key("flock.key"), "", b"\x0e"))          # one radio: it does not get the key of the backbone
        mini, plus, nano = ((f / "conf" / f"{n}.conf").read_text() for n in ("mini-1", "plus-1", "nano-1"))
        self.assertIn("tower = 02:00:00:00:00:01\nrepeater = 02:00:00:00:00:09\n", mini)
        self.assertIn("no_fly_version = 9", mini)
        self.assertEqual(mini.count("no_fly = "), 3)
        self.assertTrue("repeat_orders = no" in mini and "repeat_orders = yes" in plus and "repeater" not in plus)
        self.assertEqual(["two_radios = yes" in x for x in (mini, plus, nano)], [True, True, False])
        self.assertTrue("gnss = no" in nano and "start = " in nano and "no_fly" not in nano and "signals = 0" in nano)
        rows = json.loads((self.dir / "units.json").read_text())
        self.assertEqual(next(r for r in rows if r.get("name") == "mini-1"), {"serial": s, "model": "QN060", "rev": "A", "made": "2026-01-05", "site": f.name, "name": "mini-1", "address": "02:00:00:00:00:07", "radio": "2.4.2", "installed": "2026-01-05"})
        self.assertIn("mini-1", self.run_("list"))
        self.assertIn("is already", self.give("CN-02", "CENTINELA", 1, ok=False) and self.said)    # the same module twice

    def test_refuses(self):
        f = self.init()
        with pretend.module(radios=1) as m:
            s = re.search(r"S/N (\S+)", self.run_("serial", "CENTINELA")).group(1)
            self.assertIn("two radios", self.run_("unit", "CN-01", "--serial", s, "--port", m.port, "--yes", ok=False))
            self.assertIn("no CENTINELA has", self.run_("unit", "CN-01", "--serial", "2602-0044", "--port", m.port, "--yes", ok=False))
            self.assertIn("is not in the site", self.run_("unit", "CN-99", "--serial", s, "--port", m.port, "--yes", ok=False))
            self.assertEqual(m.saved, {})
        for old in ("2.4.1", "2.4.0", "2.3.9", "1.9.9"):
            with pretend.module(radios=2, version=old) as m:
                self.assertIn("2.4.2 or later", self.run_("unit", "CN-01", "--serial", s, "--port", m.port, "--yes", ok=False))
                self.assertEqual(m.saved, {})
        with pretend.module(mac=b"\x03\0\0\0\0\x07", radios=2) as m:
            self.assertIn("address of a group", self.run_("unit", "CN-01", "--serial", s, "--port", m.port, "--yes", ok=False))
            self.assertEqual(m.saved, {})
        with pretend.module(radios=2, version="2.10.0") as m:                           # a later one
            self.run_("unit", "CN-01", "--serial", s, "--port", m.port, "--yes")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            provision.main(["unit", "CN-01", "--serial", s, "--port", "x", "--freq-a", "868000000"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            provision.main(["init", str(SITE), "--region", "XX999"])
        self.no_fly.write_text(NO_FLY.rsplit("no_fly", 1)[0])
        shutil.rmtree(f)
        self.assertIn("no-fly zones and the file 2", self.run_("init", str(SITE), "--no-fly", str(self.no_fly), ok=False))
        self.assertIn("give that file", self.run_("init", str(SITE), ok=False))
        self.assertEqual(list(self.dir.rglob("*.key")), [])

    def test_landing_places(self):
        """Every drone lands where the server says. pads.json is what World.pad() gives for the port"""
        site, pads = json.loads(SITE.read_text()), json.loads((HERE / "pads.json").read_text())
        for d in site["drones"]:
            lat, lon = provision.landing(next(n for n in site["nests"] if n["id"] == d["nest"]), d["bay"])
            self.assertLess(abs(lat - pads[d["id"]][0]) * 111319 + abs(lon - pads[d["id"]][1]) * 85600, 0.3, d["id"])

    def test_heights_home(self):
        """Over the cranes (72 m), between two heights of the server, 18 m apart, never above the limit, and the same for Ave and for ArduPilot"""
        site = json.loads(SITE.read_text())
        self.assertEqual(provision.home_heights(site), [87, 105])
        used = [provision.home_height(site, d["id"]) for d in site["drones"] if d["model"] != "QN020"]
        self.assertLessEqual(max(map(used.count, used)), 8)
        pairs = [(d["nest"], h) for d, h in zip([d for d in site["drones"] if d["model"] != "QN020"], used)]
        crowded = {n for n, _ in pairs if [x for x, _ in pairs].count(n) > 2}                    # two of the same nest share it only if there are three
        few = [x for x in pairs if x[0] not in crowded]
        self.assertEqual(len(few), len(set(few)))
        self.assertEqual(crowded, {"NI-06", "NI-08"})
        site["maxAltM"] = 80
        with self.assertRaises(provision.Stop):
            provision.home_height(site, "micro-1")
        f = self.init()
        self.give("CN-01", "CENTINELA", 1)
        self.give("micro-2", "QN035", 7)
        self.give("nano-1", "QN020", 11, radios=1)
        read = lambda n: (f / "conf" / n).read_text()
        h = re.search(r"\nhome_altitude_m = (\d+)\n", read("micro-2.conf")).group(1)
        self.assertIn(f"\nRTL_ALT_M {h}\n", read("micro-2.parm"))
        self.assertIn("FENCE_ALT_MAX 120", read("micro-2.parm"))
        self.assertTrue("home_altitude" not in read("nano-1.conf") and "RTL_ALT_M 0\nRTL_CLIMB_MIN_M 0\n" in read("nano-1.parm"))

    def test_open_rings(self):
        """The Nano gets the script that stops its motors, its limits and its checksum. Nobody else does"""
        f = self.init()
        self.give("CN-01", "CENTINELA", 1)
        self.give("micro-2", "QN035", 7)
        self.assertFalse((f / "conf/rings.lua").exists())
        self.give("nano-1", "QN020", 11, radios=1)
        self.assertEqual((f / "conf/rings.lua").read_bytes(), provision.RINGS_LUA.read_bytes())
        text, p = (f / "conf/nano-1.parm").read_text(), dict(provision.rings_parm("QN020"))
        self.assertTrue(all(f"\n{k} {v}\n" in text for k, v in p.items()), text)
        self.assertIn("APM/scripts", text)
        self.assertEqual(p["SCR_LD_CHECKSUM"], p["SCR_RUN_CHECKSUM"])
        self.assertLess(p["SCR_LD_CHECKSUM"], 1 << 24)                                           # ArduPilot shows it as a float: exact only up to here
        self.assertTrue(2 * p["ATC_ANGLE_MAX"] <= p["SCR_USER1"] <= 45, p)                       # never a tilt that it is allowed to fly with
        self.assertNotIn("SCR_", (f / "conf/micro-2.parm").read_text())

    def test_battery_levels(self):
        """Low under the reserve of Ave, critical enough to come down, and what is written is what was calculated"""
        for code, m in provision.FLEET.items():
            for h in (10,) if code == "QN020" else (87, 105):
                x, full = provision.battery_levels(code, h), m["flight_min"] * 75
                self.assertTrue(x["critical"] < x["low"] < 25, (code, h, x))
                self.assertGreater(x["critical"] * full / 100, h / 1.5 + 20)
                # all of it, from the reach, against the wind: it lands with something left
                spent = h / 2.5 * 1.4 + x["reach_m"] / provision.home_speed(m) * provision.HOME_POWER[code] + h / 1.5 + 20
                self.assertLess(spent * 100 / full, x["low"])
                self.assertLessEqual(provision.home_speed(m) + m["wind_ms"], m["max_ms"])
            # what Ave counts for 100 m, in %, is never less than they cost against the wind limit
            self.assertGreaterEqual(100 / provision.return_speed(code) / (m["flight_min"] * 60), 100 / provision.home_speed(m) * provision.HOME_POWER[code] / (m["flight_min"] * 75))
        self.assertGreaterEqual(provision.battery_levels("QN035", 105)["reach_m"], provision.LEAST_REACH_M)
        site = json.loads(SITE.read_text())
        text = provision.copter_parm(site, next(d for d in site["drones"] if d["id"] == "mini-1"))
        self.assertTrue(all(f"\n{x}\n" in text for x in ("BATT_CAPACITY 4750", "BATT_LOW_MAH 1092", "BATT_FS_LOW_ACT 2", "BATT_FS_CRT_ACT 1", "FS_GCS_ENABLE 1", "MAV_GCS_SYSID 1", "RTL_SPEED_MS 10")), text)
        self.assertNotIn("MOT_", text)
        pro = provision.copter_parm(site, next(d for d in site["drones"] if d["model"] == "QN210"))
        self.assertTrue("\nMOT_BAT_CURR_MAX 60\nMOT_SPIN_MAX 0.95\n" in pro and "current sensor is calibrated" in pro, pro)
        cells = {"QN020": 3, "QN035": 4, "QN060": 6, "QN100": 6, "QN210": 12}                    # in series
        for code, mah in provision.CAPACITY_MAH.items():                                         # a lithium cell is 3.6 to 3.8 V
            volts = provision.FLEET[code]["battery_wh"] / mah * 950
            self.assertTrue(3.58 <= volts / cells[code] <= 3.83, (code, volts))

    def test_power_home(self):
        """HOME_POWER still agrees with the calculation of the hardware"""
        python = ROOT / "hardware/.venv/bin/python"
        if not python.exists():
            self.skipTest("the hardware tools are not installed")
        for code, x in json.loads(subprocess.run([python, HERE / "power.py"], capture_output=True, text=True, check=True).stdout).items():
            self.assertLess(abs(max(x, 1) / provision.HOME_POWER[code] - 1), 0.05, (code, x))

    def test_power(self):
        self.assertEqual([provision.power(r, g) for r, g in ((["EU868"], 0), (["EU868", "EU869"], 0), (["EU868", "EU869"], 5), (["KR920"], 0), (["US915"], 0), (["EU433"], 12))], [14, 17, 9, 10, 17, 2])

    def test_rekey(self):
        f = self.init()
        tower, _ = self.give("CN-01", "CENTINELA", 1)
        self.give("CN-02", "CENTINELA", 2)
        self.give("plus-1", "QN100", 9, "--repeats")
        self.give("mini-1", "QN060", 7)
        old = [(f / n).read_text() for n in ("flock.key", "backbone.key")]
        with pretend.module(mac=mac(1), radios=2, silent=("02:00:00:00:00:02",)) as m:
            m.saved = dict(tower.saved)
            self.assertIn("has NOT changed", self.run_("rekey", "--lost", "plus-1", "--port", m.port, ok=False))
            self.assertEqual((f / "flock.key").read_text(), old[0])
            self.assertFalse((f / "modules.txt").exists())
            m.silent, m.given = (), []
            self.run_("rekey", "--lost", "plus-1", "--port", m.port)                              # again: it is already out of the list
            self.assertEqual((m.key(0), m.key(1)), tuple((f / n).read_text().strip() for n in ("flock.key", "backbone.key")))
            admin = dict(l.split() for l in (f / "admin.txt").read_text().splitlines())
            self.assertEqual({(a, n) for a, k, n in m.given if k == admin.get(a)}, {("02:00:00:00:00:02", 0), ("02:00:00:00:00:07", 0), ("02:00:00:00:00:02", 1), ("02:00:00:00:00:07", 1)})
            self.assertNotIn("02:00:00:00:00:09", [a for a, _, _ in m.given])
        self.assertTrue(all((f / n).read_text() != o for n, o in zip(("flock.key", "backbone.key"), old)))
        self.assertNotIn("repeater", (f / "conf/mini-1.conf").read_text())
        self.assertIn("OUT", self.run_("list"))
        self.assertEqual(list(f.glob("*.next")), [])

    def test_nests(self):
        """A landing place: one radio, its own token, the drones that it can charge, and out of the server when it is lost"""
        f = self.init()
        tower, _ = self.give("CN-01", "CENTINELA", 1)
        s = re.search(r"S/N (\S+)", self.run_("serial", "NEST-S")).group(1)
        for name, why in (("NI-06", "not in the site"), ("NI-06/4", "not in the site"), ("NI-01", "no drone that a controller"), ("NI-06/2", "Prepare its drones first")):
            self.assertIn(why, self.run_("unit", name, "--serial", s, "--port", "x", ok=False))
        self.give("mini-1", "QN060", 8), self.give("plus-1", "QN100", 9), self.give("micro-1", "QN035", 6, radios=1)
        self.assertIn("where is the server?", self.run_("unit", "NI-06/2", "--serial", s, "--port", "x", ok=False))
        self.assertIn("could be read", self.run_("unit", "NI-06/2", "--serial", s, "--port", "x", "--server", "ws://a.example", ok=False))
        door = ("--server", "wss://centinela.example:8443")
        out = self.run_("unit", "NI-06/2", "--serial", s, "--dry-run", *door)
        self.assertTrue("REHEARSAL" in out and "token = (hidden)" in out)
        self.assertFalse((f / "nests.json").exists() or (f / "server.json").exists())
        m, _ = self.give("NI-06/2", "NEST-S", 20, *door, radios=1)
        self.assertEqual(m.key(0), (f / "flock.key").read_text().strip())
        self.give("NI-05", "NEST-M", 21, radios=1)                                   # the server is known now
        tokens = json.loads((f / "nests.json").read_text())
        self.assertEqual(sorted(tokens), ["NI-05", "NI-06/2"])
        self.assertTrue(len(set(tokens.values())) == 2 and all(len(t) >= 24 for t in tokens.values()))
        text = (f / "conf/NI-06-2.conf").read_text()
        self.assertTrue(all(l in text.splitlines() for l in ("name = NI-06/2", "size = S", "shell = yes", f"token = {tokens['NI-06/2']}", "server = wss://centinela.example:8443", "drone = 8, QN060, 02:00:00:00:00:08", "drone = 3, QN035, 02:00:00:00:00:06")), text)
        self.assertNotIn("QN100", text)
        self.assertIn("drone = 13, QN100, 02:00:00:00:00:09\n", (f / "conf/NI-05.conf").read_text())
        for p in (f / "nests.json", f / "server.json", f / "conf/NI-06-2.conf"):
            self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)
        with pretend.module(mac=mac(1), radios=2) as m:
            m.saved = dict(tower.saved)
            out = self.run_("rekey", "--lost", "NI-06/2", "--port", m.port)
            self.assertIn("never had its key", out)
            self.assertIn("02:00:00:00:00:15", [a for a, _, _ in m.given])            # the other nest gets the new key by radio
        self.assertEqual(sorted(json.loads((f / "nests.json").read_text())), ["NI-05"])
        self.assertFalse((f / "conf/NI-06-2.conf").exists())
        ca = pathlib.Path(self.tmp.name, "ca.pem")
        ca.write_text("-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n")
        self.give("NI-06/3", "NEST-S", 22, *door, "--ca", str(ca), radios=1)
        self.assertIn("ca = -----BEGIN CERTIFICATE-----\nca = AAAA\n", (f / "conf/NI-06-3.conf").read_text())

    def test_dry_run(self):
        self.init()
        self.give("CN-01", "CENTINELA", 1)
        s = re.search(r"S/N (\S+)", self.run_("serial", "QN060")).group(1)
        before = {p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}
        out = self.run_("unit", "mini-1", "--serial", s, "--dry-run")
        self.assertTrue("REHEARSAL" in out and "tower = 02:00:00:00:00:01" in out)
        self.assertEqual({p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}, before)

    @unittest.skipUnless(AVE.exists(), "Ave is not compiled")
    def test_nest_sensor(self):
        """A drone with the sensor that looks down takes the safe place and the heading of its nest. Without them it is not written. Only the Nano and the Micro look at their cells, and only the Micro rests"""
        self.no_fly.write_text((HERE / "no-fly-port.txt").read_text())
        f = self.init()
        self.give("CN-01", "CENTINELA", 1)
        site = json.loads(SITE.read_text())
        drone = next(d for d in site["drones"] if d["id"] == "mini-1")
        nest = next(n for n in site["nests"] if n["id"] == drone["nest"])
        drone["nestSensor"] = True
        nest.pop("safePlace", None), nest.pop("headingDeg", None)
        (f / "site.json").write_text(json.dumps(site))
        self.give("mini-1", "QN060", 7, ok=False)
        lat, lon = nest["pos"]
        nest.update(safePlace=[lat + 0.0001, lon], headingDeg=360)
        nano = next(d for d in site["drones"] if d["id"] == "nano-1")
        room = next(n for n in site["nests"] if n["id"] == nano["nest"])
        nano["nestSensor"] = True
        room["safePlace"] = [room["pos"][0] + 0.00005, room["pos"][1]]
        (f / "site.json").write_text(json.dumps(site))
        self.run_("conf")
        self.give("mini-2", "QN060", 8)
        self.give("micro-2", "QN035", 9)
        self.give("nano-1", "QN020", 11, radios=1)
        read = lambda name: (f / "conf" / name).read_text()
        self.assertIn(f"\nnest_target = yes\nsafe_place = {lat + 0.0001:.7f}, {lon:.7f}\nnest_heading = 0\nsensor_ahead_mm = 0\nsensor_right_mm = -78\n", read("mini-1.conf"))
        self.assertIn("\nPLND_ENABLED 1\nPLND_TYPE 1\nPLND_STRICT 0\nPLND_LAG 0.05\nPLND_CAM_POS_X 0\nPLND_CAM_POS_Y 0\n", read("mini-1.parm"))
        self.assertTrue("nest_target" not in read("mini-2.conf") and "PLND" not in read("mini-2.parm") and "hot_cells" not in read("mini-2.conf"))
        self.assertTrue(room["indoor"] and all(x in read("nano-1.conf") for x in ("\ngnss = no\n", "\nnest_target = yes\n", "\nsensor_ahead_mm = 27\nsensor_right_mm = 0\n")))
        self.assertIn("\nPLND_ENABLED 1\n", read("nano-1.parm"))
        self.assertIn("\nhot_cells_c = 40\n# On the ground it switches off what heats it\nrest_s = 45\n", read("micro-2.conf"))
        self.assertTrue("\nhot_cells_c = 40\n" in read("nano-1.conf") and "rest_s" not in read("nano-1.conf"))

    def test_every_drone_of_the_port_starts(self):
        """The configurations of the whole port, with the real no-fly zones of the server, are good for the real Ave"""
        self.no_fly.write_text((HERE / "no-fly-port.txt").read_text())
        f = self.init()
        self.give("CN-01", "CENTINELA", 1)
        site = json.loads(SITE.read_text())
        store = provision.Store(self.dir)
        for i, d in enumerate(site["drones"]):
            store.units.append({"serial": f"2602-{i + 500}", "model": d["model"], "rev": "A", "site": f.name, "name": d["id"], "address": mac(i + 20).hex(":"), "radio": "2.4.2"})
        store.save()
        self.assertEqual(len(self.run_("conf").splitlines()), len(site["drones"]))


if __name__ == "__main__":
    unittest.main()
