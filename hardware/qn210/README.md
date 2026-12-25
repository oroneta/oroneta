# Pro (QN210)

The long watch. Zoom gimbal, two fisheyes, scanning lidar, parachute, and two ARIS radios: a flying Centinela that carries the radio further. Its arms fold.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Pro](render/three_quarter.png)

| | |
|---|---|
| Propeller | 21 inch |
| Mass, ready to fly | 9160 g |
| Hover, keeping 20 % | 42 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 14 m/s |
| Thrust to weight | 2.5 |
| Nest | L |
| ARIS radios | 2 |
| Parts, one unit | about 7344 EUR |
| Computer check | PASS |

## Look before you print

* The motor's screw circle is not confirmed: the mount has slots from 24 to 32 mm. Measure first.
* Folding joints: buy one with a positive lock and test it to 3 times the thrust.
* The parachute's size, price and minimum height: ask its maker.
* Printed motor mounts near hot motors: read the temperature.
* Two packs in series: always charged and replaced as a pair.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `arm_clamp.stl` | 4 | PA6-CF | 57 x 57 x 25 | 22 g | PA6-CF, 6 walls, 50 % infill |
| `motor_mount.stl` | 4 | PA6-CF | 68 x 86 x 34 | 50 g | PA6-CF, 6 walls, 40 % infill, epoxy to the tube. Slots fit a motor circle of 24 to 32 mm |
| `leg_socket_a.stl` | 2 | PA6-CF | 48 x 52 x 60 | 18 g | PA6-CF, 6 walls, 40 % infill |
| `leg_foot_a.stl` | 2 | PETG | 34 x 40 x 43 | 12 g | PETG, 5 walls |
| `leg_socket_b.stl` | 2 | PA6-CF | 48 x 52 x 60 | 18 g | PA6-CF, 6 walls, 40 % infill |
| `leg_foot_b.stl` | 2 | PETG | 34 x 40 x 43 | 12 g | PETG, 5 walls |
| `wing_root_b.stl` | 2 | ASA night blue | 74 x 15 x 33 | 2 g | ASA, 2 walls, 8 % infill, glue to the stub |
| `wing_root_a.stl` | 2 | ASA night blue | 74 x 15 x 33 | 2 g | ASA, 2 walls, 8 % infill, glue to the stub |
| `canopy_rear.stl` | 1 | ASA night blue | 225 x 129 x 80 | 81 g | ASA, 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy |
| `canopy_middle.stl` | 1 | ASA night blue | 223 x 136 x 167 | 303 g | ASA, 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy |
| `canopy_front.stl` | 1 | ASA night blue | 182 x 132 x 82 | 80 g | ASA, 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy |
| `logo_inlay.stl` | 1 | ASA white | 118 x 79 x 13 | 2 g | second colour, printed together with the canopy, cut at the joint |
| `belly_rear.stl` | 1 | ASA pearl | 225 x 134 x 83 | 106 g | ASA, 1.8 mm wall |
| `belly_middle.stl` | 1 | ASA pearl | 223 x 138 x 83 | 110 g | ASA, 1.8 mm wall |
| `belly_front.stl` | 1 | ASA violet | 182 x 136 x 83 | 111 g | ASA, 1.8 mm wall |
| `waist_rear.stl` | 1 | PETG | 221 x 128 x 25 | 28 g | PETG, closes the gap between the plates |
| `waist_middle.stl` | 1 | PETG | 223 x 135 x 25 | 22 g | PETG, closes the gap between the plates |
| `waist_front.stl` | 1 | PETG | 176 x 131 x 25 | 20 g | PETG, closes the gap between the plates |
| `mask.stl` | 1 | PETG | 116 x 64 x 4 | 24 g | PETG black, 3.5 mm |
| `tail_left.stl` | 1 | ASA violet | 224 x 150 x 20 | 50 g | ASA, never carbon filled: it holds the antennas |
| `tail_right.stl` | 1 | ASA violet | 224 x 150 x 20 | 50 g | ASA, never carbon filled: it holds the antennas |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* `logo_inlay.stl` is printed inside the canopy, as a second colour. Load both files without moving them apart. With one colour: print the canopy alone and paint the recess white.
* The slicer must show walls everywhere. Some edges of the logo and of the screw posts are thinner than one line: look at them before printing.
* Never print the tail with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* Plates: 2.5 mm carbon. Tubes: 25 x 22 mm for arms, 16 x 14 mm for legs.
* **The motor mounts and clamps are printed for the first aircraft only.** For series, machine them in aluminium with the same STEP file.

Cut parts:

* lower_plate: 3K carbon plate 2.5 mm
* upper_plate: 3K carbon plate 2.5 mm
* arm_stub: woven carbon tube 25x22 mm, cut to length
* arm_tube: woven carbon tube 25x22 mm, cut to length
* leg_tube: woven carbon tube 16x14 mm, cut to length
* gimbal_plate: 3K carbon plate 4.5 mm or aluminium

Files: `dxf/lower_plate_2p5mm.dxf`, `dxf/upper_plate_2p5mm.dxf`

## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| T-Motor | 4 | 159 g | 120 EUR |
| T-Motor P21x6.3 carbon, 2 CW + 2 CCW | 4 | 30 g | 70 EUR |
| T-Motor FLAME 60A 12S | 4 | 74 g | 95 EUR |
| CubePilot Cube Orange+ standard set with ADS-B carrier board | 1 | 73 g | 510 EUR |
| 12S power monitor and step-downs: 5.2 V 6 A, 12 V 5 A | 1 | 85 g | 90 EUR |
| Tattu G-Tech semi-solid 6S 22 Ah, 488 Wh, 193x76x59 mm, two in series | 2 | 1807 g | 433 EUR |
| Pluma Duo: two ARIS-compatible radios | 1 | 9 g | 45 EUR |
| 868 MHz sleeve dipole, SMA lead | 2 | 14 g | 12 EUR |
| Raspberry Pi 5 8 GB | 1 | 46 g | 95 EUR |
| Raspberry Pi AI HAT+ 26 TOPS | 1 | 34 g | 110 EUR |
| Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm | 1 | 15 g | 30 EUR |
| 2.4 GHz antenna, U.FL lead | 2 | 4 g | 4 EUR |
| Arducam 12.3 MP IMX477 with 220 deg fisheye lens | 2 | 16 g | 95 EUR |
| SIYI ZR10 gimbal, 10x optical zoom | 1 | 381 g | 680 EUR |
| InfiRay Tiny1-C 256x192 thermal core with USB adapter | 1 | 8 g | 250 EUR |
| LightWare SF45/B scanning lidar, 50 m | 1 | 59 g | 660 EUR |
| Holybro DroneCAN H-RTK F9P Helical with compass | 1 | 61 g | 205 EUR |
| Drone Rescue Systems DRS-10 class parachute, 5-10 kg | 1 | 390 g | 1500 EUR |
| 77 mm 8 ohm 15 W waterproof horn speaker with class D amplifier | 1 | 150 g | 35 EUR |
| Two 20 W white LEDs on one aluminium core, with driver | 1 | 48 g | 30 EUR |
| Green strobe, red and green side lights | 1 | 6 g | 8 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| Halt: flight termination independent of the autopilot | 1 | 20 g | 45 EUR |
| Solid-state switch between battery and ESC, 80 V, 150 A, driven only by Halt | 1 | 35 g | 40 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| Folding joint for 25 mm tube, machined aluminium, with thumb lock | 4 | 62 g | 16 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 25 g | 40 EUR |
| Wires 10-14 AWG, XT90S, series lead, capacitors, connectors, sleeves | 1 | 330 g | 70 EUR |
| EPDM gaskets, coating, pressure vents | 1 | 30 g | 25 EUR |
| Marking plate 56x34x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 3 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Cut tubes. Round and seal the ends.
2. Glue the fixed half of each folding joint to the short tube, and the moving half to the arm. Align motors vertical with a level. 24 hours.
3. Glue the motor mounts and fit the M4x35 through-screw.
4. Close short tubes and clamps between the plates, M4x35 with nuts, 2.0 Nm, in a cross.
5. ESC under each arm, with thermal pad and two straps. Motor wires inside the tube.
6. Motors with M4 and washers, 2.0 Nm.
7. Halt switch at the battery input. Halt also to the parachute's trigger.
8. Autopilot at the back, computer in front, Pluma Duo in the centre.
9. Leg sockets and tubes. Feet with contacts: left +, right -.
10. Gimbal on its plate, 4 x M3, rubber mounts. Lidar at the back.
11. Shells: join the three pieces of each with epoxy on their inner rings. Mask, cameras and lights.
12. **Parachute last, with its safety pin in**, by a person trained by its maker.
13. Close the shells: 6 x M3x50, 0.5 Nm. Batteries from below.
14. Glue the marking plate.

## Wiring

| From | To | Note |
|---|---|---|
| Two batteries 6S in series | XT90S, Halt switch, distribution | 10 AWG, 12S |
| Four ESC | Autopilot outputs 1 to 4 | 12 AWG per arm |
| Power board | 5.2 V twice, 12 V | Autopilot with a second supply |
| Pluma Duo TX, RX | Ave D1, D0 | 115200, 3.3 V |
| Ave (XIAO ESP32S3, its own chip) | 5 V from the autopilot's 5.2 V | 0.2 A. It must go on if the computer stops |
| Ave D4, D5 | Autopilot TELEM2 | MAVLink, 921600 |
| Computer UART TX, RX, GND | Ave D7, D6, GND | 115200, 1 k in series in each signal. No power wire, no USB |
| Charge board PA9 | Ave D8 | One wire for both directions, 9600, 1 k in series, and GND |
| Gimbal ZR10 | Computer by Ethernet; autopilot by serial | 12 V |
| Lidar SF45/B | Autopilot serial | 115200 |
| GNSS RTK | Autopilot CAN1 | DroneCAN |
| Two fisheyes, thermal | Computer, MIPI and USB |  |
| Remote identification | Autopilot serial | own fuse |
| Halt | Own receiver, own cell, switch, parachute | One signal through an opto-coupler |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. The four joints locked. Pull each arm with 100 N.
5. Motors one by one: order and direction.
6. Halt: five cuts, with a lamp in place of the parachute's trigger.
7. Gimbal, lidar and cameras for one hour. Read the temperatures.
8. The arms' lock with paint marks: look at them before every flight.

## First flight, tethered

1. Open field, wind under 5 m/s. Nobody closer than 30 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.
8. Do not try the parachute at low height: it needs the height that its maker says.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/QN210.step.zip`: the whole assembly. `stl/`, `dxf/`: to make it. `web/QN210.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
