"""What starts with the drone. The service runs whole, as a program, with a pretend Ave, camera, sensor and systemd."""
import http.server
import json
import math
import os
import pty
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oroneta_vision import engine, source  # noqa: E402
from oroneta_vision.ave import Ave, Poses, Serial, Udp, parse  # noqa: E402
from oroneta_vision.detect import DFine  # noqa: E402
from oroneta_vision.locate import METRES_PER_DEGREE, Pose  # noqa: E402
from oroneta_vision.geometry import rotation  # noqa: E402
from oroneta_vision.release import MANIFEST, SIGNATURE, WHAT, ReleaseError, Store, pack, sha256  # noqa: E402
from oroneta_vision.selftest import answer, differs, drawing  # noqa: E402
from oroneta_vision.service import Heart, Pace, load, options, temperature  # noqa: E402

VISION = Path(__file__).resolve().parent.parent
MODEL = VISION / "models/dfine_n_coco.onnx"


# --- Processors
class Session:
    """An ONNX Runtime whose drivers do not load: it goes to the CPU in silence."""

    def __init__(self, *a, **k):
        pass

    def get_providers(self):
        return ["CPUExecutionProvider"]


def test_a_processor_that_does_not_start_is_an_error_not_a_silent_cpu(monkeypatch):
    monkeypatch.setattr(engine.ort, "get_available_providers", lambda: ["TensorrtExecutionProvider", "CPUExecutionProvider"])
    monkeypatch.setattr(engine.ort, "InferenceSession", Session)
    with pytest.raises(engine.EngineError, match="went to CPU"):
        engine.load("x.onnx", "tensorrt")
    assert engine.load("x.onnx", "auto").name == "cpu"


@pytest.mark.parametrize("name", ["hailo", "rockchip", "cuda"])
def test_what_is_not_here_says_so(name):
    with pytest.raises(engine.EngineError):
        engine.load(MODEL, name)


def test_a_pretend_processor_needs_one_function(monkeypatch):
    class Pretend:
        name = "pretend"

        def run(self, inputs):
            assert inputs["images"].shape == (1, 3, 640, 640)
            return np.array([[8]]), np.array([[[10, 20, 110, 90.0]]]), np.array([[0.9]])

    monkeypatch.setitem(engine.ENGINES, "pretend", lambda path, threads, cache: Pretend())
    labels, boxes, scores = DFine("none", on="pretend").raw(drawing(), 0.5)
    assert labels[0] == 8 and boxes[0][2] == 110


# --- Poses
def test_lines_of_ave():
    t, pose, armed = parse(b"pose 1234567 39.4512345 -0.3201234 30.2 91.5 -3.1 0.4 1")
    assert (t, pose.lat, pose.alt, pose.yaw, armed) == (1234567, 39.4512345, 30.2, 91.5, True)
    for bad in (b"", b"ave: hello", b"pose 1 2 3", b"pose 1 nan 0 1 1 1 1 1", b"pose 1 95 0 1 1 1 1 1", b"pose -1 1 0 1 1 1 1 1", b"pose 1 1 0 1 1 1 1 2", b"\xff pose"):
        assert parse(bad) is None


def test_the_time_is_that_of_the_frame_in_another_clock():
    """Ave's clock is 1000 s ahead and goes round in the middle. Lines take 5 to 80 ms to arrive."""
    poses, start = Poses(), 2**32 - 2000
    for i in range(60):
        taken = 50 + i / 10
        poses.add((start + i * 100) % 2**32, Pose(10 + i, 0, 30), True, taken + (0.005 if i % 7 == 0 else 0.08))
    assert poses.at(50 + 5.55).lat == pytest.approx(10 + 55.5, abs=0.06)
    assert poses.at(57) is None and poses.at(40) is None
    poses.add(300, Pose(80, 0, 30), False, 100.0)  # Ave restarts: its clock begins again
    assert poses.at(100.0).lat == 80 and poses.armed is False


