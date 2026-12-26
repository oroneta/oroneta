# Order for one Plus (QN100)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **3000 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Halt is not finished yet. **Without it, this drone does not fly free.**
* The motor's screw circle of 19 mm is assumed: measure it before printing the pods.
* It has no parachute as standard: no people below. A pod is prepared as an [option](README.md#parachute-pod-an-option).
* The board of its Halt switch has a [schematic](../boards/docs/SWITCH-PLUS-PRO.md) and no layout yet: 26 x 33 mm are kept for it.
* Fit one pod, one cover and one leg before you print all four.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/pod_front_a.stl` | 1 | 4 walls, 35 % infill |
| `stl/root_front_a.stl` | 1 | 6 walls, 60 % infill |
| `stl/pod_front_b.stl` | 1 | 4 walls, 35 % infill |
| `stl/root_front_b.stl` | 1 | 6 walls, 60 % infill |
| `stl/pod_rear_b.stl` | 1 | 4 walls, 35 % infill |
| `stl/root_rear_b_a.stl` | 1 | 6 walls, 60 % infill |
| `stl/root_rear_b_b.stl` | 1 | 6 walls, 60 % infill |
| `stl/pod_rear_a.stl` | 1 | 4 walls, 35 % infill |
| `stl/root_rear_a_a.stl` | 1 | 6 walls, 60 % infill |
| `stl/root_rear_a_b.stl` | 1 | 6 walls, 60 % infill |
| **ASA, very light grey, FDM (or night blue for the dark finish)** | | |
| `stl/arm_cover_front_a.stl` | 1 | 0.8 mm wall: carries no load |
| `stl/arm_cover_front_b.stl` | 1 | 0.8 mm wall: carries no load |
| `stl/arm_cover_rear_b.stl` | 1 | 0.8 mm wall: carries no load. Two loose pieces in the file |
| `stl/arm_cover_rear_a.stl` | 1 | 0.8 mm wall: carries no load. Two loose pieces in the file |
| `stl/canopy_front.stl` | 1 | 1.2 mm wall. Two loose pieces, left and right, glued on the glass |
| `stl/canopy_rear.stl` | 1 | 1.2 mm wall; glued on the tongue |
| `stl/fin_left.stl` | 1 | never carbon filled: it holds an antenna |
| `stl/fin_right.stl` | 1 | never carbon filled: it holds an antenna |
| **PETG black, FDM** | | |
| `stl/shoe.stl` | 4 | solid: keeps the contact away from the carbon |
| `stl/tail_tray.stl` | 1 | PETG 1.5 mm: holds charge board and Ave |
| **PETG, glossy black, FDM, polished and lacquered** | | |
| `stl/nose_glass.stl` | 1 | polished and lacquered |
| `stl/eye_block.stl` | 1 | 3 walls, 15 % infill |
| **ASA, graphite, FDM** | | |
| `stl/belly_front.stl` | 1 | 1.2 mm wall |
| `stl/belly_rear.stl` | 1 | 1.2 mm wall; glued on the tongue |
| `stl/eye_top_ring.stl` | 1 | ASA graphite |
| `stl/eye_low_ring.stl` | 1 | ASA graphite |
| **PETG, clear or violet, FDM** | | |
| `stl/light_guide.stl` | 1 | over a violet LED strip |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/arm_blade_front_5p0mm.dxf` | 2 | Carbon fibre plate, 3K twill, quasi-isotropic, **5.0 mm**, matt |
| `dxf/arm_blade_rear_a_4p0mm.dxf` | 2 | Carbon fibre plate, 3K twill, quasi-isotropic, **4.0 mm**, matt |
| `dxf/arm_blade_rear_b_4p0mm.dxf` | 2 | Carbon fibre plate, 3K twill, quasi-isotropic, **4.0 mm**, matt |
| `dxf/leg_blade_front_5p0mm.dxf` | 2 | Carbon fibre plate, 3K twill, quasi-isotropic, **5.0 mm**, matt |
| `dxf/leg_blade_rear_5p0mm.dxf` | 2 | Carbon fibre plate, 3K twill, quasi-isotropic, **5.0 mm**, matt |
| `dxf/plate_low_1p0mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **1.0 mm**, matt |
| `dxf/plate_top_0p8mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **0.8 mm**, matt |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

## 4. Turned feet

4 pieces, brass, dome 12.4 mm, tapped M3 for the cable lug, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | BrotherHobby Avenger 3110 730KV, 6S | 38 EUR | [shop or maker](https://rcdrone.top/products/src-162-brotherhobby-avenger-3110-730kv-900kv-motor-cw) | China (unverified) |
| 4 | HQProp 10x5x3 glass-fibre nylon, 2 CW + 2 CCW | 4 EUR | [shop or maker](https://www.hqprop.com) | China (unverified) |
| 1 | Holybro Tekko32 F4 4-in-1 50A AM32, 4-6S, 30.5x30.5 mm | 80 EUR | [shop or maker](https://www.getfpv.com/holybro-tekko32-50a-4-6s-am32-4-in-1-esc-30-5x30-5-f4-mcu.html) | China (unverified) |
| 1 | Holybro Pixhawk 6C Mini (ArduPilot) | 165 EUR | [shop or maker](https://holybro.com/products/pixhawk-6c-mini) | China (unverified) |
| 1 | Power monitor and 5.2 V 5 A step-down for the computer, 12 V 2 A for lights and speaker | 45 EUR | any | unknown |
| 18 | Molicel INR-21700-P50B 5000 mAh cell (pack 6S3P, 324 Wh) | 5 EUR | [shop or maker](https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html) | Taiwan (unverified) |
| 1 | Pack extras for 18 cells: nickel, 6S battery monitor, NTC, XT90, insulating rings, wrap | 38 EUR | any | unknown |
| 2 | 868 MHz sleeve dipole, flexible, U.FL or SMA lead | 9 EUR | any | unknown |
| 1 | Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP | 30 EUR | any | unknown |
| 2 | 2.4 GHz antenna, U.FL lead | 4 EUR | any | unknown |
| 2 | Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697) | 95 EUR | [shop or maker](https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html) | unknown |
| 1 | InfiRay Tiny1-C 256x192 thermal core with USB adapter | 250 EUR | [shop or maker](https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html) | China (unverified) |
| 1 | MicoAir MTF-01P optical flow and 12 m lidar | 32 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor) | China (unverified) |
| 1 | Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave | 14 EUR | [shop or maker](https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3) | China (unverified) |
| 1 | 50 mm 8 ohm 5 W waterproof speaker with class D amplifier | 18 EUR | any | unknown |
| 1 | Two 10 W white LEDs on one aluminium core, with driver | 18 EUR | any | unknown |
| 1 | Green strobe, red and green side lights | 6 EUR | any | unknown |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | Wires, XT90, 1000 uF 35 V capacitor, connectors, straps, sleeves | 30 EUR | any | unknown |
| 1 | EPDM gaskets, coating, pressure vent | 12 EUR | any | unknown |
| 1 | NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD | 650 EUR | [shop or maker](https://www.forecr.io) | module USA design, carrier Turkey (unverified) |
| 1 | Seeed XIAO ESP32S3 (runs Ave), with two 1 kOhm resistors | 8 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html) | China (unverified) |
| 1 | ARK RTK GPS (u-blox F9P) with a two-band patch antenna | 640 EUR | [shop or maker](https://arkelectron.com/product/ark-rtk-gps/) | USA, receiver from Switzerland |
| 1 | Arducam IMX477 board with 90 deg M12 lens | 60 EUR | [shop or maker](https://www.arducam.com) | China (unverified) |
| 2 | Fan 30x30x8 mm, 12 V, coated, side by side on the plate | 8 EUR | any | unknown |
| 1 | Small screws, inserts, nuts and glue that are not drawn | 6 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M3x8 with washer (motors)
* 6 x M3x14 with nut (roots)
* 24 x M2.5x6 (plates to roots)
* 18 x M2.5x14 with nut (pods, legs)
* 10 x M2.5x8 and 10 x M2.5 heat insert, 5 mm long, 3.6 mm outside (shells)
* 8 x M3 soft spacer (boards)
* Epoxy for carbon, 2 x 25 g
* EPDM foam strip 1.6 x 3 mm, 1.5 m
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board
* 1 x Halt: flight termination independent of the autopilot
* 1 x Solid-state switch between battery and ESC, 40 V, 120 A, driven only by Halt
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 44x28x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first and follow its bring-up page. The state of the others is in `../boards/README.md`. Do not order them until their design has been reviewed. The marking plate goes out from `../marking/QN100-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
