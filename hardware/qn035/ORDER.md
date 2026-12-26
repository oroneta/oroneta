# Order for one Micro (QN035)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **394 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* **The real mass.** The margin to 250 g is small.
* The arm's first mode is below the propeller speed at hover, but the motor crosses it when it starts. Tap test.
* It has no camera that looks down, so it cannot land on the Nest alone yet.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/frame.stl` | 1 | 100 % infill, 4 walls, dry filament; ribs up, no supports |
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/canopy.stl` | 1 | 1.0 mm wall (2 lines of 0.5 mm) |
| **ASA white, FDM** | | |
| `stl/logo_inlay.stl` | 1 | printed together with canopy |
| **ASA, pearl or light grey, FDM** | | |
| `stl/belly.stl` | 1 | 1.0 mm wall |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/throat.stl` | 1 | 1.0 mm wall |
| `stl/tail_fork.stl` | 1 | never carbon filled: it holds the antennas |
| **PETG black, FDM** | | |
| `stl/mask.stl` | 1 | 2.2 mm |
| `stl/leg.stl` | 4 | solid |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

`logo_inlay` goes inside the canopy as a second colour. If the service prints one colour, leave it out and paint the recess.

## 3. Turned feet

4 pieces, brass, dome 5.4 mm, stud M2x5, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 4. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | T-Motor F1404 KV2900 | 16 EUR | [shop or maker](https://www.ligpower.com/product/f1404-kv3800-fpv-motor.html) | China (unverified) |
| 4 | HQProp T3.5x2x3, 2 CW + 2 CCW | 1 EUR | [shop or maker](https://www.hqprop.com) | China (unverified) |
| 1 | MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board | 82 EUR | [shop or maker](https://micoair.com/flightcontroller_micoair743v2_aio_35a/) | China (unverified) |
| 1 | GNB 850 mAh 4S LiHV 15.2 V 60C, XT30, 73x32x18 mm | 22 EUR | [shop or maker](https://pyrodrone.com/products/gaoneng-gnb-850mah-4s-15-2v-60c-120c-xt30) | China (unverified) |
| 1 | 868 MHz quarter-wave whip, 82 mm, U.FL lead | 4 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video) (plugs into two 7-pin sockets: this is the replaceable video module of the Micro) | 15 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) | China (unverified) |
| 1 | 2.4 GHz video antenna, U.FL lead | 3 EUR | any | unknown |
| 1 | HGLRC M100-5883 GNSS and compass | 20 EUR | [shop or maker](https://www.racedayquads.com/products/hglrc-m100-5883-gps-module-10th-gen) | China (unverified) |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | Green strobe, red and green side lights | 4 EUR | any | unknown |
| 1 | Wires, XT30, 220 uF 35 V capacitor, strap | 6 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 5. Screws and small things

* 16 x M2x5 button screw (motors)
* 4 x M2x12 (shells)
* 10 x M1.6x6 with washer (8 legs, 2 tail)
* 8 x M2 soft spacer, 4 to 5 mm (boards)
* 4 x M2 brass heat insert, 4 mm long, 3.0 mm outside
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 6. Boards and plates of our own

* 1 x Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 28x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first: it is the only one that is drawn. Follow its bring-up page. Do not order the others until their design has been reviewed. The marking plate goes out from `../marking/QN035-prototype.svg`, **without the seal**.

## 7. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
