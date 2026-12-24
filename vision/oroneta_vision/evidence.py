"""One picture for each alert, with people hidden, deleted after some days. Off unless a folder is given."""
import json
import re
import time
from pathlib import Path

import cv2
import numpy as np

_OURS = re.compile(r"^\d+-[a-z_]+-\d+\.(jpg|json)$")


def hide(image, box, grow=0.15):
    """Mosaic of 6 cells at most: the detail is destroyed, not only smoothed."""
    h, w = image.shape[:2]
    gx, gy = (box[2] - box[0]) * grow, (box[3] - box[1]) * grow
    x1, y1 = max(0, int(box[0] - gx)), max(0, int(box[1] - gy))
    x2, y2 = min(w, int(np.ceil(box[2] + gx))), min(h, int(np.ceil(box[3] + gy)))
    if x2 <= x1 or y2 <= y1:
        return
    part = image[y1:y2, x1:x2]
    cells = max(1, round(6 * (x2 - x1) / max(x2 - x1, y2 - y1))), max(1, round(6 * (y2 - y1) / max(x2 - x1, y2 - y1)))
    image[y1:y2, x1:x2] = cv2.resize(cv2.resize(part, cells, interpolation=cv2.INTER_AREA), (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)


class Evidence:
    def __init__(self, folder, keep_days=7.0, hide_people=True):
        if keep_days <= 0:
            raise ValueError("keep_days must be above 0. To store nothing, do not give an evidence folder")
        self.folder, self.keep_days, self.hide_people = Path(folder), keep_days, hide_people
        self.folder.mkdir(parents=True, exist_ok=True)
        self._purged = 0.0
        self.purge()

    def save(self, record, view, people) -> str:
        """`people`: outlines of everyone detected in the frame, in camera axes."""
        image = view.image.copy()
        if self.hide_people:
            for rays in people:
                p = view.pixels(rays)
                if p is not None:
                    hide(image, (*p.min(0), *p.max(0)))
        name = f"{record['time']}-{record['class']}-{record['alertId']}"
        path = self.folder / f"{name}.jpg"
        if not cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 85]):
            raise OSError(f"cannot write {path}")
        (self.folder / f"{name}.json").write_text(json.dumps({**record, "peopleHidden": self.hide_people}), encoding="utf-8")
        self.purge()
        return str(path)

    def purge(self, now=None):
        """Deletes only files that this program wrote, by their age on disk. At most once a minute."""
        now = time.time() if now is None else now
        if abs(now - self._purged) < 60:
            return
        self._purged = now
        for f in self.folder.iterdir():
            if _OURS.match(f.name) and now - f.stat().st_mtime > self.keep_days * 86400:
                f.unlink()