def test_old_and_repeated_lines_change_nothing():
    poses = Poses()
    for t, lat in ((1000, 1), (1100, 2), (1100, 9), (1050, 9)):
        poses.add(t, Pose(lat, 0, 0), True, t / 1000)
    assert poses.at(1.1).lat == 2


def test_the_mount_of_the_camera():
    down = Pose(0, 0, 30, 90, 0, 0, rotation(0, -90, 0)).matrix @ [1, 0, 0]
    assert down == pytest.approx([0, 0, 1], abs=1e-9)
    tilted = Pose(0, 0, 30, 90, 10, 0, rotation(0, -30, 0)).matrix @ [1, 0, 0]
    assert math.degrees(math.asin(-tilted[2])) == pytest.approx(-20)


def test_ave_on_its_own_board_by_serial():
    board, port = pty.openpty()
    ave = Ave(Serial(os.ttyname(port)))
    ave.send("eyes starting -1 -1\n")
    assert os.read(board, 100) == b"eyes starting -1 -1\n"
    os.write(board, b"ave: a line of its log\npose 1000 1 2 3 4 5 6 0\npose 1100 1 2 3 4")
    end = time.monotonic() + 5
    while ave.poses.armed is None and time.monotonic() < end:
        time.sleep(0.01)
    assert ave.poses.armed is False and len(ave.poses.rows) == 1
    os.close(board)
    os.close(port)
    for _ in range(3):
        ave.send("eyes ready 5.0 60\n")  # nobody there: no error and no wait


@pytest.mark.skipif(not shutil.which("cc"), reason="needs a C compiler")
def test_with_the_real_ave(tmp_path):
    """Ave from firmware/, built here, and its pretend autopilot. Both directions."""
    firmware = VISION.parent / "firmware"
    core = [str(firmware / f) for f in ("ave/core/ave.c", "ave/core/geo.c", "ave/core/way.c", "ave/core/mav.c", "ave/core/conf.c", "trino/trino.c", "trino/aris_host.c")]
    for name, main in (("ave", "ave/port/host/main.c"), ("copter", "ave/test/copter_udp.c")):
        subprocess.run(["cc", "-std=c99", "-O1", "-o", str(tmp_path / name), str(firmware / main), *core, "-lm"], check=True)
    ports = []
    for _ in range(3):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        ports.append((s, s.getsockname()[1]))
    [s.close() for s, _ in ports]
    mav, pose, alerts = (n for _, n in ports)
    ave = Ave(Udp(pose, alerts))
    ave.send("eyes starting -1 -1\n")  # Ave is not there yet
    log = open(tmp_path / "log", "w")
    programs = [subprocess.Popen([tmp_path / "ave", "--conf", firmware / "ave/drone.example.conf", "--aris", tmp_path / "none", "--mav", f"udp:{mav}", "--alerts", str(alerts), "--pose", str(pose)], stdin=subprocess.DEVNULL, stderr=log),
                subprocess.Popen([tmp_path / "copter", str(mav), "394500000", "-3200000"], stdout=subprocess.DEVNULL)]
    try:
        end = time.monotonic() + 20
        while len(ave.poses.rows) < 10 and time.monotonic() < end:
            time.sleep(0.05)
        here = ave.poses.at(time.monotonic() - 0.3)
        assert here and (here.lat, here.lon) == pytest.approx((39.45, -0.32), abs=1e-4) and ave.poses.armed is False
        for text in ("eyes ready 5.0 60\n", "eyes fault 0.0 95\n", "eyes standby -1 -1\n", "alert 1 80 39.4500000 -0.3200000 0 12\n"):
            ave.send(text)
        time.sleep(0.5)
    finally:
        for p in programs:
            p.terminate()
            p.wait(5)
        log.close()
    assert "not understood" not in (tmp_path / "log").read_text()


# --- Time of the frame
def test_when_a_frame_was_taken():
    class Video:
        def __init__(self, said):
            self.said = said

        def get(self, _):
            return self.said

    now = time.monotonic()
    assert source._taken(Video((now - 0.2) * 1000), 0.05) == pytest.approx(now - 0.2, abs=1e-3)  # V4L2
    assert source._taken(Video(0.0 if now > 1 else -1), 0.05) == pytest.approx(now - 0.05, abs=0.05)


