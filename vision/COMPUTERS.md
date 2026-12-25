# The computer that sees

Which board runs the AI on each product, and why. Checked on 25 December 2026. Prices move: Jetson modules [rose by up to 67 % in July](https://www.cnx-software.com/2026/07/22/nvidia-increases-the-price-of-jetson-modules-and-devkits-by-up-to-101/).

## The choice

| | Board | Model | Compared with today's parts list |
|---|---|---|---|
| **Centinela** | NVIDIA Jetson Orin Nano 8 GB | D-FINE | Battery alone: 5.6 h instead of 7.3 h |
| **Pro** | NVIDIA Jetson Orin Nano 8 GB | D-FINE | -0.8 min of hover (-2 %) |
| **Plus** | NVIDIA Jetson Orin Nano 8 GB | D-FINE | -1.2 min of hover (-5 %) |
| **Mini** | Radxa Zero 3W, as today | YOLOX-S, a second model | No change. A Jetson would cost 4.2 min (-19 %) |
| **Nano, Micro** | None | None | No change. They send video |

1. **Our model does not run on the Hailo or Rockchip boards of the parts list.** Those boards are good; they need another kind of model.
2. **One Jetson for three products.** The Orin NX has the same socket: if a measurement asks for more, only the module changes.
3. **On Plus and Pro, Ave gets its own small board**, a XIAO ESP32-S3 as on the Mini. Today Ave shares the computer with the AI: if that computer hangs or overheats, Ave stops too. This matters more than which board sees. Both boards talk by a plain serial port: 115200 baud, 3.3 V, three wires (TX, RX, GND), 1 k in series in each signal wire. Not by USB, because through it the computer could feed, restart or reconfigure Ave ([details](../firmware/README.md)).

## Does D-FINE compile?

D-FINE is a transformer. It looks at the picture through an operation called GridSample, and it is in our file too.

| | Answer | Proof |
|---|---|---|
| **Hailo-8, 8L** | **No** | Hailo staff: GridSample "isn't supported", with [no plan to add it](https://community.hailo.ai/t/support-for-gridsample-operation/13957). Not in Hailo's list for the [8](https://github.com/hailo-ai/hailo_model_zoo/blob/master/docs/public_models/HAILO8/HAILO8_object_detection.rst) or the [8L](https://github.com/hailo-ai/hailo_model_zoo/blob/master/docs/public_models/HAILO8L/HAILO8L_object_detection.rst). One user [who tried](https://community.hailo.ai/t/dfine-transformer-converting-onnx-har-hef/15733) reports no success |
| **Rockchip RK3566** | **No** | [Reported to its authors](https://github.com/Peterande/D-FINE/issues/269): GridSample, and then TopK. Another project converted it for the RK3588 and got [wrong boxes](https://www.libreyolo.com/docs/export/rknn). Not in [Rockchip's list](https://github.com/airockchip/rknn_model_zoo) |
| **NVIDIA Orin** | **Yes** | TensorRT [has GridSample](https://docs.nvidia.com/deeplearning/tensorrt/latest/_static/operators/GridSample.html). Others [measured it on an Orin Nano](https://www.visionanalysis.org/hardware/jetson_orin) |

For Hailo and Rockchip these are reports from makers and users. We have not run their compilers.

**A trap on NVIDIA.** With TensorRT 10.14 on a desktop card, D-FINE [gave wrong scores without any error](https://forums.developer.nvidia.com/t/tensorrt-10-14-silently-produces-wrong-detection-scores-for-d-fine-detr-style-models-on-rtx-5090-sm-120-default-build-drops-12-detections-to-0/380512), and a larger one gave no numbers at all in 16 bits. So our program looks at a known drawing at every start and does not say *ready* if the answer changed. If it fails, set `engine = tensorrt-fp32`.

## The boards

| | Jetson Orin Nano 8 GB | Jetson Orin NX 8 / 16 GB | Pi 5 with Hailo-8L / 8 | Radxa Zero 3W |
|---|---|---|---|---|
| Mass, ready to mount | about 125 g: [module 28](https://plink-ai.com/uploads/20260529/0cf0a3910f554335f1b5138246b1775f.pdf), [carrier 43](https://www.forecr.io/products/dsboard-ornxs), [heat sink 49](https://connecttech.com/product/nvidia-jetson-orin-nano-active-heat-sink/), disk 5 | the same, or more heat sink | 80 g | 12 g |
| Power modes | 7, 15, 25 W | 10 to 40 W | about 9 W in all, estimate | about 3 W, estimate |
| Module or board, USD | [399](https://www.cnx-software.com/2026/07/22/nvidia-increases-the-price-of-jetson-modules-and-devkits-by-up-to-101/), for 1,000 | 649 / 999, for 1,000 | [130 to 175](https://www.techradar.com/pro/raspberry-pi-5-price-hike-means-the-16gb-model-now-costs-three-times-what-it-did-at-launch-and-of-course-the-global-ram-shortage-is-to-blame), sources differ, and 70 / 110 | about 32 |
| The set, estimate | 650 EUR | 900 / 1,250 EUR | 230 / 270 EUR | 32 EUR |
| Sold until | [January 2032](https://developer.nvidia.com/embedded/lifecycle) | January 2032 | not checked | not checked |
| Brand from | USA | USA | UK and Israel | China |
| Licence of the tools | Closed, free to use on NVIDIA. Read before selling | the same | Closed compiler, with registration | Closed compiler |

To try the software first, the Orin Nano developer kit costs 399 USD and weighs about 174 g. It is for the desk, not for flying.
Before ordering carrier and heat sink: price, stock, two camera connectors with the right driver, and supply voltage. The 5.2 V rail of the Plus and Pro may not feed them.

## Speed

Nobody has published D-FINE-N or S on an Orin with TensorRT. What exists:

| | Speed | Who |
|---|---|---|
| D-FINE-N, S on Orin Nano, **without** TensorRT | 86, 97 ms | [contributors](https://www.visionanalysis.org/hardware/jetson_orin) |
| D-FINE-M on Orin Nano, with TensorRT | 42 ms | the same site |
| RF-DETR Nano, a similar model, on Orin Nano | 6.8 ms | [its makers](https://roboflow.com/blog/rf-detr-for-the-edge) |
| **D-FINE-N on Orin Nano, with TensorRT** | **7 to 16 ms** | **our estimate** from the rows above |
| YOLOX-S on RK3566 | 64 ms (15.6 per second), without preparing the picture | [Rockchip](https://github.com/airockchip/rknn_model_zoo) |
| YOLOX-S, a variant, on Hailo-8L | 9 ms (109 per second) | [Hailo](https://github.com/hailo-ai/hailo_model_zoo/blob/master/docs/public_models/HAILO8L/HAILO8L_object_detection.rst) |

A 360 picture is 12 tiles, so 80 to 190 ms with that estimate: about 5 per second, the target, with one model. A second model for fire would halve it. The first measurement on a real board decides between Orin Nano and Orin NX.

## Flight time

Calculated with `hardware/calc/calc.py` and the masses of 25 December. 20 % of the battery is kept.

| | Change | Mass | Power | Hover |
|---|---|---|---|---|
| Mini, 993 g | Jetson at 15 W instead of the Radxa | +113 g | +15 W | 22.1 -> 17.9 min (**-19 %**) |
| | Jetson at 7 W | +113 g | +7 W | 22.1 -> 18.5 min (-16 %) |
| Plus, 2,572 g | Jetson at 15 W instead of Pi and Hailo, and a board for Ave | +49 g | +9 W | 25.4 -> 24.2 min (**-5 %**) |
| Pro, 9,160 g | The same | +49 g | +9 W | 44.3 -> 43.6 min (**-2 %**) |
| | Jetson at 25 W | +49 g | +20 W | 44.3 -> 43.1 min (-3 %) |

The Jetson counts as 18 W in 15 W mode, with its carrier, disk and conversion. In the Mini most of the cost is mass, so a lower power mode does not save it.

## The other way: change the model

YOLOX-S has the same free licence (Apache-2.0) and runs on every board here. In our small test it was close to D-FINE-N ([MODELS.md](MODELS.md)). With it, Plus and Centinela could keep a Pi 5 with Hailo: about 45 g and 400 EUR less for each.

We choose the Jetson because D-FINE-S, the next model, is better (its authors give 48.5 AP, against 40.5 for YOLOX-S), because it needs no conversion to 8 bits, and because the same file runs on our computers and on the drone. If the price of the Jetson stops a sale, this is the plan B, and it costs training one more model.

## The Mini

It looks forward with one camera, so YOLOX-S at 5 frames per second should fit its Radxa. That needs: training YOLOX-S with the same pictures, converting it, and writing the place kept in `oroneta_vision/engine.py`. Until then its video can be watched by a person or by a Jetson on the ground. A second source outside China is still needed for this board.

## On board

What starts, and in what order:

```
power -> autopilot and Ave fly, without waiting for anybody
      -> vision: signed models -> processor -> known drawing -> camera -> poses from Ave -> ready
```

| If | Then |
|---|---|
| It does not start, dies or hangs | Ave hears no heartbeat for 3 s: the panel says that the drone does not see. The flight does not change. systemd starts it again, up to 5 times in 5 minutes |
| The processor passes 80 C | Fewer frames per second, down to 1. It says `hot` |
| It passes 92 C | It stops looking until 80 C, and says `fault` |
| The camera breaks or repeats the same picture | `fault`, and it keeps trying |
| No poses arrive | No alerts: a place would be wrong. It says `starting` |
| The drone is in its nest | `standby`: camera closed, no work, less heat |
| A new model does not get to ready | The next start goes back alone to the one before |

It stores no picture, and writes no place in its log.

### Install

Free the serial port first: no login console on it. The name of the port goes in `vision.conf`.

```sh
sudo useradd --system --groups video,render,dialout oroneta-vision
sudo install -d -o oroneta-vision -m 700 /var/lib/oroneta-vision
sudo cp deploy/oroneta-vision.service /etc/systemd/system/
sudo cp deploy/vision.example.conf /etc/oroneta/vision.conf        # then edit it
sudo cp models.pub /etc/oroneta/models.pub                         # one line: models ssh-ed25519 AAAA...
sudo -u oroneta-vision .venv/bin/python -m oroneta_vision.release install models-1.tar
sudo systemctl enable --now oroneta-vision
```

On a Jetson, ONNX Runtime must be the one built for its JetPack, not the one of `requirements.txt`. The first start builds the engine, which takes minutes: do it in the nest, with mains power.

### New models

```sh
# At the office. The private key never goes to a drone
python -m oroneta_vision.release pack models-2.tar --version 2 --key ~/.ssh/oroneta-models
# On the drone, in its nest
python -m oroneta_vision.release install models-2.tar
sudo systemctl restart oroneta-vision
python -m oroneta_vision.release back        # to return to the one before
```

An older version, another signature or a changed file does not enter. Models that we cannot sell are never packed.

## Tested, and next

| Tested here | How |
|---|---|
| The whole service, from start to camera failure, heat and a frozen program | As a real program, on a Mac, on its processor, with a pretend camera, Ave, sensor and systemd |
| The talk with Ave | With the real Ave and its pretend autopilot, by UDP. By serial, with a pretend port |
| Signed updates and the way back | With real keys, changed files and other keys |
| Processors that are missing or fail in silence | Pretend ones |

Next, on an Orin Nano developer kit: D-FINE with TensorRT, its speed and heat; the service under a real systemd; a real camera and the time of its frames; an ESP32 by the serial port. Then a day of work in the sun, inside the closed body. The temperatures 80 and 92 C are our choice: check them against NVIDIA's thermal guide.

A camera on a gimbal (the ZR10 of the Pro) is not supported yet: the poses are those of the aircraft, so only fixed cameras give a right place.
