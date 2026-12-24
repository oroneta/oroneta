"""Follow each object for some frames, so that one bad frame never makes an alert. It follows boxes, not identities."""
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from .geometry import overlap

SHAPELESS = {"fire", "smoke"}  # they change size and shape from one frame to the next


@dataclass
class Track:
    id: int
    cls: str
    ray: np.ndarray  # world axes
    rays: np.ndarray
    last: object
    seen_at: float
    history: deque = field(default_factory=deque)  # (time, score or None if missed)

    def size(self):
        return float(np.arccos(np.clip(self.rays @ self.ray, -1, 1)).max())


class Tracker:
    """A track is confirmed after `need` hits in its last `window` frames, during `min_s` seconds or more.
    It is forgotten after `forget_s` seconds and 3 frames without a hit (a slow computer may need more than
    `forget_s` for one frame), and always after `LONGEST_GAP_S`."""

    LONGEST_GAP_S = 15.0

    def __init__(self, need=5, window=8, min_s=1.0, forget_s=2.0):
        if not 1 <= need <= window:
            raise ValueError("need must be between 1 and window")
        self.need, self.window, self.min_s, self.forget_s = need, window, min_s, forget_s
        self.tracks, self._next = [], 1

    def update(self, detections, turn, t) -> list[Track]:
        """`turn`: camera to world. Working in world directions, a turn of the camera does not break the track."""
        self.tracks = [k for k in self.tracks if self._alive(k, t)]
        rays = [(d.rays @ turn.T, turn @ d.ray) for d in detections]
        pairs = []
        for i, d in enumerate(detections):
            for track in self.tracks:
                if track.cls != d.cls:
                    continue
                union, _ = overlap(track.ray, track.rays, rays[i][0])
                apart = float(np.arccos(np.clip(track.ray @ rays[i][1], -1, 1)))
                reach = max(np.radians(1), track.size() * (1.0 if d.cls in SHAPELESS else 0.6))
                if union > 0.2 or apart < reach:
                    pairs.append((union - apart / reach, i, track))
        used_d, used_t = set(), set()
        for _, i, track in sorted(pairs, key=lambda p: -p[0]):
            if i in used_d or track.id in used_t:
                continue
            used_d.add(i)
            used_t.add(track.id)
            track.rays, track.ray = rays[i]
            track.last, track.seen_at = detections[i], t
            track.history.append((t, detections[i].score))
        for track in self.tracks:
            if track.id not in used_t:
                track.history.append((t, None))
        for i, d in enumerate(detections):
            if i not in used_d:
                self.tracks.append(Track(self._next, d.cls, rays[i][1], rays[i][0], d, t, deque([(t, d.score)], self.window)))
                self._next += 1
        return [k for k in self.tracks if k.seen_at == t and self._confirmed(k)]

    def _alive(self, track, t):
        age = t - track.seen_at
        missed = [score for _, score in list(track.history)[-3:]].count(None) == 3
        return 0 <= age <= self.LONGEST_GAP_S and not (age > self.forget_s and missed)

    def _confirmed(self, track):
        hits = [at for at, score in track.history if score is not None]
        return len(hits) >= self.need and hits[-1] - hits[0] >= self.min_s

    @staticmethod
    def confidence(track) -> float:
        """Mean score of the hits. It is the opinion of the model, not a probability."""
        return float(np.mean([s for _, s in track.history if s is not None]))
