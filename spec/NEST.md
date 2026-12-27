# The Nest controller

One board and one program in each Nest S and M. It finds the drone under its feet, charges it, and tells the server. This page is the agreement between the board, the program and the server. The limits of the charge are in [INTERFACES.md](../hardware/INTERFACES.md#nest-and-feet); the strip switch board is in [nest-strips](../hardware/boards/nest-strips/README.md).

> Design. Nothing has been built or measured.

## Three rules

1. **It charges without network and without server.** It hears the drone by its own radio. The server can only ask for less, never for more.
2. **Doubt means dark.** No answer, no beat, a strange reading: everything off.
3. **Every limit is also in hardware**, in the strip switch board or in the charge board of the drone. The program is not the only guard.

## Parts

| Part | What | Joined by |
|---|---|---|
| Computer | ESP32-S3-WROOM-1, 8 MB flash, without PSRAM. Its Wi-Fi and Bluetooth stay off | |
| Network | W5500, transformer and RJ45 | SPI 3 |
| Radio | Pluma, or an ARIS module with the same serial port | UART, 6-pin JST-SH |
| Strips | Strip switch board | SPI 2 and lines, 2x7 box header |
| Charger | A step-down module that takes voltage, current and on/off by serial, from the 28 V supply | UART, isolated if its minus is not that of the strip board |
| Charger switch | In the 28 V line of the charger. Closed only while the beat runs **and** the program asks for it | One line, gated by hardware |
| Supply | 28 V in. It makes 12 V, 1.1 A or more, **isolated from the charger**, for the strip board, and 3.3 V for itself | |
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
| GOOD | 6 | | Charger switch | 15 |
| Light green, amber | 41, 42 | | 28 V reading | 2 |
| Board temperature | 1 | | USB, program and log | 19, 20 |

TX and RX are seen from the ESP32. Pins 0, 3, 45 and 46 choose how it starts: nothing else uses them. All the lines that switch something have a resistor that keeps them off while it starts.

## What it does

| State | It does | It leaves when |
|---|---|---|
| `empty` | Everything off, fan off. The beacon is on if a drone is expected or is heard near. A scan every 2 s | The scan finds a drone |
| `check` | The tests before a charge, in the order of [INTERFACES.md](../hardware/INTERFACES.md#strip-switch-board-of-the-nests-s-and-m) | All pass, or one fails |
| `charge` | Charges, watches and scans again every 5 minutes | Full, or something is wrong |
| `full` | Strips dark. It scans, and charges again under the level | The drone leaves, or the level falls |
| `wait` | Strips dark, with a reason. It tries again after 60 s, and longer each time, up to 15 minutes | The reason has gone |
| `fault` | Strips dark, charger switch open, amber light. A person has to look | It is restarted by a person |

* **Who is on it.** The resistor gives the model. The test voltage makes the drone say `charge` 1 in its State: the drone of that model whose `charge` changes from 0 just then is the one. Two that fit: dark, and again after a random time.
* **Voltage and current** come from the model, never from the network: Nano 13.05 V and 1.7 A, Micro 17.4 V and 1.7 A, Mini 25.2 V and 7.5 A, Plus 25.2 V and 13.5 A. A Nest S refuses a Plus and a Nest M refuses the others.
* The current is the smallest of: the model, `charge_pct` of the drone, the temperature of the strips, the resistance of the contact, and what the server asks.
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
| 26 | The current jumped or the common switch opened by itself, three times | `fault` |
