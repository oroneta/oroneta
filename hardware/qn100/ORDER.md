# Order for one Plus (QN100)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **1924 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* The arms' first mode is inside the range of propeller speeds. Tap test and notch filter before flying.
* The motor's screw circle of 19 mm is assumed: measure it before printing.
* Pluma Duo and Halt are not drawn yet.
* It has no parachute: no people below.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/arm_clamp.stl` | 4 | 5 walls, 50 % infill |
| `stl/motor_mount.stl` | 4 | 5 walls, 50 % infill, epoxy to the tube |
| `stl/leg_right.stl` | 2 | 4 walls, 25 % infill, lies on its side |
| `stl/leg_left.stl` | 2 | 4 walls, 25 % infill, lies on its side |
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/wing_root_b.stl` | 2 | 2 walls, 8 % infill, glue to the tube |
| `stl/wing_root_a.stl` | 2 | 2 walls, 8 % infill, glue to the tube |
| `stl/canopy_rear.stl` | 1 | 1.6 mm wall; bond or bolt to the front half with the joint ring |
| `stl/canopy_front.stl` | 1 | 1.6 mm wall |
| **ASA white, FDM** | | |
| `stl/logo_inlay.stl` | 1 | printed together with canopy |
| **ASA, pearl or light grey, FDM** | | |
| `stl/belly.stl` | 1 | 1.6 mm wall |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/throat.stl` | 1 | 1.6 mm wall |
| `stl/tail_left.stl` | 1 | never carbon filled: it holds the antennas |
| `stl/tail_right.stl` | 1 | never carbon filled: it holds the antennas |
| **PETG black, FDM** | | |
| `stl/waist_rear.stl` | 1 | closes the gap between the plates |
| `stl/waist_front.stl` | 1 | closes the gap between the plates |
| `stl/mask.stl` | 1 | 3 mm |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.* `logo_inlay` goes inside the canopy as a second colour. If the service prints one colour, leave it out and paint the recess.

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/lower_plate_2mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **2 mm**, matt |
| `dxf/upper_plate_2mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **2 mm**, matt |
| 16 x 14 mm woven carbon tube, arms | 4 | Cut to **210.0 mm**, +-0.3 mm. Drill at home, with the printed part as a guide |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

## 4. Turned feet

4 pieces, brass, dome 12.4 mm, stud M4x8, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | BrotherHobby Avenger 3110 730KV, 6S | 38 EUR | [shop or maker](https://rcdrone.top/products/src-162-brotherhobby-avenger-3110-730kv-900kv-motor-cw) | China (unverified) |
| 4 | HQProp 10x5x3 glass-fibre nylon, 2 CW + 2 CCW | 4 EUR | [shop or maker](https://www.hqprop.com) | China (unverified) |
| 1 | Holybro Tekko32 F4 4-in-1 50A AM32, 4-6S, 30.5x30.5 mm | 80 EUR | [shop or maker](https://www.getfpv.com/holybro-tekko32-50a-4-6s-am32-4-in-1-esc-30-5x30-5-f4-mcu.html) | China (unverified) |
| 1 | Holybro Pixhawk 6C Mini (ArduPilot) | 165 EUR | [shop or maker](https://holybro.com/products/pixhawk-6c-mini) | China (unverified) |
| 1 | Power monitor and 5.2 V 5 A step-down for the computer, 12 V 2 A for lights and speaker | 45 EUR | any | unknown |
| 12 | Molicel INR-21700-P50B 5000 mAh cell (pack 6S2P) | 5 EUR | [shop or maker](https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html) | Taiwan (unverified) |
| 1 | Pack extras: nickel, 6S battery monitor, NTC, XT60, wrap | 30 EUR | any | unknown |
| 2 | 868 MHz sleeve dipole, flexible, U.FL or SMA lead | 9 EUR | any | unknown |
| 1 | Raspberry Pi 5 8 GB | 95 EUR | [shop or maker](https://www.raspberrypi.com/products/raspberry-pi-5/) | UK (unverified) |
| 1 | Raspberry Pi AI HAT+ 13 TOPS (Hailo-8L) | 70 EUR | [shop or maker](https://www.raspberrypi.com/products/ai-hat/) | UK, accelerator from Israel (unverified) |
| 1 | Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP | 30 EUR | any | unknown |
| 2 | 2.4 GHz antenna, U.FL lead | 4 EUR | any | unknown |
| 2 | Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697) | 95 EUR | [shop or maker](https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html) | unknown |
| 1 | InfiRay Tiny1-C 256x192 thermal core with USB adapter | 250 EUR | [shop or maker](https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html) | China (unverified) |
| 1 | Holybro DroneCAN H-RTK F9P Helical with compass | 205 EUR | [shop or maker](https://holybro.com/products/dronecan-h-rtk-f9p-helical) | China (unverified), receiver from Switzerland |
| 1 | MicoAir MTF-01P optical flow and 12 m lidar | 32 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor) | China (unverified) |
| 1 | 50 mm 8 ohm 5 W waterproof speaker with class D amplifier | 18 EUR | any | unknown |
| 1 | Two 10 W white LEDs on one aluminium core, with driver | 18 EUR | any | unknown |
| 1 | Green strobe, red and green side lights | 6 EUR | any | unknown |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | Wires, XT60, 1000 uF 35 V capacitor, connectors, straps, sleeves | 30 EUR | any | unknown |
| 1 | EPDM gaskets, coating, pressure vent | 12 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M3x22 with lock nut (clamps)
* 4 x M3x25 with lock nut (motor mounts)
* 16 x M3x8 with washer (motors)
* 2 x M3x12 with nut (tail)
* 6 x M3x40 (shells)
* 6 x M3 heat insert, 5.7 mm long, 4.2 mm outside
* 6 x M3 aluminium spacer, 16 mm long, 6 mm outside, through hole
* 8 x M3 soft spacer (boards)
* Epoxy for carbon, 2 x 25 g
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board
* 1 x Halt: flight termination independent of the autopilot
* 1 x Solid-state switch between battery and ESC, 40 V, 120 A, driven only by Halt
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 44x28x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first: it is the only one that is drawn. Follow its bring-up page. Do not order the others until their design has been reviewed. The marking plate goes out from `../marking/QN100-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
