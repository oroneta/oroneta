# Nest controller

It finds the drone under its feet, charges it and tells the server. It works with the [strip switch board](../nest-strips/README.md), a charger module and a [Pluma](../../pluma). Pins, registers and rules for the program: [spec/NEST.md](../../../spec/NEST.md).

> **Revision A, never built.** Lithium batteries burn. Do every test up to step 10 without a drone.

![Nest controller](renders/nest-controller.png)

| | Nest S | Nest M, the same board |
|---|---|---|
| Supply | 36 V, 226 W | 36 V, 296 W |
| Current to the drone, the most | 7.5 A, Mini | **10 A**, Plus |
| Current to the charger | 5.8 A | 7.8 A |
| Heat of the parts of this board | 3.3 W | 3.5 W |
| Heat of its copper, 1 oz | 0.1 W | 0.2 W |
| Air in the closed box, with the strip board, at 60 C outside | 67 C | 69 C |
| Heat of the charger module, outside the box | 21 W | 28 W |

All calculated: the parts with `tools/calc.py`, the copper with `tools/copper.py`, which reads the finished board. **None has been measured.** The part with the least margin is the 12 V converter: its maker gives full power up to 80 C, and here it gives a third of it. Size: 134 x 90 mm, 1.6 mm board, four M3 holes at 126 x 82 mm. The highest parts, network plug and 12 V converter, are 12 to 14 mm.

## Three sides

| Side | Its minus | What is there |
|---|---|---|
| Supply | That of the 36 V and of the charger | Double switch, input of the 12 V converter, serial port of the charger |
| Logic | That of the strip board | Computer, network, radio, 12 V, 5 V, 3.3 V |
| Cable | The frame of the Nest | Network plug, two gas tubes, M3 screw EARTH |

There is no copper in the gaps between them. Only light, transformers, and two high resistances cross: 940 k that read the 36 V, and 1 M from the frame. **The minus of supply and logic joins only on the strip board**, where the current is measured.

## What the hardware does alone

| Rule | How |
|---|---|
| No beat, no charger | Two transistors in series in the 36 V. Each has its own watchdog (U12, U13): open 61 to 82 ms after the last beat |
| One transistor stays closed | The other one opens. MID and OUT tell the program which one is bad |
| Charger gives too much | Switch A opens when its output passes 25.9 to 29.2 V |
| Short circuit in the charger | Switch A limits at 16 to 20 A, then opens and stays open until the program asks again. A hard short opens it in about a microsecond |
| Supply too low | Switch A opens under 26.4 to 28.6 V |
| Starting | Every line that switches something is held at "off" |

## One thing fails

| Failure | What happens |
|---|---|
| Q1 or Q2 stays closed | The other opens. The test before each charge finds it |
| A watchdog stays at 1 | The other opens. The same test finds it, if the program stops the beat for 100 ms |
| The program stops | Both open, and the strip board goes dark by its own watchdog |
| The program is wrong and goes on beating | **Not covered here.** The limits of the strip board and of the charge board of the drone are the guard |
| Driver of the light for Q2 fails | Q2 has no gate voltage: open |
| The thick minus of the charger breaks | Its current would look for the serial cable: R14, 10 ohm, burns. The 36 V then reads wrong |
| 12 V converter fails | No logic: both open |
| The insulation of the converter breaks | Two paths for the minus: the strip board then reads less current than there is. The charger still limits. **Not found by itself**: step 4 below |
| Lightning near the cable | Gas tubes to EARTH, transformer, and clamps at the chip. A direct hit destroys it |
| Shell plug or cable loose | The shell opens by itself after 2 s, and the server hears `stuck`: no drone comes and none goes |
| Radio plug or cable loose | No answer of the drone: no charge |

## Connections

| | |
|---|---|
| SUPPLY 36 V | XT60, pins. + is the contact beside the + on the board |
| CHARGER 36 V | XT60, sockets. The two XT60 cannot be exchanged |
| CHARGER SERIAL, 6 pins | 1 GND, 2 TX of the charger, 3 RX of the charger, 4 its VCC, 5 free, **6 a wire from the + output of the charger** |
| 12 V TO STRIPS, 3 pins | 12 V, GND, GND |
| STRIPS, 2x7 | Flat cable, pin 1 to pin 1. Tie it down |
| LIGHTS, 4 pins | 1 and 3 +12 V, 2 minus of green, 4 minus of amber. 2 A for both |
| SHELL, 4 pins | Only on a post, to the [shell board](../nest-shell/README.md): 1 +12 V, 2 and 3 GND, 4 the wire. In a power cut the 12 V come in here from its battery |
| RADIO, 6 pins | 1 5 V, 2 GND, 3 TX of the radio, 4 RX of the radio, 5 reset, 6 free |
| NETWORK | 10/100, shielded cable. No power over it |
| EARTH | M3 ring to the frame of the Nest, short and thick |
| USB | First program and log. **Never with the charger joined**: the computer at the other end would be a second path for the minus |

