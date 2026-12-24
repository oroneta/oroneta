"""Boxes on a picture, to check by eye."""
import cv2
import numpy as np

from .geometry import equirect_pixels, outline

COLOURS = {"person": (246, 92, 139), "vehicle": (200, 200, 200), "vessel": (212, 182, 6), "fire": (60, 60, 240), "smoke": (40, 170, 250)}  # BGR


def _dense(d):
    """More points on the outline: straight edges are curves in a 360 image."""
    ring = outline(d.box)
    ring = np.concatenate([np.linspace(a, b, 8, endpoint=False) for a, b in zip(ring, np.roll(ring, -1, 0))])
    return d.view.rays(ring)


def draw(frame, detections, views0=None, equirect=False):
    out = frame.copy()
    h, w = out.shape[:2]
    thick = max(1, round(min(h, w) / 350))
    for d in detections:
        colour = COLOURS.get(d.cls, (255, 255, 255))
        p = equirect_pixels(_dense(d), w, h) if equirect else views0.pixels(d.rays)
        q = np.roll(p, -1, 0)
        for a, b in zip(p, q):
            if abs(a[0] - b[0]) < w / 2:
                cv2.line(out, tuple(map(int, a)), tuple(map(int, b)), colour, thick, cv2.LINE_AA)
        text, size = f"{d.cls} {d.score:.0%}", min(h, w) / 900 + 0.2
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, thick)
        x, y = int(np.clip(p[:, 0].min(), 0, w - tw)), int(max(th + 4, p[:, 1].min() - 4))
        cv2.rectangle(out, (x, y - th - 3), (x + tw + 2, y + 4), (20, 16, 16), -1)
        cv2.putText(out, text, (x + 1, y), cv2.FONT_HERSHEY_SIMPLEX, size, colour, thick, cv2.LINE_AA)
    return out
