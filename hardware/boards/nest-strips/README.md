# Nest strip switch

The drone lands anywhere on 12 or 13 flat strips. This board finds the strips under its feet and joins the charger to those, with the right sign, and to no other.

> **Revision A, never built.** Lithium batteries burn. Do every test up to step 9 without a drone.

![Nest strip switch](renders/nest-strips.png)

| | Nest S | Nest M, the same board |
|---|---|---|
| Strips, current | 12 (terminal 13 stays free), 7.5 A | 13, 13.5 A |
| R170, R171 | 5 milliohm, 36 k | **3 milliohm** (LR2512-23R003F4, C154686), **22 k** |
| Limit of current, then it opens | 9.7 to 12.3 A | 16.2 to 20.5 A |
| Fast trip, 1.2 us at most | 16 to 26 A | 27 to 43 A |
| Heat in the parts, and in the copper, + and -, at the worst strip | 0.75 W, and 0.7 W | 2.1 W, and 1.5 W. Order 2 oz outer copper |

All of these are calculated: the parts with `tools/calc.py`, the copper with `tools/copper.py`, which reads the finished board. **None has been measured.** The copper from the charger to strip 7, the farthest, is 10 milliohm for + and 2.4 for - with 1 oz. The board reads the current about 3 % too high, because of the copper beside R170 (calculated): the limits above come 3 % earlier. Correct the reading at step 10. Size: 100 x 80 mm, 1.6 mm board, four M3 holes at 92 x 36 mm.

## What the hardware does alone

| Rule | How |
|---|---|
| Everything off without supply or without beat | U24 waits 61 to 82 ms for the next beat. Then it erases the 32 orders and opens the common switch. Old orders do not come back |
| Never + and - on one strip or on neighbours | Gates U1 to U18. `tools/check.py` reads the netlist and tries 9,856 combinations of orders: none passes |
| Short circuit | U28 limits the current for 3 to 8 ms and opens. A hard short opens it in 1.2 us. It stays open until MAIN goes to 0 and to 1 again |
| A charger that only limits its current | The common switch opens when the charger falls under 9.2 to 9.7 V. It needs 11.5 V to close |
| Too much voltage | It opens over 25.9 to 29.2 V |

## One thing fails

