# Calculations

**Everything here is calculated. No Oroneta aircraft has been built or flown.** This file is written by `calc/calc.py`; do not edit it by hand.

Masses come from the CAD volumes and the bills of materials. Motor data marked *maker* come from data sheets. The rest are assumptions, listed at the end.

## Drones

| | Nano QN020 | Micro QN035 | Mini QN060 | Plus QN100 | Pro QN210 |
|---|---|---|---|---|---|
| Take-off mass | **153 g** | **227 g** | **990 g** | **2924 g** | **8416 g** |
| First target | 160 g | 245 g | 780 g | 2300 g | 9500 g |
| Battery | 10 Wh | 13 Wh | 108 Wh | 324 Wh | 977 Wh |
| Thrust to weight | 4.3 | 5.6 | 3.5 | 3.2 | 2.6 for 15 s, 2.0 steady |
| Limited by | battery | motors | battery | battery | battery |
| Battery current in hover | 5 A | 3 A | 9 A | 26 A | 22 A |
| Battery current limit | 42 A | 42 A | 60 A | 150 A | 90 A for 15 s, 60 A steady |
| Hover power, motors | 49 W | 41 W | 183 W | 527 W | 891 W |
| Hover efficiency | 3.1 g/W | 5.6 g/W | 5.4 g/W | 5.5 g/W | 9.4 g/W |
| Electronics | 6 W | 5 W | 15 W | 34 W | 59 W |
| Hover time, 20 % kept | **8 min** | **12 min** | **24 min** | **26 min** | **46 min** |
| Cruise time, 20 % kept | 8 min at 3 m/s | 14 min at 9 m/s | 29 min at 12 m/s | 32 min at 12 m/s | 52 min at 14 m/s |
| First target | 6 min | 15 min | 30 min | 32 min | 45 min |
| Distance in cruise, still air | 1.5 km | 7.7 km | 21.3 km | 23.2 km | 44.4 km |
| Steady speed it can hold | 24 m/s | 24 m/s | 39 m/s | 46 m/s | 34 m/s |
| Wind limit proposed | 3 m/s | 8 m/s | 12 m/s | 12 m/s | 14 m/s |
| Propeller speed at hover | 28802 rpm | 13669 rpm | 10087 rpm | 6014 rpm | 2737 rpm |
| Centre of gravity from the centre | -0 mm in x | -1 mm in x | +3 mm in x | -4 mm in x | -0 mm in x |
| Gap between propeller tips | 9 mm | 11 mm | 38 mm | 14 mm | 37 mm |
| Parts cost, one unit | 321 EUR | 469 EUR | 986 EUR | 3000 EUR | 8394 EUR |

**Honest reading**

- **Nano**: 153 g against a first target of 160 g, 8 min of hover against 6 min. Mass is inside the target. Time is inside the target.
- **Micro**: 227 g against a first target of 245 g, 12 min of hover against 15 min. Mass is inside the target. Shorter than the target: the target changes. It stays under 250 g with a margin of 23 g. Weigh the first one before saying so in public.
- **Mini**: 990 g against a first target of 780 g, 24 min of hover against 30 min. Heavier than the target: the target changes. Shorter than the target: the target changes. The mass is the price of a 108 Wh battery, a thermal camera, a computer and an independent flight termination.
- **Plus**: 2924 g against a first target of 2300 g, 26 min of hover against 32 min. Heavier than the target: the target changes. Shorter than the target: the target changes.
- **Pro**: 8416 g against a first target of 9500 g, 46 min of hover against 45 min. Mass is inside the target. Time is inside the target.

## Charging on the Nest

From 20 % to 90 %. Above 90 % the charge is slow and wears the cells. **Nothing is measured.** The heat figures can be wrong by 30 % or more: a thermometer in the first pack decides.

| | Nano | Micro | Mini | Plus | Pro |
|---|---|---|---|---|---|
| Charge chosen | 2C, **1.7 A** | 2C, **1.7 A** | 1.5C, **7.5 A** | 0.67C, **10 A** | 1C, **22 A** |
| First design | 0.85 A | 0.85 A | 5 A | 15 A | 12 A |
| Voltage limit | 13.05 V | 17.4 V | 25.2 V | 25.2 V | 50.4 V |
| 20 to 90 %, cells alone, first design | 47 min | 47 min | 47 min | 47 min | 79 min |
| 20 to 90 %, cells alone | 28 min | 28 min | 34 min | 66 min | 47 min |
| 20 to 99 %, cells alone | 58 min | 58 min | 64 min | 96 min | 76 min |
| Hover from 90 to 20 % | 7 min | 11 min | 21 min | 23 min | 41 min |

