"""A tiny set to prove the steps, made from the old fire photos and videos. One folder in each of the four formats.

Boxes of fire come from a rule about orange pixels, and those of smoke are guesses. Good enough to see that nothing breaks.
"""
import json
import shutil
from pathlib import Path

import cv2
import numpy as np


def flames(image) -> np.ndarray:
    b, g, r = (image[:, :, i].astype(int) for i in range(3))
    mask = ((r > 200) & (r - b > 90) & (r - g > 30)).astype(np.uint8)
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) * 255


def frames(path, many):
    video = cv2.VideoCapture(str(path))
    every, out = max(1, int(video.get(cv2.CAP_PROP_FRAME_COUNT)) // many), []
    n = 0
    while video.grab():
        if n % every == 0 and len(out) < many:
            out.append(video.retrieve()[1])
        n += 1
    if not out:
        raise SystemExit(f"cannot read {path}")
    return out


def make(media: Path, root: Path, classes):
    """Returns (settings, data folder, test folder). `media` is drone-module/util/fireDetectionAI."""
    shutil.rmtree(root, ignore_errors=True)
    for d in ("flame/images", "flame/masks", "own/images", "own/labels", "quiet", "pyro-sdis", "final/quiet"):
        (root / d).mkdir(parents=True)
    photo = lambda n: cv2.imread(str(media / f"img/t{n:03d}.jpg"))
    for i, f in enumerate(frames(media / "video/FireForest.mp4", 6)):
        cv2.imwrite(str(root / f"flame/images/f{i}.jpg"), f)
        cv2.imwrite(str(root / f"flame/masks/f{i}.png"), flames(f))
    own = [(f"clip_2024-01-01_day_{i}", f) for i, f in enumerate(frames(media / "video/FireForest2.mp4", 6))]
    own += [(f"photo{n}_2024-01-0{n + 1}_{'night' if n == 6 else 'day'}_0", photo(n)) for n in (0, 1, 5, 6)]
    for name, image in own:
        h, w = image.shape[:2]
        _, _, stats, _ = cv2.connectedComponentsWithStats(flames(image))
        boxes = [f"0 {(x + bw / 2) / w:.5f} {(y + bh / 2) / h:.5f} {bw / w:.5f} {bh / h:.5f}" for x, y, bw, bh, area in stats[1:] if area > w * h / 5000]
        cv2.imwrite(str(root / f"own/images/{name}.jpg"), image)
        (root / f"own/labels/{name}.txt").write_text("\n".join(boxes))
    for n in (7, 8):
        cv2.imwrite(str(root / f"quiet/t{n}.jpg"), photo(n))
        cv2.imwrite(str(root / f"final/quiet/t{n}.jpg"), photo(n))

    import pyarrow as pa
    import pyarrow.parquet as pq
    rows = [{"image": {"bytes": cv2.imencode(".jpg", photo(n))[1].tobytes(), "path": None}, "annotations": "0 0.5 0.5 0.9 0.9", "image_name": f"sdis_cam{n}_2024.jpg",
             "partner": "sdis", "camera": f"cam{n}", "date": "2024-05-01T10-00-00"} for n in (2, 3, 4)]
    pq.write_table(pa.Table.from_pylist(rows), root / "pyro-sdis/train-0.parquet")

    shutil.copy(media / "video/FireForest2.mp4", root / "final")
    (root / "final/clips.json").write_text(json.dumps([{"file": "FireForest2.mp4", "condition": "day", "class": "fire", "start_s": 0, "height_m": 40, "pitch": -35}]))
    config = json.loads((Path(__file__).parent / "datasets.json").read_text())
    for d in config["datasets"]:
        d["approved"] = True
    return config, root, root / "final"
