"""Turns every approved dataset into one set of pictures and boxes, split so that the test is honest.

Rule: everything from one place goes to ONE part (train, val or test). A fixed camera has the same background every day,
so different days are not enough. Without a place, one whole day; without a day either, the whole dataset, only for training.
Then every picture is compared with those of the other parts, and near copies stop the work.
"""
import csv
import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

PARTS = {"train": 0.8, "val": 0.1, "test": 0.1}
PICTURES = {".jpg", ".jpeg", ".png"}
ALIKE = 24  # bits of 256 that may differ between two copies of the same picture


@dataclass
class Item:
    name: str
    read: object  # function that gives the picture
    boxes: list  # (class name, x1, y1, x2, y2), from 0 to 1
    source: str
    place: str = ""
    day: str = ""
    condition: str = "day"
    only: str = ""

    @property
    def group(self):
        return f"{self.source}/{self.place or self.day or 'all'}"

    @property
    def known(self):
        return bool(self.place or self.day)


def yolo_boxes(text, labels):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        v = line.split()
        if not v:
            continue
        if len(v) != 5 or v[0] not in labels:
            raise ValueError(f"line {n} is not a box of a known class: {line!r}")
        x, y, w, h = map(float, v[1:])
        box = [min(max(c, 0.0), 1.0) for c in (x - w / 2, y - h / 2, x + w / 2, y + h / 2)]
        if box[2] > box[0] and box[3] > box[1]:
            out.append((labels[v[0]], *box))
    return out


def files(folder):
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in PICTURES)


def reader(path):
    return lambda: cv2.imread(str(path))


def from_yolo(root, d):
    """images/NAME.jpg and labels/NAME.txt. A missing label file is an error: it is not the same as an empty one."""
    rule = re.compile(d["name_rule"]) if d.get("name_rule") else None
    for p in files(root / "images"):
        m = rule.fullmatch(p.stem) if rule else None
        if rule and not m:
            raise ValueError(f"{p.name} does not follow name_rule")
        where = m.groupdict() if m else {k: d.get(k, "") for k in ("place", "day")}
        label = root / "labels" / p.relative_to(root / "images").with_suffix(".txt")
        yield Item(p.stem, reader(p), yolo_boxes(label.read_text(), d["labels"]), d["id"], **where, only=d.get("only", ""))


def from_masks(root, d):
    """images/NAME.jpg and masks/NAME.png, not black where there is fire. Pieces that nearly touch are one box."""
    masks = {p.stem: p for p in files(root / "masks")}
    for p in files(root / "images"):
        mask = cv2.imread(str(masks[p.stem]), cv2.IMREAD_GRAYSCALE)
        h, w = mask.shape
        near = max(3, w // 100)
        _, _, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate((mask > 0).astype(np.uint8), np.ones((near, near), np.uint8)))
        boxes = [(d["labels"]["*"], x / w, y / h, (x + bw) / w, (y + bh) / h) for x, y, bw, bh, _ in stats[1:].tolist()]
        yield Item(p.stem, reader(p), boxes, d["id"], d.get("place", ""), d.get("day", ""), only=d.get("only", ""))


def from_empty(root, d):
    for p in files(root):
        yield Item(p.stem, reader(p), [], d["id"], d.get("place", ""), d.get("day", ""), only=d.get("only", ""))


def from_pyro(root, d):
    """Parquet files of Hugging Face, with the columns of the dataset card. It needs pyarrow."""
    import pyarrow.parquet as pq

    for p in sorted(root.rglob("*.parquet")):
        for batch in pq.ParquetFile(p).iter_batches(64):
            for r in batch.to_pylist():
                data = r["image"]["bytes"]
                yield Item(Path(r["image_name"]).stem, lambda data=data: cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR),
                           yolo_boxes(r["annotations"] or "", d["labels"]), d["id"], f"{r['partner']}-{r['camera']}", str(r["date"])[:10], only=d.get("only", ""))


FORMATS = {"yolo": from_yolo, "masks": from_masks, "empty": from_empty, "pyro": from_pyro}


def fingerprint(image) -> np.ndarray:
    """256 bits: is each point brighter than the one on its right? Survives resizing and new compression."""
    small = cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (17, 16), interpolation=cv2.INTER_AREA)
    return np.packbits(small[:, 1:] > small[:, :-1])


