# Halt: what happens when one thing fails

Halt cuts the power of the motors when the flight observer orders it. This page takes one failure at a time and says what follows.

> **On paper only.** It comes from the schematic, from the program and from 64,349 checks of the program on a computer. No board exists. Nobody has caused one of these failures on real parts. This is not a safety certificate and does not replace one.

Two dangers pull in opposite directions:

* **Does not cut** when ordered. The observer loses the last way to stop the drone.
* **Cuts by itself.** A healthy drone falls.

"READY goes away" means: before take-off the autopilot refuses to arm. In flight it is only an alarm, and the pilot must land.

## One failure at a time

| What fails | In flight | Can it still cut? | How it is found |
|---|---|---|---|
| **Cell of Halt empty or dead** | The motors go on: the switch keeps its state without Halt. While the switch is on, the main battery also feeds Halt with about 7 mA, so a weak cell lasts longer. A cell in short circuit stops Halt | **No**, once Halt is without supply | READY goes away under 3.55 V. The handset shows red after 5 s of silence |
| **Link lost** (distance, noise, antenna, handset off) | Nothing. A lost link never cuts | **No**, until it returns | READY goes away after 5 s. Red on the handset |
| **Handset fails, or its cell is empty** | The same as a lost link | **No** | The same |
| **Radio of Halt fails** | The same as a lost link | **No** | The same. At start, Halt also reads the radio chip and never gives READY without it |
| **Controller stuck** | The watchdog restarts it in about 0.5 s. The switch does not move meanwhile. After a restart it needs a new self-test, so READY stays away until landing | Yes after the restart, if the link returns. **No** if the chip is dead | READY needs a pin that keeps moving: a stopped program loses it by itself |
| **Wire OFF or ON broken** | Nothing | OFF broken: **no**. ON broken: yes | Halt tests the wires every second. Three bad tests in a row take READY away until a restart |
| **Wire OFF touches ground** | Nothing | **No** | **Only in the self-test before the flight.** In flight nobody notices |
| **Wire SENSE broken** | Nothing | Yes | The same test every second |
| **Wire GND to the switch broken** | Expected: nothing | **Do not count on it** | Expected: the same test. To be proved on the bench |
| **Wire CHG broken** | Nothing. Halt lives from its cell, about 5 h | Yes | Not seen directly. The cell voltage drops over the flight |
| **One MOSFET in short circuit** | Nothing | **Yes.** The other place in series cuts alone | Self-test: SENSE stays at 0.69 (Q1 or Q3) or falls to 0.00 (Q2 or Q4) instead of 0.42 |
| **One MOSFET open, or its solder** | The one in parallel takes all the current and gets hotter | Yes | **Not found** by the self-test. Measure the resistance of the switch at each service |
| **One driver, latch or 3.9 V supply dead** | **It can cut the power by itself, and the drone falls.** Each place has its own, so there are two sets that can do this | It is already cut | At once |
| **One latch or driver stuck in "on"** | Nothing | **Yes.** The other place cuts | Self-test: the same values as a MOSFET in short circuit |
| **Shock or noise on the wires OFF** | One edge is not enough: the latch needs a 20 kHz train of about 1 ms | Yes | |
| **READY stuck on** (opto-coupler in short circuit) | Nothing | Yes | **Not found.** The autopilot would arm without a healthy Halt. The observer looks at the green light of the handset before each flight |
| **Recorded messages sent again by somebody** | Nothing: each message has a counter, the number of the restart and a signature | Yes | |
| **Somebody jams 434 MHz** | Nothing | **No** | READY goes away after 5 s |

## What is not covered

1. **Halt is a single channel.** One controller, one radio, one cell. If one of them dies in flight, there is no cut until the drone lands. The alarm tells the pilot; it does not solve it.
2. **The switch can bring down a healthy drone.** Two sets of parts in series means that a short circuit does not matter, and that twice as many parts can open by themselves. This choice favours the cut.
3. **The parachute** of the Pro has one contact, and nothing tests it.
4. **Two failures at once** were not studied. A failure that hides (OFF to ground, READY stuck) followed by a second one is the case to fear.
5. **A drone that lives in a Nest** keeps its battery connected. The self-test needs a battery that Halt saw arrive and a TEST from the handset. So nobody does it every day. The operator must plan it.
6. **The program has never run on a chip.** The watchdog, the test of the wires and the flash are only compiled.
7. **After the cut the drone falls** (Micro and Plus). Fly only where nobody is underneath. On the Micro the cut also switches the autopilot off: they are one board.
8. No failure rate is given: there are no data. An aviation safety engineer has to review this page before any flight over other people's property.

## Tests that would prove it

Without propellers. Each one ten times, written down.

| Test | Must happen |
|---|---|
| Order the cut at 0, 11 and 30 A | Current at zero within 0.2 s of the button, every time |
| Take the cell of Halt off with the motors turning | Motors go on. READY away |
| Hold the reset of the controller; load a program that hangs | Motors go on. READY away in less than 1 s |
| Cut each wire of the five, then join each one to GND | As in the table |
| Put a wire across Q1 and Q3, then across Q2 and Q4 | It still cuts. The self-test names the place |
| Take one driver off | Write down what happens: the table says that it cuts |
| Switch the video, ESC and motors on at full power | No cut in one hour. Range of the link not less than half |
| Hot (60 C), cold (-10 C), vibration, then all again | The same |
