"""Frame + pose -> detections -> tracks -> place -> gate -> ALERT."""
import math
from dataclasses import dataclass, field

from . import trino
from .detect import detect
from .gate import Candidate, Gate
from .geometry import equirect_views, flat_views
from .locate import Locator
from .track import Tracker

# Least score to follow an object. Below it, the box is thrown away.
FLOOR = {"person": 0.5, "vehicle": 0.5, "vessel": 0.5, "fire": 0.15, "smoke": 0.7}
HIDE_FLOOR = 0.2  # people are hidden in stored pictures from a much lower score


@dataclass
class Pipeline:
    models: list
    short_id: int
    floor: dict = field(default_factory=lambda: dict(FLOOR))
    equirect: bool = False
    hfov: float = 70.0
    grid: int = 1
    tracker: Tracker = field(default_factory=Tracker)
    locator: Locator = field(default_factory=Locator)
    gate: Gate = field(default_factory=Gate)
    evidence: object = None
    sensor: str = "camera"
    _last_id: int = 0

    def __post_init__(self):
        if self.equirect:
            self.sensor = "camera360"
        self.sees_people = any("person" in m.names.values() for m in self.models)
        if self.evidence and self.evidence.hide_people and not self.sees_people:
            raise ValueError("people cannot be hidden without a person detector, so no evidence can be stored")
        self.frames, self.no_pose, self.detections = 0, 0, []

    def step(self, frame, pose, t) -> list[dict]:
        """Alerts to send now, as records ready for JSON. `t` is Unix time. Without a pose nothing is sent.
        `pose` may be a function: it is asked after the detection, when the poses around the frame have arrived."""
        self.frames += 1
        views = equirect_views(frame) if self.equirect else flat_views(frame, self.hfov, self.grid)
        floor = dict(self.floor)
        if self.evidence and self.evidence.hide_people:
            floor["person"] = min(HIDE_FLOOR, floor.get("person", 1.0))
        seen = detect(self.models, views, floor)
        people = [d.rays for d in seen if d.cls == "person"]
        self.detections = [d for d in seen if d.cls in self.floor and d.score >= self.floor[d.cls]]
        pose = pose() if callable(pose) else pose
        if pose is None:
            self.no_pose += 1
            return []
        for track in self.tracker.update(self.detections, pose.matrix, t):
            place = self.locator.place(pose, track.last.ray, track.last.foot)
            self.gate.offer(Candidate(track.cls, self.tracker.confidence(track), place, t, track))
        return [self._record(c, people, t) for c in self.gate.release(t)]

    def _record(self, c, people, now):
        # The id starts from the clock and grows by one: with less than one alert per second it is
        # not repeated after a restart, and nothing has to be stored.
        self._last_id = max(self._last_id + 1, int(now)) & 0xFFFFFFFF
        lat, lon, score, at = round(c.place.lat * 1e7), round(c.place.lon * 1e7), round(c.score * 100), int(c.t)
        error = min(math.ceil(c.place.error_m), trino.DIRECTION_ONLY - 1) if c.place.grounded else trino.DIRECTION_ONLY
        data = trino.encode_alert(self.short_id, self._last_id, trino.CLASSES[c.cls], score, lat, lon, at, trino.SENSORS[self.sensor], error)
        record = {
            "type": trino.ALERT_TYPE, "hex": data.hex(), "shortId": self.short_id, "alertId": self._last_id, "class": c.cls,
            "confidence": score, "pos": [lat / 1e7, lon / 1e7], "time": at, "sensor": self.sensor,
            "errorM": round(c.place.error_m, 1), "rangeM": round(c.place.range_m, 1), "bearing": round(c.place.bearing, 1),
            "elevation": round(c.place.elevation, 1), "directionOnly": not c.place.grounded,
        }
        # The picture must be the one where `people` were searched. An alert that waited has lost it.
        if self.evidence and c.t == now:
            record["evidence"] = self.evidence.save(record, c.track.last.view, people)
        return record
