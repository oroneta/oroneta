# Models and licences

This is an engineering reading, not legal advice. A lawyer confirms it before the first sale.

| | D-FINE-N | FireGuard v3 |
|---|---|---|
| Finds | person, vehicle, vessel | fire, smoke |
| Licence | Apache-2.0 | **AGPL-3.0**, and CC BY-NC 4.0 in its README |
| In a product | **Yes**, keeping [its licence](models/LICENSE-D-FINE) | **No** |
| File | `models/dfine_n_coco.onnx`, 15.6 MB | `models/fireguard_v3.onnx`, 44.6 MB, ignored by git |
| Comes from | [Official D-FINE release](https://github.com/Peterande/D-FINE) | `drone-module/util/fireDetectionAI/dist/v3`, the same file as the FireGuardML release |

Addresses, sizes and SHA-256 of every file: [`models/manifest.json`](models/manifest.json). To make them again: [`tools/export_models.py`](tools/export_models.py).

## Why FireGuard cannot be sold

1. **It starts from `yolov8s.pt` of Ultralytics.** The file itself carries the text `AGPL-3.0`. [Ultralytics says](https://www.ultralytics.com/license) that trained models are AGPL-3.0 too, and that a closed product needs its Enterprise licence. Converting to ONNX does not change that.
2. **The repository says CC BY-NC 4.0**, which forbids commercial use. Its author, Zheng Lin Lei, can change his own part, but not the part of Ultralytics.
3. The dataset is CC BY 4.0: commercial use is allowed with attribution. Many pictures are frames of videos by others, so the origin of each one should be checked.

The older `v1` weights are worse in this respect: they carry paths of someone else's training project from February 2023, so we do not know whose they are. We did not use or measure them.

### Recommendation

**Train a new fire and smoke model from D-FINE (Apache-2.0)** with the CC BY dataset, more public data with a clear licence, and pictures from the port. The runtime only needs a new file and its class names. This also fixes the quality problem, which is worse than the licence problem.

The other ways: pay for the Ultralytics Enterprise licence and still have a model that does not work outdoors, or publish the product under AGPL-3.0. Until then, use FireGuard only for internal demonstrations, never in a delivery.

## Why D-FINE-N

Measured here on the same 240 COCO pictures. AP at 50 % overlap, before joining double boxes:

| Model | Licence | Size | Person | Vehicle | Vessel |
|---|---|---|---|---|---|
| **D-FINE-N** 640 | Apache-2.0 | 15.6 MB | **0.72** | 0.59 | **0.55** |
| YOLOX-S 640 | Apache-2.0 | 35.9 MB | 0.70 | **0.62** | 0.51 |
| YOLOX-Tiny 416 | Apache-2.0 | 20.2 MB | 0.61 | 0.46 | 0.38 |

Looked at but not measured:

- **RF-DETR Nano**, Apache-2.0: 48.4 AP on COCO according to its authors, better than the 42.8 of D-FINE-N, but with 30.5 million parameters instead of 4. A candidate for Pro and for Centinelas. Its XL and 2XL sizes have another licence.
- **RT-DETR**, Apache-2.0: the family that D-FINE comes from, with larger models.
- Larger D-FINE files with `obj365` in their name: their authors warn that the Objects365 terms may not allow commercial use. We do not use them.

D-FINE-N was trained on COCO. Its annotations are CC BY 4.0, and its photos belong to their authors on Flickr. Using weights trained on COCO is common in the industry, but no court has settled it everywhere. Ask the lawyer about this too.
