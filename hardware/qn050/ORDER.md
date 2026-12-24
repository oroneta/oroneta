# Order for one Micro (QN050)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **901 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* Halt is not designed yet. **Without it, this drone does not fly free.**
* It passes 900 g, so it changes legal class. See the regulation page.
* Heat of the computer inside a closed body.
* Water: gasket and coating are a design for rain, not a certified grade.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/canopy.stl` | 1 | 1.6 mm wall, prints on its open edge |
| **ASA white, FDM** | | |
| `stl/logo_inlay.stl` | 1 | printed together with canopy |
| **ASA, pearl or light grey, FDM** | | |
| `stl/belly.stl` | 1 | 1.6 mm wall, prints on its open edge |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/throat.stl` | 1 | prints on its open edge |
| `stl/tail_fork.stl` | 1 | never carbon filled: it holds the antennas |
| **PETG black, FDM** | | |
| `stl/mask.stl` | 1 | 3 mm, lenses glued with silicone |
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/leg_left.stl` | 2 | 4 walls, 40 % infill |
| `stl/leg_right.stl` | 2 | 4 walls, 40 % infill |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.* `logo_inlay` goes inside the canopy as a second colour. If the service prints one colour, leave it out and paint the recess.

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/main_plate_4mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **4 mm**, matt |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

## 4. Turned feet

4 pieces, brass, dome 8.4 mm, stud M4x6, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | iFlight XING-E Pro 2207 1800KV | 16 EUR | [shop or maker](https://www.rotorama.com/product/iflight-xing-e-pro-2207-1800kv) | China (unverified) |
| 4 | HQProp 5x4.3x3 V2S, 2 CW + 2 CCW | 1 EUR | [shop or maker](https://www.hqprop.com) | China (unverified) |
| 1 | MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board | 82 EUR | [shop or maker](https://micoair.com/flightcontroller_micoair743v2_aio_35a/) | China (unverified) |
| 6 | Molicel INR-21700-P50B 5000 mAh cell (pack 6S1P) | 5 EUR | [shop or maker](https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html) | Taiwan (unverified) |
| 1 | Pack extras: nickel, 10k NTC, balance lead, XT60, wrap | 9 EUR | any | unknown |
| 1 | 868 MHz quarter-wave whip, 82 mm, U.FL lead | 5 EUR | any | unknown |
| 1 | 2.4 GHz video antenna, U.FL lead | 3 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 (runs Ave) | 8 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html) | China (unverified) |
| 1 | Radxa Zero 3W 2 GB (camera, detection, encoding; its own Wi-Fi is switched off) | 32 EUR | [shop or maker](https://radxa.com/products/zeros/zero3w) | China (unverified) |
| 1 | Raspberry Pi Camera V2 (IMX219) board with 120 deg M12-class lens | 25 EUR | [shop or maker](https://www.cnx-software.com/2023/12/08/radxa-zero-3w-sbc-rockchip-rk3566-8gb-ram-wifi6-raspberry-pi-zero-2-w-form-factor/) | UK design (unverified) |
| 1 | InfiRay Tiny1-C 256x192 thermal core with USB adapter | 250 EUR | [shop or maker](https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html) | China (unverified) |
| 1 | HGLRC M100-5883 GNSS and compass | 20 EUR | [shop or maker](https://www.racedayquads.com/products/hglrc-m100-5883-gps-module-10th-gen) | China (unverified) |
| 1 | MicoAir MTF-01P optical flow and 12 m lidar | 32 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor) | China (unverified) |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | Video radio module, replaceable, in a USB 2.0 bay of 35x25x8 mm. First version: 2.4 GHz Wi-Fi USB module limited to 100 mW EIRP | 14 EUR | [shop or maker](https://www.mediatek.com/products/broadband-wifi/mt7601u) | unknown |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | White 3 W LEDs (2), green strobe, red and green side lights, driver | 12 EUR | any | unknown |
| 1 | 5 V 3 A step-down for the computer | 7 EUR | any | unknown |
| 1 | Wires, connectors, 470 uF 35 V capacitor, straps, heatshrink | 12 EUR | any | unknown |
| 1 | 1 mm EPDM foam gasket and conformal coating | 4 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M3x8 button screw and 16 washers of 1 mm (motors)
* 8 x M3x10 (legs), 2 x M3x12 with nut (tail)
* 6 x M2.5x20 (shells)
* 8 x M3 heat insert, 4.8 mm long, 4.0 mm outside
* 6 x M2.5 heat insert, 5 mm long, 3.6 mm outside
* 4 x M3 soft spacer 6 mm, 4 x M2 soft spacer 5 mm, 4 x M2.5 soft spacer 8 mm
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm
* 1 x Halt: flight termination independent of the autopilot
* 1 x Solid-state battery switch 2x 40 V MOSFET, 60 A, driven only by Halt
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 36x22x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first: it is the only one that is drawn. Follow its bring-up page. Do not order the others until their design has been reviewed. The marking plate goes out from `../marking/QN050-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
