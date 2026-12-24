"""Decides if a model may be installed. The figures are in accept.json, written before training."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "tools")]
import cv2  # noqa: E402
import measure  # noqa: E402
from oroneta_vision import source  # noqa: E402
from oroneta_vision.locate import Pose  # noqa: E402
from oroneta_vision.pipeline import Pipeline  # noqa: E402


def thresholds(model, val: Path, precision: float) -> dict:
    """For each class, the lowest score that keeps this precision on the VALIDATION pictures. None if no score does."""
    found, _ = measure.ranked(model, measure.truth_coco(val / "boxes.json", model.names))
    out = {}
    for cls in model.names.values():
        rows, total = found.get(cls, (None, 0))
        good = [] if rows is None or not total or not len(rows) else [s for s, p in zip(rows[:, 0], measure.curve(rows, total)[0]) if p >= precision]
        out[cls] = round(float(min(good)), 3) if good else None
    return out


def clips(model, floor, folder: Path) -> list:
    """Runs the whole path on each clip of clips.json: [{"file","condition","class","start_s","height_m","pitch","hfov"}].
    A clip without "class" has no fire or smoke, and every alert in it is false."""
    out = []
    for c in json.loads((folder / "clips.json").read_text()):
        pipe = Pipeline([model], 1, dict(floor), hfov=c.get("hfov", 70))
        pose, seconds, first, false = Pose(0, 0, c.get("height_m", 8), 0, c.get("pitch", -10)), 0.0, None, 0
        for t, since, frame in source.frames(str(folder / c["file"]), 5, start=1_800_000_000):
            seconds = since
            for a in pipe.step(frame, pose, t):
                if c.get("class") == a["class"] and since >= c["start_s"]:
                    first = since - c["start_s"] if first is None else first
                elif not c.get("class") or since < c["start_s"]:
                    false += 1
        quiet = min(seconds, c["start_s"]) if c.get("class") else seconds
        out.append({**c, "first_s": first, "false": false, "quiet_s": quiet})
    return out


def judge(ran: list, quiet: tuple, limits: dict) -> list:
    """One row for each figure: (what, wanted, got, "ok" | "failed" | "not enough data")."""
    rows = []
    for e in limits["events"]:
        mine = [c for c in ran if c.get("class") == e["class"] and c["condition"] == e["condition"]]
        hits = sum(c["first_s"] is not None and c["first_s"] <= e["within_s"] for c in mine)
        got = hits / len(mine) if mine else 0
        rows.append((f"{e['class']}, {e['condition']}, found within {e['within_s']} s", f"{e['found']:.0%} of {e['least_events']} or more", f"{hits} of {len(mine)}",
                     "not enough data" if len(mine) < e["least_events"] else "ok" if got >= e["found"] else "failed"))
    f, hours = limits["false_alarms_per_day"], sum(c["quiet_s"] for c in ran) / 3600
    wrong = sum(c["false"] for c in ran)
    rows.append(("false alarms per camera and day", f"{f['most']:g} at most, on {f['least_hours']} h", f"{wrong} in {hours:.1f} h",
                 "not enough data" if hours < f["least_hours"] else "ok" if wrong / hours * 24 <= f["most"] else "failed"))
    q, (bad, total) = limits["quiet_pictures"], quiet
    rows.append(("alarms on ordinary pictures", f"{q['most_share']:.0%} at most, of {q['least_pictures']}", f"{bad} of {total}",
                 "not enough data" if total < q["least_pictures"] else "ok" if bad / total <= q["most_share"] else "failed"))
    return rows


def evaluate(model, work: Path, test: Path, limits: dict, instead=None) -> dict:
    """`test`: folder with clips.json and, in quiet/, ordinary pictures. None of it may have been used for training.
    `instead`: score for the classes without a good threshold, only to prove the steps. They count as failed all the same."""
    floor = thresholds(model, work / "val", limits["threshold_precision"])
    usable = {c: instead if t is None else t for c, t in floor.items() if t is not None or instead is not None}
    pictures = measure.boxes(model, measure.truth_coco(work / "test/boxes.json", model.names), usable)
    ran = clips(model, usable, test) if usable and (test / "clips.json").exists() else []
    ordinary = sorted((test / "quiet").glob("*.jpg"))
    bad = 0
    for p in ordinary if usable else []:
        labels, _, scores = model.raw(cv2.imread(str(p)), min(usable.values()))
        bad += any(s >= usable.get(model.names.get(int(c)), 2) for c, s in zip(labels, scores))
    rows = judge(ran, (bad, len(ordinary) if usable else 0), limits)
    rows += [(f"{c}: a threshold with {limits['threshold_precision']:.0%} precision", "one", "none", "failed") for c, t in floor.items() if t is None]
    return {"accepted": all(r[3] == "ok" for r in rows), "thresholds": floor, "figures": rows, "pictures": pictures, "clips": ran}
