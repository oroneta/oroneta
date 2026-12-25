"""Where on the ground is what the camera sees. Flat ground at the height of the take-off point."""
import bisect
import json
import math
from dataclasses import dataclass

import numpy as np

from .geometry import bearing_elevation, rotation

METRES_PER_DEGREE = 111_320.0


@dataclass
class Pose:
    """Of the camera, not of the drone: `yaw`, `pitch` and `roll` already include the gimbal. Degrees and metres."""
    lat: float
    lon: float
    alt: float  # above the ground
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    mount: np.ndarray | None = None  # camera to aircraft, when the angles are those of the aircraft

    @property
    def matrix(self):
        turn = rotation(self.yaw, self.pitch, self.roll)
        return turn if self.mount is None else turn @ self.mount


class PoseTrack:
    """Poses with a time, one JSON object per line: {"t":0.0,"lat":..,"lon":..,"alt":..,"yaw":..,"pitch":..,"roll":..}"""

    def __init__(self, poses, max_gap_s=1.0):
        self.poses, self.max_gap_s = sorted(poses, key=lambda p: p[0]), max_gap_s
        self.times = [t for t, _ in self.poses]

    @classmethod
    def read(cls, path):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        return cls([(float(r.pop("t")), Pose(**r)) for r in rows])

    def at(self, t) -> Pose | None:
        """None when no pose is close enough in time: better no alert than one in the wrong place."""
        i = bisect.bisect(self.times, t)
        before, after = self.poses[i - 1] if i else None, self.poses[i] if i < len(self.poses) else None
        if before and after and after[0] - before[0] <= 2 * self.max_gap_s:
            k = (t - before[0]) / (after[0] - before[0])
            a, b = before[1], after[1]
            turn = lambda p, q: p + ((q - p + 180) % 360 - 180) * k
            mix = lambda p, q: p + (q - p) * k
            return Pose(mix(a.lat, b.lat), mix(a.lon, b.lon), mix(a.alt, b.alt), turn(a.yaw, b.yaw), turn(a.pitch, b.pitch), turn(a.roll, b.roll))
        near = min((p for p in (before, after) if p), key=lambda p: abs(p[0] - t), default=None)
        return near[1] if near and abs(near[0] - t) <= self.max_gap_s else None


@dataclass
class Place:
    lat: float
    lon: float
    error_m: float  # one sigma, from the assumed errors below. Slopes and buildings are not in it.
    range_m: float
    bearing: float
    elevation: float
    grounded: bool  # False: only the direction is known, and the point is at `max_range`


@dataclass
class Locator:
    """Assumed errors, one sigma. They are targets for the airframe: nobody has measured them yet."""
    max_range: float = 400.0
    angle_deg: float = 2.0
    height_m: float = 3.0
    position_m: float = 3.0

    def place(self, pose: Pose, ray, foot) -> Place:
        """`ray` and `foot` are unit vectors in camera axes."""
        turn = pose.matrix
        ray, foot = turn @ ray, turn @ foot
        # Seen from almost above, the middle of the box is closer to the truth than its lower edge.
        if bearing_elevation(ray)[1] < -60:
            foot = ray
        bearing, elevation = bearing_elevation(foot)
        down = math.radians(-elevation)
        range_m = pose.alt / math.tan(down) if down > 1e-3 else math.inf
        grounded = 0 <= range_m <= self.max_range and pose.alt > 0
        angle = math.radians(self.angle_deg)
        if grounded:
            slant = math.hypot(range_m, pose.alt)
            error = math.sqrt((slant / math.sin(down) * angle) ** 2 + (slant * angle) ** 2
                              + (self.height_m / math.tan(down)) ** 2 + self.position_m ** 2)
        else:
            range_m = error = self.max_range
        north, east = range_m * math.cos(math.radians(bearing)), range_m * math.sin(math.radians(bearing))
        return Place(pose.lat + north / METRES_PER_DEGREE,
                     pose.lon + east / (METRES_PER_DEGREE * math.cos(math.radians(pose.lat))),
                     error, range_m, bearing, elevation, grounded)


def distance_m(a, b) -> float:
    north = (a.lat - b.lat) * METRES_PER_DEGREE
    east = (a.lon - b.lon) * METRES_PER_DEGREE * math.cos(math.radians(a.lat))
    return math.hypot(north, east)
