# Mini (QN060)

Shaped like an eagle ray, it arrives first and confirms: camera, thermal camera, light, and a computer that detects on board. The body fills the free space between the propellers and leaves their air alone, so it flies far with a small battery. It carries two ARIS radios, with one antenna inside each wing tip.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Mini](render/three_quarter.png)

| | |
|---|---|
| Propeller | 6 inch |
| Mass, ready to fly | 990 g |
| Hover, keeping 20 % | 24 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 12 m/s |
| Thrust to weight | 3.5 |
| Nest | S |
| ARIS radios | 2 |
| Parts, one unit | about 986 EUR |
| Computer check | PASS |

## Look before you print

* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Halt is not finished yet. **Without it, this drone does not fly free.**
* Pluma Duo is a target: 36 x 36 mm and 9 g.
* It passes 900 g, so it changes legal class. See the regulation page.
* Fit one pod, one cover and one blade before you print all four.
* Heat on a hot day: see [the figures](#wind-heat-cold-and-radio) and measure it.
* Water: gasket and coating are a design for rain, not a certified grade. Inlets and outlets are underneath and also drain.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `canopy.stl` | 1 | ASA light grey | 218 x 219 x 15 | 26 g | ASA, 1.05 mm wall, light grey, printed on its open edge |
| `nose_glass.stl` | 1 | PETG black | 197 x 53 x 14 | 6 g | PETG black, polished and lacquered, 1.05 mm; the long tongue is glued into the canopy |
| `belly.stl` | 1 | ASA graphite | 255 x 219 x 19 | 31 g | ASA graphite, 1.05 mm wall, printed on its open edge |
| `light_guide_left.stl` | 1 | PETG violet | 112 x 87 x 5 | 1 g | PETG clear with a violet LED strip behind, or violet PETG |
| `light_guide_right.stl` | 1 | PETG violet | 112 x 87 x 5 | 1 g | PETG clear with a violet LED strip behind, or violet PETG |
| `eye_block.stl` | 1 | ASA graphite | 15 x 34 x 18 | 2 g | ASA graphite, 3 walls |
| `tip_left.stl` | 1 | ASA light grey | 46 x 65 x 60 | 6 g | ASA or PETG, never carbon filled: it holds an antenna. 2 walls |
| `tip_right.stl` | 1 | ASA light grey | 46 x 65 x 60 | 6 g | ASA or PETG, never carbon filled: it holds an antenna. 2 walls |
| `root_a.stl` | 2 | PA6-CF | 19 x 19 x 22 | 3 g | PA6-CF, solid |
| `cover_a.stl` | 2 | ASA light grey | 46 x 45 x 21 | 1 g | ASA, 0.8 mm: slides over the blade from the motor side |
| `pod_a.stl` | 2 | PA6-CF | 43 x 42 x 18 | 4 g | PA6-CF, 4 walls, 60 % infill |
| `pod_cap.stl` | 4 | ASA graphite | 27 x 27 x 5 | 1 g | ASA, clipped |
| `shoe.stl` | 4 | PETG | 12 x 12 x 9 | 1 g | PETG, solid: keeps the contact away from the carbon |
| `root_b.stl` | 2 | PA6-CF | 19 x 19 x 22 | 3 g | PA6-CF, solid |
| `cover_b.stl` | 2 | ASA light grey | 46 x 45 x 21 | 1 g | ASA, 0.8 mm: slides over the blade from the motor side |
| `pod_b.stl` | 2 | PA6-CF | 43 x 42 x 18 | 4 g | PA6-CF, 4 walls, 60 % infill |
| `tray_front.stl` | 1 | PETG | 39 x 61 x 1 | 1 g | PETG, 1.2 mm, clamped between the posts |
| `tray_rear.stl` | 1 | PETG | 40 x 61 x 1 | 2 g | PETG, 1.2 mm, clamped between the posts |
| `tail_top.stl` | 1 | ASA light grey | 56 x 54 x 13 | 3 g | ASA, 1.05 mm wall; glued on the tongue |
| `tail_low.stl` | 1 | ASA graphite | 57 x 55 x 15 | 3 g | ASA graphite, 1.05 mm wall; glued on the tongue |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* The slicer must show walls everywhere. Some edges of the screw posts are thinner than one line: look at them before printing.
* Never print the wing tips (`tip_left`, `tip_right`) with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* `light_guide` files hold two loose pieces each: the arm passes between them.
* Plates 1.0 and 0.8 mm, blades 4 mm carbon: cut wet, round the edges with 240 grit, seal them with thin glue.

Cut parts:

* plate_low: 3K carbon plate 1.0 mm
* plate_top: 3K carbon plate 0.8 mm
* blade: 3K carbon plate 4 mm: arm and leg in one

Files: `dxf/blade_4mm.dxf`, `dxf/plate_low_1p0mm.dxf`, `dxf/plate_top_0p8mm.dxf`

## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| iFlight XING-E Pro 2207 1800KV | 4 | 34 g | 16 EUR |
| HQProp 6x3x3, 2 CW + 2 CCW, 5 mm hole, tips painted violet | 4 | 5 g | 1 EUR |
| MicoAir743v2-AIO-35A: ArduPilot autopilot | 1 | 10 g | 82 EUR |
| Molicel INR-21700-P50B 5000 mAh cell | 6 | 70 g | 5 EUR |
| Pack extras: nickel, 10k NTC, balance lead, XT60, wrap | 1 | 26 g | 9 EUR |
| Pluma Duo: two ARIS-compatible radios | 1 | 9 g | 45 EUR |
| 868 MHz wire, 66 mm, with a 20 nH coil at its foot and a 66 mm copper strip as its other half, one in each wing tip, U.FL lead | 2 | 3 g | 5 EUR |
| 2.4 GHz video antenna, 32 mm, inside the tail, U.FL lead | 1 | 2 g | 3 EUR |
| Seeed XIAO ESP32S3 | 1 | 3 g | 8 EUR |
| Radxa Zero 3W 2 GB | 1 | 12 g | 32 EUR |
| Raspberry Pi Camera V2 | 1 | 5 g | 25 EUR |
| InfiRay Tiny1-C 256x192 thermal core with USB adapter | 1 | 8 g | 250 EUR |
| Germanium window 13 x 0.5 mm, anti-reflection coating, for the thermal camera | 1 | 0 g | 35 EUR |
| Clear lacquer and silicone for visor and windows | 1 | 1 g | 2 EUR |
| HGLRC M100-5883 GNSS and compass | 1 | 8 g | 20 EUR |
| Infrared landing sensor looking down: PixArt PAJ7025R3 | 1 | 1 g | 14 EUR |
| MicoAir MTF-01P optical flow and 12 m lidar | 1 | 8 g | 32 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| Video radio module, replaceable, in a USB 2.0 bay of 35x25x8 mm | 1 | 5 g | 14 EUR |
| Halt: flight termination independent of the autopilot | 1 | 14 g | 38 EUR |
| Solid-state battery switch 2x 40 V MOSFET, 60 A, driven only by Halt | 1 | 8 g | 12 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| White 3 W light bar under the eyes, violet light line, red, green and white position lights, green strobe, driver | 1 | 9 g | 12 EUR |
| Fan 20x20x6 mm, 5 V, ball bearing, coated | 1 | 3 g | 4 EUR |
| 5 V 3 A step-down for the computer | 1 | 5 g | 7 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 8 g | 16 EUR |
| Wires, connectors, 470 uF 35 V capacitor, straps, heatshrink | 1 | 34 g | 12 EUR |
| 1 mm EPDM foam gasket and conformal coating | 1 | 4 g | 4 EUR |
| Marking plate 36x22x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 1 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Glue the four root blocks to the lower plate and screw them, 2 x M2.5x8 each. Slide in the four blades and close each root with one M3x16 pin screw.
2. Cover the plate and the blades with kapton where cells and wires touch.
3. Place the six cells between the plates, one layer, with insulating rings. **Welding of the pack: only a battery workshop.** Screw the upper plate, 8 x M2.5x6.
4. Slide a cover on each blade from the motor side. Pass the three motor wires beside the blade.
5. Push the pods on the blades, 2 x M2.5x12 each with nut. Screw the motors, 4 x M3x8 titanium, 1.0 Nm, thread lock. Clip the caps.
6. Glue the shoes on the feet of the blades, screw the gold contacts, and lead one wire up each leg. Left +, right -.
7. Front tray: autopilot board on soft spacers, video module under it. Halt switch and Ave in the nose. **The switch goes between battery and autopilot board.**
8. Rear tray: Pluma Duo above, remote identification and pilot receiver below. Computer under the tray, GNSS behind it.
9. Left wing: Halt, with its own cell. Right wing: charge board.
10. Fan in the tail, over the outlet, blowing out.
11. Push a wire of 66 mm in the channel of each wing tip, with its 20 nH coil and its copper strip at the foot. Left tip flock, right tip backbone. Slide the tips in the belly.
12. Glue the eye block in the nose: camera on the left, thermal camera on the right with its germanium window. Silicone around both.
13. Glue the tail halves on their tongues and the dark glass in the canopy.
14. Coat the boards. Do not coat plugs, barometer or cameras.
15. Glue the 1 mm gasket and close canopy and belly, 8 x M2x16, 0.2 Nm. The two at the wings also hold the tips.
16. Glue the marking plate.

## Wiring

| From | To | Note |
|---|---|---|
| Battery 6S | Halt switch, then autopilot board | 14 AWG, XT60 |
| Halt | Own receiver, own 1S cell, switch | Nothing else, but one signal through an opto-coupler |
| Motors 1 to 4 | Pads M1 to M4 | 3 wires each, along the arm |
| Autopilot 5.2 V | Ave and Pluma Duo | Plan 0.5 A. Never from the computer |
| Pluma Duo TX, RX | Ave D1, D0 | 115200, 3.3 V |
| Ave D4, D5 | Autopilot serial 1 | MAVLink, 921600 |
| Computer UART TX, RX, GND | Ave D7, D6, GND | 115200, 1 k in series in each signal. No power wire, no USB |
| Charge board PA9 | Ave D8 | One wire for both directions, 9600, 1 k in series, and GND |
| Computer | Own 5 V 3 A supply | Not from the autopilot |
| Video module | Computer, USB | 5 V 0.5 A |
| Fan | 5 V of the computer's supply, switched by the autopilot | On from 45 C |
| GNSS and compass | Autopilot serial 3 and I2C |  |
| Flow sensor MTF-01P | Autopilot serial 2 |  |
| Remote identification | Autopilot serial 4 | own fuse |
| ELRS receiver | Autopilot serial 6 | CRSF |
| Landing sensor | Ave D2 chip select, D3 clock, D9 data in, D10 data out | SPI, 3.3 V |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one: order and direction.
5. **Halt: five cuts.** Then disconnect the autopilot's signal and cut again.
6. Pull the computer's plug: Ave and the radios must go on.
7. Thermal camera: it must see a hand at 5 m.
8. Both ARIS radios: measure the match of each antenna with the tip mounted. Then send with one while the other listens, and note what is lost.
9. Fan on, all on, one hour in a warm room: write down the temperature of autopilot, computer and battery.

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

## Wind, heat, cold and radio

All calculated or assumed by `figures.py`. A flight test and a thermometer will replace them.

* **Side wind of 12 m/s**: it leans 4 degrees, and the wing presses it down with 6 % of its weight. At 15 m/s, 15 %.
* **Gust straight down** of 5 m/s: 6 % of the weight; of 12 m/s: 37 %. The thrust in reserve covers both with a warm battery.
* **Last 20 % of the battery**: thrust to weight 1.9 with cells at 25 C, 1.39 at 0 C, 1.09 at -10 C. So: take off with cells over 15 C (the Nest warms them while it charges), and in frost come home at 30 %.
* **35 C and full sun**, air inside, light finish: about 59 C in cruise and 70 C in hover with the fan. Dark finish: 64 and 76 C. Without the air path it would pass 95 C: the inlets and the fan are not optional. The boards accept 85 C; the battery must stay under 70 C, so on such a day fly rounds, not long hovers.
* **Antennas**: hidden in the wing tips they lean 45 degrees and lose about 3.1 dB against an upright one. They are 282 mm apart, about 20 dB: while one radio sends, the other one is deaf on a near channel. Ave must send and listen in turns.
* **Larger battery, option**: six Molicel M65A cells (6.5 Ah, 27 g more) give about 20 % more time. The thrust to weight falls to 2, and the cells were not in stock on 2026-12-25. `CELL=M65A python qn060/model.py check` writes that version.

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/`: the cut carbon parts. The smooth shells exist only as STL. `stl/`, `dxf/`: to make it. `web/QN060.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
