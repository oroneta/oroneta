"""Measure the models. Needs the runtime only.

    python tools/measure.py boxes  --model fire  --yolo DATASET/valid        labelled boxes, YOLO text format
    python tools/measure.py boxes  --model dfine --coco FOLDER/sub.json      labelled boxes, COCO format, pictures beside it
    python tools/measure.py alarms FOLDER --model fire                       pictures WITHOUT fire: how many give an alarm
    python tools/measure.py speed  --model dfine [--threads N]               milliseconds and memory
"""
import argparse
import json
import resource
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oroneta_vision.detect import COCO, FIRE, DFine, Yolov8  # noqa: E402
from oroneta_vision.pipeline import FLOOR  # noqa: E402

MODELS = Path(__file__).resolve().parent.parent / "models"


def load(name, threads=0, size=416):
    return DFine(MODELS / "dfine_n_coco.onnx", threads) if name == "dfine" else Yolov8(MODELS / "fireguard_v3.onnx", threads, size=size)


def truth_yolo(folder):
    for label in sorted((Path(folder) / "labels").glob("*.txt")):
        path = Path(folder) / "images" / (label.stem + ".jpg")
        h, w = cv2.imread(str(path)).shape[:2]
        boxes = []
        for line in label.read_text().split("\n"):
            v = line.split()
            if v and int(v[0]) in FIRE:
                p = np.array(v[1:], float)
                if len(p) == 4:
                    x1, y1, x2, y2 = p[0] - p[2] / 2, p[1] - p[3] / 2, p[0] + p[2] / 2, p[1] + p[3] / 2
                else:  # polygon
                    x1, y1, x2, y2 = p[::2].min(), p[1::2].min(), p[::2].max(), p[1::2].max()
                boxes.append((FIRE[int(v[0])], (x1 * w, y1 * h, x2 * w, y2 * h), False))
        yield path, boxes


def truth_coco(file, names=None):
    """`names`: class of each category, by its place in the list. Without it, the classes of COCO."""
    data = json.loads(Path(file).read_text())
    order = [c["id"] for c in sorted(data["categories"], key=lambda c: c["id"])]
    boxes = defaultdict(list)
    for a in data["annotations"]:
        cls = (names or COCO).get(order.index(a["category_id"]))
        if cls:
            x, y, w, h = a["bbox"]
            boxes[a["image_id"]].append((cls, (x, y, x + w, y + h), bool(a["iscrowd"])))
    for i in data["images"]:
        yield Path(file).parent / i["file_name"], boxes[i["id"]]


def iou(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    inter = max(0, w) * max(0, h)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-9)


def ranked(model, pictures):
    """Every box found, best first, with 1 if it is right (overlap of 50 % or more). {class: (rows, true boxes)}, pictures."""
    rows, total, images = defaultdict(list), defaultdict(int), 0
    for path, truth in pictures:
        images += 1
        found = sorted(((model.names.get(int(c)), b, s) for c, b, s in zip(*model.raw(cv2.imread(str(path)), 0.01))), key=lambda r: -r[2])
        used = set()
        for cls, _, crowd in truth:
            total[cls] += not crowd
        for cls, box, score in found:
            if cls is None:
                continue
            best = max(((iou(box, b), i) for i, (c, b, crowd) in enumerate(truth) if c == cls and not crowd and i not in used), default=(0, -1))
            if best[0] >= 0.5:
                used.add(best[1])
                rows[cls].append((score, 1))
            elif not any(crowd and c == cls and iou(box, b) > 0.1 for c, b, crowd in truth):
                rows[cls].append((score, 0))
    return {c: (np.array(sorted(rows[c], reverse=True), float).reshape(-1, 2), total[c]) for c in sorted(set(total) | set(rows))}, images


def curve(rows, total):
    hit = np.cumsum(rows[:, 1])
    return hit / np.arange(1, len(rows) + 1), hit / max(total, 1)


def boxes(model, pictures, floor=FLOOR):
    """AP at an overlap of 50 % (area under the envelope), precision and recall at the working threshold, and the curve."""
    found, images = ranked(model, pictures)
    out = {"images": images}
    for cls, (r, n) in found.items():
        precision, recall = curve(r, n)
        envelope = np.maximum.accumulate(precision[::-1])[::-1]
        at = lambda t: (k := int((r[:, 0] >= t).sum())) and [round(float(precision[k - 1]), 3), round(float(recall[k - 1]), 3)] or [None, 0.0]
        p, q = at(floor.get(cls, 0.5))
        out[cls] = {"boxes": n, "ap50": round(float(np.sum(np.diff(np.concatenate([[0], recall])) * envelope)), 3), "threshold": floor.get(cls, 0.5),
                    "precision": p, "recall": q, "curve": {str(t): at(t) for t in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)}}
    return out


def alarms(model, folder):
    files, out, worst = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")), defaultdict(int), []
    for f in files:
        labels, _, scores = model.raw(cv2.imread(str(f)), 0.1)
        top = {}
        for label, s in zip(labels, scores):
            cls = model.names.get(int(label))
            if cls:
                top[cls] = max(top.get(cls, 0), float(s))
        for cls, s in top.items():
            out[cls] += s >= FLOOR[cls]
            if s >= FLOOR[cls]:
                worst.append((round(s, 2), cls, f.name))
    return {"images": len(files), "imagesWithAlarm": len({w[2] for w in worst}), "byClass": dict(out), "worst": sorted(worst, reverse=True)[:12]}


def speed(model, runs=60):
    image = np.random.default_rng(1).integers(0, 255, (720, 1280, 3), np.uint8)
    for _ in range(5):
        model.raw(image, 0.3)
    ms = []
    for _ in range(runs):
        t = time.perf_counter()
        model.raw(image, 0.3)
        ms.append((time.perf_counter() - t) * 1000)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 if sys.platform == "darwin" else 1 / 1024)
    return {"p50Ms": round(float(np.median(ms)), 1), "p95Ms": round(float(np.percentile(ms, 95)), 1), "peakMemoryMB": round(peak / 1e6)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["boxes", "alarms", "speed"])
    p.add_argument("folder", nargs="?")
    p.add_argument("--model", choices=["dfine", "fire"], required=True)
    p.add_argument("--yolo")
    p.add_argument("--coco")
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--size", type=int, default=416, help="input side of the fire model")
    a = p.parse_args()
    m = load(a.model, a.threads, a.size)
    print(json.dumps(boxes(m, truth_yolo(a.yolo) if a.yolo else truth_coco(a.coco)) if a.what == "boxes"
                     else alarms(m, a.folder) if a.what == "alarms" else speed(m), indent=1))