# --- Heat
def test_pace():
    p = Pace(5, 80, 90)
    assert [p.rate(t) for t in (None, 20, 80, 85, 89.99)] == pytest.approx([5, 5, 5, 3, 1], abs=0.01)
    assert p.rate(90) == 0 and p.rate(85) == 0  # it does not start and stop all the time
    assert p.rate(80) == 5 and p.rate(85) == 3


def sensor(folder, degrees):
    zone = folder / "thermal_zone0"
    zone.mkdir(parents=True, exist_ok=True)
    (zone / "new").write_text(str(int(degrees * 1000)))
    (zone / "new").replace(zone / "temp")
    return folder


def test_temperature(tmp_path):
    assert temperature(tmp_path) is None
    sensor(tmp_path, 61)
    (tmp_path / "thermal_zone1").mkdir()
    (tmp_path / "thermal_zone1/temp").write_text("-256000")  # a part that is off
    assert temperature(tmp_path) == 61


def test_a_stuck_program_says_fault(tmp_path):
    class Deaf:
        def send(self, text):
            pass

    h = Heart(Deaf(), Pace(5, 80, 90), tmp_path)
    h.step("ready", patience=0.2)
    assert h.said() == "ready"
    time.sleep(0.3)
    assert h.said() == "fault"


# --- Releases
@pytest.fixture(scope="module")
def keys(tmp_path_factory):
    d = tmp_path_factory.mktemp("keys")
    for name in ("ours", "other"):
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "", "-f", str(d / name)], check=True)
    (d / "signers").write_text("models " + (d / "ours.pub").read_text())
    return d


def package(tmp, keys, version, key="ours", body=b"a model", models=None, late=None):
    d = Path(tmp) / f"p{version}{key}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "m.onnx").write_bytes(body)
    models = models if models is not None else [{"file": "m.onnx", "size": len(body), "sha256": sha256(d / "m.onnx")}]
    (d / MANIFEST).write_text(json.dumps({"version": version, "models": models}))
    subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(keys / key), "-n", WHAT, str(d / MANIFEST)], check=True, capture_output=True)
    if late:
        late(d)
    out = d.with_suffix(".tar")
    with tarfile.open(out, "w") as tar:
        for f in sorted(d.iterdir()):
            tar.add(f, f.name)
    return out


def test_update_and_way_back(tmp_path, keys):
    s = Store(tmp_path / "store", keys / "signers")
    with pytest.raises(ReleaseError, match="no models"):
        s.start()
    s.install(package(tmp_path, keys, 1))
    assert s.start()[1]["version"] == 1
    s.good()
    s.install(package(tmp_path, keys, 2, body=b"bad"))
    assert s.start()[1]["version"] == 2  # it never says ready
    assert s.start()[1]["version"] == 1  # the next start goes back alone
    with pytest.raises(ReleaseError, match="not newer"):
        s.install(package(tmp_path, keys, 2))
    s.install(package(tmp_path, keys, 3))
    s.start(), s.good()
    assert s.start()[1]["version"] == 3 and s.back() == 1 and s.start()[1]["version"] == 1


def test_two_bad_releases_do_not_lose_the_good_one(tmp_path, keys):
    s = Store(tmp_path / "store", keys / "signers")
    s.install(package(tmp_path, keys, 1)), s.start(), s.good()
    s.install(package(tmp_path, keys, 2)), s.start()
    s.install(package(tmp_path, keys, 3)), s.start()
    assert s.start()[1]["version"] == 1


