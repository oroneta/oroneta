# Order for one Pro (QN210)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **7344 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* The motor's screw circle is not confirmed: the mount has slots from 24 to 32 mm. Measure first.
* Folding joints: buy one with a positive lock and test it to 3 times the thrust.
* The parachute's size, price and minimum height: ask its maker.
* Printed motor mounts near hot motors: read the temperature.
* Two packs in series: always charged and replaced as a pair.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/arm_clamp.stl` | 4 | 6 walls, 50 % infill |
| `stl/motor_mount.stl` | 4 | 6 walls, 40 % infill, epoxy to the tube. Slots fit a motor circle of 24 to 32 mm |
| `stl/leg_socket_a.stl` | 2 | 6 walls, 40 % infill |
| `stl/leg_socket_b.stl` | 2 | 6 walls, 40 % infill |
| **PETG black, FDM** | | |
| `stl/leg_foot_a.stl` | 2 | 5 walls |
| `stl/leg_foot_b.stl` | 2 | 5 walls |
| `stl/waist_rear.stl` | 1 | closes the gap between the plates |
| `stl/waist_middle.stl` | 1 | closes the gap between the plates |
| `stl/waist_front.stl` | 1 | closes the gap between the plates |
| `stl/mask.stl` | 1 | 3.5 mm |
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/wing_root_b.stl` | 2 | 2 walls, 8 % infill, glue to the stub |
| `stl/wing_root_a.stl` | 2 | 2 walls, 8 % infill, glue to the stub |
| `stl/canopy_rear.stl` | 1 | 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy |
| `stl/canopy_middle.stl` | 1 | 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy |
| `stl/canopy_front.stl` | 1 | 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy |
| **ASA white, FDM** | | |
| `stl/logo_inlay.stl` | 1 | printed together with the canopy, cut at the joint |
| **ASA, pearl or light grey, FDM** | | |
| `stl/belly_rear.stl` | 1 | 1.8 mm wall |
| `stl/belly_middle.stl` | 1 | 1.8 mm wall |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/belly_front.stl` | 1 | 1.8 mm wall |
| `stl/tail_left.stl` | 1 | never carbon filled: it holds the antennas |
| `stl/tail_right.stl` | 1 | never carbon filled: it holds the antennas |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.* `logo_inlay` goes inside the canopy as a second colour. If the service prints one colour, leave it out and paint the recess.

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/lower_plate_2p5mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **2.5 mm**, matt |
| `dxf/upper_plate_2p5mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **2.5 mm**, matt |
| `step/gimbal_plate.step` | 1 | Carbon plate 4.5 mm, or aluminium 4 mm |
| 25 x 22 mm woven carbon tube, long part of the arm | 4 | Cut to **318.8 mm**, +-0.3 mm. Drill at home, with the printed part as a guide |
| 25 x 22 mm woven carbon tube, short part of the arm | 4 | Cut to **80.7 mm**, +-0.3 mm. Drill at home, with the printed part as a guide |
| 16 x 14 mm woven carbon tube, legs | 4 | Cut to **288.8 mm**, +-0.3 mm. Drill at home, with the printed part as a guide |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

Ask also for a price of `motor_mount` and `arm_clamp` in aluminium 6082, for the second aircraft. Take the shape from `step/QN210.step.zip`.

## 4. Turned feet