| Failure | What happens |
|---|---|
| A gate chip fails with its output at 1 | The same as a transistor that stays closed: test 1 finds it |
| A strip transistor stays closed | Test 1 below finds it before each charge. During a charge, the strip that must be off is over 2 V: dark. If it makes a short, U28 opens |
| The common transistor stays closed | Test 0 finds it. The gates still separate the strips and all 26 strip transistors can open. The controller must also switch the charger off by its own wire |
| A strip transistor stays closed **and** the common one too | Not covered here. Only the wire to the charger stops it. That is why the test comes before every charge |
| A wire of a strip breaks | That strip is not found, or the current falls under 20 mA: dark |
| The cable of the controller breaks | No beat: dark in 82 ms |
| The program stops, or a line stays at 1 or at 0 | No beat: dark in 82 ms. **The beat must come from the safety loop, never from a timer** |
| The watchdog U24 stays at 1 | Nothing changes until the program also stops. Test 0 finds it before each charge |
| 5 V or 12 V fails | The gates of all the transistors go to off |
| Water across the strips | The test measures the leak. Over 30 mA: dark. With clean rain it may charge, and a sudden change is dark: [rain](../../../spec/NEST.md#rain) |
| Drone turned round | The surge diode of its charge board holds the strips near 0.6 V. The test gives only 43 mA, so nothing burns. The program must see it |
| Charger wires changed over | **Not protected.** Current flows through the body diodes until the charger limits it. Step 2 below |
| Charger too high for a Micro | This board cannot know it. The charge board of the Micro must cut |

## Connections

| | |
|---|---|
| 1 to 13 | Strips. M3 screw, ring terminal, lock washer. 1.5 mm2 for S, 2.5 mm2 for M |
| CHARGER +, - | M3. From the charger |
| 12V IN, 3 pins | 12 V, GND, GND. From a supply **isolated from the charger**, 1.1 A |
| FAN, 2 pins | +12 V, switched minus. 0.6 A |
| BEACON, 4 pins | 1 and 2: + of the five LED in series. 3 and 4: minus. 0.33 A, 10.5 V at most in all |
| TEMP, 5 pins | Four thermistors of 10 k (B 3380 or similar) and GND |

The four XH plugs have different numbers of pins, so they cannot be exchanged. CONTROLLER is a box header with key but without lock: tie the cable down.

| Pin | | Pin | |
|---|---|---|---|
| 1 | 3.3 V **from** the controller | 2 | GND |
| 3 | SCK | 4 | GND |
| 5 | MOSI | 6 | MISO |
| 7 | CS1 | 8 | CS2 |
| 9 | CS3 | 10 | LATCH |
| 11 | BEAT | 12 | CHAIN |
| 13 | GOOD, 1 when the common switch is closed | 14 | GND |

## For the program

**Orders.** Send 32 bits on MOSI with the three CS at 1, then one pulse on LATCH. Send bit 31 first. SCK also runs while the ADC are read, so always send all 32. To check them, send them twice before LATCH: on the second time the first ones come back on CHAIN. Give one beat, a rising edge, every 20 ms or less.

| Bits | |
|---|---|
| 0 to 25 | In pairs, + and -, of strips 1, 13, 2, 12, 3, 11, 4, 10, 5, 9, 6, 8, 7. So bit 0 is "strip 1 to +" and bit 3 is "strip 13 to -" |
| 26 MAIN | Common switch |
| 27 TEST | 43 mA from the charger, with MAIN at 0 |
| 28 SCAN | 12 V through 10 k, with MAIN at 0 |
| 29 FAN, 30 BEACON | The beacon also goes dark without beat |
| 31 | Free |

**Readings.** Three ADC128S102 of 12 bits, 8 MHz, 5 V full scale. Its maker only guarantees 8 to 16 MHz.

| | Inputs 0 to 7 |
|---|---|
| CS1 | Thermistors 1, 2, 3, 4; strips 1, 2, 13, 12 |
| CS2 | Strips 3, 4, 11, 10; + rail; charger; current; beat alive |
| CS3 | Strips 5, 6, 7, 8, 9; 12 V; beacon; fan |

Strips, rail and charger: volts x 115 / 15. 12 V, beacon and fan: x 147 / 47. Current: volts / 50 / R170, so 4.9 mA for each step with 5 milliohm. Take off the reading with everything off.

**Before each charge**

0. **Watchdog and common switch.** With the charger on and MAIN at 0, the + rail must stay under 1 V. If not, the common transistor is closed: charger off by its own wire. Then stop the beat for 100 ms: the reading "beat alive" must go to 0 V.
1. **Transistors.** SCAN on, all strips off: every strip under 0.5 V. Then one strip at a time to +: that strip rises, and the others stay down without a drone. One that never rises has its minus transistor closed.
2. **Scan.** One strip to +, another to -, never neighbours. What leaves the source is (12 V - 0.6 V - rail) / 10 k. Take off what the board itself draws: rail / 47 k (R178), rail / 115 k (its divider) and rail / 20 k (the gate of the + transistor that is on). The resistor of the drone is the voltage **of the strip**, not of the rail, divided by that current. The rail stays some volts higher, because the + transistor needs them to open. Take off the 115 k of each strip too.
   The charger must be on, at 12 V and 0.3 A, with MAIN at 0: without it the scan feeds the charger through the body diode of Q34.
   The strips joined by feet of the same side rise together. In the wrong direction it reads the diode, about 0.6 V.
3. **Leak between neighbours.** A gate forbids + and - side by side. Put + on one strip and look at the strip beside it, which is off: if it rises, there is water or a foot between them.
4. **Polarity.** TEST on. Over 5 V in 100 ms, good. **Under 2 V, off at once**: reversed or shorted. The source heats up to 1.1 W in a short. Then wait for the drone: it says by radio "charge waits" or "charging". That takes up to 5 s, and 10 s more if one message is lost. Hold it 30 s at most.
5. **Motors.** Charge only if the drone says mode 0 **and** no pilot. A drone armed by a person on the ground also says mode 0.
6. MAIN on with the drone still open: only its resistor may draw current. Then the charger rises over 2 s.

**The beacon** is open if its reading stays under 0.3 V while BEACON is 1. A short in some LED gives a higher reading than on the first day.

## First power-on

Bench supply with current limit, multimeter, oscilloscope. No battery.

1. **No supply.** CHARGER +, 12 V and each strip against GND: no short circuit. R170 is the right one for S or M.
2. **Check + and - of the charger with the multimeter before you screw the wires.** Changed over, they burn the board.
3. **12 V, limit 0.1 A**, without controller. 4.85 to 5.15 V on C36. Every strip at 0 V. The green lamp is dark.
4. **Controller**, 3.3 V. Beat every 20 ms: the green lamp lights. Stop the beat: dark in 61 to 82 ms. Measure it. Send orders, stop the beat, start it again: all orders must be 0.
5. **Gates.** SCAN on. Order + and - on the same strip and on neighbours, for the 13 strips. No transistor may close.
6. **Common switch.** Charger input from a supply of 25.2 V, 0.2 A. MAIN on: the rail rises, the red lamp lights. Lower the supply: it opens at 9.2 to 9.7 V. Raise it: it opens at 25.9 to 29.2 V. **If it opens under 25.5 V, change R173 before you charge a Mini.**
7. **Test source.** Strip to + and another to -, joined by an ammeter: 38 to 50 mA.
8. **Resistors** of 2.2 k and 4.7 k between strips, both ways, and a diode across them. The scan must say value and direction.
9. **Water.** Tap water, then salt water, over the strips, with the supply at 0.2 A.
10. **Load of 7.5 A** on the farthest strip, 7 and 8, for one hour. No part over 80 C in the closed box. For the M, go on to 13.5 A only if it stayed under 60 C.
11. **Short** between + and - with the supply at 7.5 A: MAIN must open. Test afterwards that all the transistors still open.
12. Only now a drone, outside, half full, with 1 A.

## To order

`outputs/` has everything. 4 layers, 1.6 mm, 1 oz outside and 0.5 oz inside (M: 2 oz outside), track and gap 0.16 mm, smallest hole 0.25 mm, ENIG, parts on both sides. Coat it after the tests, but not the screws and plugs. Every part was in stock at LCSC on 2026-12-26. The least there was: 875 of the LM5069, one on each board, and 2,216 of the SI7155DP, 13 on each board. The parts of one board cost about 66 dollars if you buy for five.

**Before ordering:** somebody else reviews it; compare PT4115 and MJD45H11 with their own data sheets (pins and values here come from distributors); check the rotation of the parts in the preview of the assembler.
