"""python -m oroneta_vision SOURCE [options]. Alerts go to standard output, one JSON object per line."""
import argparse
import json
import sys
from pathlib import Path

import cv2

from . import draw, source
from .detect import DFine, load_fire
from .evidence import Evidence
from .gate import Gate
from .geometry import flat_views
from .link import Link
from .locate import Locator, Pose, PoseTrack
from .pipeline import FLOOR, Pipeline
from .track import Tracker

MODELS = Path(__file__).resolve().parent.parent / "models"


def parser():
    p = argparse.ArgumentParser("oroneta_vision", description="Find people, vehicles, vessels, fire and smoke, and write Trino alerts.")
    p.add_argument("source", help="picture, folder of pictures, video, rtsp:// or http:// address, or camera number")
    p.add_argument("--short-id", type=int, required=True, help="Trino short id of this drone or Centinela, 1-65534")
    p.add_argument("--send-to", type=int, metavar="PORT", help="UDP port on this computer where Ave or centinela.py takes alerts")
    p.add_argument("--classes", default=",".join(FLOOR), help="what to look for (default: %(default)s)")
    p.add_argument("--fire", action="store_true", help="look for fire and smoke too. Until we train our own model, with weights for demonstration only: see MODELS.md")
    p.add_argument("--360", dest="equirect", action="store_true", help="the picture is a full equirectangular 360 image")
    p.add_argument("--hfov", type=float, default=70, help="horizontal angle of a normal camera, degrees")
    p.add_argument("--grid", type=int, default=1, help="also search in N x N overlapping crops: finds smaller objects, N*N+1 times slower")
    p.add_argument("--fps", type=float, default=5, help="frames analysed per second, at most")
    p.add_argument("--threads", type=int, default=0, help="processor threads for each model; 0 lets onnxruntime choose")
    g = p.add_argument_group("pose of the camera")
    g.add_argument("--pose", help="file with one JSON pose per line; t in seconds since the start of the source")
    g.add_argument("--at", help="fixed camera: lat,lon,height_m,yaw[,pitch[,roll]]")
    g.add_argument("--max-range", type=float, default=400, help="farther than this, only the direction is trusted")
    g = p.add_argument_group("when to alert")
    g.add_argument("--need", type=int, default=5, help="frames with the object ...")
    g.add_argument("--window", type=int, default=8, help="... out of the last N")
    g.add_argument("--min-s", type=float, default=1.0, help="and seen during this many seconds")
    g.add_argument("--per-minute", type=float, default=6, help="alerts sent per minute, at most")
    g.add_argument("--repeat-s", type=float, default=300, help="silence for the same class in the same place")
    g = p.add_argument_group("what is stored")
    g.add_argument("--evidence", help="folder for one picture per alert. Without it nothing is stored")
    g.add_argument("--keep-days", type=float, default=7, help="evidence is deleted after this many days")
    g.add_argument("--show-people", action="store_true", help="do NOT hide people in the evidence")
    g.add_argument("--annotate", help="folder for every analysed frame with its boxes. For tests: people are visible")
    return p


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    classes = [c.strip() for c in a.classes.split(",") if c.strip()]
    if unknown := set(classes) - set(FLOOR):
        p.error(f"unknown class: {', '.join(sorted(unknown))}")
    if not 1 <= a.short_id <= 65534 or a.fps <= 0 or a.grid < 1 or not 0 < a.hfov < 170:
        p.error("--short-id, --fps, --grid or --hfov is out of range")
    if not a.fire and set(classes) & {"fire", "smoke"}:
        print("Fire and smoke are off: add --fire to use the demonstration weights.", file=sys.stderr)
        classes = [c for c in classes if c not in ("fire", "smoke")]
    if a.send_to is not None and not 1 <= a.send_to <= 65535:
        p.error("--send-to must be between 1 and 65535")
    if not classes:
        p.error("nothing to look for")
    poses = fixed = None
    if a.pose:
        poses = PoseTrack.read(a.pose)
    elif a.at:
        try:
            fixed = Pose(*map(float, a.at.split(",")))
        except (TypeError, ValueError):
            p.error("--at needs lat,lon,height_m,yaw[,pitch[,roll]]")
    else:
        print("No pose: detections only, no alerts.", file=sys.stderr)

    models, floors, store = [], {}, bool(a.evidence) and not a.show_people
    if store or set(classes) & {"person", "vehicle", "vessel"}:
        models.append(DFine(MODELS / "dfine_n_coco.onnx", a.threads))
    if a.fire and set(classes) & {"fire", "smoke"}:
        model, floors, warning = load_fire(MODELS, a.threads)
        models.append(model)
        if warning:
            print(warning, file=sys.stderr)
    pipe = Pipeline(models, a.short_id, {c: floors.get(c, FLOOR[c]) for c in classes}, a.equirect, a.hfov, a.grid,
                    Tracker(a.need, a.window, a.min_s), Locator(a.max_range), Gate(a.per_minute, repeat_s=a.repeat_s),
                    Evidence(a.evidence, a.keep_days, not a.show_people) if a.evidence else None)
    if a.annotate:
        Path(a.annotate).mkdir(parents=True, exist_ok=True)
    found, link = {}, Link(a.send_to) if a.send_to else None
    try:
        for t, since, frame in source.frames(a.source, a.fps):
            for record in pipe.step(frame, poses.at(since) if poses else fixed, t):
                print(json.dumps(record), flush=True)
                if link:
                    link.send(record)
            for d in pipe.detections:
                found[d.cls] = found.get(d.cls, 0) + 1
            if a.annotate:
                base = None if a.equirect else flat_views(frame, a.hfov)[0]
                cv2.imwrite(str(Path(a.annotate) / f"{pipe.frames:06d}.jpg"), draw.draw(frame, pipe.detections, base, a.equirect))
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError) as e:
        sys.exit(f"Error: {source.without_password(str(e))}")
    print(json.dumps({"frames": pipe.frames, "withoutPose": pipe.no_pose, "detections": found, "alerts": pipe.gate.count}), file=sys.stderr)


if __name__ == "__main__":
    main()
