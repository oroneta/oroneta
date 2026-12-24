"""The whole way of an alert, with the real programs: video -> vision -> centinela.py -> server -> incident in the API.

The server is a separate one: a free port, a database in memory and passwords made for this run.
There is no radio module: a tower with internet does not need it for its own alerts.
"""
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oroneta_vision.locate import METRES_PER_DEGREE  # noqa: E402

VISION = Path(__file__).resolve().parent.parent
ROOT = VISION.parent
VIDEO = Path(os.environ.get("ORONETA_TEST_VIDEO", ROOT.parent / "drone-module/util/fireDetectionAI/video/FireForest2.mp4"))
NEEDS = [VIDEO, VISION / "models/fireguard_v3.onnx", ROOT / "apps/server/node_modules"]


def free_port(kind):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def until(test, seconds, what):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if value := test():
                return value
        except OSError:
            pass
        time.sleep(0.3)
    pytest.fail(f"{what}: not in {seconds} s")


@pytest.mark.skipif(not shutil.which("node") or not all(p.exists() for p in NEEDS), reason="needs node, the packages of the server, the fire weights and the test video")
def test_from_a_video_to_an_incident(tmp_path):
    tower = json.loads((ROOT / "spec/port-llevant.json").read_text())["sentinels"][0]
    port, alerts = free_port(socket.SOCK_STREAM), free_port(socket.SOCK_DGRAM)
    token, password, session = secrets.token_urlsafe(24), secrets.token_urlsafe(15), ""
    (tmp_path / "token").write_text(token)
    env = {**os.environ, "ORONETA_ENV": str(tmp_path / "none.env"), "ORONETA_DB": ":memory:", "ORONETA_PORT": str(port), "ORONETA_HOST": "127.0.0.1",
           "ORONETA_SEAL_KEY": secrets.token_urlsafe(32), "ORONETA_CENTINELAS": json.dumps({tower["id"]: token}),
           "ORONETA_ADMIN_PASSWORD": password + "a", "ORONETA_OPERATOR_PASSWORD": password, "ORONETA_VIEWER_PASSWORD": password + "v"}

    def call(path, body=None):
        q = urllib.request.Request(f"http://127.0.0.1:{port}/api/{path}", None if body is None else json.dumps(body).encode(),
                                   {"content-type": "application/json", "authorization": f"Bearer {session}"})
        with urllib.request.urlopen(q, timeout=5) as r:
            return json.loads(r.read())

    def snapshot():
        return call("snapshot")

    programs = []
    try:
        programs.append(subprocess.Popen(["node", "--disable-warning=ExperimentalWarning", str(ROOT / "apps/server/src/main.ts")], env=env, stdout=subprocess.DEVNULL))
        until(lambda: call("health")["ok"], 40, "the server starts")
        session = call("session", {"email": "operator@llevant.example", "password": password})["token"]
        assert snapshot()["incidents"] == []
        programs.append(subprocess.Popen([sys.executable, str(ROOT / "firmware/centinela/centinela.py"), "--module", str(tmp_path / "no-module"),
                                          "--server", f"ws://127.0.0.1:{port}", "--token-file", str(tmp_path / "token"),
                                          "--short-id", str(tower["shortId"]), "--alerts-port", str(alerts)]))
        until(lambda: next(s for s in snapshot()["site"]["sentinels"] if s["id"] == tower["id"])["internet"], 20, "the tower connects")

        lat, lon = tower["pos"]
        run = subprocess.run([sys.executable, "-m", "oroneta_vision", str(VIDEO), "--short-id", str(tower["shortId"]), "--fire", "--grid", "2",
                              "--at", f"{lat},{lon},{tower['heightM']},90,-35", "--send-to", str(alerts)],
                             cwd=VISION, capture_output=True, text=True, timeout=150)
        assert run.returncode == 0, run.stderr
        sent = [json.loads(line) for line in run.stdout.splitlines()]
        assert sent, "the model found nothing in the video"
        found = until(lambda: snapshot()["incidents"], 20, "the incident")
        for i in found:
            print(json.dumps({k: i.get(k) for k in ("id", "class", "confidence", "pos", "errorM", "summary", "sources")}))
        assert {i["class"] for i in found} <= {a["class"] for a in sent}
        first = found[0]
        assert any(s["by"] == tower["id"] for s in first["sources"])
        near = min(max(abs(first["pos"][0] - a["pos"][0]), abs(first["pos"][1] - a["pos"][1])) for a in sent if a["class"] == first["class"])
        assert near * METRES_PER_DEGREE < 30
    finally:
        for p in programs:
            p.terminate()
        for p in programs:
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
