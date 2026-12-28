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
| | | | USB D-, D+: program and log | 19, 20 |

TX and RX are seen from the ESP32. Pins 0, 3, 45 and 46 choose how it starts: nothing else uses them. All the lines that switch something have a resistor that keeps them off while it starts.

| Signal | Level |
|---|---|
| Charger switch A and B, lights | 1 is on |
| MID, OUT | **0 is live**: over about 19 V there |
| Network RST | 0 resets. The board holds it at 0 until the program sets it: 500 us or more, then wait 2 ms |
| Network INT | 0 is active |
| Radio RST | Open drain: 0 resets, released runs. Never set it to 1 |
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
| `empty` | Strips dark, fan off. The charger stays on at 13 V, with the common switch open: without it, the 12 V of the scan would flow into the charger. The beacon is on if a drone is expected or is heard near, or if the radio of the Nest does not answer. A scan every 2 s | The scan finds a drone |
| `check` | First the [charger switch](#the-charger-switch), with the charger empty: A alone, B alone. Then the tests before a charge, in the order of [INTERFACES.md](../hardware/INTERFACES.md#strip-switch-board-of-the-nests-s-and-m) | All pass, or one fails |
| `charge` | Charges and watches. Every 5 minutes a pause of about 0.12 s and a new scan. If the drone has not spoken for 30 s, it does not go on after the scan | Full, or something is wrong |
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

## To the server

The Nest opens a WebSocket to `/api/nest` with `Authorization: Bearer <its token>`, like a Centinela. JSON, one object in each message. It comes only from the site network, never by remote access. Without the server, it goes on.

Nest to server, every 10 s and at each change:

```json
{"t": "nest", "state": "charge", "model": "QN060", "drone": 7, "volts": 24.1, "amps": 7.4, "contactMohm": 32, "stripC": 31, "boardC": 38, "reason": 0}
```

`model`, `drone`, `volts`, `amps`, `contactMohm` and `stripC` are left out when they are not known.

Server to Nest:

| Message | It does |
|---|---|
| `{"t": "expect", "drone": 7, "s": 300}` | A drone is on its way: the beacon goes on for `s` seconds, 900 at most |
| `{"t": "level", "pct": 90}` | Stop at this level, 50 to 100. Until the next one, or a restart |
| `{"t": "hold", "on": true}` | Do not charge. It ends with `false`, or after 24 h |

Anything else is dropped. No message can start a charge, raise a limit or skip a test.

| `reason` | Meaning | State |
|---|---|---|
| 0 | None | |
| 1 | The drone does not answer by radio | `wait` |
| 2 | It stands too much across: it has to land again | `wait` |
| 3 | Salt water or dirt on the deck | `wait` |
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

**What the program cannot see:** a drone taken away in the second before its board closes leaves the voltage on the strips for 2 s at most, and in the test with 43 mA, 30 s at most. Sea water between two strips looks like a foot in the scan: the leak shows with the full voltage.
