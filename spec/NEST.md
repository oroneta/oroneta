# The Nest controller

One board and one program in each Nest S and M. It finds the drone under its feet, charges it, and tells the server. This page is the agreement between the board, the program and the server. The limits of the charge are in [INTERFACES.md](../hardware/INTERFACES.md#nest-and-feet); the strip switch board is in [nest-strips](../hardware/boards/nest-strips/README.md), and the controller board in [nest-controller](../hardware/boards/nest-controller/README.md).

> Design. Nothing has been built or measured.

## Three rules

1. **It charges without network and without server.** It hears the drone by its own radio. The server can only ask for less, never for more.
2. **Doubt means dark.** No answer, no beat, a strange reading: everything off.
3. **Every limit is also in hardware**, in the strip switch board or in the charge board of the drone. The program is not the only guard.

## Parts

| Part | What | Joined by |
|---|---|---|
| Computer | ESP32-S3-WROOM-1U, 8 MB flash, without PSRAM. Its Wi-Fi and Bluetooth stay off, and it has no antenna | |
| Network | W5500, transformer and RJ45 | SPI 3 |
| Radio | Pluma, or an ARIS module with the same serial port | UART, 6-pin JST-SH |
| Strips | Strip switch board | SPI 2 and lines, 2x7 box header |
| Charger | Sinilink XY-6020L: a step-down module that takes voltage, current and on/off by serial, from the 36 V supply | UART, isolated on the board |
| Charger switch | In the 36 V line of the charger: two transistors in series, A and B. Each has its own watchdog of the beat, and is closed only while the beat runs **and** its line is 1 | Two lines, gated by hardware. Two lines back |
| Supply | **36 V** in: the charger needs 29.9 V or more to give 25.2 V. It makes 12 V, **isolated from the charger**, for the strip board and the lights, and 3.3 V for itself | |
| Lights | Green and amber strips of 12 V | Two switched lines |

## Pins of the ESP32-S3

| Signal | Pin | | Signal | Pin |
|---|---|---|---|---|
| Strips SCK | 12 | | Network SCK | 35 |
| Strips MOSI | 11 | | Network MOSI | 36 |
| Strips MISO | 13 | | Network MISO | 37 |
| Strips CS1, CS2, CS3 | 10, 9, 14 | | Network CS | 38 |
| LATCH | 21 | | Network INT, RST | 39, 40 |
| BEAT | 8 | | Radio TX, RX, RST | 17, 18, 16 |
| CHAIN | 7 | | Charger TX, RX | 4, 5 |
| GOOD | 6 | | Charger switch A, B | 15, 47 |
| Light green, amber | 41, 42 | | MID, OUT: what is live behind A, behind B | 48, 44 |
| Board temperature | 1 | | 36 V reading | 2 |
| Shell board, one wire | 43 | | USB D-, D+: program and log | 19, 20 |

TX and RX are seen from the ESP32. Pins 0, 3, 45 and 46 choose how it starts: nothing else uses them. All the lines that switch something have a resistor that keeps them off while it starts.

| Signal | Level |
|---|---|
| Charger switch A and B, lights | 1 is on |
| MID, OUT | **0 is live**: over about 19 V there |
| Network RST | 0 resets. The board holds it at 0 until the program sets it: 500 us or more, then wait 2 ms |
| Network INT | 0 is active |
| Radio RST | Open drain: 0 resets, released runs. Never set it to 1 |
| Shell board | Open drain, both ends: 0 is a bit, released is rest. The start of the chip also writes there: its text is dropped |
| 36 V reading | Volts x 14.82. It is measured from the minus of the strip board, so it is also wrong if the minus of the charger is not joined there |
| Board temperature | 10 k thermistor, B 3380, to minus, with 10 k to 3.3 V: half of 3.3 V at 25 C, less when hot |

## The charger switch

* To close: B to 1, 20 ms, A to 1. The voltage behind them rises in about 0.1 s (calculated).
* To open: both to 0, or no beat for 61 to 82 ms (calculated).
* **Test before each charge**, with the charger empty: MID and OUT at 1. That takes up to 6 s after the switch opens, because of the capacitors of the charger.

| A, B | Good | If not |
|---|---|---|
| 0, 0 | MID 1, OUT 1 | A and B stay closed |
| 0, 1 | MID 1, OUT 1 | A stays closed |
| 1, 0 | MID 0, OUT 1 | OUT 0: B stays closed. MID 1: A does not close |

* **Switch A also opens alone, in hardware**, if the output of the charger passes 25.9 to 29.2 V, or the supply falls under 26.4 to 28.6 V (calculated).

## The charger: Sinilink XY-6020L

Modbus RTU on a serial port of 3.3 V, 115200 baud, 8N1, address 1. CRC 16 of Modbus, low byte first. 3.5 characters of silence between frames; allow 100 ms for an answer. Functions 03 (read) and 06 (write one).

| Register | What | Scale | |
|---|---|---|---|
| 0x0000 | Voltage wanted | x100 | read, write |
| 0x0001 | Limit of current | x100, see below | read, write |
| 0x0002 | Voltage at the output | x100 | read |
| 0x0003 | Current at the output | x100, see below | read |
| 0x0005 | Voltage at the input | x100 | read |
| 0x000D | Temperature inside | x10 | read |
| 0x000F | Lock of its keys, 1 locked | | read, write |
| 0x0010 | Why it stopped; 0 clears. 1 voltage, 2 current, 3 power, 4 input too low, 5 charge, 6 time, 7 hot, 8 no output, 9 energy, 10 input current, 11 outside probe | | read, write |
| 0x0011 | 0 holds the voltage, 1 holds the current | | read |
| 0x0012 | Output, 1 on | | read, write |
| 0x0016, 0x0017 | Model and version | | read |
| 0x0052 | Stops if the input is under | x100 | read, write |
| 0x0053, 0x0054 | Stops over this voltage, over this current | x100 | read, write |
| 0x005D | Output when it gets power. **Must be 0** | | read, write |

* **It has no power while the charger switch is open.** After closing: wait up to 2 s for an answer, output 0, then voltage, current and limits, read them back, then output 1.
* Where this comes from: the [sheet of the maker](https://laskakit.cz/user/related_files/xy6020l.pdf) says Modbus, 6 to 70 V in, 20 A, and most volts out = in / 1.1 - 2. The table is the [protocol of its sister XY-SK60](https://www.mikrocontroller.net/attachment/641206/Powermodule_XY-SK60_Mosbus_protocol_english.pdf). Two open libraries agree: [xy6020l](https://github.com/Jens3382/xy6020l), for this module, and [xy-modbus](https://docs.rs/crate/xy-modbus/0.1.1). **We have not read a real one.**
* **Check the scale of the current first.** The sister uses x1000; both libraries say x100 here. Write with x100: if that is wrong, the current is ten times too small, never too big. If 0x0003 and the reading of the strip board differ by more than 20 %, reason 23.

## What it does

| State | It does | It leaves when |
|---|---|---|
| `empty` | Strips dark, fan off. The charger stays on at 12 V, with the common switch open: without it, the 12 V of the scan would flow into the charger, and with more, the charge board of a Micro would wake up in the scan. The beacon is on if a drone is expected or is heard near, or if the radio of the Nest does not answer. A scan every 2 s | The scan finds a drone |
| `check` | First the [charger switch](#the-charger-switch), with the charger empty: A alone, B alone. Then the tests before a charge, in the order of [INTERFACES.md](../hardware/INTERFACES.md#strip-switch-board-of-the-nests-s-and-m) | All pass, or one fails |
| `charge` | Charges and watches. Every 5 minutes, or 2 with rain, a pause of about 0.12 s (0.5 s with rain), a new scan and a new measure of the leak. If the drone has not spoken for 30 s, it does not go on after the scan | Full, or something is wrong |
| `full` | Strips dark. It scans, and charges again under the level | The drone leaves, or the level falls |
| `wait` | Strips dark, with a reason. It tries again after 60 s, and longer each time, up to 15 minutes | The reason has gone |
| `fault` | Strips dark, charger switch open, amber light. A person has to look | It is restarted by a person. The fault is not kept without power: the tests find it again |

* **Who is on it.** The resistor gives the model. The test voltage makes the drone say `charge` 1 in its State: the drone of that model whose `charge` changes from 0 just then is the one. It waits 6 s, because an answer takes up to 5. Two that fit: dark, and again after a random time.
* **The drones are in its configuration**: number, model and radio address. It believes only a State that the radio module says is authenticated, from the address of that number. `mode` 0 and no pilot, or it does not start.
* **Which side is +.** The scan sees the surge diode of the drone. Not in a Nano: its resistor leaves too few volts. There it tries the 43 mA for 8 ms each way, and exactly one has to show the diode. Any drone without a diode is refused, reason 9.
* **Voltage and current** come from the model, never from the network: Nano 13.05 V and 1.7 A, Micro 17.4 V and 1.7 A, Mini 25.2 V and 7.5 A, Plus 25.2 V and 10 A (the charger; its boards are made for 13.5 A). A Nest S refuses a Plus and a Nest M refuses the others.
* The current is the smallest of: the model, `charge_pct` of the drone, the temperature of the strips, the resistance of the contact, and what the server asks.
* **The resistance of the contact** is what the volts rise for each ampere while the current goes up, less a fixed part for the battery and its wires. That part is assumed for each model: measure it in the first real one. The State does not say the voltage at the feet.
* **Hot strips:** less current from 50 °C, dark over 60. Without one thermistor, a quarter. Without two, dark.
* **It stops at the level**, 100 % unless its configuration or the server says less. Once a day it goes to 100 % and holds the full voltage for one hour, so that the cells are balanced.
* `mode` other than 0, or `pilot` 1: dark at once.

## Rain

A Micro, a Mini and a Plus charge on a deck that is wet with rain. The Nano lives indoors: on a wet deck it waits. **All of this is calculated or tested on a pretend deck. Nothing is measured.**

| Film of water, mm | 0.05 | 0.1 | 0.2 | 0.3 | 0.5 | 1 |
|---|---|---|---|---|---|---|
| Clean rain | yes | yes | yes | yes | yes | yes |
| Rain on salt dust, even film | yes | yes | yes | some | no | no |
| Sea water, even film | no | no | no | no | no | no |

The table is for an even film; ponds of 2 or 3 mm of clean rain can also be too much. "Some": it depends on the voltage and on how many strips there are between the feet. With an uneven film, a dry gap between + and - lets any of them charge, because nothing leaks.

* **Which side is +.** Water joins the strips the same in both directions. The surge diode of a drone does not: with 43 mA from its - to its + there is 0.7 V, and several volts the other way. If there is nothing in both directions, it is sea water or metal: dark.
* **Which model.** Water hides the resistor, and can only make it look smaller. So the resistor says which models are impossible, and the drone says which one it is: test voltage of the lowest that fits, 12 s, then the next. A higher voltage waits until every drone of the list with a lower one is known to be in another place: it flies, it charges, or after its own test it said that it has nothing on its feet. In a list with several models this takes up to two minutes. One of them silent: no charge while it rains.
* **Its battery has to agree** with that model, by the volts of its cells when its board closes.
* **30 mA of leak at most, for the whole deck**, measured before the drone closes its board. Heat is not the limit: 0.8 W. The strips are: the leak eats the edges of those at +. The test source gives 43 mA, so with more leak the test voltage does not stand either.
* **A sudden leak is dark** in 10 ms: volts that change on a strip that is off, or the current. Then all the tests again. More than three times in ten minutes: `wait`.
* The leak is taken off before it decides that the drone has gone, so that water does not hide it.
* The fan runs while it is wet, and two minutes more.

**Wear of the + strips, calculated.** If all the leak dissolved nickel, it would take 1.1 g for each ampere-hour. The nickel of one edge, 5 um on a band of 1.8 mm (assumed), is 38 mg: about 6 hours at full voltage with the 6 mA of clean rain, and about 1 hour at the limit of 30 mA. Gold and pure water make it slower; how much, only a test says. So, with rain:

* Fewer hours at full voltage are better, not a lower current. It does not hold the hour for the balance, and it stops when the drone says *full*. A level of 80 or 90 % saves the slow end.
* Rinse salt off with fresh water, and look at the edges after each rainy month.
* Before a real nest charges outdoors, leave a strip at + in rain and in salt spray, and weigh it.

**What it cannot see with rain:** a drone that is not in its list and is of a lower voltage. It can get the test voltage of another, 43 mA at most, and its own charge board opens. A new leak that grows slowly shows at the next pause, 2 minutes at most. And 30 mA protects the strips, not a person: that depends on the 25 V, and needs the electrical safety review.

## The shell, on a post

Outdoors the Nest S stands [on a post](../hardware/nest/post/README.md), under a shell of two halves that move by themselves. It is programmed and tested on a pretend shell: [`shell.c`](../firmware/nest/core/shell.c) for the halves, `nest.c` for when. It runs on a small board with its own battery, the [shell board](../hardware/boards/nest-shell/README.md): drawn, never built.

**The controller decides, the shell board moves.** Many times a second the controller says two things: "it has to be open" or "it may close", and "do not move, there is wind". After 2 s without a word, the shell opens. In the other direction, a shell that does not answer for 1 s counts as `stuck`: no drone comes and none goes.

| State | Halves | Landing lights | It leaves when |
|---|---|---|---|
| `closed` | Both on their closed switch | No power | It has to be open |
| `opening` | Moving, 6 s | No power | Both open switches: `open`. More than 12 s: `stuck` |
| `open` | Both on their open switch | As the controller says | Nobody has needed it for 30 s, and both light barriers are free: `closing` |
| `closing` | Moving | No power | Both closed switches: `closed`. A touch, something in a barrier, or somebody needs it: `opening` |
| `stuck` | Not where they should be, or a half on both switches at once | No power | A person has looked at it and presses its button |

**It has to be open** if any of these is true:

* The server says that a drone leaves (`leave`) or comes (`expect`).
* A drone of its list says by radio that it flies home, lands or has lost its way.
* The radio of the Nest does not answer, or the mains are gone.
* The server has been silent for 20 s. The Centinelas send drones by themselves after 30 s, and then it is already open.
* A drone stands on the deck, and it is not known to stand within 80 mm of the middle.

**Where it stands** comes from the drone: `off_mm` in its [State](TRINO.md), the last sight of its landing sensor before the motors stopped. A drone that a person has put there does not know it, so the shell stays open until its first flight.

* **The landing lights get their power through the two open switches, in series.** So a drone never comes down on a closed or half-open shell: without lights it goes to its [safe place](../docs/MANUAL.md#a-nest-with-a-beacon).
* **No take-off before `open`.** The server says `leave`, waits, and sends the drone only when the shell says `open`. If it does not open in time, another drone goes.
* **A touch** is a current over the limit for 0.1 s: stop, and back to `open`. It tries again after 30 s, and after three touches in a row, after 10 minutes. The limit, 2.5 A, is an estimate until the first one is measured.
* **Over 20 m/s of wind it does not begin to move.** If it is moving, it finishes.
* **The light barriers are tested once a minute**: their emitters go out for 20 ms, and both receivers have to say "dark". If one does not, the shell stays open.
* The deck does not depend on it: every rule of the charge on this page is the same, with the shell open or closed. A Nest without a shell leaves `shell` out.

`shell = yes` in the configuration of the controller says that this Nest has a shell. Then a board that never answers also counts as `stuck`. Without that line a Nest without a shell works as always.

### The line of the shell

One wire for both ways, 9600 baud, 8N1, open drain, against GND. The controller asks every 100 ms and the board answers each good question once. Each end hears its own bytes too: the first one tells them apart. A word with a wrong sum is dropped. Program: [`line.c`](../firmware/nest/core/line.c).

| Byte | Question | Answer |
|---|---|---|
| 0 | `A5` | `5A` |
| 1 | 1 it has to be open, 2 do not move, 4 the mains are there | State: 1 closed, 2 opening, 3 open, 4 closing, 5 stuck |
| 2 | Sum, high | News: 1 a driver has stopped by itself, 2 a motor takes no current, 4 a light barrier does not pass its test, 8 battery low, 16 battery too cold or too hot to fill, or without its sensor, 32 the battery feeds the 12 V, 64 it fills |
| 3 | Sum, low | Left motor, 32 mA each step |
| 4 | | Right motor, 32 mA each step |
| 5 | | Battery, 0.1 V each step |
| 6 | | Battery, C, with sign |
| 7, 8 | | Sum |

The sum is CRC-16/CCITT-FALSE of the bytes before it.

## To the server

The Nest opens a WebSocket to `/api/nest` with `Authorization: Bearer <its token>`, like a Centinela. JSON, one object in each message. It comes only from the site network, never by remote access. Without the server, it goes on.

Nest to server, every 10 s and at each change:

```json
{"t": "nest", "state": "charge", "model": "QN060", "drone": 7, "volts": 24.1, "amps": 7.4, "contactMohm": 32, "stripC": 31, "boardC": 38, "reason": 0}
```

`model`, `drone`, `volts`, `amps`, `contactMohm` and `stripC` are left out when they are not known. A Nest with a shell adds `"shell": "open"`, with the names of [its states](#the-shell-on-a-post).

Server to Nest:

| Message | It does |
|---|---|
| `{"t": "expect", "drone": 7, "s": 300}` | A drone is on its way: the shell opens and the beacon goes on, for `s` seconds, 900 at most |
| `{"t": "leave", "drone": 7, "s": 60}` | A drone is going to take off: the shell opens and stays open for `s` seconds, 900 at most. The server says it again every 20 s while the drone is there |
| `{"t": "wind", "ms": 14}` | The wind, in m/s: over 20 the shell does not begin to move. It is forgotten after 3 minutes |
| `{"t": "level", "pct": 90}` | Stop at this level, 50 to 100. Until the next one, or a restart |
| `{"t": "hold", "on": true}` | Do not charge. It ends with `false`, or after 24 h |

Anything else is dropped. No message can start a charge, raise a limit, skip a test or close a shell.

| `reason` | Meaning | State |
|---|---|---|
| 0 | None | |
| 1 | The drone does not answer by radio | `wait` |
| 2 | It stands too much across: it has to land again | `wait` |
| 3 | Too much leak: sea water, much salt or dirt on the deck | `wait` |
| 4 | The contacts need cleaning | `charge`, slower |
| 5 | Too hot | `wait` or slower |
| 6 | The battery refuses: cold, hot or wrong. The drone says which | `wait` |
| 7 | This Nest is not for this model | `wait` |
| 8 | Held by the server | `wait` |
| 9 | The drone is reversed or shorted | `wait` |
| 20 | A strip transistor does not open or close | `fault` |
| 21 | The common switch does not open | `fault` |
| 22 | The watchdog does not stop | `fault` |
| 23 | The charger does not obey or does not answer | `fault` |
| 24 | The beacon is broken. **It goes on charging** | any |
| 25 | A supply is out of its limits | `fault` |
| 26 | The current jumped or the common switch opened by itself, three times in ten minutes | `fault` |
| 27 | The strip switch board does not answer: the orders do not come back on CHAIN | `fault` |

**What the program cannot see:** a drone taken away in the second before its board closes leaves the voltage on the strips for 2 s at most, and in the test with 43 mA, 30 s at most. Sea water between two strips looks like a foot in the scan, and the strip beside it is used too: a leak to the other side shows with the full voltage.
