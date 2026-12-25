# Vision

Looks at camera frames, finds people, vehicles and vessels, and writes a Trino ALERT ([spec](../spec/TRINO.md)) with a place on the map. It runs on a drone or next to a Centinela (our camera and radio tower). The AI proposes and a person decides.

```
frame + camera pose -> detect -> follow for some frames -> place on the ground -> one alert, not fifty -> 24 bytes
```

## Run it

Python 3.12. No torch.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# A fixed camera: latitude, longitude, height in metres, bearing, pitch
.venv/bin/python -m oroneta_vision video.mp4 --short-id 7 --at 39.748,-0.17,30,90,-20

# The 360 camera of a Centinela
.venv/bin/python -m oroneta_vision rtsp://10.0.0.20/live --short-id 60001 --360 --at 39.748,-0.17,8,0

# A drone: one pose per line, {"t":0.0,"lat":39.748,"lon":-0.17,"alt":30,"yaw":90,"pitch":-20}
.venv/bin/python -m oroneta_vision flight.mp4 --short-id 7 --pose poses.jsonl --annotate out/
```

**On a drone it starts by itself**, with live poses from Ave, signed models and a heartbeat: [COMPUTERS.md](COMPUTERS.md#on-board). The commands above are for recorded video and for tests.

Alerts go to standard output, one JSON object per line. `hex` is the ALERT for the radio. `errorM` is the likely error of the position, and `directionOnly` says that the distance is unknown: then the place is only a point in that direction, 400 m away. A summary goes to standard error.

`--send-to PORT` also hands each alert to the program that has the radio on the same computer: Ave (the on-board program) or `firmware/centinela/centinela.py`. It is one line of text by UDP, `alert CLASS CONFIDENCE LATITUDE LONGITUDE SENSOR ERROR_M`, and never leaves the computer.

`--grid 2` is meant for small, distant things and is 5 times slower. Do not use it with the old fire weights: false alarms multiply. `--evidence DIR` stores one picture per alert with people hidden. `--help` lists the rest.

Tests, with one command: `./test.sh`. One of them runs the whole way: video, this program, `centinela.py`, the server and an incident in its API. It is skipped if node, the fire weights or the old video are missing.

## When it alerts

- Seen in 5 of the last 8 frames and for 1 s or more. All of it is adjustable.
- Same class in the same place (25 m, or more if the position is poor): silent for 5 minutes.
- 6 alerts per minute at most. Fire and smoke go first, and one place in the queue is kept for them.
- Without a recent pose it sends nothing.

## Limits

- **Fire and smoke are not ready for a customer.** The old weights give false alarms and miss real fires, and their licence does not allow a closed product. They only load with `--fire`. See [BENCHMARK.md](BENCHMARK.md) and [MODELS.md](MODELS.md).
- Never tested at a port, at night, in rain, on thermal images, on a drone or on the target board.
- Classes 6 to 10 of Trino (intrusion, object in the water, hot spot, tampering, interference) are not made here.
- Small and distant people are missed. Someone in the water has not been tested at all.
- The position assumes flat ground at take-off height. Its error uses assumed sensor errors. On a roof, a ship or a quay it is worse.
- A vessel longer than one 360 tile can appear twice.
- The confidence is the opinion of the model, not a probability.
- A live HTTP stream was tested. RTSP uses the same code but was not tested with a real camera.
- `--send-to` has no acknowledgement. If the radio program is stopped, the alert is lost and a warning is written.
- Live poses are those of the aircraft: a camera on a gimbal gets a wrong place.

[COMPUTERS.md](COMPUTERS.md) boards and start-up · [MODELS.md](MODELS.md) licences · [BENCHMARK.md](BENCHMARK.md) measurements and test plan · [TRAINING.md](TRAINING.md) the next fire model · [PRIVACY.md](PRIVACY.md) privacy
