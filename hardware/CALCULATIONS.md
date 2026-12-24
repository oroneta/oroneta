# Calculations

**Everything here is calculated. No Oroneta aircraft has been built or flown.** This file is written by `calc/calc.py`; do not edit it by hand.

Masses come from the CAD volumes and the bills of materials. Motor data marked *maker* come from data sheets. The rest are assumptions, listed at the end.

## Drones

| | Nano QN020 | Mini QN035 | Micro QN050 | Plus QN100 | Pro QN210 |
|---|---|---|---|---|---|
| Take-off mass | **174 g** | **243 g** | **1053 g** | **2574 g** | **8942 g** |
| First target | 160 g | 245 g | 780 g | 2300 g | 9500 g |
| Battery | 6 Wh | 13 Wh | 108 Wh | 216 Wh | 977 Wh |
| Thrust to weight | 2.5 | 5.3 | 3.0 | 3.5 | 2.6 |
| Limited by | battery | motors | battery | battery | motors |
| Battery current in hover | 4 A | 3 A | 11 A | 18 A | 22 A |
| Battery current limit | 16 A | 42 A | 60 A | 120 A | 150 A |
| Hover power, motors | 41 W | 38 W | 228 W | 363 W | 924 W |
| Hover efficiency | 4.2 g/W | 6.5 g/W | 4.6 g/W | 7.1 g/W | 9.7 g/W |
| Electronics | 6 W | 5 W | 14 W | 25 W | 45 W |
| Hover time, 20 % kept | **6 min** | **13 min** | **20 min** | **25 min** | **45 min** |
| Cruise time, 20 % kept | 6 min at 3 m/s | 14 min at 9 m/s | 21 min at 12 m/s | 28 min at 12 m/s | 52 min at 14 m/s |
| First target | 6 min | 15 min | 20 min | 32 min | 45 min |
| Distance in cruise, still air | 1.1 km | 8.0 km | 15.7 km | 20.2 km | 43.9 km |
| Steady speed it can hold | 17 m/s | 22 m/s | 30 m/s | 30 m/s | 34 m/s |
| Wind limit proposed | 3 m/s | 8 m/s | 12 m/s | 12 m/s | 14 m/s |
| Propeller speed at hover | 30640 rpm | 14146 rpm | 13504 rpm | 5642 rpm | 2822 rpm |
| Centre of gravity from the centre | -3 mm in x | -5 mm in x | -5 mm in x | -4 mm in x | -3 mm in x |
| Gap between propeller tips | 11 mm | 11 mm | 13 mm | 14 mm | 37 mm |
| Parts cost, one unit | 284 EUR | 394 EUR | 901 EUR | 1924 EUR | 7291 EUR |

**Honest reading**

- **Nano**: 174 g against a first target of 160 g, 6 min of hover against 6 min. Heavier than the target: the target changes. Time is inside the target.
- **Mini**: 243 g against a first target of 245 g, 13 min of hover against 15 min. Mass is inside the target. Shorter than the target: the target changes. It stays under 250 g with a margin of 7 g. Weigh the first one before saying so in public.
- **Micro**: 1053 g against a first target of 780 g, 20 min of hover against 20 min. Heavier than the target: the target changes. Time is inside the target. The mass is the price of a 108 Wh battery, a thermal camera, a computer and an independent flight termination.
- **Plus**: 2574 g against a first target of 2300 g, 25 min of hover against 32 min. Heavier than the target: the target changes. Shorter than the target: the target changes.
- **Pro**: 8942 g against a first target of 9500 g, 45 min of hover against 45 min. Mass is inside the target. Time is inside the target.

## Arms

One motor at full thrust, arm fixed at the body. Safety factor against the allowed stress of the material.

| | Material | Stress | Safety factor | Tip moves | First bending mode | Propeller turns at hover | Blades pass at hover |
|---|---|---|---|---|---|---|---|
| Mini | PA6-CF printed, moist, E 4.5 GPa | 3 MPa | 17.7 | 0.2 mm | 170 Hz | 236 Hz (up to 541) | 707 Hz |
| Micro | woven carbon plate 4 mm, E 50 GPa | 21 MPa | 16.6 | 0.5 mm | 114 Hz | 225 Hz (up to 392) | 675 Hz |
| Plus | woven tube 16x14, E 60 GPa | 28 MPa | 10.6 | 0.5 mm | 106 Hz | 94 Hz (up to 177) | 282 Hz |
| Pro | woven tube 25x22, E 60 GPa, joint taken as rigid | 32 MPa | 9.2 | 1.7 mm | 55 Hz | 47 Hz (up to 76) | 94 Hz |