4 pieces, brass, dome 18 mm, stud M5x6, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | T-Motor (LIGPOWER) Antigravity MN6007 II KV160, 12S | 120 EUR | [shop or maker](https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html) | China (unverified) |
| 4 | T-Motor P21x6.3 carbon, 2 CW + 2 CCW | 70 EUR | [shop or maker](https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html) | China (unverified) |
| 4 | T-Motor FLAME 60A 12S | 95 EUR | [shop or maker](https://store.tmotor.com/product/flame-60a-12s-V2-esc.html) | China (unverified) |
| 1 | CubePilot Cube Orange+ standard set with ADS-B carrier board (ArduPilot) | 510 EUR | [shop or maker](https://www.lumenier.com/products/cubepilot-the-cube-orange-standard-set) | Taiwan or Australia (unverified) |
| 1 | 12S power monitor and step-downs: 5.2 V 6 A, 12 V 5 A | 90 EUR | any | unknown |
| 2 | Tattu G-Tech semi-solid 6S 22 Ah, 488 Wh, 193x76x59 mm, two in series | 433 EUR | [shop or maker](https://gensace.de/products/tattu-semi-solid-state-300wh-kg-22000mah-10c-22-2v-6s1p-g-tech-lipo-battery-pack-with-xt90s-f.oembed) | China (unverified) |
| 2 | 868 MHz sleeve dipole, SMA lead | 12 EUR | any | unknown |
| 1 | Raspberry Pi 5 8 GB | 95 EUR | [shop or maker](https://www.raspberrypi.com/products/raspberry-pi-5/) | UK (unverified) |
| 1 | Raspberry Pi AI HAT+ 26 TOPS (Hailo-8) | 110 EUR | [shop or maker](https://www.raspberrypi.com/products/ai-hat/) | UK, accelerator from Israel (unverified) |
| 1 | Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP | 30 EUR | any | unknown |
| 2 | 2.4 GHz antenna, U.FL lead | 4 EUR | any | unknown |
| 2 | Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697) | 95 EUR | [shop or maker](https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html) | unknown |
| 1 | SIYI ZR10 gimbal, 10x optical zoom (the rail also takes a ZT6 (197 g) or a ZT30 (854 g)) | 680 EUR | [shop or maker](https://balticdrones.eu/products/fpv-hd-camera-siyi-zr10-4mp-10x-optical-zoom-gimbal) | China (unverified) |
| 1 | InfiRay Tiny1-C 256x192 thermal core with USB adapter | 250 EUR | [shop or maker](https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html) | China (unverified) |
| 1 | LightWare SF45/B scanning lidar, 50 m | 660 EUR | [shop or maker](https://www.mybotshop.de/Lightware-SF45-B-50m-320-LiDAR_3) | South Africa or USA (unverified) |
| 1 | Holybro DroneCAN H-RTK F9P Helical with compass | 205 EUR | [shop or maker](https://holybro.com/products/dronecan-h-rtk-f9p-helical) | China (unverified), receiver from Switzerland |
| 1 | Drone Rescue Systems DRS-10 class parachute, 5-10 kg | 1500 EUR | [shop or maker](https://www.unmannedsystemstechnology.com/company/drone-rescue-systems/drs-15-drone-parachute-system/) | Austria (unverified) |
| 1 | 77 mm 8 ohm 15 W waterproof horn speaker with class D amplifier | 35 EUR | any | unknown |
| 1 | Two 20 W white LEDs on one aluminium core, with driver | 30 EUR | any | unknown |
| 1 | Green strobe, red and green side lights | 8 EUR | any | unknown |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 4 | Folding joint for 25 mm tube, machined aluminium, with thumb lock | 16 EUR | any | unknown |
| 1 | Wires 10-14 AWG, XT90S, series lead, capacitors, connectors, sleeves | 70 EUR | any | unknown |
| 1 | EPDM gaskets, coating, pressure vents | 25 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M4x35 with lock nut (clamps)
* 4 x M4x35 with lock nut (motor mounts)
* 16 x M4x12 with washer (motors; check depth)
* 2 x M4x16 with nut (tail)
* 6 x M3x50 (shells)
* 6 x M3 heat insert, 5.7 mm long, 4.2 mm outside
* 6 x M3 aluminium spacer, 25 mm long, 7 mm outside, through hole
* 4 x M3x12 (gimbal), 4 x M2.5x10 (lidar)
* 8 x M3 soft spacer (boards)
* Epoxy for carbon, 2 x 50 g
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board
* 1 x Halt: flight termination independent of the autopilot
* 1 x Solid-state switch between battery and ESC, 80 V, 150 A, driven only by Halt
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 56x34x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first: it is the only one that is drawn. Follow its bring-up page. Do not order the others until their design has been reviewed. The marking plate goes out from `../marking/QN210-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
