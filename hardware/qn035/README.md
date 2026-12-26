# Micro (QN035)

A fast first look, under 250 g. A short, tall head leans forward and carries one camera deep under a brow. Behind it a smoked hood shows the boards, and a line of light marks where the head ends and the back begins. The back falls to a wedge with the strobe. Four carbon tubes sit in one clamp, so an arm can be changed; the legs come off.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Micro](render/three_quarter.png)

| | |
|---|---|
| Propeller | 3.5 inch |
| Mass, ready to fly | 227 g |
| Hover, keeping 20 % | 12 min, cautious figure ([method](../CALCULATIONS.md)) |
| Wind limit proposed | 8 m/s |
| Thrust to weight | 5.6 |
| Nest | S |
| ARIS radios | 1 |
| Parts, one unit | about 469 EUR |
| Computer check | PASS |

## Look before you print

* **The real mass.** 250 g is the line of the law: weigh the parts before you glue them.
* The motor's screw circle of 9 mm: measure it before printing the pods.
* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Do not leave it switched on in the sun without a Nest or wind: see [the figures](#time-heat-and-arms).
* Fit one pod, one leg and one sleeve before you print all four.

## Printed parts

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `arm_sleeve_front_a.stl` | 1 | ASA light grey | 39 x 40 x 13 | 1 g | ASA, one line of 0.45 mm: carries no load |
| `pod_front_a.stl` | 1 | PA6-CF | 26 x 30 x 14 | 2 g | PA6-CF, solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `leg_front_a.stl` | 1 | ASA graphite | 17 x 19 x 27 | 1 g | ASA, 0.8 mm wall, closed foot |
| `arm_sleeve_front_b.stl` | 1 | ASA light grey | 39 x 40 x 13 | 1 g | ASA, one line of 0.45 mm: carries no load |
| `pod_front_b.stl` | 1 | PA6-CF | 26 x 30 x 14 | 2 g | PA6-CF, solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `leg_front_b.stl` | 1 | ASA graphite | 17 x 19 x 27 | 1 g | ASA, 0.8 mm wall, closed foot |
| `arm_sleeve_rear_b.stl` | 1 | ASA light grey | 35 x 39 x 13 | 1 g | ASA, one line of 0.45 mm: carries no load |
| `pod_rear_b.stl` | 1 | PA6-CF | 26 x 30 x 14 | 2 g | PA6-CF, solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `leg_rear_b.stl` | 1 | ASA graphite | 17 x 19 x 27 | 1 g | ASA, 0.8 mm wall, closed foot |
| `arm_sleeve_rear_a.stl` | 1 | ASA light grey | 35 x 39 x 13 | 1 g | ASA, one line of 0.45 mm: carries no load |
| `pod_rear_a.stl` | 1 | PA6-CF | 26 x 30 x 14 | 2 g | PA6-CF, solid, 1.0 mm walls; the tube is glued 14 mm deep |
| `leg_rear_a.stl` | 1 | ASA graphite | 17 x 19 x 27 | 1 g | ASA, 0.8 mm wall, closed foot |
| `core.stl` | 1 | PA6-CF | 94 x 38 x 7 | 4 g | PA6-CF, solid, 4 walls |
| `clamp.stl` | 1 | PA6-CF | 44 x 36 x 5 | 2 g | PA6-CF, solid: holds the four tubes |
| `mask.stl` | 1 | ASA graphite | 60 x 41 x 82 | 6 g | ASA graphite, 0.65 mm wall: chin, eye tunnel, brow and crest in one |
| `belly.stl` | 1 | ASA graphite | 78 x 40 x 15 | 3 g | ASA graphite, 0.65 mm wall |
| `canopy.stl` | 1 | ASA light grey | 106 x 41 x 41 | 6 g | ASA light grey, 0.65 mm wall; one screw, for the battery |
| `hood_left.stl` | 1 | PETG smoked | 62 x 43 x 16 | 2 g | smoked PETG, 0.65 mm; or polycarbonate sheet formed over this part |
| `hood_right.stl` | 1 | PETG smoked | 62 x 43 x 16 | 2 g | smoked PETG, 0.65 mm; or polycarbonate sheet formed over this part |
| `light_line.stl` | 1 | PETG violet | 55 x 41 x 28 | 0 g | PETG clear or violet, over a violet LED strip; glued on mask and hood |
| `battery_tray.stl` | 1 | PETG | 72 x 28 x 11 | 1 g | PETG, 0.8 mm; glued on the core |
| `board_rack.stl` | 1 | PETG | 20 x 26 x 34 | 2 g | PETG black, 0.9 mm: one sees it through the hood, so print it clean |
| `fin_left.stl` | 1 | ASA light grey | 34 x 29 x 9 | 1 g | ASA, never carbon filled: it holds an antenna |
| `fin_right.stl` | 1 | ASA light grey | 34 x 29 x 9 | 1 g | ASA, never carbon filled: it holds an antenna |

* Files are already turned the way they should be printed. Bed of 256 x 256 mm.
* Layers of 0.2 mm, nozzle of 0.4 mm. ASA in a closed printer, bed at 100 C.
* **The shells need tree supports inside.** Remove them and check that no crumbs stay.
* The slicer must show walls everywhere. Some edges of the screw posts are thinner than one line: look at them before printing.
* Never print the fins with a carbon-filled material: it holds the antennas.
* PA6-CF: dry the filament 8 h at 80 C, hardened nozzle, 280 C. Leave the part one day in normal air before using it.
* Shells of 0.65 mm: two lines of 0.33 mm, nozzle of 0.3 mm. Sleeves: one line of 0.45 mm.
* `light_line` holds two loose pieces.
* **Weigh every part.** The table is the budget.


## Parts to buy

Links, origin and how sure we are: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| T-Motor F1404 KV2900 | 4 | 9 g | 16 EUR |
| HQProp T3.5x2x3, 2 CW + 2 CCW | 4 | 2 g | 1 EUR |
| MicoAir743v2-AIO-35A: ArduPilot autopilot | 1 | 10 g | 82 EUR |
| GNB 850 mAh 4S LiHV 15.2 V 60C, XT30, 73x32x18 mm | 1 | 73 g | 22 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm | 1 | 5 g | 25 EUR |
| 868 MHz wire, 45 mm, with a loading coil at its foot and a 60 mm copper strip in the tail as its other half, U.FL lead | 1 | 2 g | 5 EUR |
| Seeed XIAO ESP32S3 Sense with OV3660 camera | 1 | 6 g | 15 EUR |
| 2.4 GHz video antenna, U.FL lead | 1 | 1 g | 3 EUR |
| Flywoo GOKU GM10 Mini V3 GNSS with compass | 1 | 4 g | 20 EUR |
| MicoAir MTF-02P optical flow and 6 m lidar | 1 | 2 g | 20 EUR |
| Infrared landing sensor looking down: PixArt PAJ7025R3 | 1 | 1 g | 14 EUR |
| Dronetag BS direct remote ID | 1 | 2 g | 85 EUR |
| ELRS 2.4 GHz receiver for the safety pilot | 1 | 1 g | 14 EUR |
| White 0.5 W light under the eye, green strobe in the tail, red and green side lights, violet line | 1 | 2 g | 6 EUR |
| Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor | 1 | 3 g | 10 EUR |
| Wires, XT30, 220 uF 35 V capacitor, strap | 1 | 11 g | 6 EUR |
| Pultruded carbon tube 8x6 mm, high modulus | 4 | 2 g | 3 EUR |
| Epoxy, clear UV lacquer, silicone, thread lock | 1 | 1 g | 4 EUR |
| Marking plate 28x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 1 g | 4 EUR |

Screws, inserts and spacers: metric, see the assembly.

## Assembly, in order

Torque and glue: [PRODUCTION.md](../PRODUCTION.md). Plugs and sizes: [INTERFACES.md](../INTERFACES.md).

1. Weigh the prints: 43 g for all of them, see the table.
2. Glue the four tubes in the pods with epoxy, 14 mm deep. Lay each arm on the flat table to keep the motor upright. 24 h.
3. Pass the three motor wires and the foot wire through the tube. Screw the motor from below, 4 x M2x5, thread lock. The screw must not touch the winding: turn the motor by hand.
4. Slide each sleeve on its tube from the open end.
5. Lay the four tubes in the core and close the clamp from below, 6 x M2x7, a little on each, 0.2 Nm. Two letters on the files, a and b, say which corner.
6. Glue the battery tray and the board rack on the core.
7. Autopilot board and Pluma on 8 soft spacers, arrow to the nose. Solder motors, XT30 and the 220 uF capacitor.
8. Rack, from below to the top: pilot receiver, charge board, remote identification, GNSS. **One sees them: tidy wires, no loose tape.**
9. Plug each leg in its pod, one M2x5 screw at the side. Gold contact at the end: left +, right -.
10. Glue the hood halves and the light line on the mask. Glue the camera board behind the tunnel, silicone around the lens.
11. Mask and belly from below, 2 x M2x8 each.
12. Fins with their antennas: left 868 MHz, right 2.4 GHz. ASA only.
13. Slide the battery in from the tail and close the strap. Canopy: front edge under the line, one M2x8 at the tail.
14. Flow sensor in the bump of the belly, landing sensor in the square window under the autopilot board, both looking down. Silicone around them, clean lenses, gloves.
15. Coat the boards before closing. Do not coat plugs, barometer or camera.
16. Glue the marking plate. **Weigh the drone: 235 g or less.**

## Wiring

| From | To | Note |
|---|---|---|
| Motors 1 to 4 | Pads M1 to M4 of the autopilot board | 3 wires each, through the tube |
| Battery 4S | XT30, then board | 18 AWG, 220 uF capacitor |
| Pluma TX, RX | Ave (XIAO) serial 1 | 115200, 3.3 V |
| Ave TX, RX | Autopilot serial 1 | MAVLink, 115200 |
| GNSS and compass | Autopilot serial 3 and I2C | 115200 |
| Remote identification | Autopilot serial 4 | MAVLink, 57600, own fuse |
| ELRS receiver | Autopilot serial 6 | CRSF |
| Flow sensor MTF-02P | Autopilot serial 2 | MAVLink, 115200; set FLOW_TYPE and RNGFND1_TYPE |
| Landing sensor | Ave D2 chip select, D3 clock, D9 data in, D10 data out | SPI, 3.3 V. The card slot of the XIAO Sense stays empty |
| Load switch of GNSS and remote identification | Ave D6 | Off when the drone sleeps |
| Feet | Charge board, then battery | 24 AWG, through the tubes |

Serial port numbers are a proposal: check them against the board's page in ArduPilot.

## First power, without propellers

1. **Propellers off.** They go on only for the tethered flight.
2. Laboratory supply at the battery voltage, limit of 0.5 A. If the current runs away, stop and look for the short.
3. Load ArduCopter 4.6 or newer, and our parameters. Calibrate accelerometer, compass and radio.
4. Motors one by one: order and direction.
5. GNSS outdoors: 12 satellites or more, video on.
6. A telephone must read the remote identification.
7. ARIS: 1000 messages at 100 m. The antenna is shorter than a quarter wave: write down what it loses.
8. Everything on for 10 minutes in a warm room, without wind: it must not pass 60 C under the hood. If it does, it sleeps on the ground.
9. Tap test of the four arms: over 322 Hz.

## First flight, tethered

1. Outdoors, wind under 3 m/s. Nobody closer than 10 m. Eye protection, fire extinguisher, and one person only for safety.
2. Tie a cord from the centre of the frame to a weight on the ground, long enough to rise 1 m. Keep it away from the propellers.
3. Fit the propellers: 1 and 2 are counter-clockwise, 3 and 4 clockwise. Leading edge up.
4. Pilot by hand, in Stabilize. Rise to 0.5 m for 10 s and land. Touch the motors: warm is fine, hot is not.
5. Read the log: vibration under 30 m/s2, no clipping, motors within 10 % of each other.
6. Set the harmonic notch with the frequency of the log. Then AltHold, 2 minutes.
7. Try each failsafe: switch off the pilot's radio, disconnect ARIS, lower the battery limit.

Only after ten clean hovers is the cord removed. Before flying outdoors, read [the regulation page](../../docs/regulation/README.md).

## Time, heat and arms

All calculated or assumed by `figures.py`. A flight test and a thermometer will replace them.

* **Time**, 20 % of the battery kept: 12.8 min in hover and 14.2 min at 9 m/s. If the real aircraft comes out 5 % heavier: 12.0 and 13.3 min.
* **35 C and full sun**, air under the hood: about 51 C in hover and 42 C in cruise. Air enters by 14 slots under the chin and leaves by 10 behind the battery. The battery ends one flight at about 47 C, if it starts at 35 C.
* **On the ground in the sun, no wind and all switched on: about 94 C.** So it sleeps when it stands: 56 C, and 41 C with the fan of the Nest. A white band inside the hood would take only 2 C more away, so it has none.
* **Arms**: the propellers turn at 228 Hz in hover and 279 Hz at 1.5 times the weight, the most in normal flight. The first mode is 458 Hz with a stiff tube (100 GPa) and 355 Hz with a common one (60 GPa); 321 Hz are needed. At full thrust, 541 Hz, the propeller crosses it: only for moments.
* **Camera**: nothing of the drone stands in its way up to 35 degrees from the middle. The hood is not in front of it.
* **Nest S**: the body stays 19 mm over the strips and 13 mm over the rim.

## Heat: what the program must do

Requirements for Ave and the autopilot, from the calculation above. A thermometer will correct the numbers.

1. **It sleeps within 60 seconds after landing**: camera, Wi-Fi, GNSS and remote identification off. Awake in the sun without wind, the air under the hood passes 60 C after about 129 s.
2. **It does not take off with cells over 40 C.** It may again under 35 C.
3. **In flight it goes home when the cells reach 43 C.** 45 C is the limit.
4. A flight of the full 12.8 minutes stays under 45 C only if the cells start at 40.5 C or less with air of 25 C, 35.0 C with 30 C, and 30.0 C with 35 C. **So at 35 C in full sun a full flight is not possible**: cells at 35 C reach 45 C after 9.6 minutes, cells at 40 C after 5.4. Plan rounds by that.
5. The charge board reads the cells and tells Ave (D8). Without a reading for 5 s: no take-off, and in flight, home.

## To change an arm

Canopy off, battery out, belly and mask off (4 screws). Unsolder three wires, open the clamp (6 screws), pull the tube with its pod and sleeve, put the new one in. About 25 minutes, with a soldering iron (our guess).

## The hood: printed or formed

The files give a hood for printing. It is also the form for a bought sheet. Area 42 cm2. The properties are typical ones, to confirm with the seller.

| | PETG, printed 0.65 mm | **Polycarbonate film, formed 0.5 mm** | Acrylic, formed 1.5 mm |
|---|---|---|---|
| Mass of both halves | 3.5 g | 2.5 g | 7.5 g |
| Looks | lines of the print, milky | clear | clearest |
| Sun | yellows; needs clear UV lacquer | yellows; buy it with a UV layer | best |
| Salt | good | good; no strong cleaners | good |
| Knocks | bends | hardly breaks | breaks |
| Softens at about | 80 C | 145 C | 100 C |
| Cost of a pair, estimate | 3 EUR | 6 EUR and a form of 20 EUR | 8 EUR and the same form |

**Our choice:** printed for the first ones, smoked polycarbonate with a UV layer for the series. Acrylic is too heavy here.

## Files

* [ORDER.md](ORDER.md): what to send to a workshop and what to buy.
* `model.py`: the source. `step/`: the cut carbon parts. The smooth shells exist only as STL. `stl/`, `dxf/`: to make it. `web/QN035.glb`: for the panel. `render/`: pictures.
* `verification.txt`: what the computer checked: solids, closed meshes, parts that touch, propeller distances, bed size.

![From above](render/top.png)

![From below](render/below.png)
