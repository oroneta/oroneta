# Plus (QN100)

The patrol drone. Two fisheye cameras, above and below, see all around it at once. Two ARIS radios, so it can repeat orders to the small ones.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Plus](render/three_quarter.png)

| | |
|---|---|
| Propeller | 10 inch |
| Mass, ready to fly | 2572 g |
| Hover, keeping 20 % | 21 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 12 m/s |
| Thrust to weight | 3.1 |
| Nest | M |
| ARIS radios | 2 |
| Parts, one unit | about 1924 EUR |
| Computer check | PASS |

## Look before you print

* The arms' first mode is inside the range of propeller speeds. Tap test and notch filter before flying.
* The motor's screw circle of 19 mm is assumed: measure it before printing.
* Pluma Duo and Halt are not drawn yet.
* It has no parachute: no people below.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `arm_clamp.stl` | 4 | PA6-CF | 42 x 43 x 16 | 8 g | PA6-CF, 5 walls, 50 % infill |
| `motor_mount.stl` | 4 | PA6-CF | 44 x 56 x 23 | 17 g | PA6-CF, 5 walls, 50 % infill, epoxy to the tube |
| `leg_right.stl` | 2 | PA6-CF | 125 x 35 x 33 | 12 g | PA6-CF, 4 walls, 25 % infill, lies on its side |
| `leg_left.stl` | 2 | PA6-CF | 125 x 35 x 33 | 12 g | PA6-CF, 4 walls, 25 % infill, lies on its side |
| `wing_root_b.stl` | 2 | ASA night blue | 71 x 57 x 20 | 6 g | ASA, 2 walls, 8 % infill, glue to the tube |
| `wing_root_a.stl` | 2 | ASA night blue | 71 x 57 x 20 | 6 g | ASA, 2 walls, 8 % infill, glue to the tube |
| `canopy_rear.stl` | 1 | ASA night blue | 245 x 96 x 53 | 61 g | ASA, 1.6 mm wall; bond or bolt to the front half with the joint ring |
| `canopy_front.stl` | 1 | ASA night blue | 110 x 94 x 52 | 33 g | ASA, 1.6 mm wall |
| `logo_inlay.stl` | 1 | ASA white | 123 x 84 x 34 | 2 g | second colour, printed together with canopy |
| `belly.stl` | 1 | ASA pearl | 245 x 96 x 57 | 76 g | ASA, 1.6 mm wall |
| `throat.stl` | 1 | ASA violet | 110 x 94 x 57 | 38 g | ASA violet, 1.6 mm wall |
| `waist_rear.stl` | 1 | PETG | 242 x 95 x 16 | 15 g | PETG, closes the gap between the plates |
| `waist_front.stl` | 1 | PETG | 101 x 93 x 16 | 6 g | PETG, closes the gap between the plates |
| `mask.stl` | 1 | PETG | 81 x 52 x 3 | 12 g | PETG black, 3 mm |
| `tail_left.stl` | 1 | ASA violet | 165 x 90 x 16 | 20 g | ASA, never carbon filled: it holds the antennas |
| `tail_right.stl` | 1 | ASA violet | 165 x 90 x 16 | 20 g | ASA, never carbon filled: it holds the antennas |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* `logo_inlay.stl` is printed inside the canopy, as a second colour. Load both files without moving them apart. With one colour: print the canopy alone and paint the recess white.
* The slicer must show walls everywhere. Some edges of the logo and of the screw posts are thinner than one line: look at them before printing.
* Never print the tail with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* Plates: 2 mm carbon. Tubes: woven carbon 16 x 14 mm, cut with a diamond wheel. Round the edge and seal it.

Cut parts:

* lower_plate: 3K carbon plate 2.0 mm
* upper_plate: 3K carbon plate 2.0 mm
* arm_tube: woven carbon tube 16x14 mm, cut to length

Files: `dxf/lower_plate_2mm.dxf`, `dxf/upper_plate_2mm.dxf`

## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| BrotherHobby Avenger 3110 730KV, 6S | 4 | 76 g | 38 EUR |
| HQProp 10x5x3 glass-fibre nylon, 2 CW + 2 CCW | 4 | 17 g | 4 EUR |
| Holybro Tekko32 F4 4-in-1 50A AM32, 4-6S, 30.5x30.5 mm | 1 | 14 g | 80 EUR |
| Holybro Pixhawk 6C Mini | 1 | 39 g | 165 EUR |
| Power monitor and 5.2 V 5 A step-down for the computer, 12 V 2 A for lights and speaker | 1 | 32 g | 45 EUR |
| Molicel INR-21700-P50B 5000 mAh cell | 12 | 70 g | 5 EUR |
| Pack extras: nickel, 6S battery monitor, NTC, XT60, wrap | 1 | 55 g | 30 EUR |
| Pluma Duo: two ARIS-compatible radios | 1 | 9 g | 45 EUR |
| 868 MHz sleeve dipole, flexible, U.FL or SMA lead | 2 | 8 g | 9 EUR |
| Raspberry Pi 5 8 GB | 1 | 46 g | 95 EUR |
| Raspberry Pi AI HAT+ 13 TOPS | 1 | 34 g | 70 EUR |
| Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm | 1 | 15 g | 30 EUR |
| 2.4 GHz antenna, U.FL lead | 2 | 3 g | 4 EUR |
| Arducam 12.3 MP IMX477 with 220 deg fisheye lens | 2 | 16 g | 95 EUR |
| InfiRay Tiny1-C 256x192 thermal core with USB adapter | 1 | 8 g | 250 EUR |
| Holybro DroneCAN H-RTK F9P Helical with compass | 1 | 61 g | 205 EUR |
| MicoAir MTF-01P optical flow and 12 m lidar | 1 | 8 g | 32 EUR |
| 50 mm 8 ohm 5 W waterproof speaker with class D amplifier | 1 | 62 g | 18 EUR |
| Two 10 W white LEDs on one aluminium core, with driver | 1 | 24 g | 18 EUR |
| Green strobe, red and green side lights | 1 | 4 g | 6 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| Halt: flight termination independent of the autopilot | 1 | 14 g | 38 EUR |
| Solid-state switch between battery and ESC, 40 V, 120 A, driven only by Halt | 1 | 15 g | 22 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 12 g | 22 EUR |
| Wires, XT60, 1000 uF 35 V capacitor, connectors, straps, sleeves | 1 | 105 g | 30 EUR |
| EPDM gaskets, coating, pressure vent | 1 | 12 g | 12 EUR |
| Marking plate 44x28x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 2 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Cut the four tubes to 210 mm. Drill the 3.2 mm hole with the motor mount as a guide.
2. Clean the ends with 120 grit and alcohol. Glue the motor mounts with epoxy, all on a flat table, motors vertical. 24 hours.
3. Slide legs and wing roots on the tubes. Do not glue the legs until the end.
4. Close tubes and clamps between the two plates. M3x22 with nuts, 0.8 Nm, in a cross.
5. Screw the motors, 4 x M3x8, 0.5 Nm into the printed mount, with washers.
6. ESC on the lower plate, 30.5 mm, soft spacers. Halt switch between battery and ESC.
7. Pluma Duo behind the ESC. Autopilot, computer, video module and GNSS on the upper plate.
8. Tail halves, M3x12. Left tip backbone, right tip flock. Video antennas below.
9. Cameras in both shells with silicone, clean lenses, gloves.
10. Mask with thermal camera and lights.
11. Coat the boards, gasket, close both shells: 6 x M3x40, 0.5 Nm.
12. Glue the legs with a flat table as reference: the four feet must touch.
13. Glue the marking plate.

## Wiring

| From | To | Note |
|---|---|---|
| Battery 6S2P | Halt switch, then ESC | 12 AWG, XT60 |
| ESC | Autopilot outputs 1 to 4 | DShot, telemetry to a serial port |
| Power board | 5.2 V autopilot, 5.2 V computer, 12 V lights | Two separate 5.2 V rails |
| Pluma Duo TX, RX | Ave D1, D0 | 115200, 3.3 V |
| Ave (XIAO ESP32S3, its own chip) | 5 V from the autopilot's 5.2 V | 0.2 A. It must go on if the computer stops |
| Ave D4, D5 | Autopilot TELEM2 | MAVLink, 921600 |
| Computer UART TX, RX, GND | Ave D7, D6, GND | 115200, 1 k in series in each signal. No power wire, no USB |
| Charge board PA9 | Ave D8 | One wire for both directions, 9600, 1 k in series, and GND |
| Two fisheyes | Computer, CAM0 and CAM1 | MIPI, shielded |
| Thermal | Computer, USB 2.0 |  |
| Video module | Computer, USB 3 | Keep 40 mm from the GNSS: USB 3 makes noise |
| GNSS RTK | Autopilot CAN1 | DroneCAN |
| Flow and lidar | Autopilot serial |  |
| Remote identification | Autopilot serial | own fuse |
| Halt | Own receiver, own cell, switch | One signal through an opto-coupler |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one: order and direction.
5. Halt: five cuts. The autopilot must stay alive.
6. Both cameras joined in one 360 picture.
7. ARIS with both radios. See how much one deafens the other.
8. GNSS with everything on: RTK fixed in 2 minutes.

## First flight, tethered

1. Open field, wind under 5 m/s. Nobody closer than 20 m. Eye protection, fire extinguisher, and one person only for safety.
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
* `model.py`: the source. `step/QN100.step.zip`: the whole assembly. `stl/`, `dxf/`: to make it. `web/QN100.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
