# Plus (QN100)

The patrol drone. Eighteen cells lie in one flat layer, and the shell follows the circles of the propellers, so it is wide but thin and leaves their air alone. Two lenses, above and below, see all around at once; a camera and a thermal camera look forward from under the brow. It carries two ARIS radios with one antenna in each fin, so it can repeat orders to the small ones.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Plus](render/three_quarter.png)

| | |
|---|---|
| Propeller | 10 inch |
| Mass, ready to fly | 2924 g |
| Hover, keeping 20 % | 26 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 12 m/s |
| Thrust to weight | 3.2 |
| Nest | M |
| ARIS radios | 2 |
| Parts, one unit | about 3000 EUR |
| Computer check | PASS |

## Look before you print

* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Halt is not finished yet. **Without it, this drone does not fly free.**
* The motor's screw circle of 19 mm is assumed: measure it before printing the pods.
* It has no parachute as standard: no people below. A pod is prepared as an [option](#parachute-pod-an-option).
* The board of its Halt switch has a [schematic](../boards/docs/SWITCH-PLUS-PRO.md) and no layout yet: 26 x 33 mm are kept for it.
* Fit one pod, one cover and one leg before you print all four.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `pod_front_a.stl` | 1 | PA6-CF | 40 x 44 x 19 | 9 g | PA6-CF, 4 walls, 35 % infill |
| `arm_cover_front_a.stl` | 1 | ASA light grey | 60 x 115 x 25 | 6 g | ASA, 0.8 mm wall: carries no load |
| `root_front_a.stl` | 1 | PA6-CF | 18 x 22 x 21 | 3 g | PA6-CF, 6 walls, 60 % infill |
| `shoe.stl` | 4 | PETG | 27 x 34 x 38 | 4 g | PETG, solid: keeps the contact away from the carbon |
| `pod_front_b.stl` | 1 | PA6-CF | 40 x 44 x 19 | 9 g | PA6-CF, 4 walls, 35 % infill |
| `arm_cover_front_b.stl` | 1 | ASA light grey | 60 x 115 x 25 | 6 g | ASA, 0.8 mm wall: carries no load |
| `root_front_b.stl` | 1 | PA6-CF | 18 x 22 x 21 | 3 g | PA6-CF, 6 walls, 60 % infill |
| `pod_rear_b.stl` | 1 | PA6-CF | 41 x 44 x 19 | 10 g | PA6-CF, 4 walls, 35 % infill |
| `arm_cover_rear_b.stl` | 1 | ASA light grey | 99 x 128 x 26 | 10 g | ASA, 0.8 mm wall: carries no load. Two loose pieces in the file |
| `root_rear_b_a.stl` | 1 | PA6-CF | 15 x 22 x 13 | 2 g | PA6-CF, 6 walls, 60 % infill |
| `root_rear_b_b.stl` | 1 | PA6-CF | 16 x 22 x 17 | 2 g | PA6-CF, 6 walls, 60 % infill |
| `pod_rear_a.stl` | 1 | PA6-CF | 41 x 44 x 19 | 10 g | PA6-CF, 4 walls, 35 % infill |
| `arm_cover_rear_a.stl` | 1 | ASA light grey | 99 x 128 x 26 | 10 g | ASA, 0.8 mm wall: carries no load. Two loose pieces in the file |
| `root_rear_a_a.stl` | 1 | PA6-CF | 15 x 22 x 13 | 2 g | PA6-CF, 6 walls, 60 % infill |
| `root_rear_a_b.stl` | 1 | PA6-CF | 16 x 22 x 17 | 2 g | PA6-CF, 6 walls, 60 % infill |
| `canopy_front.stl` | 1 | ASA light grey | 169 x 246 x 48 | 41 g | ASA light grey, 1.2 mm wall. Two loose pieces, left and right, glued on the glass |
| `canopy_rear.stl` | 1 | ASA light grey | 170 x 239 x 47 | 35 g | ASA light grey, 1.2 mm wall; glued on the tongue |
| `nose_glass.stl` | 1 | PETG black | 197 x 197 x 43 | 16 g | PETG black, polished and lacquered |
| `belly_front.stl` | 1 | ASA graphite | 195 x 246 x 23 | 48 g | ASA graphite, 1.2 mm wall |
| `belly_rear.stl` | 1 | ASA graphite | 170 x 240 x 21 | 32 g | ASA graphite, 1.2 mm wall; glued on the tongue |
| `light_guide.stl` | 1 | PETG violet | 212 x 248 x 10 | 1 g | PETG clear or violet, over a violet LED strip |
| `tail_tray.stl` | 1 | PETG | 56 x 30 x 2 | 2 g | PETG 1.5 mm: holds charge board and Ave |
| `eye_block.stl` | 1 | PETG black | 27 x 50 x 23 | 6 g | PETG black, 3 walls, 15 % infill |
| `eye_top_ring.stl` | 1 | ASA graphite | 28 x 29 x 10 | 2 g | ASA graphite |
| `eye_low_ring.stl` | 1 | ASA graphite | 28 x 28 x 7 | 1 g | ASA graphite |
| `fin_left.stl` | 1 | ASA light grey | 84 x 70 x 26 | 5 g | ASA, never carbon filled: it holds an antenna |
| `fin_right.stl` | 1 | ASA light grey | 84 x 70 x 26 | 5 g | ASA, never carbon filled: it holds an antenna |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* The slicer must show walls everywhere. Some edges of the screw posts are thinner than one line: look at them before printing.
* Never print the fins with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* `canopy_front`, `arm_cover_rear` and `light_guide` hold loose pieces in one file.
* Canopy and belly are printed in halves and glued on their tongues with ASA glue or epoxy. Sand the joint before painting.
* Plates 0.8 and 1.0 mm, blades 4 and 5 mm carbon: cut wet, round the edges with 240 grit, seal them with thin glue.

Cut parts:

* arm_blade_front: quasi-isotropic carbon plate 5 mm
* leg_blade_front: quasi-isotropic carbon plate 5 mm
* arm_blade_rear_a: quasi-isotropic carbon plate 4 mm
* arm_blade_rear_b: quasi-isotropic carbon plate 4 mm
* leg_blade_rear: quasi-isotropic carbon plate 5 mm
* plate_top: 3K carbon plate 0.8 mm
* plate_low: 3K carbon plate 1.0 mm

Files: `dxf/arm_blade_front_5p0mm.dxf`, `dxf/arm_blade_rear_a_4p0mm.dxf`, `dxf/arm_blade_rear_b_4p0mm.dxf`, `dxf/leg_blade_front_5p0mm.dxf`, `dxf/leg_blade_rear_5p0mm.dxf`, `dxf/plate_low_1p0mm.dxf`, `dxf/plate_top_0p8mm.dxf`

## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| BrotherHobby Avenger 3110 730KV, 6S | 4 | 76 g | 38 EUR |
| HQProp 10x5x3 glass-fibre nylon, 2 CW + 2 CCW | 4 | 17 g | 4 EUR |
| Holybro Tekko32 F4 4-in-1 50A AM32, 4-6S, 30.5x30.5 mm | 1 | 14 g | 80 EUR |
| Holybro Pixhawk 6C Mini | 1 | 39 g | 165 EUR |
| Power monitor and 5.2 V 5 A step-down for the computer, 12 V 2 A for lights and speaker | 1 | 32 g | 45 EUR |
| Molicel INR-21700-P50B 5000 mAh cell | 18 | 70 g | 5 EUR |
| Pack extras for 18 cells: nickel, 6S battery monitor, NTC, XT90, insulating rings, wrap | 1 | 75 g | 38 EUR |
| Pluma Duo: two ARIS-compatible radios | 1 | 9 g | 45 EUR |
| 868 MHz sleeve dipole, flexible, U.FL or SMA lead | 2 | 8 g | 9 EUR |
| Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm | 1 | 15 g | 30 EUR |
| 2.4 GHz antenna, U.FL lead | 2 | 3 g | 4 EUR |
| Arducam 12.3 MP IMX477 with 220 deg fisheye lens | 2 | 16 g | 95 EUR |
| InfiRay Tiny1-C 256x192 thermal core with USB adapter | 1 | 8 g | 250 EUR |
| MicoAir MTF-01P optical flow and 12 m lidar | 1 | 8 g | 32 EUR |
| Infrared landing sensor looking down: PixArt PAJ7025R3 | 1 | 1 g | 14 EUR |
| 50 mm 8 ohm 5 W waterproof speaker with class D amplifier | 1 | 62 g | 18 EUR |
| Two 10 W white LEDs on one aluminium core, with driver | 1 | 24 g | 18 EUR |
| Green strobe, red and green side lights | 1 | 4 g | 6 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| Halt: flight termination independent of the autopilot | 1 | 14 g | 38 EUR |
| Solid-state switch between battery and ESC, 40 V, 120 A, driven only by Halt | 1 | 15 g | 22 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 12 g | 22 EUR |
| Wires, XT90, 1000 uF 35 V capacitor, connectors, straps, sleeves | 1 | 105 g | 30 EUR |
| EPDM gaskets, coating, pressure vent | 1 | 12 g | 12 EUR |
| NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD | 1 | 125 g | 650 EUR |
| Seeed XIAO ESP32S3 | 1 | 3 g | 8 EUR |
| ARK RTK GPS | 1 | 45 g | 640 EUR |
| Arducam IMX477 board with 90 deg M12 lens | 1 | 8 g | 60 EUR |
| Fan 30x30x8 mm, 12 V, coated, side by side on the plate | 2 | 6 g | 8 EUR |
| Small screws, inserts, nuts and glue that are not drawn | 1 | 16 g | 6 EUR |
| Marking plate 44x28x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 2 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Glue the six root blocks to the lower plate and screw them, 2 x M2.5x6 each. Slide in the arm blades: one in front, two behind on each side. Close each root with one M3x14 pin screw.
2. Cover plates and blades with kapton where cells and wires touch.
3. Place the 18 cells across, one layer, with insulating rings. **Welding of the pack: only a battery workshop.** Screw the upper plate, 12 x M2.5x6.
4. Slide the covers on the blades from the motor side. The two behind form a triangle. Pass the motor wires beside the blade.
5. Push the pods on the blades and close them with M2.5x14 and nut. Screw the motors, 4 x M3x8, 1.0 Nm, thread lock.
6. Slide each leg blade into its pod, 2 x M2.5x14. Glue and pin the foot on its end: its flanks run on in the flanks of the blade. Gold contact and one wire up each leg. Left +, right -. The four feet must touch a flat table.
7. On the upper plate, from front to tail: Halt and GNSS over the autopilot, computer, two fans, power board over the ESC, Halt switch over Pluma Duo. **The switch goes between battery and ESC.**
8. The fans blow towards the tail: air enters by the slots behind the brow and leaves by the slots before the fins.
9. Tail tray: charge board below, Ave and the pilot receiver above. Landing sensor beside it, over its window in the rear belly. Flow sensor in the belly.
10. Video module and speaker in the nose. Glue the eye block: camera and thermal camera, silicone around both.
11. The two 360 lenses in their rings, clean lenses, gloves.
12. Fins with their antennas: left flock, right backbone. ASA only.
13. Join the shell halves on their tongues. Coat the boards. Do not coat plugs, barometer or cameras.
14. Close the shells from below, 10 x M2.5x8, 0.3 Nm.
15. Glue the marking plate.

## Wiring

| From | To | Note |
|---|---|---|
| Battery 6S3P | Halt switch, then ESC | 10 AWG, XT90 |
| ESC | Autopilot outputs 1 to 4 | DShot, telemetry to a serial port |
| Motors | ESC | 3 x 16 AWG each, beside the arm blade |
| Power board | 5.2 V autopilot, 19 V computer, 12 V lights and fans | The computer has its own rail |
| Pluma Duo TX, RX | Ave D1, D0 | 115200, 3.3 V |
| Ave (XIAO ESP32S3, its own chip) | 5 V from the autopilot's 5.2 V | 0.2 A. It must go on if the computer stops |
| Ave D4, D5 | Autopilot TELEM2 | MAVLink, 921600 |
| Computer UART TX, RX, GND | Ave D7, D6, GND | 115200, 1 k in series in each signal. No power wire, no USB |
| Charge board PA9 | Ave D8 | One wire for both directions, 9600, 1 k in series, and GND |
| Two 360 lenses | Computer, CAM0 and CAM1 | MIPI, shielded |
| Front camera and thermal camera | Computer, USB |  |
| Video module | Computer, USB 3 | Keep 40 mm from the GNSS: USB 3 makes noise |
| GNSS RTK | Autopilot CAN1 | DroneCAN |
| Fans | 12 V, switched by the autopilot, speed signal back | Both on from 40 C |
| Flow and lidar | Autopilot serial |  |
| Landing sensor | Ave D2 chip select, D3 clock, D9 data in, D10 data out | SPI, 3.3 V |
| Remote identification | Autopilot serial | own fuse |
| Halt | Own receiver, own cell, switch | One signal through an opto-coupler |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one: order and direction.
5. **Halt: five cuts.** The autopilot must stay alive.
6. Stop one fan by hand: the autopilot must warn and the computer must go to its low power mode.
7. Both lenses joined in one 360 picture.
8. ARIS with both radios. See how much one deafens the other.
9. GNSS with everything on: RTK fixed in 2 minutes.
10. Everything on for one hour in a warm room: write down the temperature of computer, ESC and battery.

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

## Time, heat, landing and arms

All calculated or assumed by `figures.py`. A flight test and a thermometer will replace them.

* **Time**, 20 % of the battery kept: 26.3 min in hover and 32.2 min at 12 m/s. If the real aircraft comes out 5 % heavier: 24.6 and 30.0 min.
* **35 C and full sun**, air inside, light finish: about 56 C with both fans. If one stops, 66 C, or 61 C with the computer in its low power mode: it warns and comes home. With none, over 100 C after some minutes: it lands at once. Dark finish: 60 C with both.
* **Halt switch**: 26.1 A in hover, 0.74 W, 9 to 15 C warmer than the air around it.
* **Hard landing**: the legs are 5 mm carbon blades that bend. Down at 0.5 m/s, the normal speed, they use 73 of the 350 MPa that we allow. The limit is **2.5 m/s on four feet and 1.7 m/s on two**.
* **Arms**: the propellers turn at 100 Hz in hover, 123 Hz at 1.5 times the weight, the most in normal flight, and 181 Hz at full thrust. The first modes are 174 Hz in front and 167 Hz behind, with a soft joint counted. Tap test all the same.
* **View**: together the two 360 lenses miss 0.4 % of the sphere.
* **Nest M**: the smallest gap between drone and Nest is 8.7 mm.

## Parachute pod, an option

`PARA=1 python qn100/model.py quick` draws it: a pod on the back, over the fans, on four posts that stand on the upper plate, so that the shell carries nothing. Its lid opens straight up between the propellers, in front of the fins. The lines go to the root blocks of the four arms; they are not drawn. No product is chosen: 210 g with posts and lines is a target.

With it the Plus weighs 3134 g and flies 23.9 min in hover and 29.0 min at 12 m/s. A canopy of about 2.05 m2 brings it down at 5 m/s, 39 J. Without it, and with the motors cut, it falls at about 25 m/s.

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/`: the cut carbon parts. The smooth shells exist only as STL. `stl/`, `dxf/`: to make it. `web/QN100.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
