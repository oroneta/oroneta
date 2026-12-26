# Order for one Micro (QN035)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **469 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* **The real mass.** 250 g is the line of the law: weigh the parts before you glue them.
* The motor's screw circle of 9 mm: measure it before printing the pods.
* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Do not leave it switched on in the sun without a Nest or wind: see [the figures](README.md#time-heat-and-arms).
* Fit one pod, one leg and one sleeve before you print all four.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **ASA, very light grey, FDM (or night blue for the dark finish)** | | |
| `stl/arm_sleeve_front_a.stl` | 1 | one line of 0.45 mm: carries no load |
| `stl/arm_sleeve_front_b.stl` | 1 | one line of 0.45 mm: carries no load |
| `stl/arm_sleeve_rear_b.stl` | 1 | one line of 0.45 mm: carries no load |
| `stl/arm_sleeve_rear_a.stl` | 1 | one line of 0.45 mm: carries no load |
| `stl/canopy.stl` | 1 | 0.65 mm wall; one screw, for the battery |
| `stl/fin_left.stl` | 1 | never carbon filled: it holds an antenna |
| `stl/fin_right.stl` | 1 | never carbon filled: it holds an antenna |
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/pod_front_a.stl` | 1 | solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `stl/pod_front_b.stl` | 1 | solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `stl/pod_rear_b.stl` | 1 | solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `stl/pod_rear_a.stl` | 1 | solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `stl/core.stl` | 1 | solid, 4 walls |
| `stl/clamp.stl` | 1 | solid: holds the four tubes |
| **ASA, graphite, FDM** | | |
| `stl/leg_front_a.stl` | 1 | 0.8 mm wall, closed foot |
| `stl/leg_front_b.stl` | 1 | 0.8 mm wall, closed foot |
| `stl/leg_rear_b.stl` | 1 | 0.8 mm wall, closed foot |
| `stl/leg_rear_a.stl` | 1 | 0.8 mm wall, closed foot |
| `stl/mask.stl` | 1 | 0.65 mm wall: chin, eye tunnel, brow and crest in one |
| `stl/belly.stl` | 1 | 0.65 mm wall |
| **PETG, smoked, clear enough to guess the boards behind, FDM** | | |
| `stl/hood_left.stl` | 1 | 0.65 mm; or polycarbonate sheet formed over this part |
| `stl/hood_right.stl` | 1 | 0.65 mm; or polycarbonate sheet formed over this part |
| **PETG, clear or violet, FDM** | | |
| `stl/light_line.stl` | 1 | over a violet LED strip; glued on mask and hood |
| **PETG black, FDM** | | |
| `stl/battery_tray.stl` | 1 | 0.8 mm; glued on the core |
| `stl/board_rack.stl` | 1 | 0.9 mm: one sees it through the hood, so print it clean |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

## 3. Carbon workshop

| File or part | Pieces | Material |
|---|---|---|
| `dxf/arm_tube_8x6x71mm.dxf`: drawing of the end | 4 | Carbon tube 8 x 6 mm, along the fibre 100 GPa or more, cut to **71 mm**, +-0.3 mm. Ends straight and sealed with thin epoxy |

Tell the workshop: *scale 1:1 in millimetres; all lines are cuts; tolerance +-0.1 mm; holes to nominal size.*

## 4. Turned feet

4 pieces, brass, hollow dome 5.4 mm, 0.3 g, pin of 1.5 mm for the wire, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 5. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | T-Motor F1404 KV2900 | 16 EUR | [shop or maker](https://www.ligpower.com/product/f1404-kv3800-fpv-motor.html) | China (unverified) |
| 4 | HQProp T3.5x2x3, 2 CW + 2 CCW | 1 EUR | [shop or maker](https://www.hqprop.com) | China (unverified) |
| 1 | MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board | 82 EUR | [shop or maker](https://micoair.com/flightcontroller_micoair743v2_aio_35a/) | China (unverified) |
| 1 | GNB 850 mAh 4S LiHV 15.2 V 60C, XT30, 73x32x18 mm | 22 EUR | [shop or maker](https://pyrodrone.com/products/gaoneng-gnb-850mah-4s-15-2v-60c-120c-xt30) | China (unverified) |
| 1 | 868 MHz wire, 45 mm, with a loading coil at its foot and a 60 mm copper strip in the tail as its other half, U.FL lead | 5 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video) (plugs into two 7-pin sockets: this is the replaceable video module of the Micro) | 15 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) | China (unverified) |
| 1 | 2.4 GHz video antenna, U.FL lead | 3 EUR | any | unknown |
| 1 | Flywoo GOKU GM10 Mini V3 GNSS with compass | 20 EUR | [shop or maker](https://www.flywoo.net/products/goku-gm10-mini-v3-gps-w-compass) | China (unverified) |
| 1 | MicoAir MTF-02P optical flow and 6 m lidar | 20 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-02p) | China (unverified) |
| 1 | Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave | 14 EUR | [shop or maker](https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3) | China (unverified) |
| 1 | Dronetag BS direct remote ID | 85 EUR | [shop or maker](https://newbeedrone.com/products/dronetag-bs) | Czechia (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | White 0.5 W light under the eye, green strobe in the tail, red and green side lights, violet line | 6 EUR | any | unknown |
| 1 | Wires, XT30, 220 uF 35 V capacitor, strap | 6 EUR | any | unknown |
| 4 | Pultruded carbon tube 8x6 mm, high modulus (100 GPa along the tube), 71 mm. A common one of 60 GPa also passes, with less room | 3 EUR | any | to choose |
| 1 | Epoxy, clear UV lacquer, silicone, thread lock | 4 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three), GNSS and antenna.

## 6. Screws and small things

* 16 x M2x5 titanium (motors)
* 6 x M2x7 titanium (clamp)
* 5 x M2x8 titanium (4 shells, 1 canopy)
* 4 x M2x5 titanium (legs)
* 8 x M2 soft spacer, 3 mm (boards)
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 7. Boards and plates of our own

* 1 x Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 28x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first and follow its bring-up page. The state of the others is in `../boards/README.md`. Do not order them until their design has been reviewed. The marking plate goes out from `../marking/QN035-prototype.svg`, **without the seal**.

## 8. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