@pytest.mark.parametrize("key,late", [
    ("other", None),
    ("ours", lambda d: (d / "m.onnx").write_bytes(b"A model")),
    ("ours", lambda d: (d / MANIFEST).write_text((d / MANIFEST).read_text().replace("9", "8"))),
    ("ours", lambda d: (d / SIGNATURE).unlink()),
    ("ours", lambda d: (d / "run.sh").write_text("x")),
    ("ours", lambda d: ((d / "m.onnx").unlink(), (d / "m.onnx").symlink_to("/etc/hosts"))),
])
def test_what_is_not_signed_does_not_enter(tmp_path, keys, key, late):
    s = Store(tmp_path / "store", keys / "signers")
    s.install(package(tmp_path, keys, 1)), s.start(), s.good()
    with pytest.raises(ReleaseError):
        s.install(package(tmp_path / "bad", keys, 9, key, late=late))
    assert s.state["now"] == 1 and [p.name for p in (tmp_path / "store/releases").iterdir()] == ["1"]


def test_a_file_changed_on_the_drone_is_found(tmp_path, keys):
    s = Store(tmp_path / "store", keys / "signers")
    s.install(package(tmp_path, keys, 1)), s.start(), s.good()
    (s.path(1) / "m.onnx").write_bytes(b"b model")
    with pytest.raises(ReleaseError, match="not the one"):
        s.start()


def test_pack_real_models(tmp_path, keys):
    pack(VISION / "models", tmp_path / "r.tar", 1, keys / "ours")
    s = Store(tmp_path / "store", keys / "signers")
    s.install(tmp_path / "r.tar")
    folder, manifest = s.start()
    assert [m["file"] for m in manifest["models"]] == ["dfine_n_coco.onnx"]  # never the one that cannot be sold
    assert load(folder, manifest, "cpu", 0, None)[0][0].engine.name == "cpu"
    manifest["models"][0]["answer"]["score"] = 0.9
    with pytest.raises(engine.EngineError, match="in the drawing"):
        load(folder, manifest, "cpu", 0, None)


# --- Settings
def test_example_settings():
    a = options(["--conf", str(VISION / "deploy/vision.example.conf")])
    assert (a.short_id, a.engine, a.mount, a.ave_serial, a.ave_baud) == (7, "tensorrt", [0, -20, 0], "/dev/ttyTHS1", 115200)


def test_nothing_of_the_flight_waits_for_the_eyes():
    unit = (VISION / "deploy/oroneta-vision.service").read_text()
    rows = [r for r in unit.splitlines() if not r.startswith("#")]
    assert "Type=notify" in rows and any(r.startswith("WatchdogSec=") for r in rows) and "User=oroneta-vision" in rows
    assert not any(r.split("=")[0] in ("Before", "RequiredBy", "PartOf", "BindsTo") for r in rows)


# --- All together
class Camera(http.server.BaseHTTPRequestHandler):
    """MJPEG by HTTP: the boat, with the noise of a sensor."""
    on = True

    def do_GET(self):
        self.send_response(200)
        self.send_header("content-type", "multipart/x-mixed-replace; boundary=f")
        self.end_headers()
        noise = np.random.default_rng(0)
        try:
            while type(self).on:
                image = np.clip(drawing() + noise.normal(0, 3, (360, 640, 3)), 0, 255).astype(np.uint8)
                self.wfile.write(b"--f\r\ncontent-type: image/jpeg\r\n\r\n" + cv2.imencode(".jpg", image)[1].tobytes() + b"\r\n")
                time.sleep(0.05)
        except OSError:
            pass

    def log_message(self, *a):
        pass


