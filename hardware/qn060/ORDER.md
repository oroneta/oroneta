# Order for one Mini (QN060)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **986 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Halt is not finished yet. **Without it, this drone does not fly free.**
* Pluma Duo is a target: 36 x 36 mm and 9 g.
* It passes 900 g, so it changes legal class. See the regulation page.
* Fit one pod, one cover and one blade before you print all four.
* Heat on a hot day: see [the figures](README.md#wind-heat-cold-and-radio) and measure it.
* Water: gasket and coating are a design for rain, not a certified grade. Inlets and outlets are underneath and also drain.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **ASA, very light grey, FDM (or night blue for the dark finish)** | | |
| `stl/canopy.stl` | 1 | 1.05 mm wall, light grey, printed on its open edge |
| `stl/tip_left.stl` | 1 | never carbon filled: it holds an antenna. 2 walls |
| `stl/tip_right.stl` | 1 | never carbon filled: it holds an antenna. 2 walls |
| `stl/cover_a.stl` | 2 | 0.8 mm: slides over the blade from the motor side |
| `stl/cover_b.stl` | 2 | 0.8 mm: slides over the blade from the motor side |
| `stl/tail_top.stl` | 1 | 1.05 mm wall; glued on the tongue |
| **PETG, glossy black, FDM, polished and lacquered** | | |
| `stl/nose_glass.stl` | 1 | polished and lacquered, 1.05 mm; the long tongue is glued into the canopy |
| **ASA, graphite, FDM** | | |
| `stl/belly.stl` | 1 | 1.05 mm wall, printed on its open edge |
| `stl/eye_block.stl` | 1 | 3 walls |
| `stl/pod_cap.stl` | 4 | clipped |
| `stl/tail_low.stl` | 1 | 1.05 mm wall; glued on the tongue |
| **PETG, clear or violet, FDM** | | |
| `stl/light_guide_left.stl` | 1 | or violet PETG |
| `stl/light_guide_right.stl` | 1 | or violet PETG |
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/root_a.stl` | 2 | solid |
| `stl/pod_a.stl` | 2 | 4 walls, 60 % infill |
| `stl/root_b.stl` | 2 | solid |
| `stl/pod_b.stl` | 2 | 4 walls, 60 % infill |
| **PETG black, FDM** | | |
| `stl/shoe.stl` | 4 | solid: keeps the contact away from the carbon |
| `stl/tray_front.stl` | 1 | 1.2 mm, clamped between the posts |
| `stl/tray_rear.stl` | 1 | 1.2 mm, clamped between the posts |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/blade_4mm.dxf` | 4 | Carbon fibre plate, 3K twill, quasi-isotropic, **4 mm**, matt |
| `dxf/plate_low_1p0mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **1.0 mm**, matt |
| `dxf/plate_top_0p8mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **0.8 mm**, matt |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

## 4. Turned feet

4 pieces, brass, dome 8.4 mm, tapped M2 for the cable lug, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | iFlight XING-E Pro 2207 1800KV | 16 EUR | [shop or maker](https://www.rotorama.com/product/iflight-xing-e-pro-2207-1800kv) | China (unverified) |
| 4 | HQProp 6x3x3, 2 CW + 2 CCW, 5 mm hole, tips painted violet | 1 EUR | [shop or maker](https://www.getfpv.com/hqprop-dp6x3x3-polycarbonate-3-blade-propeller-set-of-4.html) | China (unverified) |
| 1 | MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board | 82 EUR | [shop or maker](https://micoair.com/flightcontroller_micoair743v2_aio_35a/) | China (unverified) |
| 6 | Molicel INR-21700-P50B 5000 mAh cell (pack 6S1P) | 5 EUR | [shop or maker](https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html) | Taiwan (unverified) |
| 1 | Pack extras: nickel, 10k NTC, balance lead, XT60, wrap | 9 EUR | any | unknown |
| 2 | 868 MHz wire, 66 mm, with a 20 nH coil at its foot and a 66 mm copper strip as its other half, one in each wing tip, U.FL lead | 5 EUR | any | unknown |
| 1 | 2.4 GHz video antenna, 32 mm, inside the tail, U.FL lead | 3 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 (runs Ave) | 8 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html) | China (unverified) |
| 1 | Radxa Zero 3W 2 GB (camera, detection, encoding; its own Wi-Fi is switched off) | 32 EUR | [shop or maker](https://radxa.com/products/zeros/zero3w) | China (unverified) |
| 1 | Raspberry Pi Camera V2 (IMX219) board with 120 deg M12-class lens | 25 EUR | [shop or maker](https://www.cnx-software.com/2023/12/08/radxa-zero-3w-sbc-rockchip-rk3566-8gb-ram-wifi6-raspberry-pi-zero-2-w-form-factor/) | UK design (unverified) |
| 1 | InfiRay Tiny1-C 256x192 thermal core with USB adapter | 250 EUR | [shop or maker](https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html) | China (unverified) |
| 1 | Germanium window 13 x 0.5 mm, anti-reflection coating, for the thermal camera | 35 EUR | any | unknown |
| 1 | Clear lacquer and silicone for visor and windows | 2 EUR | any | unknown |
| 1 | HGLRC M100-5883 GNSS and compass | 20 EUR | [shop or maker](https://www.racedayquads.com/products/hglrc-m100-5883-gps-module-10th-gen) | China (unverified) |
| 1 | Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave | 14 EUR | [shop or maker](https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3) | China (unverified) |
| 1 | MicoAir MTF-01P optical flow and 12 m lidar | 32 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor) | China (unverified) |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | Video radio module, replaceable, in a USB 2.0 bay of 35x25x8 mm. First version: 2.4 GHz Wi-Fi USB module limited to 100 mW EIRP | 14 EUR | [shop or maker](https://www.mediatek.com/products/broadband-wifi/mt7601u) | unknown |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | White 3 W light bar under the eyes, violet light line, red, green and white position lights, green strobe, driver | 12 EUR | any | unknown |
| 1 | Fan 20x20x6 mm, 5 V, ball bearing, coated | 4 EUR | any | unknown |
| 1 | 5 V 3 A step-down for the computer | 7 EUR | any | unknown |
| 1 | Wires, connectors, 470 uF 35 V capacitor, straps, heatshrink | 12 EUR | any | unknown |
| 1 | 1 mm EPDM foam gasket and conformal coating | 4 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M3x8 button screw, titanium (motors)
* 4 x M3x16 with nut (roots)
* 8 x M2.5x12 with nut (pods)
* 8 x M2.5x8 and 8 x M2.5x6 (plates to roots)
* 8 x M2x16 (shells)
* 8 x M2 heat insert, 5 mm long, 3.0 mm outside
* 4 x M2x6 (contacts)
* 4 x M3 soft spacer 3 mm (autopilot)
* Epoxy, 25 g (shoes, tail, roots)
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma Duo: two ARIS-compatible radios (backbone and flock), 868 MHz, 36x36x6 mm
* 1 x Halt: flight termination independent of the autopilot
* 1 x Solid-state battery switch 2x 40 V MOSFET, 60 A, driven only by Halt
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 36x22x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first and follow its bring-up page. The state of the others is in `../boards/README.md`. Do not order them until their design has been reviewed. The marking plate goes out from `../marking/QN060-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