The cells are not the limit: heat is. A pack comes back warm from the flight and must cool while it charges. Below, flight and charge follow each other without a pause, for hours. In brackets, the highest temperature of the pack.

| Place | Nano | Micro | Mini | Plus | Pro |
|---|---|---|---|---|---|
| 20 C, shade, fan | 28 min (25 C) | 28 min (23 C) | 34 min (37 C) | 66 min (34 C) | 47 min (30 C) |
| 20 C, shade, no fan | 28 min (26 C) | 28 min (23 C) | 34 min (46 C) | 66 min (37 C) | 47 min (36 C) |
| 35 C, shade, fan | 28 min (40 C) | 28 min (38 C) | 35 min (52 C) | 66 min (49 C) | 65 min (43 C) |
| 35 C, shade, no fan | 28 min (41 C) | 28 min (38 C) | 45 min (53 C) | 66 min (51 C) | 88 min (43 C) |
| 35 C, sun, fan, pearl back | 46 min (44 C) | 36 min (41 C) | 41 min (55 C) | 68 min (54 C) | 125 min (46 C) |
| 35 C, sun, fan, night-blue back | does not finish (51 C) | does not finish (49 C) | 66 min (59 C) | 130 min (60 C) | does not finish (51 C) |
| 35 C, sun, no fan, night-blue back | does not finish (74 C) | does not finish (71 C) | does not finish (72 C) | does not finish (79 C) | does not finish (71 C) |

**Honest reading**

- In mild weather and shade the Plus needs about **66 min** and the Pro **47 min**. In summer at 35 C, in shade, 66 and 65 min, if they fly without a pause.
- A stronger charger does not help in summer. It only adds heat.
- **In full sun a night-blue drone hardly charges.** A light back solves most of it: Nano, Micro, Mini and Plus have one, and the Pro can be printed in light. A fixed roof is not safe, see [the Nest](nest/README.md).
- The Plus stays at 10 A because of the charger in the Nest: its seller advises half of its 20 A for long use. Its charge board is made for 13.5 A, which would save 15 min.
- Plus and Pro run their own two fans while they charge.
- Any temperature over 60 C in the table means that the drone lands already too hot, before charging. The Mini and the Plus need a rest or a shorter flight on such a day.
- The charge current falls from full at 50 C to zero at 60 C (P50B), and from 40 to 45 C for the other packs. The maker of the P50B stops at 70 C.

### Contacts and mains

| | Nano | Micro | Mini | Plus | Pro |
|---|---|---|---|---|---|
| Current in each foot, two feet on each side | 0.85 A | 0.85 A | 3.8 A | 5 A | 11 A |
| Current if one foot fails | 1.7 A | 1.7 A | 7.5 A | 10 A | 22 A |
| Heat in a foot, 20 mohm | 0.01 W (0.06 W if the other one fails) | 0.01 W (0.06 W if the other one fails) | 0.28 W (1.12 W if the other one fails) | 0.50 W (2.00 W if the other one fails) | 2.42 W (9.68 W if the other one fails) |
| Mains power while charging | 35 W | 44 W | 225 W | 296 W | 1270 W |
| Nest | S | S | S | M | L |

Each contact is rated for the whole current. The controller measures each one and stops when the two feet of a side differ by more than a half, or at 60 C.

If somebody puts the Nest inside a closed cabinet, the air must take the heat out: about **3 m3/h for each watt, for one degree**. For 5 C more than outside, a Plus with its charger losses needs 31 m3/h and a Pro 106 m3/h.

### How long the batteries last

| | Nano | Micro | Mini | Plus | Pro |
|---|---|---|---|---|---|
| Full cycles until 80 % | 150 to 300 | 150 to 300 | 500 to 1000 | 500 to 1000 | 300 to 1200 |
| Flights of 90 to 20 % | 210 to 430 | 210 to 430 | 710 to 1430 | 710 to 1430 | 430 to 1710 |
| Hours of flight | 25 to 50 h | 39 to 80 h | 257 to 517 h | 272 to 549 h | 294 to 1169 h |