def test_the_service_from_power_up_to_a_failure(tmp_path, keys, monkeypatch):
    # A signed release with the real model. The threshold is low because a drawing is not a boat.
    body = MODEL.read_bytes()
    models = [{"file": "m.onnx", "size": len(body), "sha256": sha256(MODEL), "use": "objects", "classes": None, "thresholds": {"vessel": 0.15}, "answer": answer(DFine(MODEL))}]
    store = tmp_path / "store"
    Store(store, keys / "signers").install(package(tmp_path, keys, 1, body=body, models=models))
    heat = sensor(tmp_path / "heat", 50)
    Camera.on = True
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Camera)
    web.daemon_threads = True
    threading.Thread(target=web.serve_forever, daemon=True).start()
    ave = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ave.bind(("127.0.0.1", 0))
    ave.settimeout(0.2)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        pose_port = s.getsockname()[1]
    monkeypatch.chdir(tmp_path)  # the path of a UNIX socket must be short
    systemd = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    systemd.bind("n")
    systemd.setblocking(False)

    drone, lines, stop = {"armed": 0, "speak": True}, [], threading.Event()

    def fly():
        out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        while not stop.is_set():
            if drone["speak"]:
                t = int((time.monotonic() + 5000) * 1000) % 2**32
                out.sendto(b"pose %d 39.45 -0.32 30 90 0 0 %d" % (t, drone["armed"]), ("127.0.0.1", pose_port))
            time.sleep(0.1)

    def hear():
        while not stop.is_set():
            try:
                lines.append((time.monotonic(), ave.recv(256).decode()))
            except OSError:
                pass

    for f in (fly, hear):
        threading.Thread(target=f, daemon=True).start()

    def until(what, seconds=40):
        since, end = time.monotonic(), time.monotonic() + seconds
        while time.monotonic() < end:
            for at, text in list(lines):
                if at > since and text.startswith(what):
                    return text
            time.sleep(0.05)
        pytest.fail(f"{what!r} not in {seconds} s. Last lines: {lines[-5:]}")

    log = open(tmp_path / "log", "w")
    p = subprocess.Popen([sys.executable, "-m", "oroneta_vision.service", "--short-id", "7", "--camera", f"http://127.0.0.1:{web.server_port}/", "--mount", "0,-20,0",
                          "--pose-port", str(pose_port), "--alerts-port", str(ave.getsockname()[1]), "--engine", "auto", "--store", str(store), "--signers", str(keys / "signers"),
                          "--thermal", str(heat)], stderr=log, stdout=log, env={**os.environ, "PYTHONPATH": str(VISION), "PYTHONDONTWRITEBYTECODE": "1", "NOTIFY_SOCKET": "n"})
    try:
        until("eyes standby -1 50")
        assert lines[0][1].startswith("eyes starting -1")
        told = []
        while True:
            try:
                told.append(systemd.recv(100))
            except BlockingIOError:
                break
        assert b"READY=1" in told and b"WATCHDOG=1" in told
        assert not Store(store, keys / "signers").state["trial"]
        assert not any(t.startswith("alert") for _, t in lines)

        drone["armed"] = 1
        until("eyes ready")
        word, cls, confidence, lat, lon, sensor_id, error = until("alert").split()
        assert cls == "3" and sensor_id == "0" and int(error) < 65535
        east = (float(lon) + 0.32) * METRES_PER_DEGREE * math.cos(math.radians(39.45))
        assert 40 < east < 120 and abs(float(lat) - 39.45) * METRES_PER_DEGREE < 10  # 30 m high, looking east, 20 degrees down

        sensor(heat, 85), until("eyes hot")
        sensor(heat, 95), until("eyes fault")
        sensor(heat, 60), until("eyes ready")
        drone["speak"] = False
        until("eyes starting")  # no poses, so no alerts
        drone["speak"] = True
        until("eyes ready")
        Camera.on = False  # the camera breaks
        until("eyes fault")
        Camera.on = True
        until("eyes ready")
        os.kill(p.pid, signal.SIGSTOP)  # the whole computer hangs
        time.sleep(1)
        n = len(lines)
        time.sleep(3)
        assert len(lines) == n  # Ave hears nothing, and after 3 s it says that nobody looks
        os.kill(p.pid, signal.SIGCONT)
        until("eyes ready")
        assert p.poll() is None
    finally:
        p.send_signal(signal.SIGCONT)
        p.terminate()
        p.wait(10)
        stop.set()
        web.shutdown()
        log.close()
    said = (tmp_path / "log").read_text()
    assert "39.4" not in said and "alert" not in said  # no places in the log
    assert not [f for f in store.rglob("*") if f.suffix in (".jpg", ".png", ".json") and f.name not in (MANIFEST, "state.json")]
    print(said)