**Without the wire on pin 6 of CHARGER SERIAL, the guard against too much voltage does not exist.** Step 8 tests it.

The charger is a Sinilink XY-6020L: 6 to 70 V in, up to 20 A out. The most it gives is (in / 1.1) - 2 volts, so 25.2 V needs 29.9 V: that is why the supply has 36 V. The supply for both sizes is a Mean Well HLG-480H-36A. The HLG-320H-36A is enough for the S, but it was dearer in December 2026.

**The Nest M gives 10 A, not 13.5.** The seller advises half of the 20 A for long use. The Plus then needs 66 minutes from 20 to 90 % instead of 51 (calculated with `../../calc/charge.py`, 20 C, shade). We looked at two other ways:

| Way | Why not now |
|---|---|
| Two XY-6020L side by side, 6.75 A each | The maker says nothing about joining outputs. One that is off can take current back from the other, and both have the same address: it needs a second serial port, a second wire against too much voltage and a part that stops the way back. That is another board |
| A bigger module: Riden RD6030, 30 A, about 200 EUR; Sinilink XY7025, 25 A | We found no figure of its maker for use without end, hot. Half of 25 A is 12.5 A. Riden publishes no registers |

The strip board and the charge board of the Plus are made for 13.5 A: a better module can use it later.

The module is 42 mm high and has a fan. It does not go into the controller box: it stands in the air of the Nest's fan, with a cover against rain. The box for this board, the strip board and Pluma is 200 x 200 x 34 mm outside: [Nest](../../nest/README.md#under-the-deck-sizes-s-and-m).

## Radio

The only radio is the module on the RADIO plug. The computer is an ESP32-S3-WROOM-**1U**: it has a plug for an antenna and nothing on it, and its program leaves Wi-Fi and Bluetooth off. This board speaks ARIS only through the module, so it carries no ARIS seal.

## First power-on

Bench supply with current limit, multimeter, oscilloscope. No battery.

1. **No supply.** 36 V against its minus, 12 V, 5 V and 3.3 V against GND: no short circuit. Between the minus of the supply and GND: over 0.9 megohm. Between EARTH and GND: 1 megohm.
2. **Measure + and - of both XT60 cables.** Changed over at the supply, D1 conducts and the supply must limit. Changed over at the charger, you burn the charger.
3. **USB alone**, nothing else joined: 3.2 to 3.4 V. Load the program. Lights and both red lamps dark. Take the USB away.
4. **36 V, limit 0.2 A**, without charger: 12 V, 5 V, 3.3 V. Between the minus of the supply and GND: still no path.
5. **Switch.** Beat every 20 ms, both lines at 1: both red lamps light, 36 V at CHARGER. Stop the beat: 0 on both in 61 to 82 ms. Measure each one.
6. **One at a time.** A alone, then B alone: nothing at CHARGER. MID and OUT read as in the table of spec/NEST.md.
7. **Supply slowly down**: A opens at 26.4 to 28.6 V, and closes again near 29.6 V.
8. **24 V, then slowly up, on pin 6 of CHARGER SERIAL**, against pin 1: A opens at 25.9 to 29.2 V. **If it opens under 25.5 V, change R7 before you charge a Mini.**
9. **Charger** joined, its output free, limit 1 A. Read its registers. Order 13 V and 0.3 A and measure with the multimeter. Then a load of 0.2 A: this shows if the scale of the current is right.
10. **With the strip board**: its own first power-on, steps 1 to 11, now with this charger. Then 7.5 A for one hour in the closed box, in its place under the deck. No part over 100 C, U8 under 90 C, the charger under 80 C. For the M, then 10 A for 70 minutes, only if it stayed under 60 C.
11. **Shell board**, if there is one: its own first power-on, steps 1 to 11. Then 36 V off with both joined: this board goes on, and MID and OUT say that the charger is dark.
12. **Network** with 100 m of cable, for one day.
13. Only now a drone, outside, half full, with 1 A.

## To order

`outputs/` has everything. 4 layers, 1.6 mm, 1 oz outside and 0.5 oz inside, track 0.18 and gap 0.15 mm, smallest hole 0.25 mm, ENIG, parts on one side. Coat it after the tests, but not the plugs. Every part was in stock at LCSC on 2026-12-28. The least there was: 120 of the converter URB4812YMD-40WR3 and 877 of the LM5069, one of each on a board. The parts of one board cost about 56 dollars if you buy for five; 22 of them are the converter.

| Outside the board, one of each | Price, December 2026 | Another source |
|---|---|---|
| Charger Sinilink XY-6020L | 25 EUR, eBay Germany | 82 USD, Newegg |
| Supply Mean Well HLG-480H-36A | 116 to 119 EUR without VAT, RS | Any Mean Well dealer |

**Before ordering:** somebody else reviews it; buy one charger first and read its registers; check the rotation of the parts in the preview of the assembler.
