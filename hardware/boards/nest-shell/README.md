# Nest shell board

It opens and closes the two halves over a [Nest on a post](../../nest/post/README.md), and keeps the Nest alive in a power cut. It works with the [Nest controller](../nest-controller/README.md), that says when. Rules and the wire between them: [spec/NEST.md](../../../spec/NEST.md#the-shell-on-a-post).

> **Revision A, never built.** The halves weigh several kilograms and the motors are strong. Do every test up to step 7 with the motors on a table.

![Nest shell board](renders/nest-shell.png)

| | |
|---|---|
| Motors | Two, 12 V, with worm gear |
| Current of one motor, in wind of 15 m/s | About 1.1 A |
| The program stops at | 2.5 A |
| The driver limits by itself at | 5.5 to 7.5 A |
| Heat in one driver | 0.4 W at 1.1 A, 1.9 W at 2.5 A |
| Heat of the copper, one motor at 5 A | 0.5 W |
| Battery | LiFePO4, 12.8 V, 6 Ah, with its own protection |
| Charger | 13.3 to 14.3 V, 0.4 A |
| In a power cut, landing lights on | About 12 hours, new battery |

All calculated: the parts with `tools/calc.py`, the copper with `tools/copper.py`. **None has been measured.** Size: 100 x 62 mm, 1.6 mm board, four M3 holes at 92 x 54 mm.

## What the hardware does alone

| Rule | How |
|---|---|
| No landing lights over a shell that is not open | Their current goes through the two open switches, one after the other. No program is in that way: with a switch open, this board can let through 0.14 mA at most |
| The shell stays where it is without power | The worm gears hold it |
| No current without end | Each driver limits its motor, and stops if it is too hot or has a short circuit |
| Battery changed over | Q1 does not conduct: nothing happens |
| Mains gone | Four diodes give the battery to the 12 V at once. A moment later Q3 closes and the lights have their full voltage |
| Starting, or the program stops | Drivers asleep, charger off, Q3 open. A watchdog starts the program again after 0.2 s, and then the shell opens |

## One thing fails

| Failure | What happens |
|---|---|
| The wire to the controller | The shell opens after 2 s. The controller says `stuck`: no drone comes and none goes |
| A wire of a closed switch | That half never says "closed": the shell opens again |
| A wire of an open switch | Dark landing lights, and `stuck` after 12 s |
| A switch says open and closed at once | `stuck`, motors off |
| A receiver of a light barrier, stuck at "light" | The test finds it, once a minute. The shell stays open |
| A wire of a light barrier | It reads as "something is there": the shell stays open |
| A motor or its wire | `stuck` after 12 s, and the news says that a motor takes no current |
| A driver stops by itself | It counts as a touch: pause, and again. After 12 s, `stuck` |
| Q3 stays closed | With mains, battery and 12 V are joined through D7: the battery feeds the Nest until it is as low as they are. The news shows a battery that does not fill |
| Battery empty or missing | With mains everything goes on, but no motor turns: the shell needs its battery |
| The program is wrong | **It could close over a drone.** The controller has asked it to stay open, the light barriers and the current are read by the same program. The landing lights do go dark |

## Connections

| | |
|---|---|
| BATTERY | XT30, + beside the + on the board. Fuse of 10 A on the board. The battery needs its own near its pole too |
| MOTOR L, MOTOR R | 1 and 2. If a half goes the wrong way, change its two wires over |
| SWITCH L, 4 pins | 1 closed switch, 2 its other wire, 3 and 4 the open switch |
| SWITCH R, 4 pins | The same |
| BARRIER L, BARRIER R, 4 pins | 1 +12 V of the receiver, 2 GND, 3 output of the receiver, 4 +12 V of the emitter |
| LIGHTS, 4 pins | From the BEACON plug of the [strip board](../nest-strips/README.md) and to the landing lights: 1 + that comes, 2 + of the lights, 3 and 4 their minus |
| CONTROLLER, 4 pins | 1 +12 V, 2 and 3 GND, 4 the wire. Pin to pin with SHELL of the controller |
| NTC, 2 pins | 10 k, beta 3380, on the battery. **Without it the battery does not fill** |
| BUTTON, 2 pins | A button at the foot of the post, as LOOKED on the board: "a person has looked at it" |

The switches close when they are pressed. The receivers have an output that joins to GND while they see light. Left and right have the same plug: mark the cables.

Lamps, red and green: green, it hears the controller; a short green flash, it does not; red, `stuck`; red that flashes, something needs a look. The [answer on the wire](../../../spec/NEST.md#the-line-of-the-shell) says what.

## Battery

* A cold LiFePO4 must not be charged. Under 4 C and over 45 C the charger is off; the battery still gives current.
* The charger takes 7 W more from the converter of the controller, 21 of its 40 W, and the closed box is 1.6 K warmer while it fills.
* From empty to full: about 14 hours.

## Program

[`post.c`](../../../firmware/nest/core/post.c) around [`shell.c`](../../../firmware/nest/core/shell.c), and its [port](../../../firmware/nest/port/stm32g031/main.c) for the STM32G031K8. In `firmware/`: `make shell-board` builds it, `make t-post` tests it on pretend halves.

## First power-on

Bench supply with current limit, multimeter, oscilloscope. No battery and no motors until a step says so.

1. **No supply.** Battery +, 12 V and 3.3 V against GND: no short circuit.
2. **BATTERY at 12.8 V, limit 0.1 A**: 3.2 to 3.4 V. Changed over: nothing, 0 mA.
3. Load the program over the five pads SWD. Short green flash.
4. **Landing lights**: a lamp in place of the LEDs. It lights only with both open switches pressed. Try the four cases, and also with the program held in reset.
5. **Switches and barriers.** Press each one, cover each barrier. The emitters go out for 20 ms once a minute.
6. **Charger**: 12 V at CONTROLLER, a real controller or a computer that says "mains". No battery, 100 ohm at BATTERY: 13.3 to 14.3 V. Then a supply of 12 V with a load as battery: 0.37 to 0.47 A.
7. **Motors on the table**, one at a time, limit 3 A. Hold the shaft with a brake: it stops at 2.5 A, and measure that current, because the limit is an estimate.
8. **Power cut**: battery joined, take the 12 V of the controller away. Its 3.3 V must not move, and the lights are bright again in 0.2 s.
9. **On the shell**, with sandbags and nobody near: the [first test](../../nest/post/README.md#first-test) of the post.
10. One hour with the shell opening and closing without rest, in the closed box: no part over 80 C.
11. A night outside in winter: it must open, and must not fill the battery under 4 C.

## To order

`outputs/` has everything. 4 layers, 1.6 mm, 1 oz outside and 0.5 oz inside, track 0.18 and gap 0.15 mm, smallest hole 0.25 mm, ENIG, parts on one side. Coat it after the tests, but not the plugs. The parts of one board cost about 15 dollars; 9 of them are the two motor drivers.

Stock seen at LCSC on 2026-12-30: all, except **the processor STM32G031K8U6, that we did not find there**: look for it at another dealer first. Of the driver DRV8873HPWPR there were 1342.

**Before ordering:** somebody else reviews it; measure a real motor, because its current decides the limits; check the rotation of the parts in the preview of the assembler.
