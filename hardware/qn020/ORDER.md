# Order for one Nano (QN020)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **284 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* The mass of battery and propellers: estimates.
* The space of 1.2 mm between propeller and ring, after printing.
* No remote identification is fitted: indoors only.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/frame.stl` | 1 | 100 % infill; supports only under the deck |
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/canopy.stl` | 1 | 1.0 mm wall |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/throat.stl` | 1 | 1.0 mm wall |
| `stl/tail_fork.stl` | 1 | never carbon filled: it holds the antennas |
| **ASA white, FDM** | | |
| `stl/logo_inlay.stl` | 1 | printed together with canopy |
| **PETG black, FDM** | | |
| `stl/mask.stl` | 1 | 2.2 mm |
| `stl/leg.stl` | 4 | solid |
| **ASA, pearl or light grey, FDM** | | |
| `stl/battery_cradle.stl` | 1 | clips under the deck |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

`logo_inlay` goes inside the canopy as a second colour. If the service prints one colour, leave it out and paint the recess.

## 3. Turned feet

4 pieces, brass, dome 6.2 mm, tapped M3, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 4. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | BETAFPV LAVA 1104 7200KV | 13 EUR | [shop or maker](https://betafpv.com/collections/1102-1104-motors/products/lava-series-1104-brushless-motors) | China (unverified) |
| 4 | Gemfan D51 ducted 5-blade, 51 mm, 1.5 mm shaft, 2 CW + 2 CCW | 1 EUR | [shop or maker](https://www.gfprops.com) | China (unverified) |
| 1 | MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board | 82 EUR | [shop or maker](https://micoair.com/flightcontroller_micoair743v2_aio_35a/) | China (unverified) |
| 1 | 3S 550 mAh LiHV 11.4 V, XT30, about 58x31x18 mm | 14 EUR | [shop or maker](https://www.gaoneng-battery.com) | China (unverified) |
| 1 | 868 MHz quarter-wave whip, 82 mm, U.FL lead | 4 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video) (replaceable: plugs into two 7-pin sockets) | 15 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) | China (unverified) |
| 1 | 2.4 GHz video antenna, U.FL lead | 3 EUR | any | unknown |
| 1 | MicoAir MTF-02P optical flow and 6 m lidar | 20 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-02p) | China (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | Two white 1 W LEDs | 3 EUR | any | unknown |
| 1 | Wires, XT30, 220 uF 25 V capacitor, strap | 5 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 5. Screws and small things

* 16 x M2x4 socket button screw, A2 (motors)
* 2 x M2x6 and 2 x M2x10 (canopy)
* 2 x M2x6 and 2 x M2 nut (battery cradle)
* 4 x M2 soft spacer, 3 mm (autopilot)
* 4 x M2x6 nylon and nuts (Pluma)
* 4 x M2 brass heat insert, 4 mm long, 3.0 mm outside
* 4 x M3x20 brass rod or stud (feet)
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 6. Boards and plates of our own

* 1 x Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 27x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first and follow its bring-up page. The state of the others is in `../boards/README.md`. Do not order them until their design has been reviewed. The marking plate goes out from `../marking/QN020-prototype.svg`, **without the seal**.

## 7. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