The P50B sheet shows about 90 % left after 500 cycles at 1C and nearly the same at 3C, with a gentle discharge, and 80 to 84 % with a hard one. The line is drawn on by us. A Plus that flies day and night makes about 16 flights a day: its battery is worn in **44 to 88 days**. The figures of the other packs are guesses or the seller's words.

**A year of rounds, not of flight without end.** The routes of the invented port in `spec/port-llevant.json`, 24 hours a day, each flown by the first drone of its list. A round uses only a part of the battery, and wear is counted by that part (ASSUMED).

| Round | Drone | Rounds a day | One round | Of a flight 90 to 20 % | Batteries worn in a year | Cost in a year |
|---|---|---|---|---|---|---|
| North perimeter | Plus | 72 | 5.0 km, 8.4 min | 30 % | 5.5 to 11.0 | 704 to 1409 EUR |
| South perimeter | Plus | 72 | 5.3 km, 8.9 min | 32 % | 5.8 to 11.6 | 744 to 1487 EUR |
| Quays and yard (every 20 min: our guess) | Mini | 72 | 3.5 km, 6.4 min | 25 % | 4.5 to 9.0 | 176 to 352 EUR |
| Fishing dock and ro-ro | Micro | 72 | 1.5 km, 4.2 min | 34 % | 20.8 to 41.6 | 458 to 916 EUR |
| High watch | Pro | 48 | 4.5 km, 18.9 min | 41 % | 4.2 to 16.7 | 3607 to 14429 EUR |
| Inside Warehouse 4 | Nano | 48 | 0.2 km, 2.8 min | 40 % | 16.2 to 32.4 | 211 to 421 EUR |
| **All** | | | | | | **5900 to 19014 EUR** |

Prices of cells at one unit, without the work of welding a pack and without alarms. A round over 100 % needs a stop to charge or a second drone. Age wears a battery too: change it after three years at most (our guess).

The balancer of the charge board works only at 4.20 V in each cell. A drone that always stops at 90 % is never balanced: charge it to 100 % once a day, at a quiet hour.

Sources and assumptions:

- Nano: SHOP: 1C to 5C. No data sheet found. Temperature limits ASSUMED.
- Micro: SHOP: 1C to 5C. No data sheet found. Temperature limits ASSUMED.
- Mini: MAKER data sheet v1.1, Molicel INR-21700-P50B: standard 1C (5 A), maximum 5C (25 A), 70 C cut-off, ambient -20 to 60 C, 12.8 mohm DC.
- Plus: MAKER data sheet v1.1, Molicel INR-21700-P50B: standard 1C (5 A), maximum 5C (25 A), 70 C cut-off, ambient -20 to 60 C, 12.8 mohm DC.
- Pro: MAKER page of the series says 2C and over 1,200 cycles, but gives no charge figure for this pack; a sister pack says 300 cycles. No data sheet found. 1C and the temperature limits ASSUMED.
- Heat resistance of each pack, surfaces and heat transfer (10, 20, 8, 20 and 40 W/m2K) are ASSUMED, in `calc/charge.py`. Mains to battery: 88 % (ASSUMED).


## Arms

One motor at full thrust, arm fixed at the body. Safety factor against the allowed stress of the material.

| | Material | Stress | Safety factor | Tip moves | First bending mode | Propeller turns at hover | Blades pass at hover |
|---|---|---|---|---|---|---|---|
| Micro | carbon tube 8x6 mm, counted with a common one of 60 GPa | 6 MPa | 102.6 | 0.0 mm | 355 Hz | 228 Hz (up to 541) | 683 Hz |
| Mini | woven carbon plate 4 mm standing on edge, 13.5 mm high at the root, E 50 GPa | 10 MPa | 34.7 | 0.1 mm | 241 Hz | 168 Hz (up to 315) | 504 Hz |
| Plus | carbon blades standing on edge: one of 5 mm in front, two of 4 mm behind, E 50 GPa | 16 MPa | 22.3 | 0.2 mm | 167 Hz | 100 Hz (up to 181) | 301 Hz |
| Pro | tube 30x27 in one piece, E 60 GPa | 19 MPa | 15.4 | 0.7 mm | 70 Hz | 46 Hz (up to 73) | 91 Hz |

