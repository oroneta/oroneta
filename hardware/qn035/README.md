# Micro (QN035)

A cheap and light pair of eyes, under 250 g. One printed frame with ribs, two thin shells.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Micro](render/three_quarter.png)

| | |
|---|---|
| Propeller | 3.5 inch |
| Mass, ready to fly | 243 g |
| Hover, keeping 20 % | 11 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 8 m/s |
| Thrust to weight | 5.3 |
| Nest | S |
| ARIS radios | 1 |
| Parts, one unit | about 394 EUR |
| Computer check | PASS |

## Look before you print

* **The real mass.** The margin to 250 g is small.
* The arm's first mode is below the propeller speed at hover, but the motor crosses it when it starts. Tap test.
* It has no camera that looks down, so it cannot land on the Nest alone yet.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `frame.stl` | 1 | PA6-CF | 140 x 164 x 8 | 36 g | PA6-CF, 100 % infill, 4 walls, dry filament; ribs up, no supports |
| `canopy.stl` | 1 | ASA night blue | 152 x 48 x 28 | 12 g | ASA, 1.0 mm wall (2 lines of 0.5 mm) |
| `logo_inlay.stl` | 1 | ASA white | 56 x 38 x 11 | 0 g | second colour, printed together with canopy |
| `belly.stl` | 1 | ASA pearl | 114 x 46 x 16 | 7 g | ASA, 1.0 mm wall |
| `throat.stl` | 1 | ASA violet | 38 x 45 x 15 | 3 g | ASA violet, 1.0 mm wall |
| `mask.stl` | 1 | PETG | 24 x 25 x 2 | 1 g | PETG black, 2.2 mm |
| `leg.stl` | 4 | PETG | 17 x 5 x 24 | 1 g | PETG, solid |
| `tail_fork.stl` | 1 | ASA violet | 62 x 67 x 6 | 3 g | ASA, never carbon filled: it holds the antennas |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* `logo_inlay.stl` is printed inside the canopy, as a second colour. Load both files without moving them apart. With one colour: print the canopy alone and paint the recess white.
* The slicer must show walls everywhere. Some edges of the logo and of the screw posts are thinner than one line: look at them before printing.
* Never print the tail with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* The frame is printed upside down, ribs up, solid. If you have no PA6-CF, use PETG-CF for the first fit, not for flying.


## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| T-Motor F1404 KV2900 | 4 | 9 g | 16 EUR |
| HQProp T3.5x2x3, 2 CW + 2 CCW | 4 | 2 g | 1 EUR |
| MicoAir743v2-AIO-35A: ArduPilot autopilot | 1 | 10 g | 82 EUR |
| GNB 850 mAh 4S LiHV 15.2 V 60C, XT30, 73x32x18 mm | 1 | 73 g | 22 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm | 1 | 5 g | 25 EUR |
| 868 MHz quarter-wave whip, 82 mm, U.FL lead | 1 | 2 g | 4 EUR |
| Seeed XIAO ESP32S3 Sense with OV3660 camera | 1 | 6 g | 15 EUR |
| 2.4 GHz video antenna, U.FL lead | 1 | 1 g | 3 EUR |
| HGLRC M100-5883 GNSS and compass | 1 | 8 g | 20 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| Green strobe, red and green side lights | 1 | 2 g | 4 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 3 g | 10 EUR |
| Wires, XT30, 220 uF 35 V capacitor, strap | 1 | 11 g | 6 EUR |
| Marking plate 28x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 1 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Clean the frame and weigh it: 36 g or less.
2. Press the M2 inserts into the canopy.
3. Screw the motors, 4 x M2x5 each, with thread lock. Check that the screw does not touch the winding.
4. Mount the autopilot board under the plate on soft spacers, M2, arrow to the nose. Solder motors, XT30 and capacitor.
5. Mount Pluma behind it, with silicone on both plugs.
6. Screw the tail, 2 x M1.6x6. Left tip 868 MHz, right tip 2.4 GHz.
7. Screw the legs, 2 x M1.6x5 each, by hand. Wire the contacts: left +, right -.
8. Fit GNSS on its shelf in the canopy, remote identification and camera in front.
9. Fit the mask with silicone.
10. Close belly and canopy with 4 x M2x12, 0.15 Nm.
11. Battery on top of the plate, held by the strap through the slots.
12. Glue the marking plate in its recess. Weigh the drone.

## Wiring

| From | To | Note |
|---|---|---|
| Motors 1 to 4 | Pads M1 to M4 of the autopilot board | 3 wires each |
| Battery 4S | XT30, then board | 18 AWG, 220 uF capacitor |
| Pluma TX, RX | Ave (XIAO) serial 1 | 115200, 3.3 V |
| Ave TX, RX | Autopilot serial 1 | MAVLink, 115200 |
| GNSS and compass | Autopilot serial 3 and I2C | 115200 |
| Remote identification | Autopilot serial 4 | MAVLink, 57600, own fuse |
| ELRS receiver | Autopilot serial 6 | CRSF |
| Feet | Charge board, then battery | 22 AWG |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one: order and direction.
5. GNSS outdoors: 12 satellites or more, video on.
6. A telephone must read the remote identification.
7. ARIS: 1000 messages at 100 m.

## First flight, tethered

1. Outdoors, wind under 3 m/s. Nobody closer than 10 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/QN035.step.zip`: the whole assembly. `stl/`, `dxf/`: to make it. `web/QN035.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
