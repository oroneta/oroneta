"""The command radio is slow and shared, so an alert is sent once and few are sent per minute."""
from dataclasses import dataclass

from .locate import Place, distance_m

URGENT = ("fire", "smoke")
PRIORITY = {c: i for i, c in enumerate(("fire", "smoke", "person", "vessel", "vehicle"))}


@dataclass
class Candidate:
    cls: str
    score: float
    place: Place
    t: float
    track: object = None


class Gate:
    """Same class in the same place: silent for `repeat_s`. In total: `per_minute`, with short bursts.
    One place in the burst is kept for fire and smoke, so a crowd cannot delay them."""

    def __init__(self, per_minute=6, burst=3, repeat_s=300.0, same_place_m=25.0, stale_s=60.0):
        if burst < 2 or per_minute <= 0:
            raise ValueError("burst must be 2 or more, and per_minute above 0")
        self.rate, self.burst, self.repeat_s, self.same_place_m, self.stale_s = per_minute / 60, burst, repeat_s, same_place_m, stale_s
        self.tokens, self.clock = float(burst), None
        self.sent, self.waiting = [], []
        self.count = {"sent": 0, "repeated": 0, "stale": 0}

    def _same(self, a, b):
        near = max(self.same_place_m, min(a.place.error_m + b.place.error_m, 4 * self.same_place_m))
        return a.cls == b.cls and distance_m(a.place, b.place) <= near

    def offer(self, c: Candidate):
        if any(self._same(c, s) for s in self.sent if c.t - s.t < self.repeat_s):
            self.count["repeated"] += 1
            return
        for i, w in enumerate(self.waiting):
            if self._same(c, w):
                self.waiting[i] = c  # the newest look is the useful one
                return
        self.waiting.append(c)

    def release(self, t) -> list[Candidate]:
        if self.clock is not None:
            self.tokens = min(self.burst, self.tokens + max(0.0, t - self.clock) * self.rate)
        self.clock = t
        self.sent = [s for s in self.sent if t - s.t < self.repeat_s]
        fresh = [w for w in self.waiting if t - w.t <= self.stale_s]
        self.count["stale"] += len(self.waiting) - len(fresh)
        self.waiting = []
        out = []
        for c in sorted(fresh, key=lambda c: (PRIORITY.get(c.cls, 9), -c.score)):
            if self.tokens >= (1 if c.cls in URGENT else 2):
                self.tokens -= 1
                self.sent.append(c)
                out.append(c)
            else:
                self.waiting.append(c)
        self.count["sent"] += len(out)
        return out
