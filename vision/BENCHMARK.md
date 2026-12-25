# Benchmark

Measured on 24 December 2026 on an **Apple M2 with 8 GB. It is not the target board.** To repeat it: [`tools/measure.py`](tools/measure.py).
AP is the usual score of a detector, from 0 to 1, counting a box as right when it overlaps the true one by 50 %.

## In short

- **People, vehicles and vessels: usable to start testing.** It misses many small ones.
- **Fire and smoke: do not use.** The published 0.87 does not show how it works outdoors.

## What the old fire model really does

FireGuard v3 is a YOLOv8s trained in March 2024 for 25 epochs at 416 pixels. The plots in `FireGuardML/doc/yolov8s` seem to be its own: our figures below are close but not equal. The plots for YOLO26 (mAP50 0.876 and 0.903) belong to other models, whose weights are not in our folders.

It has three classes: `fire`, `smoke` and `default`, a normal scene. The old drone program raised an alarm for **any** of the three, so a quiet landscape was an alarm: it gives `default` 76 % for a green valley. Here `default` is ignored.

| Test | Pictures | Fire | Smoke |
|---|---|---|---|
| Published, validation set | 47 | AP 0.80 | AP 0.94 |
| Repeated by us, same set | 47 | AP 0.82 | AP 0.93 |
| Repeated by us, test set | 55 | AP 0.90 | AP 1.00 |

**Those numbers cannot be trusted:**

- The validation set has 18 boxes of fire and 30 of smoke.
- **All 47 validation pictures are frames of videos that are also in the training set.** So are 30 of the 55 test pictures. The model is asked about scenes that it already knows.

On pictures it had not seen (with the first thresholds: fire 0.25, smoke 0.40):

| Test | Result |
|---|---|
| 7 photos with fire or smoke, in `drone-module` | Finds something in **2 of 7** |
| 2 photos without fire, same folder | No false alarm |
| 2 videos of forest fires | **No alert in either** |
| The same videos with `--grid 2` | Alerts in both, with loose boxes and 27-59 % confidence |
| 240 everyday COCO pictures | **29 give an alarm (12 %)**: 4 fire, 25 smoke. We looked at all: one is real smoke, from a stunt plane |

It calls smoke a bear, a bathroom, a cloudy sky over the sea and the sails of a boat. Grey sky and sails are what a port has every day. Waiting for several frames does not help, because the same mistake repeats in each one. With a smoke threshold of 0.7, 4 of the 240 pictures still give a false smoke alarm, and all the real smoke in the photos and videos above is missed.

At 640 pixels instead of 416 it gets much worse on its own validation set (AP 0.46 fire, 0.22 smoke).

Our ONNX version gives the same scores as the original program on the 9 photos, to 5 decimals, when the picture is prepared in the same way. Normally we fit it in a square, and scores move a little (0.875 becomes 0.853). The result on the validation set is the same with both.

### What thresholds, crops and time can do

Measured on what was on this disk: 19 pictures with fire or smoke (7 photos and 12 frames of the 2 videos), and 24 landscape photos without either (22 small ones that come with macOS, mostly coast, clouds and rock, and 2 of ours). For alerts, each landscape became a slow camera move of 4 seconds.

| | Fire videos with a fire alert | Landscapes with a false alert |
|---|---|---|
| Before: fire 0.25, smoke 0.40 | 0 of 2 | 9 of 24 |
| **Now: fire 0.15, smoke 0.70** | **1 of 2** | **4 of 24** |
| Before, with `--grid 2` | 2 of 2 | 21 of 24 |
| `--grid 2`, smoke 0.80, seen in 10 of 15 frames instead of 5 of 8 | 1 of 2 | 9 of 24 |
| Now, but seen in 8 of 12 frames | 1 of 2 | 4 of 24 |

In single pictures, whole frame:

| Threshold | 0.10 | 0.15 | 0.25 | 0.40 | 0.70 |
|---|---|---|---|---|---|
| Fire found, of 16 | 12 | 7 | 2 | 0 | 0 |
| Fire false, of 24 | 4 | 3 | 2 | 1 | 0 |
| Smoke found, of 19 | 4 | 3 | 1 | 1 | 0 |
| Smoke false, of 24 | 8 | 7 | 5 | 3 | 0 |

- **Smoke: no threshold works.** The model says smoke more often on landscapes than on real smoke. At 0.70 it is nearly switched off, on purpose.
- **Crops make this model worse**, because in a crop almost anything pale becomes smoke. Do not use `--grid` with FireGuard at a real site.
- Asking for more frames does not help: the mistakes are as steady as the fires.
- The thresholds were chosen on these same few pictures, so the real result will be worse. The 240 COCO pictures were not on disk any more to repeat the test with 0.15.

