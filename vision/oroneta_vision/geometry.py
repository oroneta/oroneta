"""Directions, camera views and overlap between boxes.

Camera axes: x forward, y right, z down. World axes: x north, y east, z down.
Every box becomes a small set of unit vectors, so boxes from different views of a 360 image can be compared.
"""
from dataclasses import dataclass, field
from functools import lru_cache

import cv2
import numpy as np


def rotation(yaw=0.0, pitch=0.0, roll=0.0) -> np.ndarray:
    """Camera to world. Degrees. Yaw clockwise from north, pitch up is positive, roll right side down is positive."""
    y, p, r = np.radians([yaw, pitch, roll])
    cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), np.cos(r), np.sin(r)
    return (np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
            @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
            @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]))


def bearing_elevation(ray) -> tuple[float, float]:
    x, y, z = ray
    return float(np.degrees(np.arctan2(y, x)) % 360), float(np.degrees(np.arcsin(np.clip(-z, -1, 1))))


@dataclass
class View:
    """A flat picture that looks in one direction: a normal camera, a crop of it, or a tile of a 360 image."""
    image: np.ndarray
    f: float
    cx: float
    cy: float
    turn: np.ndarray = field(default_factory=lambda: np.eye(3))  # view to camera

    def rays(self, points) -> np.ndarray:
        """Pixels (n,2) to unit vectors in camera axes."""
        p = np.asarray(points, float).reshape(-1, 2)
        v = np.stack([np.ones(len(p)), (p[:, 0] - self.cx) / self.f, (p[:, 1] - self.cy) / self.f], 1)
        return (v / np.linalg.norm(v, axis=1, keepdims=True)) @ self.turn.T

    def pixels(self, rays) -> np.ndarray | None:
        """Unit vectors in camera axes to pixels. None if any of them is behind or almost sideways."""
        v = np.asarray(rays, float) @ self.turn
        if (v[:, 0] < 0.05).any():
            return None
        return np.stack([v[:, 1] / v[:, 0] * self.f + self.cx, v[:, 2] / v[:, 0] * self.f + self.cy], 1)

    def cuts(self, box, margin=3) -> bool:
        """Does the box touch the border of the view? Then the object probably continues outside."""
        h, w = self.image.shape[:2]
        return box[0] < margin or box[1] < margin or box[2] > w - margin or box[3] > h - margin


def flat_views(frame, hfov=70.0, grid=1, overlap=0.2) -> list[View]:
    """The whole picture, plus grid x grid overlapping crops when grid > 1 (for small, distant objects)."""
    h, w = frame.shape[:2]
    f = w / 2 / np.tan(np.radians(hfov) / 2)
    views = [View(frame, f, w / 2, h / 2)]
    if grid > 1:
        cw, ch = (int(np.ceil(n / (grid - (grid - 1) * overlap))) for n in (w, h))
        for y in np.linspace(0, h - ch, grid).astype(int):
            for x in np.linspace(0, w - cw, grid).astype(int):
                views.append(View(frame[y:y + ch, x:x + cw], f, w / 2 - x, h / 2 - y))
    return views


# Ring at the horizon, ring looking down, and one straight down. The sky above 45 degrees is not searched.
TILES = tuple((yaw, 0) for yaw in range(0, 360, 60)) + tuple((yaw, -50) for yaw in range(0, 360, 72)) + ((0, -90),)


@lru_cache(maxsize=64)
def _tile_map(width, height, yaw, pitch, fov, size):
    f = size / 2 / np.tan(np.radians(fov) / 2)
    u, v = np.meshgrid(np.arange(size) + 0.5, np.arange(size) + 0.5)
    tile = View(np.empty((0, 0)), f, size / 2, size / 2, rotation(yaw, pitch))
    x, y, z = tile.rays(np.stack([u.ravel(), v.ravel()], 1)).T
    map_x = (np.arctan2(y, x) / (2 * np.pi) + 0.5) * width - 0.5
    map_y = (np.arcsin(np.clip(z, -1, 1)) / np.pi + 0.5) * height - 0.5
    return map_x.reshape(size, size).astype(np.float32), map_y.reshape(size, size).astype(np.float32), f, tile.turn


def equirect_views(frame, tiles=TILES, fov=90.0, size=640) -> list[View]:
    """Flat tiles of a 360 image in equirectangular projection: centre is camera forward, top is up."""
    h, w = frame.shape[:2]
    if abs(w / h - 2) > 0.02:
        raise ValueError(f"a full equirectangular image is twice as wide as high; this one is {w}x{h}")
    # Copy a few columns from the other side, so that the seam at the back is not visible.
    wrapped = np.concatenate([frame[:, -2:], frame, frame[:, :2]], 1)
    out = []
    for yaw, pitch in tiles:
        mx, my, f, turn = _tile_map(w, h, yaw, pitch, fov, size)
        img = cv2.remap(wrapped, mx + 2, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out.append(View(img, f, size / 2, size / 2, turn))
    return out


def equirect_pixels(rays, width, height) -> np.ndarray:
    x, y, z = np.asarray(rays, float).T
    return np.stack([(np.arctan2(y, x) / (2 * np.pi) + 0.5) * width, (np.arcsin(np.clip(z, -1, 1)) / np.pi + 0.5) * height], 1)


def outline(box) -> np.ndarray:
    """The four corners and the four middle points of a box, in order."""
    x1, y1, x2, y2 = box
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    return np.array([(x1, y1), (mx, y1), (x2, y1), (x2, my), (x2, y2), (mx, y2), (x1, y2), (x1, my)], float)


def overlap(centre, a, b) -> tuple[float, float]:
    """(intersection over union, intersection over the smaller) of two outlines given as unit vectors,
    measured on the plane that touches the sphere at `centre`. It also works at the poles and across the seam."""
    up = np.array([0, 0, -1.0]) if abs(centre[2]) < 0.9 else np.array([1.0, 0, 0])
    right = np.cross(centre, up)
    right /= np.linalg.norm(right)
    basis = np.stack([centre, right, np.cross(centre, right)], 1)
    rects = []
    for rays in (a, b):
        v = rays @ basis
        if (v[:, 0] < 0.05).any():
            return 0.0, 0.0
        p = v[:, 1:] / v[:, :1]
        rects.append((*p.min(0), *p.max(0)))
    (ax1, ay1, ax2, ay2), (bx1, by1, bx2, by2) = rects
    inter = max(0.0, min(ax2, bx2) - max(ax1, bx1)) * max(0.0, min(ay2, by2) - max(ay1, by1))
    sa, sb = (ax2 - ax1) * (ay2 - ay1), (bx2 - bx1) * (by2 - by1)
    return inter / max(sa + sb - inter, 1e-12), inter / max(min(sa, sb), 1e-12)
