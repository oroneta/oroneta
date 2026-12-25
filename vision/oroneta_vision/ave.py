"""The talk with Ave, the on-board program: poses come in, alerts and a heartbeat go out. Lines of text.

    pose T_MS LAT LON ALT_M YAW PITCH ROLL ARMED      from Ave, 10 per second. T_MS is Ave's own clock
    alert CLASS CONFIDENCE LAT LON SENSOR ERROR_M     to Ave
    eyes STATE FPS TEMP_C                             to Ave, 1 per second

By a serial port of three wires when Ave is on its own board, or by UDP inside this computer. Nothing here can stop or
delay Ave. Not by USB: through it, this computer could feed, restart or reconfigure Ave.
"""
import math
import os
import select
import socket
import sys
import termios
import threading
import time
import tty

from .locate import Pose, PoseTrack

STATES = ("starting", "ready", "standby", "hot", "fault")


class Udp:
    def __init__(self, pose_port, alert_port):
        self.box = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.box.bind(("127.0.0.1", pose_port))
        self.out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.out.setblocking(False)
        self.out.connect(("127.0.0.1", alert_port))

    def read(self, wait_s):
        return self.box.recv(512).splitlines() if select.select([self.box], [], [], wait_s)[0] else []

    def write(self, text):
        self.out.send(text.encode())


class Serial:
    """The port can disappear and come back: Ave may restart."""

    def __init__(self, path, baud=115200):
        self.speed = getattr(termios, f"B{baud}")
        self.path, self.fd, self.rest, self.lock = path, None, b"", threading.Lock()

    def _open(self):
        if self.fd is None:
            fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            try:
                tty.setraw(fd)
                speed = termios.tcgetattr(fd)
                speed[4] = speed[5] = self.speed
                termios.tcsetattr(fd, termios.TCSANOW, speed)
            except (OSError, termios.error) as e:
                os.close(fd)
                raise OSError(f"{self.path} is not a serial port") from e
            self.fd, self.rest = fd, b""

    def _lost(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def read(self, wait_s):
        with self.lock:
            self._open()
            fd = self.fd
        try:
            if not select.select([fd], [], [], wait_s)[0]:
                return []
            data = os.read(fd, 4096)
            if not data:
                raise OSError(f"{self.path}: lost")
        except (OSError, ValueError) as e:
            with self.lock:
                self._lost()
            raise OSError(str(e)) from e
        *lines, self.rest = (self.rest + data).split(b"\n")
        self.rest = self.rest[-512:]
        return lines

    def write(self, text):
        with self.lock:
            self._open()
            os.write(self.fd, text.encode())  # what does not fit is lost: never wait


def parse(line):
    """(Ave's clock in ms, pose of the aircraft, armed), or None if it is something else, such as Ave's own log."""
    f = line.split()
    if len(f) != 9 or f[0] != b"pose":
        return None
    try:
        t, armed, v = int(f[1]), int(f[8]), [float(x) for x in f[2:8]]
    except ValueError:
        return None
    if not all(map(math.isfinite, v)) or not (0 <= t < 2**32 and abs(v[0]) <= 90 and abs(v[1]) <= 180 and armed in (0, 1)):
        return None
    return t, Pose(*v), bool(armed)


class Poses:
    """Recent poses, in the clock of this computer.

    Ave has its own clock. The line that travelled fastest in the last minute gives the difference between both,
    so a line that arrives late still gets the right time."""

    def __init__(self, keep_s=5.0, max_gap_s=0.3):
        self.keep_s, self.max_gap_s, self.lock = keep_s, max_gap_s, threading.Lock()
        self._clear()

    def _clear(self):
        self.rows, self.gaps, self.last, self.turns, self.armed, self.at_s = [], [], None, 0, None, -math.inf

    def add(self, t_ms, pose, armed, now):
        with self.lock:
            if self.last is not None:
                step = (t_ms - self.last + 2**31) % 2**32 - 2**31  # the clock of Ave goes round every 49 days
                if step < -1000 or now - self.at_s > 60:
                    self._clear()  # Ave has restarted
                elif step <= 0:
                    return
                elif t_ms < self.last:
                    self.turns += 1
            self.last, self.armed, self.at_s = t_ms, armed, now
            theirs = (t_ms + self.turns * 2**32) / 1000
            self.gaps = [(n, g) for n, g in self.gaps if now - n < 60] + [(now, now - theirs)]
            self.rows = [r for r in self.rows if theirs - r[0] < self.keep_s] + [(theirs, pose)]

    def at(self, moment) -> Pose | None:
        """Pose at a moment of time.monotonic(). None if there is none near: no alert is better than one in the wrong place."""
        with self.lock:
            if not self.rows:
                return None
            gap = min(g for _, g in self.gaps)
            rows = list(self.rows)
        return PoseTrack(rows, self.max_gap_s).at(moment - gap)

    def age(self, now):
        with self.lock:
            return now - self.at_s


class Ave:
    def __init__(self, wire):
        self.wire, self.poses, self._said = wire, Poses(), None
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        while True:
            try:
                for line in self.wire.read(1.0):
                    if row := parse(line):
                        self.poses.add(*row, time.monotonic())
            except OSError as e:
                self._say(e)
                time.sleep(1)

    def send(self, text):
        """Never waits and never fails: if Ave is not there, the line is lost."""
        try:
            self.wire.write(text)
            self._said = None
        except OSError as e:
            self._say(e)

    def _say(self, e):
        if self._said != str(e):  # once, not every second
            self._said = str(e)
            print(f"Ave does not answer: {e}", file=sys.stderr)
