# Nano (QN020)

The smallest one, for holds, warehouses and containers. It looks like a small Micro: a dark head with one deep eye, a smoked hood, a line of light and a light back. Its four propellers turn inside rings, so a wall touches a ring and not a propeller. The rings are open from above. It has no GNSS: it holds its place with a flow sensor. It lands alone on Nest S, like the Micro.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Nano](render/three_quarter.png)

## Safety, first of all

* **The propellers are open from above.** The rings protect walls and shelves. They do not protect a hand that comes from above.
* **Nobody within arm's length while the motors can turn.** 1 m or more, eye protection in the tests.
* **Never catch it by hand**, and never push it away. Let it land or fall.
* **The motors stop after a hard touch or a tilt.** It then falls: never fly it over people. The program is [rings.lua](../../tools/provision/rings.lua), inside the autopilot. Without it the drone does not arm. Its limits are assumed: test it in the net, tied to its cord, before any free flight.
* Battery out before you touch a propeller or a net.

| | |
|---|---|
| Propeller | 2 inch |
| Mass, ready to fly | 153 g |
| Hover, keeping 20 % | 8 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 3 m/s |
| Thrust to weight | 4.3 |
| Nest | S, indoors |
| ARIS radios | 1 |
| Parts, one unit | about 321 EUR |
| Computer check | PASS |

## Look before you print

* **Read the safety rules above.**
* The battery: GNB 850 mAh 3S 60C, long type, 73 x 24 x 18 mm, 56 g. There is a 120C pack of the same capacity that is thicker: it does not fit. **Measure the capacity of the first one**: the 7 minutes need 795 mAh or more.
* The propeller of 51 mm: its mass is an estimate. Measure it: the ring is made for 1.2 mm of space around it.
* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Print one pair of rings first. Check that it is round and weigh it.
* No remote identification is fitted: indoors only.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `frame.stl` | 1 | PA6-CF | 108 x 115 x 11 | 5.6 g | PA6-CF, solid, 4 walls; supports under arms and spokes |
| `rings_left.stl` | 1 | ASA light grey | 121 x 59 x 19 | 4.9 g | ASA, two lines of 0.3 mm, printed on its lip; never carbon filled: it holds an antenna |
| `ring_edge_left.stl` | 1 | ASA violet | 114 x 54 x 7 | 0.3 g | ASA violet, second colour of the ring: load both files together, or paint it |
| `rings_right.stl` | 1 | ASA light grey | 121 x 59 x 19 | 4.9 g | ASA, two lines of 0.3 mm, printed on its lip; never carbon filled: it holds an antenna |
| `ring_edge_right.stl` | 1 | ASA violet | 114 x 54 x 7 | 0.3 g | ASA violet, second colour of the ring: load both files together, or paint it |
| `heel_a.stl` | 2 | ASA graphite | 13 x 3 x 17 | 0.2 g | ASA, solid; its tongue is glued inside the ring |
| `heel_b.stl` | 2 | ASA graphite | 13 x 3 x 17 | 0.2 g | ASA, solid; its tongue is glued inside the ring |
| `belly.stl` | 1 | ASA graphite | 94 x 57 x 14 | 2.3 g | ASA graphite, 0.55 mm wall |
| `mask.stl` | 1 | ASA graphite | 42 x 28 x 25 | 1.7 g | ASA graphite, 0.55 mm wall: chin, eye tunnel and brow in one |
| `canopy.stl` | 1 | ASA light grey | 78 x 58 x 32 | 3.8 g | ASA light grey, 0.55 mm wall; one screw, for the battery |
| `hood_left.stl` | 1 | PETG smoked | 36 x 34 x 15 | 0.9 g | smoked PETG, 0.55 mm; or polycarbonate sheet formed over this part |
| `hood_right.stl` | 1 | PETG smoked | 36 x 34 x 15 | 0.9 g | smoked PETG, 0.55 mm; or polycarbonate sheet formed over this part |
| `light_line.stl` | 1 | PETG violet | 21 x 29 x 6 | 0.1 g | PETG clear or violet, over a violet LED strip; glued on the hood |
| `fin_left.stl` | 1 | ASA light grey | 15 x 15 x 6 | 0.1 g | ASA or TPU; glued on the canopy, holds nothing |
| `fin_right.stl` | 1 | ASA light grey | 15 x 15 x 6 | 0.1 g | ASA or TPU; glued on the canopy, holds nothing |
| `net.stl` | 4 | ASA graphite | 50 x 50 x 1 | 0.1 g | ASA or PETG, one line of 0.4 mm; glued in the ring, under the propeller |
| `battery_tray.stl` | 1 | PETG | 68 x 18 x 8 | 0.9 g | PETG, 0.8 mm; held by the front and rear screws of the boards |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* `ring_edge` is the violet second colour of `rings`. Load both files without moving them apart. With one colour: print both in light grey, glue them and paint the edge.
* The slicer must show walls everywhere. Some edges of the screw posts are thinner than one line: look at them before printing.
* Never print the rings with a carbon-filled material: they hold the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* Rings: two lines of 0.3 mm, printed on the lip. They must be round: 53.4 mm inside. Shells of 0.55 mm: two lines, nozzle of 0.3 mm. Nets: one line of 0.4 mm.
* **Weigh every part.** The table is the budget.


## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| BETAFPV LAVA 1104 7200KV | 4 | 5 g | 13 EUR |
| Gemfan D51 ducted 5-blade, 51 mm, 1.5 mm shaft, 2 CW + 2 CCW | 4 | 1 g | 1 EUR |
| MicoAir743v2-AIO-35A: ArduPilot autopilot | 1 | 10 g | 82 EUR |
| GNB 850 mAh 3S LiHV 11.4 V 60C | 1 | 56 g | 13 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm | 1 | 5 g | 25 EUR |
| 868 MHz quarter-wave wire, 82 mm, laid under the lip of the left front ring, U.FL lead | 1 | 2 g | 4 EUR |
| Seeed XIAO ESP32S3 Sense with OV3660 camera | 1 | 6 g | 15 EUR |
| 2.4 GHz video antenna, wire of 31 mm under the lip of the right front ring, U.FL lead | 1 | 1 g | 3 EUR |
| MicoAir MTF-02P optical flow and 6 m lidar | 1 | 2 g | 20 EUR |
| Infrared landing sensor looking down: PixArt PAJ7025R3 | 1 | 1 g | 14 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| White 0.5 W light under the eye, green strobe in the tail, violet line | 1 | 1 g | 5 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 2 g | 8 EUR |
| Wires, XT30, 220 uF 25 V capacitor, strap | 1 | 8 g | 5 EUR |
| Epoxy, clear UV lacquer, silicone, thread lock | 1 | 1 g | 4 EUR |
| Marking plate 27x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 1 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Weigh the prints: about 28 g for all of them.
2. Screw the four motors on the frame from below, 4 x M2x4 each, blue thread lock. The screw must not touch the winding: turn the motor by hand.
3. Lay the antennas in the channel under the lip of the front rings: left 868 MHz, 82 mm, right 2.4 GHz, 31 mm. Small drops of silicone. The cables follow the same channel to the body. Nothing may show from above.
4. Glue the two pairs of rings on the pads of the frame with epoxy, three pads for each ring. 24 h on a flat table. Then pass a gauge of 53 mm through each ring.
5. Solder a wire to each gold contact and glue it in its heel. Glue the tongue of the heel inside the ring. Wires along the arms: left +, right -.
6. Glue the four nets in the rings, over the arms.
7. Flow sensor and landing sensor in the windows of the belly, both looking down. Silicone around them, clean lenses, gloves. Then glue the belly under the frame.
8. Solder motors, XT30 and the 220 uF capacitor to the autopilot board. Mount it with the ESC side down, over the slots of the belly, on four soft spacers, arrow to the nose.
9. Four more spacers, Pluma, and the battery tray on the front and the rear screw. 4 x M2x12 through all, 0.1 Nm.
10. Charge board and pilot receiver behind them, in the tail.
11. Glue the hood halves and the light line on the mask. Camera board behind the tunnel, silicone around the lens, light in the chin.
12. Put the head on: one M2x5 from below, in the chin. It comes off for the boards.
13. Glue the two fins on the canopy. They hold nothing.
14. Coat the boards before closing. Do not coat plugs, barometer or camera.
15. Slide the battery in on its tray and close the strap. Canopy: front edge under the line of light, one M2x8 from below at the tail.
16. Fit the propellers only for the tethered flight.
17. Glue the marking plate under the belly. **Weigh the drone: 160 g or less.**