The Nano has no free arm: each ring is glued to its arm and to two spokes, so they form one closed frame. An arm alone, without its ring, would have 91 Hz, far under the 480 Hz of its propeller in hover: the propeller passes that point only while it starts.

- **Micro**: 355 Hz with every mass at its place and 10 % taken off for a soft joint. The propeller turns at 228 Hz in hover and 279 Hz at 1.5 times the weight, the most in normal flight; 15 % more is 321 Hz: the arm is over it. The blades pass at 611 Hz or more, over the mode. At full thrust, 541 Hz, the propeller crosses the mode: only for moments. Tap test and notch filter all the same.
- **Mini**: 241 Hz with every mass at its place and 10 % taken off for a soft joint. The propeller turns at 168 Hz in hover and 206 Hz at 1.5 times the weight, the most in normal flight; 15 % more is 237 Hz: the arm is over it. The blades pass at 451 Hz or more, over the mode. At full thrust, 315 Hz, the propeller crosses the mode: only for moments. Tap test and notch filter all the same.
- **Plus**: 167 Hz with every mass at its place and 10 % taken off for a soft joint. The propeller turns at 100 Hz in hover and 123 Hz at 1.5 times the weight, the most in normal flight; 15 % more is 141 Hz: the arm is over it. The blades pass at 269 Hz or more, over the mode. At full thrust, 181 Hz, the propeller crosses the mode: only for moments. Tap test and notch filter all the same.
- **Pro**: 70 Hz with every mass at its place and 10 % taken off for a soft joint. The propeller turns at 46 Hz in hover and 56 Hz at 1.5 times the weight, the most in normal flight; 15 % more is 64 Hz: the arm is over it. The blades pass at 82 Hz or more, over the mode. At full thrust, 73 Hz, the propeller crosses the mode: only for moments. Tap test and notch filter all the same.

## Parachute

- **Pro**: 8.4 kg. The DRS-10 class is made for 5 to 10 kg, so there are 1.6 kg left. A heavier payload needs the DRS-15 (10 to 15 kg), with the same listed size and mass. The minimum height to open must come from its maker.
- **Plus**: 2.92 kg. As standard it has none. A pod is drawn as an option, 210 g with posts and lines (target, no product chosen): 3134 g, 23.9 min of hover and 29.0 min in cruise. A canopy of about 2.05 m2 (Cd 1.0) brings it down at 5 m/s, 39 J.
- Without one, a Plus with its motors cut falls at up to about 25 m/s (914 J). So the standard version flies over ground and water without people below, and Halt only ends the flight. A parachute is needed before any flight over people.

## Centinela mast in the wind

Steel tube 76.1x5.0 mm, 5 m, S235, wind of 150 km/h (41.7 m/s, pressure 1063 Pa).

| Part | Drag factor | Area | Height | Force |
|---|---|---|---|---|
| mast | 1.2 | 0.381 m2 | 2.50 m | 486 N |
| equipment box and shield | 1.4 | 0.120 m2 | 1.65 m | 179 N |
| head shells, side view | 1.0 | 0.060 m2 | 5.02 m | 64 N |
| camera and lamp | 1.1 | 0.010 m2 | 4.93 m | 12 N |
| two 868 MHz antennas | 1.2 | 0.012 m2 | 5.17 m | 15 N |
| two 2.4 GHz antennas | 1.2 | 0.005 m2 | 4.91 m | 6 N |
| cap, plate edge and cables | 1.3 | 0.063 m2 | 3.90 m | 87 N |

| Result | |
|---|---|
| Total force | 849 N |
| Bending moment at the base | **2338 Nm** |
| Stress in the tube | 125 MPa |
| Use of S235 with load factor 1.5 | **80 %** |
| Top moves | 93 mm |
| First natural frequency | 2.3 Hz |
| Wind speed that makes it hum (vortices) | 0.9 m/s |
| Pull on each of two anchor bolts, factored | 9.3 kN |
| Concrete block, 0.8 m deep | 0.80 x 0.80 m |

