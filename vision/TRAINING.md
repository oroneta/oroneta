# Training a new fire and smoke detector

**No model has been trained.** Everything is ready to do it with one command, and it waits for somebody to approve the downloads. The reason for a new model is in [MODELS.md](MODELS.md): the old weights cannot be sold and do not work outdoors.

## To approve

Nothing in this table has been downloaded for the training. Licence pages read on 24 December 2026.

| | Name and address | Size | Licence | For |
|---|---|---|---|---|
| 1 | [`dfine_s_coco.pth`](https://github.com/Peterande/storage/releases/download/dfinev1.0/dfine_s_coco.pth), base weights | 41,841,422 bytes | Apache-2.0 | The base |
| 2 | [Pyro-SDIS v2.0](https://huggingface.co/datasets/pyronear/pyro-sdis), folder `data/` | 1,318,526,032 bytes | Apache-2.0 | Smoke, fixed cameras |
| 3 | [FLAME](https://ieee-dataport.org/open-access/flame-dataset-aerial-imagery-pile-burn-detection-using-drones-uavs), only the fire frames and their masks | 5.3 GB and 23 MB. Needs a free account | CC BY 4.0 | Fire from a drone |
| 4 | [Open Images V7](https://storage.googleapis.com/openimages/web/index.html), 2,000 pictures with boats, sky and lamps, not the whole set | about 0.6 GB (estimate) | Pictures listed as CC BY 2.0, without guarantee. Labels CC BY 4.0 | Pictures without fire |
| 5 | [D-Fire](https://github.com/gaiasd/DFireDataset), only the 6,722 `AoF` pictures. Second round | Not stated on the page | [CC0](https://raw.githubusercontent.com/gaiasd/DFireDataset/master/LICENSE) with doubts, see below | Fire and smoke, fixed cameras |
| 6 | [FLAME 2](https://ieee-dataport.org/open-access/flame-2-fire-detection-and-modeling-aerial-multi-spectral-image-dataset), item 8. Only for the thermal model, later | 126 GB, 21.6 GB of it thermal | CC BY 4.0 | Thermal |

And money: a rented RTX 4090, [0.89 USD per hour](https://www.runpod.io/pricing) on that day. With rows 1 to 4: **about 2 hours and 2 USD per run, and up to 30 USD for a first round of ten runs** with disk and mistakes. Estimate, not measured.

What that first round can give: a smoke model to compare with the old one. **It cannot give a fire model that we can sell**: all of FLAME is one place, so there is no other place to test fire. For that we need our own recordings.

## One command

On a computer with an NVIDIA GPU, with [D-FINE](https://github.com/Peterande/D-FINE) at commit `c09540b`:

```sh
pip install -r training/requirements.txt
python training/run.py --data /data --test /data/final --dfine /src/D-FINE \
       --base /weights/dfine_s_coco.pth --holdout PORT_NAME --work /work
```

1. **Prepare.** Reads only datasets with `approved: true` in [`training/datasets.json`](training/datasets.json), and writes the author and licence of each picture in `origins.csv`.
2. **Split** by place, and stop if two parts have nearly equal pictures.
3. **Train** D-FINE-S.
4. **Export** to ONNX.
5. **Judge.** Chooses each threshold on the validation pictures and runs the whole program on the test clips. The figures are fixed in [`training/accept.json`](training/accept.json).
6. **Install** in `models/`, only if every figure is met. The program uses it instead of FireGuard by itself.

What the test folder holds is described in [`training/evaluate.py`](training/evaluate.py).

**What is proved:** `training/run.py --check` ran every step up to the judge on this Mac, on a processor: 21 pictures in the four formats, D-FINE-N from random weights, 2 rounds of 8 steps, export, and the judge, which refused it as it should. **The result is not a model.** Not proved: a GPU, D-FINE-S, starting from the base weights, and the real files of the datasets, which may differ from their description. Installing the model was only tried by hand in another folder.

## The base

[D-FINE-S](https://github.com/Peterande/D-FINE), Apache-2.0, 10 million parameters, starting from `dfine_s_coco.pth`. If it is too slow on the target board, D-FINE-N, which we already run. We do not start from the files with `obj365` in their name: their authors warn about the terms of that dataset.

No Ultralytics code or weights in any step, not even to label: that would bring AGPL-3.0 back.

One model, three classes at least: `fire`, `smoke` and `steam`. Steam and exhaust are normal at a port, and a class of their own teaches the difference. Only the first two make an alert.

## The pictures

Read the licence pages again on the day of the download and keep a copy.

| Dataset | What it has | Licence | Use it? |
|---|---|---|---|
| [Pyro-SDIS](https://huggingface.co/datasets/pyronear/pyro-sdis) | 12,378 pictures from fixed cameras of French fire services; 1,634 are false alarms | Apache-2.0 | **Yes.** Closest to a Centinela (our camera tower) |
| [FLAME](https://ieee-dataport.org/open-access/flame-dataset-aerial-imagery-pile-burn-detection-using-drones-uavs) | Drone over burning piles; 2,003 large pictures with fire masks | CC BY 4.0 | **Yes**, with attribution. Masks become boxes |
| [FLAME 2](https://ieee-dataport.org/open-access/flame-2-fire-detection-and-modeling-aerial-multi-spectral-image-dataset) | Drone, about 53,000 pairs of colour and thermal frames | CC BY 4.0 | **Yes**, one frame in 50. We have to draw the boxes |
| [D-Fire](https://github.com/gaiasd/DFireDataset) | 21,527 pictures; 9,838 without fire or smoke | [CC0](https://raw.githubusercontent.com/gaiasd/DFireDataset/master/LICENSE), **but** its authors say that they do not own the copyright of the pictures | **Only the 6,722 from their own cameras** (names with `AoF`). Ask them to confirm. Not the web ones |
| [Open Images](https://storage.googleapis.com/openimages/web/factsfigures_v7.html) | Ordinary scenes with boats, sails, clouds, sunsets | Labels CC BY 4.0; pictures listed as CC BY 2.0, without guarantee | **Yes, as pictures without fire**, keeping author and licence of each one |
| The old FireGuard set | 979 pictures | CC BY 4.0 in its own file. The [Roboflow page](https://universe.roboflow.com/custom-thxhn/fire-wrpgm) could not be read automatically | No: small, from videos of others, and mixed between training and test |
| FASDD | More than 100,000 pictures | We could not read its licence page | Not until somebody reads it |
| [FIgLib](https://www.hpwren.ucsd.edu/FIgLib/) | Start of wildfires from fixed cameras | Asks for credit; no licence stated | Not without written permission |

Public pictures show forests, not ports. **What decides the result is what we record ourselves**, with the agreement of the port:

- 6,000 pictures without fire: grey sky, sails, foam, steam, exhaust, welding, orange lamps, sunset, rain on the lens, dust. The old model fails on these.
- 2,000 pictures of controlled burns and smoke machines, with firefighters: diesel, wood, plastic; day and night.
- The same moments in thermal. Colour and thermal are two models, not one.

People are hidden or cropped out before labelling. See [PRIVACY.md](PRIVACY.md).

## Splitting it

The old set put frames of the same video in training and in test, so its 0.87 means nothing. The rules:

1. Every picture has `source`, `place` and `day`. **A place goes whole** to training, validation or test, with all its days: a fixed camera sees the same background every day. If the place is not known, a whole day; if neither is known, only to training.
2. At least one complete port, never seen in training, is only for the test.
3. Nearly equal pictures are looked for between the three parts with an image fingerprint. One pair found stops the work.
4. The test is used once per version. Thresholds are chosen on validation.
5. Results are given by condition: day, night, rain, glare, thermal. Also by size of the fire in pixels.

## Steps, time and money

**Estimates, not measurements.** For the complete model, with our own recordings. The assumption for the GPU is 100 pictures per second, 30,000 pictures and 50 rounds: about 4 hours per run.

| Step | People | GPU |
|---|---|---|
| 1. Download, check licences, list with author and origin of each picture | 1 week | |
| 2. Record at the port, in different weather | 4 weeks, partly waiting | |
| 3. Label and check about 10,000 pictures: 1 minute each, 20 % checked by a second person | 200 h | |
| 4. First run and check that everything works | 2 days | 5 h |
| 5. Colour: about 12 runs, adding the mistakes of each one to the next | 2 weeks | 50 h |
| 6. Thermal: about 8 runs | 1 week | 35 h |
| 7. Final test, export to ONNX, speed on the target board | 1 week | 2 h |

GPU: 92 h, about 82 USD. With disk, failed runs and margin, **reserve 250 USD**. The real cost is people: about 3 months of one engineer and 200 h of labelling, plus the firefighters.

## When it is accepted

On the final test, with the alert rules of this program (5 of 8 frames), not picture by picture. These are targets.

| | Colour, day | Colour, night | Thermal |
|---|---|---|---|
| Open fire of 1 m2 at 100 m, alert within 10 s | 90 % | 90 % | 95 % |
| Smoke column of 5 m at 300 m, alert within 30 s | 85 % | not promised | not promised |
| False alarms per camera and day, on 100 h without fire | under 1 | under 1 | under 1 |

Also needed, all of them:

- On the 240 COCO pictures of [BENCHMARK.md](BENCHMARK.md), at most 2 false alarms. The old model gives 28.
- At the port that was not in training, at most 10 points below the others.
- At least 5 frames per second for one view on the target board. The Micro needs its own model, YOLOX-S, trained with the same pictures: `run.py` does not do it yet ([why](COMPUTERS.md#the-micro)).
- The list of origins and licences is complete, and a lawyer has read it.

If the test has fewer than 40 real fires, the percentages are not published: with so few, one fire more or less changes them by over 2 points.

If one figure is not reached, the model is not shipped, and Oroneta says so to the customer. A camera with a detector for people and a person watching is honest. A smoke alarm that cries at every cloud gets switched off.
