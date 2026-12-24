"""Preparation of the pictures and the judge. The training itself is proved with training/run.py --check."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "training")]
import evaluate  # noqa: E402
import prepare as pre  # noqa: E402

LIMITS = json.loads((ROOT / "training/accept.json").read_text())


def scene(seed, shift=0):
    small = np.random.default_rng(seed).integers(0, 255, (9, 12, 3), np.uint8)
    return np.roll(cv2.resize(small, (320, 240), interpolation=cv2.INTER_CUBIC), shift, 1)


def own(tmp_path, pictures):
    for d in ("images", "labels"):
        (tmp_path / "own" / d).mkdir(parents=True)
    for name, image in pictures:
        cv2.imwrite(str(tmp_path / f"own/images/{name}.jpg"), image)
        (tmp_path / f"own/labels/{name}.txt").write_text("0 0.5 0.5 0.2 0.4\n")
    config = json.loads((ROOT / "training/datasets.json").read_text())
    for d in config["datasets"]:
        d["approved"] = d["id"] == "own"
    return config


def test_a_place_is_never_in_two_parts(tmp_path):
    config = own(tmp_path, [(f"p{p}_2026-01-0{d}_day_{i}", scene(100 * p + 10 * d + i)) for p in range(10) for d in (1, 2) for i in range(2)])
    s = pre.prepare(tmp_path, tmp_path / "work", config, holdout=["p3"])
    assert s["pictures"] == {"train": 32, "val": 4, "test": 4} and s["groups"]["test"] == ["own/p3"]
    assert len({g for p in s["groups"].values() for g in p}) == sum(len(p) for p in s["groups"].values()) == 10
    data = json.loads((tmp_path / "work/train/boxes.json").read_text())
    assert data["annotations"][0]["bbox"] == pytest.approx([128, 72, 64, 96]) and data["images"][0]["condition"] == "day"
    assert len((tmp_path / "work/origins.csv").read_text().splitlines()) == 41


def test_frames_of_one_video_under_two_names_stop_the_work(tmp_path):
    """The mistake of the old model."""
    pictures = [(f"p{p}_2026-01-01_day_{i}", scene(1, shift=p)) for p in range(10) for i in range(1)]
    with pytest.raises(SystemExit, match="nearly equal"):
        pre.prepare(tmp_path, tmp_path / "work", own(tmp_path, pictures))


def test_a_copy_is_found_after_resizing_and_compressing():
    image = scene(5)
    again = cv2.imdecode(cv2.imencode(".jpg", cv2.resize(image, (200, 150)), [cv2.IMWRITE_JPEG_QUALITY, 40])[1], 1)
    prints = [pre.fingerprint(x) for x in (image, again, scene(6))]
    assert [(i, j) for i, j, _ in pre.copies(prints, ["train", "test", "test"])] == [(0, 1)]


def test_nothing_enters_without_approval(tmp_path):
    config = json.loads((ROOT / "training/datasets.json").read_text())
    assert not any(d["approved"] for d in config["datasets"])
    with pytest.raises(SystemExit, match="approved"):
        pre.prepare(tmp_path, tmp_path / "work", config)


def test_bad_labels_are_not_skipped():
    with pytest.raises(ValueError):
        pre.yolo_boxes("7 0.5 0.5 0.1 0.1", {"0": "fire"})


def clip(cls, condition="day", first=1.0, false=0, quiet=0.0):
    return {"class": cls, "condition": condition, "first_s": first, "false": false, "quiet_s": quiet}


def verdicts(clips, quiet=(0, 240)):
    return [r[3] for r in evaluate.judge(clips, quiet, LIMITS)]


def test_the_judge():
    good = [clip("fire")] * 40 + [clip("fire", "night")] * 40 + [clip("smoke")] * 40 + [clip(None, first=None, quiet=100 * 3600, false=4)]
    assert verdicts(good) == ["ok"] * 5
    assert verdicts(good[:-1] + [clip(None, first=None, quiet=100 * 3600, false=5)])[3] == "failed"  # 1.2 a day
    assert verdicts([clip("fire", first=11)] * 5 + good[5:])[0] == "failed"
    assert verdicts(good, (3, 240))[4] == "failed"
    assert set(verdicts([], (0, 0))) == {"not enough data"}
