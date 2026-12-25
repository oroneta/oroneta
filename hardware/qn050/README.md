> **Replaced by the [QN060](../qn060/README.md). Not for new work.**

# Mini (QN050)

It arrives first and confirms: camera, thermal camera, light, and a computer that detects on board. It can end its flight without the autopilot.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Mini](render/three_quarter.png)

| | |
|---|---|
| Propeller | 5 inch |
| Mass, ready to fly | 1053 g |
| Hover, keeping 20 % | 17 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 12 m/s |
| Thrust to weight | 2.7 |
| Nest | S |
| ARIS radios | 2 |
| Parts, one unit | about 901 EUR |
| Computer check | PASS |

## Look before you print

* Halt is not designed yet. **Without it, this drone does not fly free.**
* It passes 900 g, so it changes legal class. See the regulation page.
* Heat of the computer inside a closed body.
* Water: gasket and coating are a design for rain, not a certified grade.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `canopy.stl` | 1 | ASA night blue | 240 x 69 x 53 | 54 g | ASA, 1.6 mm wall, prints on its open edge |
| `logo_inlay.stl` | 1 | ASA white | 92 x 62 x 35 | 1 g | second colour, printed together with canopy |
| `belly.stl` | 1 | ASA pearl | 188 x 69 x 33 | 34 g | ASA, 1.6 mm wall, prints on its open edge |
| `throat.stl` | 1 | ASA violet | 52 x 64 x 31 | 10 g | ASA violet, prints on its open edge |
| `mask.stl` | 1 | PETG | 46 x 42 x 3 | 4 g | PETG black, 3 mm, lenses glued with silicone |
| `leg_left.stl` | 2 | PA6-CF | 14 x 25 x 46 | 3 g | PA6-CF or PETG, 4 walls, 40 % infill |
| `leg_right.stl` | 2 | PA6-CF | 14 x 25 x 46 | 3 g | PA6-CF or PETG, 4 walls, 40 % infill |
| `tail_fork.stl` | 1 | ASA violet | 94 x 92 x 9 | 11 g | ASA or PETG, never carbon filled: it holds the antennas |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* `logo_inlay.stl` is printed inside the canopy, as a second colour. Load both files without moving them apart. With one colour: print the canopy alone and paint the recess white.
* The slicer must show walls everywhere. Some edges of the logo and of the screw posts are thinner than one line: look at them before printing.
* Never print the tail with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* Main plate: 4 mm carbon, cut wet. Round the edges with 240 grit and seal them with thin glue.

Cut parts:

* main_plate: 3K carbon plate 4.0 mm, 0 deg swept arms

Files: `dxf/main_plate_4mm.dxf`

## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| iFlight XING-E Pro 2207 1800KV | 4 | 34 g | 16 EUR |
| HQProp 5x4.3x3 V2S, 2 CW + 2 CCW | 4 | 4 g | 1 EUR |
| MicoAir743v2-AIO-35A: ArduPilot autopilot | 1 | 10 g | 82 EUR |
| Molicel INR-21700-P50B 5000 mAh cell | 6 | 70 g | 5 EUR |
| Pack extras: nickel, 10k NTC, balance lead, XT60, wrap | 1 | 26 g | 9 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm | 1 | 5 g | 25 EUR |
| 868 MHz quarter-wave whip, 82 mm, U.FL lead | 1 | 3 g | 5 EUR |
| 2.4 GHz video antenna, U.FL lead | 1 | 2 g | 3 EUR |
| Seeed XIAO ESP32S3 | 1 | 3 g | 8 EUR |
| Radxa Zero 3W 2 GB | 1 | 12 g | 32 EUR |
| Raspberry Pi Camera V2 | 1 | 5 g | 25 EUR |
| InfiRay Tiny1-C 256x192 thermal core with USB adapter | 1 | 8 g | 250 EUR |
| HGLRC M100-5883 GNSS and compass | 1 | 8 g | 20 EUR |
| MicoAir MTF-01P optical flow and 12 m lidar | 1 | 8 g | 32 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| Video radio module, replaceable, in a USB 2.0 bay of 35x25x8 mm | 1 | 5 g | 14 EUR |
| Halt: flight termination independent of the autopilot | 1 | 14 g | 38 EUR |
| Solid-state battery switch 2x 40 V MOSFET, 60 A, driven only by Halt | 1 | 8 g | 12 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| White 3 W LEDs | 1 | 9 g | 12 EUR |
| 5 V 3 A step-down for the computer | 1 | 5 g | 7 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 8 g | 16 EUR |
| Wires, connectors, 470 uF 35 V capacitor, straps, heatshrink | 1 | 34 g | 12 EUR |
| 1 mm EPDM foam gasket and conformal coating | 1 | 4 g | 4 EUR |
| Marking plate 36x22x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 1 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Press the inserts: M2.5 in the canopy, M3 in the legs.
2. Screw the motors, 4 x M3x8 each with a 1 mm washer, 1.0 Nm, thread lock.
3. Mount the autopilot board under the plate, M3, soft spacers. Mount Pluma behind it, and the computer in front.
4. Mount Halt and its switch at the back. **The switch goes between battery and autopilot board.** Halt has its own cell.
5. Solder motors, XT60 and the 470 uF capacitor. Cover carbon edges where wires pass.
6. Screw the tail, 2 x M3x12 with nuts. Left tip 868 MHz, right tip 2.4 GHz.
7. Screw the legs, 2 x M3x10 each. Wire the contacts: left +, right -.
8. Mount cameras and lights in the mask, with silicone.
9. Fit GNSS on the canopy shelf, and remote identification.
10. Put the video module in its bay, 2 x M2.
11. Coat the boards. Do not coat plugs, barometer or cameras.
12. Glue the 1 mm gasket and close both shells, 6 x M2.5, 0.3 Nm.
13. Battery over the plate, two straps.
14. Glue the marking plate.

## Wiring

| From | To | Note |
|---|---|---|
| Battery 6S | Halt switch, then autopilot board | 14 AWG, XT60 |
| Halt | Own receiver, own 1S cell, switch | Nothing else, but one signal through an opto-coupler |
| Motors 1 to 4 | Pads M1 to M4 | 3 wires each |
| Pluma TX, RX | Ave (XIAO) serial 1 | 115200, 3.3 V |
| Ave D4, D5 | Autopilot serial 1 | MAVLink, 921600 |
| Computer UART TX, RX, GND | Ave D7, D6, GND | 115200, 1 k in series in each signal. No power wire, no USB |
| Charge board PA9 | Ave D8 | One wire for both directions, 9600, 1 k in series, and GND |
| Computer | Own 5 V 3 A supply | Not from the autopilot |
| Video module | Computer, USB | 5 V 0.5 A |
| GNSS and compass | Autopilot serial 3 and I2C |  |
| Flow sensor MTF-01P | Autopilot serial 2 |  |
| Remote identification | Autopilot serial 4 | own fuse |
| ELRS receiver | Autopilot serial 6 | CRSF |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one: order and direction.
5. **Halt: five cuts.** Then disconnect the autopilot's signal and cut again.
6. Thermal camera: it must see a hand at 5 m.
7. ARIS, video, remote identification and pilot link, all on, for one hour.

## First flight, tethered

1. Outdoors, wind under 4 m/s. Nobody closer than 15 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.
8. Fire Halt at 0.5 m, over a mat.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/QN050.step.zip`: the whole assembly. `stl/`, `dxf/`: to make it. `web/QN050.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
