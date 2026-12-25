# Nano (QN020)

The smallest one, for holds, warehouses and containers. Its propellers turn inside rings, so it can touch a wall. It has no GNSS: it holds its place with a flow sensor.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Nano](render/three_quarter.png)

| | |
|---|---|
| Propeller | 2 inch |
| Mass, ready to fly | 174 g |
| Hover, keeping 20 % | 5 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 3 m/s |
| Thrust to weight | 2.2 |
| Nest | XS |
| ARIS radios | 1 |
| Parts, one unit | about 284 EUR |
| Computer check | PASS |

## Look before you print

* The mass of battery and propellers: estimates.
* The space of 1.2 mm between propeller and ring, after printing.
* No remote identification is fitted: indoors only.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `frame.stl` | 1 | PA6-CF | 121 x 168 x 15 | 30 g | PA12-CF or PETG, 100 % infill; supports only under the deck |
| `canopy.stl` | 1 | ASA night blue | 94 x 40 x 28 | 7 g | ASA, 1.0 mm wall |
| `throat.stl` | 1 | ASA violet | 24 x 36 x 23 | 2 g | ASA violet, 1.0 mm wall |
| `logo_inlay.stl` | 1 | ASA white | 46 x 31 x 13 | 0 g | second colour, printed together with canopy |
| `mask.stl` | 1 | PETG | 13 x 21 x 2 | 0 g | PETG black, 2.2 mm |
| `battery_cradle.stl` | 1 | ASA pearl | 63 x 34 x 24 | 6 g | PETG or ASA, clips under the deck |
| `leg.stl` | 4 | PETG | 12 x 7 x 19 | 1 g | PETG, solid |
| `tail_fork.stl` | 1 | ASA violet | 48 x 53 x 6 | 2 g | ASA, never carbon filled: it holds the antennas |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* `logo_inlay.stl` is printed inside the canopy, as a second colour. Load both files without moving them apart. With one colour: print the canopy alone and paint the recess white.
* The slicer must show walls everywhere. Some edges of the logo and of the screw posts are thinner than one line: look at them before printing.
* Never print the tail with a carbon-filled material: it holds the antennas.
* The frame is one piece with four rings. Print it slowly: the rings must be round. The propeller has 1.2 mm of space around it.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.


## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| BETAFPV LAVA 1104 7200KV | 4 | 5 g | 13 EUR |
| Gemfan D51 ducted 5-blade, 51 mm, 1.5 mm shaft, 2 CW + 2 CCW | 4 | 1 g | 1 EUR |
| MicoAir743v2-AIO-35A: ArduPilot autopilot | 1 | 10 g | 82 EUR |
| 3S 550 mAh LiHV 11.4 V, XT30, about 58x31x18 mm | 1 | 46 g | 14 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm | 1 | 5 g | 25 EUR |
| 868 MHz quarter-wave whip, 82 mm, U.FL lead | 1 | 2 g | 4 EUR |
| Seeed XIAO ESP32S3 Sense with OV3660 camera | 1 | 6 g | 15 EUR |
| 2.4 GHz video antenna, U.FL lead | 1 | 1 g | 3 EUR |
| MicoAir MTF-02P optical flow and 6 m lidar | 1 | 2 g | 20 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| Two white 1 W LEDs | 1 | 1 g | 3 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 2 g | 8 EUR |
| Wires, XT30, 220 uF 25 V capacitor, strap | 1 | 8 g | 5 EUR |
| Marking plate 27x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 1 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Clean the frame. Pass a 53 mm gauge through each ring.
2. Press the M2 inserts into the canopy at 240 C.
3. Screw the four motors with 4 x M2x4 each and a drop of blue thread lock. The screw must not touch the winding: turn the motor by hand.
4. Mount the autopilot board on four soft spacers, M2, arrow to the nose. Solder motors, XT30 and the 220 uF capacitor.
5. Mount Pluma behind it. Connect its 6-pin plug and its antenna cable. A drop of neutral silicone on both.
6. Fit the tail with the two rear shell screws. Left tip 868 MHz, right tip 2.4 GHz. Tie the cables to the tail.
7. Fit the four legs with the contact screw M3. Wire them: left +, right -.
8. Fit the camera board, the mask and the two lights with silicone.
9. Screw the battery cradle with its flow sensor, 2 x M2x6.
10. Close the canopy, 2 x M2x6 in front and 2 x M2x10 behind, 0.15 Nm. Slide the battery and fix the strap.
11. Glue the marking plate under the cradle.

## Wiring

| From | To | Note |
|---|---|---|
| Motors 1 to 4 | Pads M1 to M4 of the autopilot board | 3 wires each |
| Battery 3S | XT30, then board | 18 AWG, capacitor at the pads |
| Pluma TX, RX | Ave (XIAO) serial 1 | 115200, 3.3 V |
| Ave TX, RX | Autopilot serial 1 | MAVLink, 115200 |
| Flow sensor MTF-02P | Autopilot serial 2 | 115200 |
| ELRS receiver | Autopilot serial 6 | CRSF |
| Feet | Charge board, then battery | 22 AWG |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one from the ground program: order and direction.
5. Move the drone by hand 30 cm over a carpet: the flow sensor must follow in the right direction.
6. Send an order by ARIS from a second board. Ave must answer.

## First flight, tethered

1. In a closed net of 3 x 3 m. Nobody closer than 3 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/QN020.step.zip`: the whole assembly. `stl/`, `dxf/`: to make it. `web/QN020.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
