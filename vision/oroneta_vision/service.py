"""The program that starts with the drone: python -m oroneta_vision.service --conf /etc/oroneta/vision.conf

Checks the models, the processor and the camera, waits for poses from Ave, and says ready. Then it looks while the
drone is armed, and rests in the nest. It keeps no picture and writes no place in its log.
Ave never waits for it. If it stops, Ave hears no `eyes` line and says that this drone does not see.
"""
import argparse
import os
import socket
import sys
import threading
import time
from pathlib import Path

import numpy as np

from . import source
from .ave import Ave, Serial, Udp
from .detect import FIRE, DFine
from .engine import ENGINES, EngineError
from .gate import Gate
from .geometry import rotation
from .link import line
from .locate import Locator, Pose
from .pipeline import FLOOR, Pipeline
from .release import ReleaseError, Store
from .selftest import answer, differs

STUCK_S = 5.0  # without a step of the main loop for longer, the heartbeat says fault. systemd restarts it later


def parser():
    p = argparse.ArgumentParser("oroneta_vision.service", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--conf", help="file with one `option = value` per line: the options below, with _ for -")
    p.add_argument("--short-id", type=int, required=True)
    p.add_argument("--camera", required=True, help="camera number, or rtsp:// or http:// address")
    p.add_argument("--camera-delay-ms", type=float, default=0, help="usual delay of a camera that does not say when it took each frame")
    p.add_argument("--hfov", type=float, default=70)
    p.add_argument("--equirect", choices=["yes", "no"], default="no", help="the camera gives a full 360 picture")
    p.add_argument("--mount", default="0,0,0", help="yaw,pitch,roll of the camera on the aircraft, degrees. Looking down is -90 of pitch")
    p.add_argument("--at", help="a Centinela: lat,lon,height_m,yaw,pitch,roll of its camera. It has no Ave and always looks")
    p.add_argument("--ave-serial", help="serial port with the board of Ave, for example /dev/ttyTHS1. Without it, UDP in this computer:")
    p.add_argument("--ave-baud", type=int, choices=[57600, 115200, 230400], default=115200)
    p.add_argument("--pose-port", type=int, default=7711)
    p.add_argument("--alerts-port", type=int, default=7710)
    p.add_argument("--engine", choices=["auto", *ENGINES], default="auto")
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--classes", default="person,vehicle,vessel")
    p.add_argument("--fps", type=float, default=5)
    p.add_argument("--slow-at-c", type=float, default=80, help="from here it looks less often")
    p.add_argument("--stop-at-c", type=float, default=92, help="from here it does not look until it is at --slow-at-c again")
    p.add_argument("--store", default="/var/lib/oroneta-vision")
    p.add_argument("--signers", default="/etc/oroneta/models.pub")
    p.add_argument("--thermal", default="/sys/class/thermal", help=argparse.SUPPRESS)
    return p


def options(argv):
    first, rest = argparse.ArgumentParser(add_help=False, allow_abbrev=False), []
    first.add_argument("--conf")
    conf, argv = first.parse_known_args(argv)
    if conf.conf:
        for n, row in enumerate(Path(conf.conf).read_text(encoding="utf-8").splitlines(), 1):
            if row := row.split("#")[0].strip():
                name, equals, value = (x.strip() for x in row.partition("="))
                if not equals:
                    raise ValueError(f"{conf.conf}:{n}: not understood")
                rest.append(f"--{name.replace('_', '-')}={value}")
    p = parser()
    a = p.parse_args(rest + argv)
    a.classes = [c.strip() for c in a.classes.split(",") if c.strip()]
    a.mount = [float(v) for v in a.mount.split(",")]
    a.at = Pose(*map(float, a.at.split(","))) if a.at else None
    if not 1 <= a.short_id <= 65534 or not 0 < a.fps <= 60 or not 0 < a.hfov < 170 or len(a.mount) != 3 or not a.classes or set(a.classes) - set(FLOOR) or a.slow_at_c >= a.stop_at_c:
        p.error("short_id, fps, hfov, mount, classes or temperatures out of range")
    return a


def temperature(folder) -> float | None:
    """The hottest sensor, in degrees. None if there are none."""
    found = []
    for f in Path(folder).glob("thermal_zone*/temp"):
        try:
            found.append(int(f.read_text()) / 1000)
        except (OSError, ValueError):  # Jetson has sensors of parts that are switched off
            pass
    found = [t for t in found if -40 < t < 150]
    return max(found, default=None)


class Pace:
    """Frames per second for a temperature: all of them, then fewer and fewer down to 1, then none until it cools."""

    def __init__(self, fps, slow, stop):
        self.fps, self.slow, self.stop, self.stopped = fps, slow, stop, False

    def rate(self, t) -> float:
        if t is None:
            return self.fps
        self.stopped = t >= self.stop or (self.stopped and t > self.slow)
        if self.stopped:
            return 0.0
        least = min(1.0, self.fps)
        return self.fps - (self.fps - least) * min(1.0, max(0.0, (t - self.slow) / (self.stop - self.slow)))


def notify(text):
    """Tells systemd. Without systemd, nothing."""
    if where := os.environ.get("NOTIFY_SOCKET"):
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            try:
                s.sendto(text.encode(), "\0" + where[1:] if where[0] == "@" else where)
            except OSError as e:
                print(f"systemd does not hear: {e}", file=sys.stderr)


class Heart:
    """Says to Ave every second how the camera is. It is another thread, so it also tells when the main one is stuck."""

    def __init__(self, ave, pace, thermal, quiet=False):
        self.ave, self.pace, self.thermal, self.quiet = ave, pace, thermal, quiet  # quiet: centinela.py takes only alerts
        self.state, self.fps, self.temp, self.step_at, self.patience = "starting", -1.0, None, time.monotonic(), STUCK_S
        self.rate = pace.rate(None)
        threading.Thread(target=self._run, daemon=True).start()

    def step(self, state=None, patience=STUCK_S):
        """The main loop is alive. `patience`: how long until its next step, at most."""
        if state and state != self.state:
            print(state, file=sys.stderr, flush=True)
        self.state, self.patience, self.step_at = state or self.state, patience, time.monotonic()
        notify("WATCHDOG=1")

    def said(self):
        state = self.state
        if time.monotonic() - self.step_at > self.patience:
            return "fault"
        if state == "ready" and self.temp is not None and self.temp >= self.pace.slow:
            return "hot"
        return state

    def _run(self):
        while True:
            self.temp = temperature(self.thermal)
            self.rate = self.pace.rate(self.temp)
            if self.quiet:
                time.sleep(1)
                continue
            fps = f"{self.fps:.1f}" if self.state == "ready" and self.fps >= 0 else "-1"
            self.ave.send(f"eyes {self.said()} {fps} {-1 if self.temp is None else round(self.temp)}\n")
            time.sleep(1)


def load(folder, manifest, engine, threads, cache):
    """Models, thresholds and names of their processors. An error if one does not see what it saw when it was packed."""
    models, floors = [], {}
    for m in manifest["models"]:
        names = {} if m["classes"] is None else {"names": {i: n for i, n in enumerate(m["classes"]) if n in FIRE.values()}}
        model = DFine(folder / m["file"], threads, on=engine, cache=cache, **names)
        if wrong := differs(answer(model), m["answer"]):
            raise EngineError(f"{m['file']} on {model.engine.name}: {wrong}")
        models.append(model)
        floors |= m["thresholds"]
    return models, floors


def camera_works(camera, delay_s):
    """Three pictures that are not all the same: a sensor always has some noise, and a stuck one repeats itself."""
    frames = []
    for _, image in source.live(camera, lambda: 10.0, delay_s):
        frames.append(image)
        if len(frames) == 3:
            break
    if all(np.array_equal(frames[0], f) for f in frames[1:]):
        raise OSError("the camera repeats the same picture")


def resting(ave):
    """In the nest, and Ave says so now. If Ave is silent it keeps looking."""
    return ave.poses.armed is False and ave.poses.age(time.monotonic()) < 3


def look(a, pipe, ave, heart, clock):
    """Until the drone is in its nest or something fails."""
    mount, before = rotation(*a.mount), None

    def pose(at):
        p = a.at or ave.poses.at(at)
        if p and not a.at:
            p.mount = mount
        return p

    for at, frame in source.live(a.camera, lambda: heart.rate or 1.0, a.camera_delay_ms / 1000):
        if resting(ave):
            return
        if not heart.rate:
            heart.fps = 0.0
            heart.step("fault")
            continue
        blind = pipe.no_pose
        for record in pipe.step(frame, lambda: pose(at), clock + at):
            ave.send(line(record))
        if before is not None and at > before:
            heart.fps = 1 / (at - before) if heart.fps <= 0 else 0.8 * heart.fps + 0.2 / (at - before)
        before = at
        heart.step("starting" if pipe.no_pose > blind else "ready")  # without a pose there are no alerts: it is not ready


def main(argv=None):
    try:
        a = options(argv)
    except (OSError, ValueError) as e:
        sys.exit(f"Error: {e}")
    ave = Ave(Serial(a.ave_serial, a.ave_baud) if a.ave_serial else Udp(a.pose_port, a.alerts_port))
    heart = Heart(ave, Pace(a.fps, a.slow_at_c, a.stop_at_c), a.thermal, bool(a.at))
    heart.step("starting", patience=900)  # TensorRT takes minutes the first time
    store = Store(a.store, a.signers)
    try:
        folder, manifest = store.start()
        cache = Path(a.store) / "cache" / f"{manifest['version']}-{a.engine}"
        cache.mkdir(parents=True, exist_ok=True)
        models, floors = load(folder, manifest, a.engine, a.threads, cache)
        missing = set(a.classes) - {n for m in models for n in m.names.values()}
        if missing:
            raise ReleaseError(f"no installed model finds {', '.join(sorted(missing))}")
    except Exception as e:  # any failure of a processor: systemd tries again, and a release on trial goes back
        heart.step("fault")
        time.sleep(1.5)  # so that Ave hears it
        sys.exit(f"Error: {e}")
    store.good()  # the camera is not the fault of a model
    print(f"models {manifest['version']} on {', '.join(m.engine.name for m in models)}", file=sys.stderr, flush=True)
    notify("READY=1")
    pipe = Pipeline(models, a.short_id, {c: floors.get(c, FLOOR[c]) for c in a.classes}, a.equirect == "yes", a.hfov, locator=Locator(), gate=Gate())
    clock = time.time() - time.monotonic()  # fixed: the time of the drone jumps when GNSS arrives
    checked = False
    while True:
        try:
            if checked and resting(ave):
                heart.fps = -1.0
                heart.step("standby")
                time.sleep(0.5)
                continue
            if not checked:
                heart.step(patience=15)
                camera_works(a.camera, a.camera_delay_ms / 1000)
                checked = True
                heart.step("starting")
                continue
            heart.step(patience=15)
            look(a, pipe, ave, heart, clock)
        except (OSError, ValueError) as e:
            print(source.without_password(str(e)), file=sys.stderr, flush=True)
            checked = False
            heart.step("fault")
            time.sleep(1)


if __name__ == "__main__":
    main()
