"""Everything but the real models is tested with a stand-in that sees red patches, so results are exact."""
import json
import math
import os
import socket
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oroneta_vision import source, trino  # noqa: E402
from oroneta_vision.detect import DFine, Yolov8, detect, nms  # noqa: E402
from oroneta_vision.evidence import Evidence  # noqa: E402
from oroneta_vision.link import Link, line  # noqa: E402
from oroneta_vision.gate import Candidate, Gate  # noqa: E402
from oroneta_vision.geometry import bearing_elevation, equirect_views, flat_views, rotation  # noqa: E402
from oroneta_vision.locate import Locator, Place, Pose, PoseTrack, distance_m  # noqa: E402
from oroneta_vision.pipeline import Pipeline  # noqa: E402
from oroneta_vision.track import Tracker  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VECTORS = json.loads((ROOT.parent / "spec/trino-vectors.json").read_text())
HERE = Pose(39.748, -0.17, 30, 0, -20)


class Red:
    """Finds red patches."""
    names = {0: "person"}

    def raw(self, image, floor):
        mask = ((image[:, :, 2] > 150) & (image[:, :, 1] < 90)).astype(np.uint8)
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        boxes = [(x, y, x + w, y + h) for x, y, w, h, area in stats[1:n] if area > 20]
        return np.zeros(len(boxes), int), np.array(boxes, float).reshape(-1, 4), np.full(len(boxes), 0.9)


def flat(*boxes, size=(360, 640)):
    image = np.full((*size, 3), 60, np.uint8)
    for x1, y1, x2, y2 in boxes:
        image[y1:y2, x1:x2] = (0, 0, 255)
    return image