The Nano has no free arm: the ducts, beams and deck form one closed frame.

- **Mini**: the first mode (170 Hz) is outside the range of propeller speeds (236 to 541 Hz).
- **Micro**: the first mode (114 Hz) is outside the range of propeller speeds (225 to 392 Hz).
- **Plus**: the first mode (106 Hz) falls inside the range of propeller speeds (94 to 177 Hz). It can shake at some throttle. Balance the propellers, use the harmonic notch filter of ArduPilot, and tap-test the arm before the first flight.
- **Pro**: the first mode (55 Hz) falls inside the range of propeller speeds (47 to 76 Hz). It can shake at some throttle. Balance the propellers, use the harmonic notch filter of ArduPilot, and tap-test the arm before the first flight.

## Parachute

- **Pro**: 8.9 kg. The DRS-10 class is made for 5 to 10 kg, so there are 1.1 kg left. A heavier payload needs the DRS-15 (10 to 15 kg), with the same listed size and mass. The minimum height to open must come from its maker.
- **Plus**: 2.57 kg. A canopy of about 1.36 m2 (Cd 1.0) would bring it down at 5.5 m/s, about 39 J. With its launcher it would weigh 150 to 200 g (estimate) and cost about 9 % of the flight time.
- Without one, a Plus with its motors cut falls at up to about 23 m/s (707 J). So the first version flies over ground and water without people below, and Halt only ends the flight. A parachute is needed before any flight over people. The place for it is the back, between the GNSS and the computer; it is not modelled.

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
| Raspberry Pi 5 with AI accelerator | 9.0 W |
| ARIS Classic with two radios | 0.8 W |
| 360 camera | 7.0 W |
| video module | 6.0 W |
| PoE switch, UPS, losses | 7.0 W |
| **Total without the lamp** | **30 W** |

The 256 Wh battery keeps the tower alive about **7 h** without the lamp, or 5 h with it (10 W). The figure is calculated at 20 C.

## Coverage of one tower

- Backbone, LoRa SF7, 20 dBm and a 3 dBi antenna, drone at 40 m: about 19 km in clear view with 20 dB of margin. Receiver sensitivity of -123 dBm at 125 kHz is the chip maker's.
- Flock, FSK 50 kbit/s, 25 mW ERP: about 2.7 km in the same conditions, with an assumed sensitivity of -104 dBm.
- Cranes, containers and ships shorten both a lot. Only a walk around the site with two radios gives the real figure.

## Method

- Hover power: momentum theory, P = T * sqrt(T / (2 * rho * A)) / (figure of merit * motor and ESC efficiency). For the Pro, the maker's thrust table instead.
- Usable energy: rated energy x 0.95 x 0.80. The last 20 % is never planned.
- Cruise: induced power after Glauert, 30 % of the hover shaft power taken as blade drag, body drag added. Expect errors of 20 %.
- Speed it can hold: tilt of at most 35 degrees and 75 % of the maximum thrust. Proposed wind limit: half of it, and never more than the ceiling in the script.
- Thrust to weight: the smaller of two limits, what the motors can give and what the battery can feed (current limit x voltage under load, thrust grows with power to the 2/3). Set the same current limit in the autopilot.
- Air at sea level and 15 C. Cold batteries, heat, height and rain make every time shorter.
- Arm mode: cantilever with the motor at the tip. A real joint is softer, so the real value is lower.

### Assumptions per drone

| | Motor thrust | Figure of merit | Motor and ESC | Drag area |
|---|---|---|---|---|
| Nano | MAKER 230 g with a 2.2 in propeller at 12 V, cut to 190 g for the smaller propeller (ASSUMED) | 0.5 | 0.65 | 0.0065 m2 |
| Mini | MAKER 350 g at 16.7 V, cut to 320 g for a loaded battery (ASSUMED) | 0.55 | 0.72 | 0.0055 m2 |
| Micro | bench tests of similar 2207 motors, about 1350 g, cut to 1300 g (ASSUMED) | 0.55 | 0.75 | 0.013 m2 |
| Plus | MAKER 3.3 kg class at full 6S, cut to 2900 g (ASSUMED) | 0.62 | 0.8 | 0.033 m2 |
| Pro | MAKER table at 12S | in the table | in the table | 0.085 m2 |

The Nano also counts a power factor of 0.85 for its ducts.

## How to replace these numbers

1. Weigh every part and the whole aircraft.
2. Run one motor and propeller on a thrust stand: thrust, volts, amps, rpm.
3. Tap each arm and read the frequency with the autopilot's accelerometer.
4. Fly a hover until 20 % and note the time.
5. Write the measured value beside the calculated one, and say *measured*.