This is as far as it goes without training. The plan is in [TRAINING.md](TRAINING.md).

## People, vehicles and vessels

D-FINE-N on 240 pictures of COCO val2017: 80 chosen at random among those with boats and 160 among the rest. It is a small sample, of photos taken from the ground and not from a drone.

| | True boxes | AP | Threshold | Right when it says so | Found |
|---|---|---|---|---|---|
| Person | 571 | 0.72 | 0.5 | 85 % | 64 % |
| Vehicle | 280 | 0.62 | 0.5 | 77 % | 52 % |
| Vessel | 245 | 0.57 | 0.5 | 67 % | 46 % |

How the thresholds were chosen, on the same pictures. Each cell: right when it says so / found.

| Threshold | Person | Vehicle | Vessel |
|---|---|---|---|
| 0.35 | 59 / 72 % | 56 / 62 % | 50 / 64 % |
| 0.45 | 79 / 67 % | 73 / 54 % | 64 / 52 % |
| **0.50** | **85 / 64 %** | **77 / 52 %** | **67 / 46 %** |
| 0.55 | 89 / 60 % | 81 / 45 % | 74 / 40 % |
| 0.60 | 92 / 55 % | 88 / 43 % | 80 / 35 % |

Before: person and vessel at 0.45, and double boxes not joined: 77 / 67 % for people, 71 / 52 % for vehicles and 63 / 52 % for vessels.

`--grid` should help with small people and boats, but **we have not measured it**: there are no labelled pictures of them on this computer.

The 360 path was checked by eye on an **artificial** panorama: five photos pasted in different directions, one across the seam. The boxes fell in place. No real 360 picture has been tested.

## Speed and memory

Other programs were using the computer heavily during every measurement (load of 18 to 40 on 8 cores), so **these times are worse than the real ones** and only give an order of magnitude. Two sessions gave results up to 3 times apart, and the table shows both. Repeat them on an idle computer.

| | Typical | Slow (95 %) | Peak memory |
|---|---|---|---|
| D-FINE-N, 1 thread | 213 / 405 ms | 387 / 569 ms | 187 MB |
| D-FINE-N, 4 threads | 190 / 420 ms | 257 / 620 ms | 187 MB |
| FireGuard at 416, 1 thread | 210 / 594 ms | 245 / 880 ms | 196 MB |
| FireGuard at 416, 4 threads | 238 / 316 ms | 361 / 668 ms | 202 MB |
| Whole path, one flat view 1280x720, D-FINE-N | 306 / 129 ms | | under 337 MB |
| Whole path, 360 image 3840x1920 (12 tiles), D-FINE-N | 3.3 / 1.4 s | | 337 MB |

At these speeds the first alert from a 360 image takes 6 to 13 s. A Centinela needs a board with an accelerator. The choice is a Jetson Orin Nano ([COMPUTERS.md](COMPUTERS.md)); measuring on it is the next step.

## Test set for a real port

Nothing above says how it will work at a port. Before promising anything to a customer:

| Part | Least amount | Why |
|---|---|---|
| Normal days, **no event** | 100 h from at least 4 fixed cameras and 10 flights | False alarms per day are what makes an operator switch it off |
| People walking, at 20-150 m | 300 passes, with their real position from GNSS | Found or not, and error of the place |
| Vehicles and vessels | 200 of each, from small boats to ships | |
| Person or dummy in the water | 60 passes, with a rescue team | The hardest and the most important |
| Fire and smoke | 40 controlled burns with firefighters, plus steam, exhaust, dust, fog and welding | Things that look like smoke |

Each part is repeated by day, at dusk, at night with port lights, with rain, with sea glare at low sun, and in thermal. Report each condition separately: an average hides the night.

Rules: split by **day and place**, never by frame, which is the mistake explained above. People who take part give their consent. Two people label each event. The final test is used once per version.

**Targets, not results:**

| | Day | Night, thermal |
|---|---|---|
| Person at 50 m, found within 3 s | 95 % | 90 % |
| Vessel over 5 m, at 200 m | 95 % | 85 % |
| Open fire of 1 m2 at 100 m, within 10 s | 90 % | 95 % |
| Person in the water at 50 m | 80 % | 85 % |
| False alarms per camera and day | under 2 | under 2 |
| Error of the place at 50 m, half of the cases | under 5 m | under 5 m |
| Frames per second on the target board, one view | 5 | 5 |

On thermal images D-FINE-N needs training: it only knows colour photos.
