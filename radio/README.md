# aris-air: the radio of Cielo

`aris-air` simulates the air. The nodes inside run the **real** ARIS code (`lib-protoarisr-c`). Only the air is a model.
The server starts it as a separate process and talks to it over `stdin`/`stdout`, one JSON line at a time.
The results of the experiments are in [RESULTS.md](RESULTS.md).

```bash
make                                   # uses ~/aris/lib-protoarisr-c
make ARIS_HOME=/path/lib-protoarisr-c  # another copy
./build/aris-air                       # reads commands from stdin
make test                              # tests of the protocol
make bench                             # repeats the experiment of RESULTS.md
```

Tested with `lib-protoarisr-c` at `2c6c58f` (ARIS firmware 2.4.2).

Licence: GPL-2.0-or-later, because it links ARIS. That is why it is a separate process.

## Protocol

Rules:

1. A command is one line with a JSON object and the field `cmd`.
2. Every command ends with **one** closing line: `{"ev":"ok",...}` or `{"ev":"error","code","msg"}`. They come in the order of the commands.
3. The events of a `step` come before its closing line, ordered by time. Other commands give no events.
4. The clock only advances with `step`. `t` and `now` are milliseconds since `reset`. The same seed and the same commands give the same result.
5. If a command has `req` (number or text), its closing line repeats it.
6. Nodes are named with text: 1 to 31 characters of `A-Z a-z 0-9 . _ -`. Positions are metres on a plane.
7. Ignore the fields and events that you do not know.
8. The two layers are called `bandada` (flock: FSK50, EU868, 1 %) and `troncal` (backbone: LoRa SF7, EU869, 10 %).

### Commands

| `cmd` | Fields (and default) | Does |
|---|---|---|
| `reset` | `seed` 1, `hello_s` 15, `loss_bandada` 3.0, `loss_troncal` 3.0, `dbm_bandada` 14, `dbm_troncal` 17 | Deletes everything and sets the clock to 0. It is also the configuration. `loss_*` is the path loss exponent: 2 empty space, 2.7 open, 3 port, 3.5 very obstructed |
| `add` | `id`, `x`, `y`, `role`, `layers`, `relay` | Creates a node, switched on. `role`: `centinela` or `drone`. `layers`: list with `bandada`, `troncal` or both. Default: both in a Centinela, `bandada` in a drone. `relay`: whether it forwards for others. Default false: see RESULTS.md |
| `move` | `id`, `x`, `y` | Changes the position. It also takes `nodes`: `[["D1",10,20],["D2",30,40]]`, to move many at once |
| `power` | `id`, `on` | Switches off or on. On is a new boot: routes take a while |
| `send` | `from`, `to`, `type`, `hex`, `tag` "", `layer` "bandada", `reliable` false | Queues a message in the node. See below |
| `step` | `ms` | Advances the clock, 1 to 60000 ms |
| `stats` | | The closing line has the counts per layer and node |
| `route` | `from`, `to`, `layer` "bandada" | Closing line with `next` (node or `null`) and `metric` (or `null`) |
| `trace` | `hops` true, `hello` false | `hop` events on or off. On at the start, without those of `hello` |
| `quit` | | Closes and exits. So does closing `stdin` |

`send`, field by field:

| Field | Value |
|---|---|
| `to` | A node, `"*"` for all, or `"tower"`: the Centinela with the best route right now |
| `type` | ARIS type, 0 to 65535, as a number: State = 1, ORDER = 65296 (`0xFF10`) |
| `hex` | Data without the type, in hexadecimal. At most 250 bytes |
| `tag` | Your own text, up to 47 characters. It comes back in `delivered`, `sent` and `failed` |
| `reliable` | With acknowledgement and up to 6 attempts. Not with `"*"` |

The closing line of `send` has `to` (the node chosen, if it was `"tower"`). If the queue is full it is an error with `"code":"busy"`: wait and repeat.
A broadcast is not repeated by itself: the caller sends the 3 copies of an ORDER.

Error codes: `bad_json`, `too_long`, `unknown_cmd`, `bad_value`, `unknown_node`, `exists`, `full`, `off`, `no_layer`, `no_route`, `busy`, `refused`.

### Events

| `ev` | Fields | Means |
|---|---|---|
| `delivered` | `t`, `layer`, `to`, `from`, `hops`, `ms`, `type`, `tag`, `hex` | The program of `to` has the message, decrypted and authenticated. `ms`: time since `send` |
| `sent` | `t`, `layer`, `from`, `to`, `tag`, `ms` | With `reliable`, the acknowledgement arrived. Without it, only that it left the antenna |
| `failed` | `t`, `layer`, `from`, `to`, `tag`, `ms` | With `reliable`, no attempts left. The message may have arrived and its acknowledgement got lost |
| `hop` | `t`, `layer`, `from`, `to`, `ok`, `kind`, `origin`, `ms` | A transmission of `from`, which lasted `ms`. One line for each node in range: `ok` true if it heard it whole, false if it lost it to a collision. `kind`: `data`, `ack`, `hello` or `sync` |

