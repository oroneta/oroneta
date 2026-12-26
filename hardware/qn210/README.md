# Pro (QN210)

The long watch: 46 minutes in the air, a zoom camera, a lidar, two lenses that see all around, and a parachute. Two eyes sit deep under a brow, the arms are thick at the shoulder, and one line runs from head to tail, where the parachute lies. It carries two ARIS radios with one antenna in each fin, so it is also a flying Centinela that carries the radio further.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Pro](render/three_quarter.png)

| | |
|---|---|
| Propeller | 21 inch |
| Mass, ready to fly | 8416 g |
| Hover, keeping 20 % | 46 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 14 m/s |
| Thrust to weight | 2.6 for 15 s, 2.0 steady |
| Nest | L |
| ARIS radios | 2 |
| Parts, one unit | about 8394 EUR |
| Computer check | PASS |

## Look before you print

* Halt is not finished yet. **Without it, this drone does not fly free.**
* The motor's screw circle of 25 mm is not confirmed. Measure a motor before you print the nacelles.
* **Parachute: write to its maker first.** The questions are [below](#parachute).
* Lidar: the computer reads it. Support in ArduPilot for the Mid-360 or the OS0 is not confirmed, so the distances reach the autopilot by MAVLink from our program.
* Printed nodes and nacelles carry the aircraft: load test before the first flight.
* Two packs in series: always charged and replaced as a pair.
* Battery: buy the 10C pack, TARBG3022K06S10X, about 1.8 kg. The 5C pack of the same name weighs 2250 g. The shop gives 60 A steady and 90 A for 15 s, not the 220 A that 10C suggests: set the [limit in the autopilot](#time-heat-and-view).

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `node_a.stl` | 2 | PA6-CF | 62 x 60 x 41 | 21 g | PA6-CF, 6 walls, 40 % infill: clamps the arm tube on the plate |
| `shoulder_front_a.stl` | 1 | ASA night blue | 127 x 67 x 56 | 13 g | ASA, 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `arm_ring.stl` | 4 | ASA graphite | 44 x 34 x 40 | 4 g | ASA graphite, solid: carries shoulder and sleeve |
| `sleeve_a.stl` | 2 | ASA night blue | 122 x 153 x 50 | 18 g | ASA, 0.9 mm wall: slides over the tube, carries no load |
| `nacelle_front_a.stl` | 1 | PA6-CF | 110 x 144 x 54 | 69 g | PA6-CF, 4 walls, 25 % infill |
| `leg_a.stl` | 2 | ASA night blue | 112 x 209 x 108 | 24 g | ASA, 1.2 mm wall, two halves glued over the spar |
| `shoe.stl` | 4 | PETG | 27 x 27 x 19 | 6 g | PETG, 5 walls: keeps the contact away from the carbon |
| `node_b.stl` | 2 | PA6-CF | 62 x 60 x 41 | 21 g | PA6-CF, 6 walls, 40 % infill: clamps the arm tube on the plate |
| `shoulder_front_b.stl` | 1 | ASA night blue | 127 x 67 x 56 | 13 g | ASA, 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `sleeve_b.stl` | 2 | ASA night blue | 122 x 153 x 50 | 18 g | ASA, 0.9 mm wall: slides over the tube, carries no load |
| `nacelle_front_b.stl` | 1 | PA6-CF | 110 x 144 x 54 | 69 g | PA6-CF, 4 walls, 25 % infill |
| `leg_b.stl` | 2 | ASA night blue | 112 x 209 x 108 | 24 g | ASA, 1.2 mm wall, two halves glued over the spar |
| `shoulder_rear_b.stl` | 1 | ASA night blue | 127 x 64 x 56 | 13 g | ASA, 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `nacelle_rear_b.stl` | 1 | PA6-CF | 110 x 144 x 54 | 69 g | PA6-CF, 4 walls, 25 % infill |
| `shoulder_rear_a.stl` | 1 | ASA night blue | 127 x 64 x 56 | 13 g | ASA, 1.2 mm wall: part of the arm, sits on the hull with a foam strip |
| `nacelle_rear_a.stl` | 1 | PA6-CF | 110 x 144 x 54 | 69 g | PA6-CF, 4 walls, 25 % infill |
| `canopy_front.stl` | 1 | ASA night blue | 244 x 181 x 66 | 68 g | ASA night blue, 1.3 mm wall |
| `canopy_rear.stl` | 1 | ASA night blue | 215 x 180 x 66 | 56 g | ASA night blue, 1.3 mm wall; screwed on the tongue |
| `nose_glass.stl` | 1 | PETG black | 183 x 135 x 64 | 24 g | PETG black, polished and lacquered |
| `face.stl` | 1 | PETG black | 46 x 98 x 22 | 26 g | PETG black, holds both eyes |
| `belly_front.stl` | 1 | ASA graphite | 135 x 176 x 68 | 43 g | ASA graphite, 1.3 mm wall |
| `belly_rear.stl` | 1 | ASA graphite | 181 x 179 x 68 | 56 g | ASA graphite, 1.3 mm wall |
| `battery_tray.stl` | 1 | ASA graphite | 215 x 182 x 68 | 90 g | ASA graphite, 1.3 mm wall: comes off with four screws |
| `chute_lid.stl` | 1 | ASA graphite | 73 x 77 x 11 | 10 g | ASA, 1.6 mm, held by four 1 mm nylon pins that the parachute breaks |
| `chute_saddle_front.stl` | 1 | PA6-CF | 34 x 96 x 48 | 8 g | PA6-CF: takes the opening force of the parachute into the plate |
| `chute_saddle_rear.stl` | 1 | PA6-CF | 33 x 81 x 16 | 4 g | PA6-CF, glued into the rear belly |
| `gnss_mast.stl` | 1 | PETG | 32 x 32 x 46 | 6 g | PETG |
| `eye_top_ring.stl` | 1 | ASA graphite | 31 x 32 x 14 | 3 g | ASA graphite |
| `eye_low_ring.stl` | 1 | ASA graphite | 34 x 34 x 19 | 8 g | ASA graphite |
| `lidar_plate.stl` | 1 | ASA graphite | 80 x 82 x 16 | 12 g | ASA graphite, 3 walls, 20 % infill: a wedge that holds the lidar level |
| `fin_top_left.stl` | 1 | ASA night blue | 116 x 92 x 33 | 16 g | ASA, never carbon filled: it holds an antenna |
| `fin_low_left.stl` | 1 | ASA night blue | 69 x 72 x 22 | 7 g | ASA, never carbon filled |
| `fin_top_right.stl` | 1 | ASA night blue | 116 x 92 x 33 | 16 g | ASA, never carbon filled: it holds an antenna |
| `fin_low_right.stl` | 1 | ASA night blue | 69 x 72 x 22 | 7 g | ASA, never carbon filled |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* The slicer must show walls everywhere. Some edges of the screw posts are thinner than one line: look at them before printing.
* Never print the fins with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* Front and rear nacelles differ, and `a` and `b` are mirror images: mark each one when it leaves the printer.
* Plate: 2 mm carbon. Arms: carbon tube 30 x 27 mm. **Nodes and nacelles are printed for the first aircraft.** For series, ask for them in aluminium.

Cut parts:

* plate: 3K carbon plate 2.0 mm
* switch_plate: aluminium 2 mm, thermal pad to the switch: carries its heat into the air from the front slots

Files: `dxf/plate_2p0mm.dxf`, `dxf/switch_plate_2p0mm.dxf`

## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| T-Motor | 4 | 159 g | 120 EUR |
| T-Motor P21x6.3 carbon, 2 CW + 2 CCW, tips painted violet | 4 | 30 g | 70 EUR |
| T-Motor FLAME 60A 12S | 4 | 74 g | 95 EUR |
| CubePilot Cube Orange+ standard set with ADS-B carrier board | 1 | 73 g | 510 EUR |
| 12S power monitor and step-downs: 5.2 V 6 A, 12 V 5 A, 19 V 3 A for the Jetson on its own rail | 1 | 85 g | 90 EUR |
| Tattu G-Tech semi-solid 6S 22 Ah, 488 Wh, 193x76x59 mm, two in series | 2 | 1807 g | 433 EUR |
| Pluma Duo: two ARIS-compatible radios | 1 | 9 g | 45 EUR |
| 868 MHz sleeve dipole, bare, U.FL lead, one in each fin | 2 | 9 g | 12 EUR |
| Seeed XIAO ESP32S3 | 1 | 3 g | 8 EUR |
| NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD | 1 | 125 g | 650 EUR |
| Arducam IMX477 board with 90 deg M12 lens, right eye | 1 | 8 g | 60 EUR |
| Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm | 1 | 15 g | 30 EUR |
| 2.4 GHz antenna, U.FL lead | 2 | 3 g | 4 EUR |
| Arducam 12.3 MP IMX477 with 220 deg fisheye lens | 2 | 16 g | 95 EUR |
| SIYI ZR10 gimbal, 10x optical zoom | 1 | 381 g | 680 EUR |
| InfiRay Tiny1-C 256x192 thermal core with USB adapter, left eye | 1 | 8 g | 250 EUR |
| Germanium window 16 x 0.7 mm, anti-reflection coating, for the thermal camera | 1 | 1 g | 45 EUR |
| Livox Mid-360, 360 x 59 deg, 40 m on dark surfaces | 1 | 265 g | 900 EUR |
| ARK RTK GPS | 1 | 45 g | 640 EUR |
| Drone Rescue Systems DRS-10 parachute, 5 to 10 kg, no pyrotechnics | 1 | 400 g | 1500 EUR |
| 50 mm 8 ohm 10 W waterproof speaker with class D amplifier | 1 | 62 g | 22 EUR |
| Two 20 W white LEDs on one aluminium core, with driver | 1 | 48 g | 30 EUR |
| Green strobe on the back, red and green side lights on the front motors, violet line, driver | 1 | 9 g | 12 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| Halt: flight termination independent of the autopilot | 1 | 20 g | 45 EUR |
| Solid-state switch between battery and ESC, 80 V, 60 A steady, 150 A peak, driven only by Halt | 1 | 35 g | 40 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 25 g | 40 EUR |
| Fan 40x40x10 mm, 12 V, IP67 or coated | 2 | 16 g | 9 EUR |
| XT90S, series lead, MT30 at each arm root, signal plugs, 1000 uF 63 V capacitor at each ESC | 1 | 118 g | 45 EUR |
| Conformal coating, adhesive, two pressure vents | 1 | 14 g | 18 EUR |
| Carbon tube 30x27 mm, roll wrapped, E 60 GPa or more, 339 mm long | 4 | 71 g | 14 EUR |
| Carbon tube, oval 26x9 mm, 1 mm wall, 170 mm, one bend | 4 | 16 g | 16 EUR |
| Silicone wire: 14 AWG in the arms, 10 AWG at the battery, 16 AWG to the feet, signal leads | 1 | 171 g | 45 EUR |
| Straps for the batteries, cable ties, foam pads | 1 | 28 g | 8 EUR |
| Marking plate 56x34x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 3 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Round and seal the ends of the four arm tubes. They are one piece from the body to the motor: nothing folds. An arm comes off with four screws.
2. Glue one node to the inner end of each tube, on a flat table, and close it with two M3x35. 24 hours.
3. Slide shoulder, ring and sleeve on the tube. Pull the battery and signal wires through.
4. Push the nacelle on the tube, motor vertical, and close it with two M3x35 with nut. ESC below the tube with its thermal pad. Motor, 4 x M3x10, 1.0 Nm, thread lock.
5. Glue the oval tube of the leg in the nacelle, then the two halves of the leg over it, then the shoe with its gold contact. Left +, right -. The four feet must touch a flat table.
6. Screw the four nodes to the carbon plate, 4 x M4x14 each with lock nut, 2.0 Nm, in a cross.
7. Halt switch on its aluminium plate, with thermal pad, under the front of the plate. **It goes between battery and ESC.**
8. On the plate, from front to tail: video module, Halt with its own cell, autopilot (left) and computer (right), two fans, GNSS mast, power board and charge board, Ave, Pluma Duo.
9. The two fans blow towards the tail. The air enters by the slots under the chin and leaves by the slots under the tail.
10. **The parachute.** Its line goes to the four arm nodes, never to the shell. A person trained by its maker fits it, with the safety pin in. Four nylon pins of 1 mm hold the lid.
11. Belly, front: the gimbal, 4 x M2.5x8 in the holes of its own plate, its case inside the hull. Rear: the lidar on its wedge, level.
12. Glue the eyes in the face: thermal camera on the left with its germanium window, camera on the right. Silicone around both. The two 360 lenses in the back and under the belly.
13. Fins with their antennas: left flock, right backbone. ASA only.
14. Coat the boards. Do not coat plugs, barometer or cameras.
15. Glue the foam gasket. Close the canopy from below the plate, 6 x M3x10, 0.5 Nm.
16. Batteries in their tray, two straps. Close the tray with 4 captive M4x18: that is how the batteries are changed.
17. Glue the marking plate.

## Wiring

| From | To | Note |
|---|---|---|
| Two batteries 6S in series | XT90S, Halt switch, distribution | 10 AWG, 12S |
| Four ESC | Distribution, and autopilot outputs 1 to 4 | 2 x 14 AWG in each arm, MT30 at the root |
| Power board | 5.2 V autopilot, 12 V gimbal, lidar and fans, 19 V computer | The computer has its own rail |
| Pluma Duo TX, RX | Ave D1, D0 | 115200, 3.3 V |
| Ave (XIAO ESP32S3, its own chip) | 5 V from the autopilot's 5.2 V | 0.2 A. It must go on if the computer stops |
| Ave D4, D5 | Autopilot TELEM2 | MAVLink, 921600 |
| Computer UART TX, RX, GND | Ave D7, D6, GND | 115200, 1 k in series in each signal. No power wire, no USB |
| Charge board PA9 | Ave D8 | One wire for both directions, 9600, 1 k in series, and GND |
| Gimbal ZR10 | Computer by Ethernet; autopilot by serial | 12 V, 3 W |
| Lidar | Computer by Ethernet | 12 V, 6.5 W. It does not talk to the autopilot |
| Computer | Autopilot TELEM1 | MAVLink: distances from the lidar |
| GNSS RTK | Autopilot CAN1 | DroneCAN |
| Two 360 lenses, camera, thermal | Computer, MIPI and USB |  |
| Fans | 12 V, switched by the autopilot | Both on from 40 C |
| Remote identification | Autopilot serial | own fuse |
| Halt | Own receiver, own cell, switch, parachute | One signal through an opto-coupler |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Pull each arm with 100 N, up and sideways. Look at the nodes for cracks.
5. Motors one by one: order and direction.
6. **Halt: five cuts**, with a lamp in place of the parachute's trigger.
7. Stop one fan by hand: the autopilot must warn.
8. Gimbal, lidar, computer and cameras for one hour in a warm room. Write down the temperatures of computer, battery and switch.
9. Both ARIS radios: measure the match of each antenna in its fin.

## First flight, tethered

1. Open field, wind under 5 m/s. Nobody closer than 30 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.
8. Do not try the parachute at low height: it needs 20 to 30 m to open, says its maker.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Time, heat and view

All calculated or assumed by `figures.py`. A flight test and a thermometer will replace them.

* **Time**, 20 % of the battery kept: 46.9 min in hover and 52.9 min at 14 m/s. If the real aircraft comes out 5 % heavier: 44.0 and 50.2 min. With the Ouster OS0 lidar (8.6 kg): 45.1 and 51.1 min.
* **35 C and full sun**, air inside, dark finish: about 53 C with both fans, 59 C if one stops and 72 C with none: then it comes home. Light finish: 50, 55 and 69 C. The slots are underneath and also let water out.
* **Battery current.** Its shop page gives 60 A without end and 90 A for 15 s. Hover takes 23 A. In 12 m/s of wind it holds its place with 19 A, and climbs there at 4 m/s with 33 A; on 60 A it could climb at 11 m/s. Cruise, 14 m/s through the air: 20 A. Against that wind this is 2 m/s over the ground; 8 m/s take 29 A, and 14 m/s would take 47 A at 26 m/s of air speed, over its limit of 20.
* **Limit it in the autopilot**: `MOT_BAT_CURR_MAX` 60, with the current sensor calibrated, and `MOT_SPIN_MAX` no higher than 0.95. ArduPilot needs 1 to 5 s to bring the current down, so short peaks pass: full throttle would take about 95 A by the motor maker's table. Measure that on the bench.
* **Halt switch**: 21 A in hover warm its aluminium plate by about 6 C. At 60 A without end it would be 48 C: that is for climbs and gusts only.
* **View**: together the two 360 lenses miss 0.5 % of the sphere. The body hides 5 % of what the lidar could see.
* **Arms**: 19 MPa at full thrust. The propellers turn at 46 Hz in hover, 56 Hz at 1.5 times the weight, the most in normal flight, and 74 Hz at full thrust. Their two blades pass at 82 Hz or more. The first mode of the arm, 70 Hz with a soft joint counted, sits between the two on purpose: a stiffer tube would meet the blades. The first design, 25 x 22 mm, had 52 Hz. At full thrust the propellers cross the mode: only for moments. Tap test, and set the notch filter of ArduPilot.
* **Nest L**: the smallest gap between body and Nest is 24 mm, also when it lands off centre.

## Change an arm, and transport

Nothing folds: the Pro lives on its Nest. One arm, with its motor and its leg, is one piece. About **20 minutes** with two hex keys and a socket (estimate, not tried):

1. Battery tray off, 4 screws. **Batteries unplugged first.**
2. Canopy off, 6 screws from below. It lifts off: its sides are open under each arm.
3. Unplug the motor cable (MT30), the signal and the foot wire.
4. Undo the 4 x M4 nuts of the node and lift the arm. Fit the new one, 2.0 Nm, in a cross.
5. Canopy and tray back. Check the direction of the motor without a propeller, then hover for one minute.

| | Length x width x height |
|---|---|
| Complete, without propellers | 638 x 797 x 321 mm |
| Body, arms off | 535 x 182 x 274 mm |
| One arm with motor and leg | 422 x 96 x 300 mm |

Box for the complete one: 680 x 840 x 360 mm inside. With arms off: 560 x 580 x 320 mm inside, body in the middle and two arms on each side, foam all around. **The batteries travel apart**, as dangerous goods.

## Parachute

DRS-10, made for 5 to 10 kg. The aircraft weighs 8.4 kg, so 1.58 kg are left, or 1.16 kg if it comes out 5 % heavier.

The maker's brochure gives 2 to 4 m/s for that range. At our mass that is about **3.4 m/s**, an impact of 50 J (calculated by us between the two ends of the range, not confirmed by the maker). It needs 20 to 30 m to open.

Questions for the maker, before anybody pays:

1. The canister lies in the tail and points backwards, 7 degrees above the horizon, not upwards. Is that allowed? If not, from which angle on, and does it change the height it needs?
2. Exact mass, mounting holes and pull of the line at 8.8 kg.
3. The lines pass between two fins, 100 mm apart at the root. Is that enough, and what keeps them away from propellers that still turn?
4. The trigger of our Halt: voltage, length of the pulse, and how it reports a fault.

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/`: the cut carbon parts. The smooth shells exist only as STL. `stl/`, `dxf/`: to make it. `web/QN210.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