def split(groups: dict, fixed: dict) -> dict:
    """{group: number of pictures} -> {group: part}. Same input, same answer. `fixed`: groups whose part is already decided."""
    part, have, total = dict(fixed), Counter(), sum(groups.values())
    for g, p in fixed.items():
        have[p] += groups[g]
    # The largest first, each to the part that is furthest from its share.
    for g in sorted(set(groups) - set(fixed), key=lambda g: (-groups[g], hashlib.sha256(g.encode()).digest())):
        p = max(PARTS, key=lambda p: PARTS[p] - have[p] / total)
        part[g] = p
        have[p] += groups[g]
    return part


def copies(prints, parts, alike=ALIKE) -> list:
    """Pairs (i, j, bits) of nearly equal pictures in different parts."""
    bits, parts, out = np.ascontiguousarray(prints, np.uint8).view(np.uint64), np.array(parts), []
    for i in range(len(bits)):
        apart = np.bitwise_count(bits[i + 1:] ^ bits[i]).sum(1)
        out += [(i, int(i + 1 + j), int(apart[j])) for j in np.flatnonzero((apart <= alike) & (parts[i + 1:] != parts[i]))]
    return out


def prepare(data: Path, work: Path, config: dict, holdout=(), longest=1280) -> dict:
    """Writes work/{train,val,test}/ with pictures and boxes.json (COCO format), and work/origins.csv."""
    names, use = config["classes"], [d for d in config["datasets"] if d["approved"]]
    if not use:
        raise SystemExit("No dataset is approved in datasets.json. Read each licence page first.")
    counts, fixed = Counter(), {}
    for d in use:  # first only the groups
        if not (data / d["folder"]).is_dir():
            raise SystemExit(f"{d['name']} is approved but {data / d['folder']} does not exist")
        for item in FORMATS[d["format"]](data / d["folder"], d):
            counts[item.group] += 1
            if item.only or not item.known:
                fixed[item.group] = item.only or "train"
    for place in holdout:
        mine = [g for g in counts if g.split("/", 1)[1] == place]
        if not mine:
            raise SystemExit(f"The place {place}, kept for the test, has no pictures")
        fixed.update({g: "test" for g in mine})
    part = split(counts, fixed)

    out = {p: {"images": [], "annotations": [], "categories": [{"id": i, "name": n} for i, n in enumerate(names)]} for p in PARTS}
    prints, where, rows = [], [], []
    for p in PARTS:
        (work / p).mkdir(parents=True, exist_ok=True)
        for old in (work / p).glob("*.jpg"):
            old.unlink()
    for d in use:
        for item in FORMATS[d["format"]](data / d["folder"], d):
            image = item.read()
            if image is None:
                raise SystemExit(f"cannot read {item.source}/{item.name}")
            k = longest / max(image.shape[:2])
            if k < 1:
                image = cv2.resize(image, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            h, w = image.shape[:2]
            p, n = part[item.group], len(rows)
            file, boxes = f"{n:07d}.jpg", out[p]["annotations"]
            cv2.imwrite(str(work / p / file), image, [cv2.IMWRITE_JPEG_QUALITY, 92])
            out[p]["images"].append({"id": n, "file_name": file, "width": w, "height": h, "condition": item.condition, "group": item.group})
            for cls, x1, y1, x2, y2 in item.boxes:
                bw, bh = (x2 - x1) * w, (y2 - y1) * h
                boxes.append({"id": len(boxes) + 1, "image_id": n, "category_id": names.index(cls), "bbox": [x1 * w, y1 * h, bw, bh], "area": bw * bh, "iscrowd": 0})
            prints.append(fingerprint(image))
            where.append(p)
            rows.append([file, p, item.source, item.name, item.place, item.day, d["licence"], d["credit"], d["url"]])
    for p in PARTS:
        (work / p / "boxes.json").write_text(json.dumps(out[p]))
    with open(work / "origins.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["file", "part", "dataset", "original", "place", "day", "licence", "credit", "url"], *rows])
    found = copies(prints, where)
    (work / "copies.json").write_text(json.dumps([{"a": rows[i][:4], "b": rows[j][:4], "bits": b} for i, j, b in found], indent=1))
    summary = {"pictures": {p: where.count(p) for p in PARTS}, "groups": {p: sorted(g for g in part if part[g] == p) for p in PARTS},
               "boxes": {p: dict(Counter(names[a["category_id"]] for a in out[p]["annotations"])) for p in PARTS}, "copiesBetweenParts": len(found)}
    (work / "summary.json").write_text(json.dumps(summary, indent=1))
    if found:
        raise SystemExit(f"{len(found)} pairs of nearly equal pictures are in different parts: see {work / 'copies.json'}. Nothing is trained.")
    if empty := [p for p in PARTS if not out[p]["images"]]:
        raise SystemExit(f"No pictures for: {', '.join(empty)}. More places are needed.")
    return summary