This is a first check, not a structural project. A local engineer must sign each site: wind zone, ground, fatigue, and the wall or roof if there is no block.

## Centinela power

| Load | |
|---|---|
| NVIDIA Jetson Orin Nano 8 GB with its carrier | 18.0 W |
| ARIS Classic with two radios | 0.8 W |
| 360 camera | 7.0 W |
| video module | 6.0 W |
| PoE switch, UPS, converter, losses | 9.0 W |
| **Total without the lamp** | **41 W** |

The 256 Wh battery keeps the tower alive about **5 h** without the lamp, or 4 h with it (10 W). The figure is calculated at 20 C.

## Coverage of one tower

- Backbone, LoRa SF7, 20 dBm and a 3 dBi antenna, drone at 40 m: about 19 km in clear view with 20 dB of margin. Receiver sensitivity of -123 dBm at 125 kHz is the chip maker's.
- Flock, FSK 50 kbit/s, 25 mW ERP: about 2.7 km in the same conditions, with an assumed sensitivity of -104 dBm.
- Cranes, containers and ships shorten both a lot. Only a walk around the site with two radios gives the real figure.

## Method

- Hover power: momentum theory, P = T * sqrt(T / (2 * rho * A)) / (figure of merit * motor and ESC efficiency). For the Pro, the maker's thrust table instead.
- Cautious step, the same rule for every model: the formula's hover power is multiplied by 1.20, because two makers' tables of similar motors (EMAX ECOIII 2207 with a 5 inch propeller, 3.84 g/W at 350 g; EMAX 2807 with 7 inch, 5.07 g/W at 340 g) give 10 to 20 % less thrust for each watt than the formula. The Pro uses its own motor's table, so only 1.05 is added, for parts under the propellers (ASSUMED). A thrust stand will replace both.
- Usable energy: rated energy x 0.95 x 0.80. The last 20 % is never planned.
- Cruise: induced power after Glauert, 30 % of the hover shaft power taken as blade drag, body drag added. Expect errors of 20 %.
- Speed it can hold: tilt of at most 35 degrees and 75 % of the maximum thrust. Proposed wind limit: half of it, and never more than the ceiling in the script.
- Thrust to weight: the smaller of two limits, what the motors can give and what the battery can feed (current limit x voltage under load, thrust grows with power to the 2/3). Set the same current limit in the autopilot.
- Air at sea level and 15 C. Cold batteries, heat, height and rain make every time shorter.
- Arm mode: cantilever with the motor at the tip. A real joint is softer, so the real value is lower. Micro, Mini, Plus and Pro: a finite element beam in `calc/beam.py`, less 10 % for the joint.

### Assumptions per drone

| | Motor thrust | Figure of merit | Motor and ESC | Drag area |
|---|---|---|---|---|
| Nano | MAKER 230 g with a 2.2 in propeller at 12 V, cut to 190 g for the smaller propeller (ASSUMED) | 0.5 | 0.65 | 0.00303 m2 |
| Micro | MAKER 350 g at 16.7 V, cut to 320 g for a loaded battery (ASSUMED) | 0.55 | 0.72 | 0.0044 m2 |
| Mini | bench tests of similar 2207 motors, about 1350 g, cut to 1300 g (ASSUMED) | 0.583 | 0.75 | 0.00744 m2 |
| Plus | MAKER 3.3 kg class at full 6S, cut to 2900 g (ASSUMED) | 0.62 | 0.8 | 0.0157 m2 |
| Pro | MAKER table at 12S | in the table | in the table | 0.0815 m2 |

The rings of the Nano count as no help at all; only what stands under its propellers is counted: 1.016, for 7.3 % of the thrust lost. If the rings give the 15 % that is usual for good ducts, it hovers 9.2 min. With 5 % more mass and no help it hovers 7.5 min; 7 min hold up to 169 g. The QN060 counts 0.934 because less of its body stands under the propellers than in its predecessor (1.94 % of the thrust lost, not 6.3 %).

## How to replace these numbers

1. Weigh every part and the whole aircraft.
2. Run one motor and propeller on a thrust stand: thrust, volts, amps, rpm.
3. Tap each arm and read the frequency with the autopilot's accelerometer.
4. Fly a hover until 20 % and note the time.
5. Write the measured value beside the calculated one, and say *measured*.