### Counts (`stats`)

```json
{"ev":"ok","cmd":"stats","now":60000,
 "layers":{"bandada":{"channel_pct":4.21,"tx":310,"heard":2950,"collisions":41,"range_m":1021,"duty_limit_pct":1},
           "troncal":{"channel_pct":2.02,"tx":40,"heard":180,"collisions":0,"range_m":4652,"duty_limit_pct":10}},
 "nodes":[{"id":"C1","on":true,"bandada":{"air_pct":0.31,"hour_pct":0.005,"tx":25},"troncal":{"air_pct":0.4,"hour_pct":0.007,"tx":8}}]}
```

* `channel_pct`: share of the time with somebody on the channel, since `reset`.
* `air_pct`: share of the time that this node transmits, since `reset`. High in the first minutes, because ARIS lets a node start with 10 % of its hour in one go. **Do not compare it with the law.**
* `hour_pct`: its airtime in the last hour, as a share of an hour. This is what the law limits: compare it with `duty_limit_pct`.
* `range_m`: distance at which the mean signal is just enough. Calculated, not a promise.

### Example

```text
> {"cmd":"reset","seed":7}
< {"ev":"ok","cmd":"reset","now":0}
> {"cmd":"add","id":"C1","x":0,"y":0,"role":"centinela"}
< {"ev":"ok","cmd":"add","id":"C1"}
> {"cmd":"add","id":"D1","x":300,"y":0,"role":"drone"}
< {"ev":"ok","cmd":"add","id":"D1"}
> {"cmd":"step","ms":3000}
< {"ev":"ok","cmd":"step","now":3000}
> {"cmd":"send","from":"C1","to":"D1","type":65296,"hex":"0102","tag":"o-17","reliable":true,"req":5}
< {"ev":"ok","cmd":"send","to":"D1","req":5}
> {"cmd":"step","ms":1000}
< {"ev":"hop","t":3013,"layer":"bandada","from":"C1","to":"D1","ok":true,"kind":"data","origin":"C1","ms":12}
< {"ev":"delivered","t":3013,"layer":"bandada","to":"D1","from":"C1","hops":1,"ms":13,"type":65296,"tag":"o-17","hex":"0102"}
< {"ev":"hop","t":3030,"layer":"bandada","from":"D1","to":"C1","ok":true,"kind":"ack","origin":"D1","ms":12}
< {"ev":"sent","t":3030,"layer":"bandada","from":"C1","to":"D1","tag":"o-17","ms":30}
< {"ev":"ok","cmd":"step","now":4000}
```

After `reset` and `add`, advance some 20 s before you measure: the nodes need that time to find each other.
The keys inside are fixed and public. They are for the simulation only.

## Real radios for the first test

**Buy two Heltec WiFi LoRa 32 V3, of 868 MHz in Europe.** One USB cable each, nothing to solder, and no adapter. They answer the question that matters most: how far the radio reaches in a real port.

| | [Heltec V3](https://aris-radio.github.io/documentation/start/heltec-v3.html) | [RAK4631](https://aris-radio.github.io/documentation/start/rak4631.html) on a RAK19007 | Pluma |
|---|---|---|---|
| Soldering | None by USB | The holes of its serial port may come without pins: ask before buying | A board to order, and its radio |
| Extra parts | None | USB to serial adapter of 3.3 V | The same adapter |
| Nodes that it remembers | 128 | 128 | 64 today: [request 1](../docs/ARIS-REQUESTS.md) |
| Radios | 1 | 1 | 1 |
| Size | 50 x 26 x 10 mm | 30 x 60 mm | 30 x 30 mm |
| Mass | The maker does not say: weigh it | The maker does not say: weigh it | 4 to 4.5 g, estimate |
| Receiving / sending | The maker does not say | 17 mA / 92 mA at 17 dBm, for the module alone | 41 mA / 151 mA at 20 dBm, calculated |
| ARIS firmware 2.4.2 | Pre-release, only tried in an emulator | The same | The same as any F411 |

Sizes and currents: the makers' pages, read on 25 December 2026. We have none of them.

* **In a prototype that flies:** either one can be the radio of a Nano, Micro or Mini, if there is room. None fits in the place of Pluma (30 x 30 mm). The RAK4631 takes little current, and later its module could go on a small board of ours.
* **Not for a Plus, a Pro or a Centinela.** They need two radios, and the installer refuses a module with one. For a test on a table, one can play the tower, on the flock layer only.
* The antenna goes on before the power, always.
