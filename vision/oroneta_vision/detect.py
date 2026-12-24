"""ONNX detectors. No torch and no code from the training tools: only onnxruntime, OpenCV and numpy."""
import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from .geometry import View, outline, overlap

COCO = {0: "person", 1: "vehicle", 2: "vehicle", 3: "vehicle", 5: "vehicle", 7: "vehicle", 8: "vessel"}
FIRE = {0: "fire", 2: "smoke"}  # 1 is "default": a normal scene. It is never an alert.


@dataclass
class Detection:
    cls: str
    score: float
    box: tuple  # pixels in its view
    view: View
    rays: np.ndarray  # outline, unit vectors in camera axes
    ray: np.ndarray  # centre
    foot: np.ndarray  # middle of the lower edge: where it touches the ground


def nms(boxes, scores, limit) -> list[int]:
    order, keep = np.argsort(-scores), []
    area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    while len(order):
        i, rest = order[0], order[1:]
        keep.append(int(i))
        side = np.minimum(boxes[i, 2:], boxes[rest, 2:]) - np.maximum(boxes[i, :2], boxes[rest, :2])
        inter = np.clip(side, 0, None).prod(1)
        order = rest[inter / (area[i] + area[rest] - inter + 1e-9) <= limit]
    return keep


def suppress(kinds, boxes, scores, limit) -> list[int]:
    """nms inside each kind of object."""
    return [int(i) for k in np.unique(kinds) for i in np.flatnonzero(kinds == k)[nms(boxes[kinds == k], scores[kinds == k], limit)]]


def session(path, threads=0):
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def letterbox(image, size, pad=114):
    """Fit in a square and keep the proportions. Returns the picture, the scale and the left and top margins."""
    h, w = image.shape[:2]
    k = min(size / h, size / w)
    nw, nh = round(w * k), round(h * k)
    left, top = (size - nw) // 2, (size - nh) // 2
    out = np.full((size, size, 3), pad, np.uint8)
    out[top:top + nh, left:left + nw] = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return out, k, left, top


class DFine:
    """D-FINE. Input stretched to 640x640, RGB, 0-1. It should need no suppression, but it does sometimes box
    a thing twice, for example as car and as truck. Both are `vehicle` here, so one of them is removed."""

    def __init__(self, path, threads=0, names=COCO):
        self.run, self.names = session(path, threads).run, names

    def raw(self, image, floor):
        h, w = image.shape[:2]
        x = cv2.cvtColor(cv2.resize(image, (640, 640), interpolation=cv2.INTER_LINEAR), cv2.COLOR_BGR2RGB)
        x = x.transpose(2, 0, 1)[None].astype(np.float32) / 255
        labels, boxes, scores = self.run(None, {"images": x, "orig_target_sizes": np.array([[w, h]], np.int64)})
        ok = scores[0] >= floor
        labels, boxes, scores = labels[0][ok], boxes[0][ok], scores[0][ok]
        kinds = np.array([self.names.get(int(n), str(n)) for n in labels])
        keep = suppress(kinds, boxes, scores, 0.7)
        return labels[keep], boxes[keep], scores[keep]


class Yolov8:
    """Output layout of the FireGuard weights: 4 numbers of the box and one score for each class."""

    def __init__(self, path, threads=0, names=FIRE, size=416):
        self.run, self.names, self.size = session(path, threads).run, names, size

    def raw(self, image, floor):
        x, k, left, top = letterbox(image, self.size)
        x = x[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
        out = self.run(None, {"images": x})[0][0].T
        labels, scores = out[:, 4:].argmax(1), out[:, 4:].max(1)
        ok = scores >= floor
        out, labels, scores = out[ok], labels[ok], scores[ok]
        boxes = np.concatenate([out[:, :2] - out[:, 2:4] / 2, out[:, :2] + out[:, 2:4] / 2], 1)
        boxes = (boxes - [left, top, left, top]) / k
        keep = suppress(labels, boxes, scores, 0.6)
        return labels[keep], boxes[keep], scores[keep]


def load_fire(folder, threads=0):
    """The fire and smoke model, its thresholds, and a warning or None.
    A model of our own is fire.onnx with fire.json beside it, both written by training/run.py. Until there is one, FireGuard."""
    folder = Path(folder)
    if (folder / "fire.json").exists():
        about = json.loads((folder / "fire.json").read_text(encoding="utf-8"))
        wanted = {i: n for i, n in enumerate(about["classes"]) if n in FIRE.values()}  # steam is only there to be told apart
        return DFine(folder / "fire.onnx", threads, wanted), about["thresholds"], None
    return Yolov8(folder / "fireguard_v3.onnx", threads), {}, "FireGuard weights are AGPL-3.0 and give many false alarms: demonstration only."


def detect(models, views, floor) -> list[Detection]:
    """Run every model on every view and join what is seen in more than one view. `floor`: least score, by class."""
    found = []
    for view in views:
        h, w = view.image.shape[:2]
        for model in models:
            wanted = [floor[n] for n in model.names.values() if n in floor]
            if not wanted:
                continue
            for label, box, score in zip(*model.raw(view.image, min(wanted))):
                cls = model.names.get(int(label))
                if cls not in floor or score < floor[cls]:
                    continue
                x1, y1, x2, y2 = np.clip(box, 0, [w, h, w, h])
                if x2 - x1 < 2 or y2 - y1 < 2:
                    continue
                middle = view.rays([((x1 + x2) / 2, (y1 + y2) / 2), ((x1 + x2) / 2, y2)])
                found.append(Detection(cls, float(score), (x1, y1, x2, y2), view, view.rays(outline((x1, y1, x2, y2))), *middle))
    return join_views(found) if len(views) > 1 else found


def join_views(found) -> list[Detection]:
    """Suppression across views. A piece cut by the border of its view gives way to the box that covers it."""
    keep = []
    # Whole objects first, then pieces: a piece never removes the whole object.
    for d in sorted(found, key=lambda d: (d.view.cuts(d.box), -d.score)):
        for k in keep:
            if k.cls != d.cls or k.view is d.view:
                continue
            union, small = overlap(k.ray, k.rays, d.rays)
            if union > 0.5 or (small > 0.7 and d.view.cuts(d.box)):
                k.score = max(k.score, d.score)
                break
        else:
            keep.append(d)
    return keep