## Wiring

| From | To | Note |
|---|---|---|
| Motors 1 to 4 | Pads M1 to M4 of the autopilot board | 3 wires each, along the arm |
| Battery 3S | XT30, then board | 18 AWG, 220 uF capacitor at the pads |
| Pluma TX, RX | Ave (XIAO) serial 1 | 115200, 3.3 V |
| Ave TX, RX | Autopilot serial 1 | MAVLink, 115200 |
| Flow sensor MTF-02P | Autopilot serial 2 | MAVLink, 115200; set FLOW_TYPE and RNGFND1_TYPE |
| Landing sensor | Ave D2 chip select, D3 clock, D9 data in, D10 data out | SPI, 3.3 V. The card slot of the XIAO Sense stays empty |
| ELRS receiver | Autopilot serial 6 | CRSF |
| Feet | Charge board, then battery | 26 AWG, along the arms |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one from the ground program: order and direction.
5. Copy `rings.lua` to the card of the autopilot, folder `APM/scripts`.
6. Move the drone by hand 30 cm over a carpet: the flow sensor must follow in the right direction.
7. Send an order by ARIS from a second board. Ave must answer. The antenna is bent round the ring: write down what it loses against a straight one.
8. **Without propellers**, motors slow: knock the ring, then tilt the drone by hand. The motors must stop each time.
9. Everything on for 10 minutes: read the temperature under the hood. If it passes 60 C, it sleeps on the ground.

## First flight, tethered

1. In a closed net of 3 x 3 m. Nobody closer than 3 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Time, rings, heat and arms

All calculated or assumed by `figures.py`. A flight test and a thermometer will replace them.

* **Time**, 20 % of the battery kept: 8.0 min in hover and 8.1 min at 3 m/s. If the real aircraft comes out 5 % heavier: 7.5 and 7.6 min. **The promise is 7 minutes**: it holds up to 169 g.
* **The rings are not counted as a help.** If they give the 15 % that is usual for good ducts, it hovers 9.2 min.
* **Rings**: 1.2 mm of space around the propeller. The lip leans outwards and its edge turns down by 2 mm. That makes it about 63 times stiffer than a plain thin ring. Pinched between two fingers with 10 N it gives 1.71 mm in all; it touches the propeller at about 14 N. The antennas lie in the channel of the edge.
* **Nets** under the propellers: 0.4 g for the four, and about 0.2 min. They keep cables and leaves out from below. `NET=0 python qn020/model.py check` leaves them out.
* **35 C in a hall, without sun**: about 64 C under the hood in hover. Air enters by eight slots under the autopilot board and leaves behind the battery. The cells end a full flight at 38 C with air of 20 C, 43 with 25, 48 with 30 and 53 with 35, if they start as warm as the air. Their limit is 45 C: **at 35 C fly 4 minutes at most**.
* **On the ground with all switched on: about 95 C.** So it sleeps when it stands: 40 C. Over the fan of the Nest, all on: 64 C.
* **Arms**: the propellers turn at 480 Hz in hover. An arm alone, without its ring, would have 91 Hz, so the propeller passes that point only while it starts. The ring joins arm and spokes and makes it stiffer; how much is not calculated. Tap test, and set the notch filter of ArduPilot.
* **Camera**: nothing of the drone stands in its way up to 42 degrees from the middle.
* **Nest S**: the body stays 5 mm over the strips.

## What the program must do

1. **Stop the motors after a hard touch or a tilt**, and stay off until a person switches it off and on: [rings.lua](../../tools/provision/rings.lua).
2. Sleep within 60 seconds after landing.
3. No take-off with cells over 40 C. In flight, land when they reach 43 C.
4. Land on the Nest with the nose along the strips, like the Micro.

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/foot_contact.step`: the turned contact. The smooth shells exist only as STL. `stl/`: to print it. Nothing is cut from plate. `web/QN020.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
