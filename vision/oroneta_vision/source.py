"""Frames from pictures, a video file or a live stream (RTSP, HTTP or a camera number)."""
import re
import threading
import time
from pathlib import Path

import cv2

PICTURES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def without_password(source: str) -> str:
    return re.sub(r"//[^/]*@", "//", source)


def is_live(source: str) -> bool:
    return "://" in source or source.isdigit()


def frames(source: str, fps: float, start: float | None = None):
    """Yields (Unix time, seconds since the start, frame), at `fps` frames per second at most."""
    if is_live(source):
        yield from _live(source, fps)
        return
    start = time.time() if start is None else start
    path = Path(source)
    if path.is_dir() or path.suffix.lower() in PICTURES:
        files = sorted(f for f in path.iterdir() if f.suffix.lower() in PICTURES) if path.is_dir() else [path]
        for i, f in enumerate(files):
            image = cv2.imread(str(f))
            if image is None:
                raise OSError(f"cannot read {f}")
            yield start + i / fps, i / fps, image
        return
    video = cv2.VideoCapture(str(path))
    if not video.isOpened():
        raise OSError(f"cannot open {source}")
    rate = video.get(cv2.CAP_PROP_FPS) or 25
    n, due = 0, 0.0
    try:
        while video.grab():
            at = n / rate
            n += 1
            if at + 1e-6 < due:
                continue
            due = max(due + 1 / fps, at)
            ok, image = video.retrieve()
            if ok:
                yield start + at, at, image
    finally:
        video.release()


def _taken(video, delay_s):
    """When the frame was taken, in time.monotonic(). A V4L2 camera says it. For the others, now less the usual delay."""
    now = time.monotonic()
    said = video.get(cv2.CAP_PROP_POS_MSEC) / 1000
    return said if 0 <= now - said < 1 else now - delay_s


def live(source, fps, delay_s=0.0, wait_s=10.0):
    """Yields (time.monotonic() when it was taken, frame). Always the newest frame: if detection is slow, frames are
    skipped and delay does not grow. It reconnects. `fps` is a function: the rate can change while it runs."""
    box, ready, stop = {}, threading.Condition(), threading.Event()

    def read():
        while not stop.is_set():
            video = cv2.VideoCapture(int(source) if source.isdigit() else source)
            while not stop.is_set():
                ok, image = video.read()
                if not ok:
                    break
                with ready:
                    box["frame"] = (_taken(video, delay_s), image)
                    ready.notify()
            video.release()
            stop.wait(1)

    threading.Thread(target=read, daemon=True).start()
    due = 0.0
    try:
        while True:
            with ready:
                if "frame" not in box and not ready.wait_for(lambda: "frame" in box, wait_s):
                    raise OSError(f"no picture from {without_password(source)} for {wait_s:.0f} s")
                at, image = box.pop("frame")
            if at < due:
                continue
            due = max(due + 1 / fps(), at)
            yield at, image
    finally:
        stop.set()


def _live(source, fps):
    begin, start = time.monotonic(), time.time()
    for at, image in live(source, lambda: fps):
        yield start + at - begin, at - begin, image
