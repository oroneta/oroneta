# Order for one Pro (QN210)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **8394 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* Halt is not finished yet. **Without it, this drone does not fly free.**
* The motor's screw circle of 25 mm is not confirmed. Measure a motor before you print the nacelles.
* **Parachute: write to its maker first.** The questions are [below](README.md#parachute).
* Lidar: the computer reads it. Support in ArduPilot for the Mid-360 or the OS0 is not confirmed, so the distances reach the autopilot by MAVLink from our program.
* Printed nodes and nacelles carry the aircraft: load test before the first flight.
* Two packs in series: always charged and replaced as a pair.
* Battery: buy the 10C pack, TARBG3022K06S10X, about 1.8 kg. The 5C pack of the same name weighs 2250 g. The shop gives 60 A steady and 90 A for 15 s, not the 220 A that 10C suggests: set the [limit in the autopilot](README.md#time-heat-and-view).

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/node_a.stl` | 2 | 6 walls, 40 % infill: clamps the arm tube on the plate |
| `stl/nacelle_front_a.stl` | 1 | 4 walls, 25 % infill |
| `stl/node_b.stl` | 2 | 6 walls, 40 % infill: clamps the arm tube on the plate |
| `stl/nacelle_front_b.stl` | 1 | 4 walls, 25 % infill |
| `stl/nacelle_rear_b.stl` | 1 | 4 walls, 25 % infill |
| `stl/nacelle_rear_a.stl` | 1 | 4 walls, 25 % infill |
| `stl/chute_saddle_front.stl` | 1 | PA6-CF: takes the opening force of the parachute into the plate |
| `stl/chute_saddle_rear.stl` | 1 | glued into the rear belly |
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/shoulder_front_a.stl` | 1 | 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `stl/sleeve_a.stl` | 2 | 0.9 mm wall: slides over the tube, carries no load |
| `stl/leg_a.stl` | 2 | 1.2 mm wall, two halves glued over the spar |
| `stl/shoulder_front_b.stl` | 1 | 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `stl/sleeve_b.stl` | 2 | 0.9 mm wall: slides over the tube, carries no load |
| `stl/leg_b.stl` | 2 | 1.2 mm wall, two halves glued over the spar |
| `stl/shoulder_rear_b.stl` | 1 | 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `stl/shoulder_rear_a.stl` | 1 | 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `stl/canopy_front.stl` | 1 | 1.3 mm wall |
| `stl/canopy_rear.stl` | 1 | 1.3 mm wall; screwed on the tongue |
| `stl/fin_top_left.stl` | 1 | never carbon filled: it holds an antenna |
| `stl/fin_low_left.stl` | 1 | never carbon filled |
| `stl/fin_top_right.stl` | 1 | never carbon filled: it holds an antenna |
| `stl/fin_low_right.stl` | 1 | never carbon filled |
| **ASA, graphite, FDM** | | |
| `stl/arm_ring.stl` | 4 | solid: carries shoulder and sleeve |
| `stl/belly_front.stl` | 1 | 1.3 mm wall |
| `stl/belly_rear.stl` | 1 | 1.3 mm wall |
| `stl/battery_tray.stl` | 1 | 1.3 mm wall: comes off with four screws |
| `stl/chute_lid.stl` | 1 | 1.6 mm, held by four 1 mm nylon pins that the parachute breaks |
| `stl/eye_top_ring.stl` | 1 | ASA graphite |
| `stl/eye_low_ring.stl` | 1 | ASA graphite |
| `stl/lidar_plate.stl` | 1 | 3 walls, 20 % infill: a wedge that holds the lidar level |
| **PETG black, FDM** | | |
| `stl/shoe.stl` | 4 | 5 walls: keeps the contact away from the carbon |
| `stl/gnss_mast.stl` | 1 | PETG |
| **PETG, glossy black, FDM, polished and lacquered** | | |
| `stl/nose_glass.stl` | 1 | polished and lacquered |
| `stl/face.stl` | 1 | holds both eyes |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/plate_2p0mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **2.0 mm**, matt |
| `dxf/switch_plate_2p0mm.dxf` | 1 | Carbon fibre plate, 3K twill, quasi-isotropic, **2.0 mm**, matt |
| 30 x 27 mm woven carbon tube, arm in one piece | 4 | Cut to **339.0 mm**, +-0.3 mm. Drill at home, with the printed part as a guide |
| Oval carbon tube 26 x 9 mm, 1 mm wall, leg, to the drawing | 4 | Cut to **170.0 mm**, +-0.3 mm. Drill at home, with the printed part as a guide |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

`switch_plate` is **aluminium 6082, 2 mm**, not carbon. Ask also for a price of `node` and `nacelle` in aluminium 6082, for the second aircraft: the shape is in `stl/`.

## 4. Turned feet

4 pieces, brass, dome 18 mm, tapped M3 for the cable lug, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | T-Motor (LIGPOWER) Antigravity MN6007 II KV160, 12S | 120 EUR | [shop or maker](https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html) | China (unverified) |
| 4 | T-Motor P21x6.3 carbon, 2 CW + 2 CCW, tips painted violet | 70 EUR | [shop or maker](https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html) | China (unverified) |
| 4 | T-Motor FLAME 60A 12S | 95 EUR | [shop or maker](https://store.tmotor.com/product/flame-60a-12s-V2-esc.html) | China (unverified) |
| 1 | CubePilot Cube Orange+ standard set with ADS-B carrier board (ArduPilot) | 510 EUR | [shop or maker](https://www.lumenier.com/products/cubepilot-the-cube-orange-standard-set) | Taiwan or Australia (unverified) |
| 1 | 12S power monitor and step-downs: 5.2 V 6 A, 12 V 5 A, 19 V 3 A for the Jetson on its own rail | 90 EUR | any | unknown |
| 2 | Tattu G-Tech semi-solid 6S 22 Ah, 488 Wh, 193x76x59 mm, two in series | 433 EUR | [shop or maker](https://gensace.de/products/tattu-semi-solid-state-300wh-kg-22000mah-10c-22-2v-6s1p-g-tech-lipo-battery-pack-with-xt90s-f.oembed) | China (unverified) |
| 2 | 868 MHz sleeve dipole, bare, U.FL lead, one in each fin | 12 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 (runs Ave), with two 1 kOhm resistors | 8 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html) | China (unverified) |
| 1 | NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD | 650 EUR | [shop or maker](https://www.forecr.io) | module USA design, carrier Turkey (unverified) |
| 1 | Arducam IMX477 board with 90 deg M12 lens, right eye | 60 EUR | [shop or maker](https://www.arducam.com) | China (unverified) |
| 1 | Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP | 30 EUR | any | unknown |
| 2 | 2.4 GHz antenna, U.FL lead | 4 EUR | any | unknown |
| 2 | Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697) | 95 EUR | [shop or maker](https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html) | unknown |
| 1 | SIYI ZR10 gimbal, 10x optical zoom (a ZT6 (197 g) or a ZT30 (854 g) needs its own plate) | 680 EUR | [shop or maker](https://www.manualslib.com/manual/2833934/Siyi-Zr10.html) | China (unverified) |
| 1 | InfiRay Tiny1-C 256x192 thermal core with USB adapter, left eye | 250 EUR | [shop or maker](https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html) | China (unverified) |
| 1 | Germanium window 16 x 0.7 mm, anti-reflection coating, for the thermal camera | 45 EUR | any | unknown |
| 1 | Livox Mid-360, 360 x 59 deg, 40 m on dark surfaces | 900 EUR | [shop or maker](https://www.livoxtech.com/mid-360) | China (unverified) |
| 1 | ARK RTK GPS (u-blox F9P) with a two-band patch antenna | 640 EUR | [shop or maker](https://arkelectron.com/product/ark-rtk-gps/) | USA, receiver from Switzerland |
| 1 | Drone Rescue Systems DRS-10 parachute, 5 to 10 kg, no pyrotechnics | 1500 EUR | [shop or maker](https://www.unmannedsystemstechnology.com/wp-content/uploads/2022/05/DRS-Product-Portfolio.pdf) | Austria |
| 1 | 50 mm 8 ohm 10 W waterproof speaker with class D amplifier | 22 EUR | any | unknown |
| 1 | Two 20 W white LEDs on one aluminium core, with driver | 30 EUR | any | unknown |
| 1 | Green strobe on the back, red and green side lights on the front motors, violet line, driver | 12 EUR | any | unknown |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 2 | Fan 40x40x10 mm, 12 V, IP67 or coated | 9 EUR | any | unknown |
| 1 | XT90S, series lead, MT30 at each arm root, signal plugs, 1000 uF 63 V capacitor at each ESC | 45 EUR | any | unknown |
| 1 | Conformal coating, adhesive, two pressure vents | 18 EUR | any | unknown |
| 4 | Carbon tube 30x27 mm, roll wrapped, E 60 GPa or more, 339 mm long | 14 EUR | any | unknown |
| 4 | Carbon tube, oval 26x9 mm, 1 mm wall, 170 mm, one bend (or two pieces glued in a sleeve) | 16 EUR | any | unknown |
| 1 | Silicone wire: 14 AWG in the arms, 10 AWG at the battery, 16 AWG to the feet, signal leads | 45 EUR | any | unknown |
| 1 | Straps for the batteries, cable ties, foam pads | 8 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M4x14 with lock nut (nodes to the plate)
* 16 x M3x35 with lock nut (nodes and nacelles on the tubes)
* 16 x M3x10 with washer (motors; check depth)
* 6 x M3x10 and 6 x M3 heat insert, 5.7 mm long, 4.2 mm outside (canopy)
* 4 x captive M4x18 and 4 x aluminium post, 7 mm outside, tapped M4, 58 mm long (battery tray)
* 4 x M2.5x8 (gimbal), 4 x M3x10 (lidar)
* 4 x M3x8 (plate of the Halt switch)
* 8 x M3 soft spacer (boards)
* Epoxy for carbon, 2 x 50 g
* EPDM foam strip 1.6 x 3 mm, 2 m
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board
* 1 x Halt: flight termination independent of the autopilot
* 1 x Solid-state switch between battery and ESC, 80 V, 60 A steady, 150 A peak, driven only by Halt
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 56x34x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first and follow its bring-up page. The state of the others is in `../boards/README.md`. Do not order them until their design has been reviewed. The marking plate goes out from `../marking/QN210-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