def pano(*spots, radius=3.0, width=2048):
    """360 image with a red cap of `radius` degrees around each (yaw, elevation)."""
    lon = (np.arange(width) + 0.5) / width * 2 * np.pi - np.pi
    lat = np.pi / 2 - (np.arange(width // 2) + 0.5) / (width // 2) * np.pi
    lon, lat = np.meshgrid(lon, lat)
    rays = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), -np.sin(lat)], 2)
    image = np.full((width // 2, width, 3), 60, np.uint8)
    for yaw, elevation in spots:
        image[rays @ (rotation(yaw, elevation) @ [1, 0, 0]) > math.cos(math.radians(radius))] = (0, 0, 255)
    return image


# --- Trino

def alerts(kind):
    return [pytest.param(v, id=v["name"]) for v in VECTORS[kind] if v["msg"] == "alert"]


@pytest.mark.parametrize("v", alerts("good"))
def test_good_vectors(v):
    assert v["type"] == trino.ALERT_TYPE
    assert trino.decode_alert(bytes.fromhex(v["hex"])) == v["fields"]
    f = dict(v["fields"])
    assert trino.encode_alert(cls=f.pop("class"), **f).hex() == v["hex"]


@pytest.mark.parametrize("v", alerts("bad"))
def test_bad_vectors(v):
    with pytest.raises(ValueError):
        trino.decode_alert(bytes.fromhex(v["hex"]))


def test_there_are_vectors_of_both_kinds():
    assert alerts("good") and alerts("bad")


# --- geometry

@pytest.mark.parametrize("yaw,pitch,want", [(0, 0, (0, 0)), (90, 0, (90, 0)), (270, -30, (270, -30)), (10, 45, (10, 45))])
def test_camera_forward(yaw, pitch, want):
    assert bearing_elevation(rotation(yaw, pitch) @ [1, 0, 0]) == pytest.approx(want, abs=1e-6)


def test_right_and_low_in_the_picture_is_clockwise_and_down():
    view = flat_views(flat(), hfov=90)[0]
    bearing, elevation = bearing_elevation(rotation(100, 0) @ view.rays([(640, 180)])[0])
    assert (bearing, elevation) == pytest.approx((145, 0), abs=1e-6)
    assert bearing_elevation(view.rays([(320, 300)])[0])[1] < 0


def test_pixels_undo_rays():
    for view in flat_views(flat(), grid=2) + equirect_views(pano()):
        p = np.array([(10.0, 20.0), (200.0, 150.0)])
        assert view.pixels(view.rays(p)) == pytest.approx(p)


# Ahead, between tiles, across the seam at the back, low, and straight down.
@pytest.mark.parametrize("yaw,elevation", [(0, 0), (30, -5), (180, -10), (-179.5, -30), (100, -40), (36, -72), (0, -89)])
def test_360_gives_one_box_in_the_right_direction(yaw, elevation):
    found = detect([Red()], equirect_views(pano((yaw, elevation))), {"person": 0.5})
    assert len(found) == 1
    want = rotation(yaw, elevation) @ [1, 0, 0]
    assert math.degrees(math.acos(min(1, found[0].ray @ want))) < 1


def test_360_keeps_neighbours_apart():
    found = detect([Red()], equirect_views(pano((25, -5), (35, -5), (180, 0))), {"person": 0.5})
    assert len(found) == 3


def test_360_needs_the_whole_sphere():
    with pytest.raises(ValueError):
        equirect_views(flat())


def test_grid_joins_the_same_object():
    assert len(detect([Red()], flat_views(flat((300, 160, 340, 200)), grid=3), {"person": 0.5})) == 1


def test_nms():
    boxes = np.array([(0, 0, 10, 10), (1, 1, 11, 11), (50, 50, 60, 60)], float)
    assert nms(boxes, np.array([0.5, 0.9, 0.3]), 0.5) == [1, 2]


# --- place

def test_place_on_flat_ground():
    ray = rotation(0, -45) @ [1, 0, 0]
    p = Locator().place(Pose(39.748, -0.17, 50, yaw=90), ray, ray)
    assert p.grounded and p.range_m == pytest.approx(50) and p.bearing == pytest.approx(90)
    assert p.lat == pytest.approx(39.748) and (p.lon + 0.17) * 111320 * math.cos(math.radians(39.748)) == pytest.approx(50)


def test_error_grows_with_distance():
    e = [Locator().place(Pose(0, 0, 50), r, r).error_m for r in (rotation(0, -a) @ [1, 0, 0] for a in (80, 45, 20, 10))]
    assert e == sorted(e) and e[0] < 6 < 40 < e[-1]


def test_error_estimate_matches_random_trials():
    """The formula against 20000 random errors of the same size."""
    rng, height, angle = np.random.default_rng(3), 50, 30
    down = np.radians(angle + rng.normal(0, 2, 20000))
    along = (height + rng.normal(0, 3, 20000)) / np.tan(down) + rng.normal(0, 3 / math.sqrt(2), 20000)
    across = height / math.tan(math.radians(angle)) / math.cos(math.radians(angle)) * np.radians(rng.normal(0, 2, 20000)) + rng.normal(0, 3 / math.sqrt(2), 20000)
    real = math.sqrt(np.mean((along - height / math.tan(math.radians(angle))) ** 2 + across ** 2))
    ray = rotation(0, -angle) @ [1, 0, 0]
    assert Locator().place(Pose(0, 0, height), ray, ray).error_m == pytest.approx(real, rel=0.1)


@pytest.mark.parametrize("elevation", [5, 0, -0.5])
def test_above_the_horizon_only_the_direction_is_known(elevation):
    ray = rotation(0, elevation) @ [1, 0, 0]
    p = Locator(max_range=400).place(Pose(0, 0, 5), ray, ray)
    assert not p.grounded and p.range_m == 400


def test_poses_in_between_and_missing():
    track = PoseTrack([(0.0, Pose(0, 0, 10, 350)), (1.0, Pose(0, 0, 20, 10)), (30.0, Pose(0, 0, 0))])
    assert track.at(0.5).alt == 15 and track.at(0.5).yaw % 360 == pytest.approx(0)
    assert track.at(1.9).alt == 20
    assert track.at(10) is None and PoseTrack([]).at(0) is None


# --- time

def pipeline(**kw):
    return Pipeline([Red()], 7, {"person": 0.5}, **kw)


def run(p, pictures, fps=5, t0=1_790_000_000, pose=HERE):
    out = []
    for i, image in enumerate(pictures):
        out += p.step(image, pose(i) if callable(pose) else pose, t0 + i / fps)
    return out


SPOT = flat((300, 160, 320, 200))


def test_an_alert_needs_time():
    assert run(pipeline(), [SPOT] * 4 + [flat()] * 20) == []
    sent = run(pipeline(), [SPOT] * 30)
    assert len(sent) == 1
    fields = trino.decode_alert(bytes.fromhex(sent[0]["hex"]))
    assert fields["short_id"] == 7 and fields["class"] == 1 and fields["confidence"] == 90 and fields["sensor"] == 0
    assert fields["error_m"] == math.ceil(sent[0]["errorM"]) and not sent[0]["directionOnly"]
    assert [fields["lat_e7"] / 1e7, fields["lon_e7"] / 1e7] == sent[0]["pos"] and fields["time"] == sent[0]["time"]


def test_without_distance_the_bytes_say_so():
    sent = run(pipeline(), [SPOT] * 8, pose=Pose(39.748, -0.17, 30, 0, 10))
    assert sent[0]["directionOnly"] and trino.decode_alert(bytes.fromhex(sent[0]["hex"]))["error_m"] == trino.DIRECTION_ONLY


def test_the_line_for_the_radio_program():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        s.settimeout(2)
        record = run(pipeline(), [SPOT] * 8)[0]
        Link(s.getsockname()[1]).send(record)
        got = s.recv(200).decode()
    f = trino.decode_alert(bytes.fromhex(record["hex"]))
    word, cls, confidence, lat, lon, sensor, error = got.split()
    assert got == line(record) and (word, cls, confidence, sensor, error) == ("alert", "1", "90", "0", str(f["error_m"]))
    assert (round(float(lat) * 1e7), round(float(lon) * 1e7)) == (f["lat_e7"], f["lon_e7"])


def test_missed_frames_are_forgiven():
    assert len(run(pipeline(), [SPOT, SPOT, flat(), SPOT, SPOT, flat(), SPOT, SPOT])) == 1


def test_flashes_in_different_places_are_not_one_object():
    assert run(pipeline(), [flat((40 + 120 * (i % 5), 40 + 60 * (i % 4), 50 + 120 * (i % 5), 50 + 60 * (i % 4))) for i in range(40)]) == []


def test_the_track_survives_a_turn_of_the_camera():
    """The object stays in the world while the camera turns 4 degrees in each frame."""
    view = flat_views(flat())[0]
    pictures = []
    for i in range(10):
        x, y = view.pixels([rotation(20 - 4 * i) @ [1, 0, 0]])[0]
        pictures.append(flat((int(x) - 8, int(y) - 8, int(x) + 8, int(y) + 8)))
    p = pipeline()
    run(p, pictures, pose=lambda i: Pose(39.748, -0.17, 30, yaw=4 * i))
    assert len(p.tracker.tracks) == 1


def test_a_slow_computer_still_alerts():
    """A 360 image can take 3 s."""
    assert len(run(pipeline(), [SPOT] * 8, fps=1 / 3)) == 1


def test_a_long_gap_starts_again():
    p = pipeline()
    assert run(p, [SPOT] * 4) == [] and run(p, [SPOT] * 4, t0=1_790_000_060) == []


def test_no_pose_no_alert():
    p = pipeline()
    assert run(p, [SPOT] * 20, pose=lambda i: None) == [] and p.no_pose == 20


def test_ids_do_not_repeat_after_a_restart():
    a = run(pipeline(), [SPOT] * 10)[0]["alertId"]
    b = run(pipeline(), [SPOT] * 10, t0=1_790_000_060)[0]["alertId"]
    assert a != b


# --- gate

def candidate(cls="person", north=0.0, t=0.0, error=5):
    return Candidate(cls, 0.9, Place(39.748 + north / 111320, -0.17, error, 50, 0, -30, True), t)


def test_same_place_is_sent_once_until_the_time_passes():
    gate, sent = Gate(repeat_s=300), []
    for t in range(0, 400):
        gate.offer(candidate(t=t))
        sent += gate.release(t)
    assert [c.t for c in sent] == [0, 300]


def test_a_crowd_does_not_fill_the_radio():
    gate, sent = Gate(per_minute=6, burst=3), []
    for t in range(60):
        for k in range(50):
            gate.offer(candidate(north=200 * k, t=t))
        sent += gate.release(t)
    assert len(sent) <= 6 + 3


def test_fire_goes_first_even_when_the_burst_is_spent():
    gate = Gate()
    for k in range(20):
        gate.offer(candidate(north=200 * k))
    gate.release(0)
    gate.offer(candidate("fire", t=0.1))
    assert [c.cls for c in gate.release(0.1)] == ["fire"]


def test_what_waited_too_long_is_dropped():
    gate = Gate(per_minute=1, burst=2, stale_s=60)
    for k in range(10):
        gate.offer(candidate(north=200 * k))
    gate.release(0)
    gate.release(100)
    assert gate.count["stale"] == 9 and not gate.waiting


# --- privacy

def test_people_are_hidden_in_the_evidence(tmp_path):
    noise = np.random.default_rng(1).integers(0, 255, (40, 20, 3), np.uint8)
    noise[:, :, 2], noise[:, :, 1] = 255, noise[:, :, 1] // 4
    image = flat()
    image[160:200, 300:320] = noise
    p = pipeline(evidence=Evidence(tmp_path))
    sent = run(p, [image] * 8)
    stored = cv2.imread(sent[0]["evidence"])[160:200, 300:320]
    detail = lambda im: np.abs(np.diff(im[:, :, 0].astype(int), axis=0)).mean()
    assert detail(stored) < detail(noise) / 5
    assert (image[160:200, 300:320] == noise).all()  # the picture in memory is not touched


def test_no_evidence_when_people_cannot_be_hidden(tmp_path):
    fire = type("Fire", (Red,), {"names": {0: "fire"}})()
    with pytest.raises(ValueError):
        Pipeline([fire], 7, {"fire": 0.5}, evidence=Evidence(tmp_path))
    Pipeline([fire], 7, {"fire": 0.5}, evidence=Evidence(tmp_path, hide_people=False))


def test_old_evidence_is_deleted_and_other_files_are_not(tmp_path):
    old = time.time() - 8 * 86400
    for name in ("1790000000-person-5.jpg", "1790000000-person-5.json", "holiday.jpg"):
        (tmp_path / name).write_text("x")
        os.utime(tmp_path / name, (old, old))
    (tmp_path / "1790000001-person-6.jpg").write_text("x")
    Evidence(tmp_path, keep_days=7)
    assert sorted(f.name for f in tmp_path.iterdir()) == ["1790000001-person-6.jpg", "holiday.jpg"]


def test_passwords_are_not_shown():
    assert source.without_password("rtsp://user:p@ss@10.0.0.2/live") == "rtsp://10.0.0.2/live"


# --- real models, only if the files are there

@pytest.mark.parametrize("kind,file", [(DFine, "dfine_n_coco.onnx"), (Yolov8, "fireguard_v3.onnx")])
def test_models_load_and_match_their_record(kind, file):
    import hashlib
    path = ROOT / "models" / file
    if not path.exists():
        pytest.skip(f"{file} is not here: see MODELS.md")
    record = {m["file"]: m for m in json.loads((ROOT / "models/manifest.json").read_text())["models"]}[file]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
    labels, boxes, scores = kind(path).raw(flat(), 0.01)
    assert len(labels) == len(boxes) == len(scores) and boxes.shape[1] == 4
