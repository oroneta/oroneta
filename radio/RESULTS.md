# Does the radio hold a swarm?

> [!IMPORTANT]
> **All of this is simulated.** The code of the nodes is the real one of ARIS; the air is a model. Nothing was measured on a real radio, and nothing has flown.

Run on 25 December 2026 with `lib-protoarisr-c` at `2c6c58f`, the library of the ARIS firmware 2.4.2. With the one before, of 2.4.0, the answers were the same.

## The answer

**Yes, up to 70 drones over a port of 2.5 × 1.5 km with six Centinelas,** when Mini, Plus and Pro have two radios: [why](#where-it-breaks). Up to 100 if only one in five has two, or with a bigger table in the module. And only with these settings:

| Setting | Value | If not |
|---|---|---|
| Forwarding (`relay`) | Nobody, towers included | If only the towers forward, orders to one drone take 18 s and 7 out of 10 are lost |
| State | To all, every 5 s | To a single tower, a dead tower hides a drone for up to 121 s |
| Peer table of the ARIS module | 128 nodes | With the 64 of the F411 module, 100 drones **collapse**: 17 % of the states arrive |
| HELLO | Every 60 s since drones have [two radios](#two-radios-in-a-drone). The other tables here were run with 30 s, which is heavier | Every 15 s fills the backbone and takes from the towers what they need for orders. With 60 s, routes take 3 minutes to notice a dead tower: that is why an order tries another layer or tower |
| A tower that has spent its allowance | It says so, and the server sends the order through another | In a busy hour, 100 drones lose 26 % of the orders to one (15 s HELLO, no second tower; run with the library of 2.4.0) |
| BEACON of each tower | Every 10 s | Every 5 s it takes a tower to 0.9 %, its limit |
| Replies to an order for all | To all, spread over 3 s | To a single tower, 27 % are lost |
| Distance between towers | About 900 m, or 550 m among tall containers | At exponent 3.5, six towers lose 42 % of the states |

With them:

| Drones | States that arrive | Orders to all (3 copies) | p50 / p95 | Orders to one, first try | p50 / p95 | Flock channel in use | Busiest drone (law: 1 %) |
|---|---|---|---|---|---|---|---|
| 10 | 99.8 % | 100 % | 42 / 92 ms | 99.4 % | 17 / 368 ms | 7 % | 0.46 % |
| 30 | 99.4 % | 100 % | 42 / 117 ms | 98.9 % | 17 / 266 ms | 16 % | 0.48 % |
| 60 | 98.7 % | 100 % | 42 / 133 ms | 99.2 % | 17 / 279 ms | 31 % | 0.55 % |
| 100 | 97.6 % | 99.97 % | 54 / 188 ms | 96.9 % | 27 / 541 ms | 53 % | 0.63 % |

100 % means that none was lost in these runs, about 40 orders in each of three. It does not mean never.
How much each node transmits, against the law, is in [its own section](#the-law-1--of-each-hour).
An order to one drone that fails is known: ARIS says so. The server must send it again through another Centinela.

## The law: 1 % of each hour

In Europe each node may transmit 1 % of any hour on the flock layer, and 10 % on the backbone. So the mean of all of them says nothing: here is **the worst node, in its worst 60 minutes in a row**.
Two hours from power on. In the second one, 4 times more orders for one drone (one every 2.5 s), twice as many for all (one every 15 s, three copies), and a dead tower.

| | Worst drone, flock | Worst tower, flock | Worst drone, backbone | Worst tower, backbone | Orders to all | Orders to one, first try | p95 |
|---|---|---|---|---|---|---|---|
| 18 drones, normal | 0.46 % | 0.49 % | 0.8 % | 2.2 % | 100 % | 98.9 % | 0.2 s |
| 18 drones, busy, one tower dead | 0.53 % | 1.00 % | 0.8 % | 3.6 % | 100 % | 98.9 % | 0.5 s |
| 60 drones, normal | 0.54 % | 0.60 % | 1.6 % | 2.9 % | 100 % | 99.1 % | 0.3 s |
| 60 drones, busy, one tower dead | 0.59 % | 1.00 % | 1.6 % | 4.5 % | 99.96 % | 98.1 % | 4.9 s |
| 100 drones, normal | 0.64 % | 0.72 % | 2.4 % | 3.7 % | 99.99 % | 98.3 % | 0.5 s |
| 100 drones, busy, one tower dead | 0.68 % | 1.00 % | 2.4 % | 5.2 % | 99.93 % | 95.8 % | 8.6 s |

* **No node passes the limit, if its module does not restart.** ARIS counts its own airtime and waits when it has none left: at most 10 % of the hour in one go, and 90 % spread over it.
* **But in a busy hour the towers reach it,** with any size of swarm. There is no margin left, and orders wait: 9 s is a lot for a HOLD.
* An hour that starts now can look worse. A node that has just started may send its first 10 % at once: 2 minutes later that is up to 3.9 % of *those* 2 minutes, and still 0.13 % of an hour. `stats` of `aris-air` gives `hour_pct`, which is the one to compare with the law.

### A module that restarts forgets what it spent

It has again a tenth of its hour to spend at once. The same busy hour, and every module restarts in it:

| | Worst drone, flock | Worst tower, flock |
|---|---|---|
| 18 drones, 1 restart | 0.54 % | **1.005 %** |
| 18 drones, 6 restarts | 0.56 % | **1.10 %** |
| 100 drones, 1 restart | 0.72 % | **1.03 %** |
| 100 drones, 6 restarts | 0.75 % | **1.50 %** |

* **Drones stay inside the law** also with a restart every 10 minutes, as when a battery is changed.
* **A tower does not, in a busy hour.** One restart is enough. In a normal hour it has room: 0.72 %, and a restart adds 0.1 % at most (calculated).
* So nothing of ours restarts a module: Ave and the Centinela never send it a configuration, only the installer does. And closing the port leaves its lines still, because in many USB boards they are wired to the reset.
* Whoever restarts a tower by hand in a busy hour should know it. [Asked of ARIS](../docs/ARIS-REQUESTS.md#9-airtime-that-survives-a-restart).

### In a busy hour

What to do about it: do not send the same order from a tower that is at its limit, keep orders for all for what matters, and ask ARIS for [a reserve for urgent messages](../docs/ARIS-REQUESTS.md).

## How often can a drone say where it is

| Period | 10 drones | 30 | 60 | 100 | Busiest drone |
|---|---|---|---|---|---|
| 1 s | 46.0 % | 46.0 % | 42.8 % | 34.8 % | 0.90 %, at its limit |
| 2 s | 93.3 % | 90.9 % | 84.0 % | 68.5 % | 0.90-0.92 %, at its limit |
| **3 s** | 99.6 % | 99.0 % | 98.0 % | 96.0 % | 0.69-0.85 % |
| **5 s** | 99.8 % | 99.4 % | 98.7 % | 97.6 % | 0.46-0.63 % |
| 10 s | 99.9 % | 99.5 % | 99.1 % | 98.5 % | 0.29-0.47 % |

Two seconds cannot be sustained, whatever the size of the swarm: the limit is the 1 % of each drone. ARIS stops at 0.9 % and the rest waits.
Three seconds is the least. **Five leaves room** for replies, alerts and HELLOs.
For something smoother on the screen, the server has to draw the drone between two states. It must show the age of the last one.

## Who forwards

100 drones, state every 5 s:

| | States | Orders to one | p50 | Longest silence of a drone |
|---|---|---|---|---|
| **State to all, nobody forwards** | 98 % | 97 % | 27 ms | 20 s |
| State to the best tower, nobody forwards | 90 % | 100 % | 17 ms | 110 s |
| State to the best tower, towers forward | 77 % | 33 % | 17 s | 156 s |
| The same, and Plus and Pro too | 65 % | 32 % | 18 s | 783 s |
| The same, and everybody | 37 % | 44 % | 31 s | 962 s |

The mesh of ARIS is made for few messages. Here each relay pays for the others until its 1 % runs out.
With 30 drones it already happens: 38 % of the orders to one arrive when only the towers forward.

So the swarm does not use the mesh. The program does what is needed, once: see *How each one is sent* in [TRINO.md](../spec/TRINO.md).
The price: a drone out of reach of every tower can receive orders for all through a Plus or a Pro, but **its state does not come back**.

## A Centinela dies

One of the six, the middle one, switched off in the middle of the run:

| | States | Orders to all | First silence, p95 | Longest |
|---|---|---|---|---|
| 30 drones, state to all | 99.1 % | 100 % | 5 s | 6 s |
| 30 drones, state to one tower | 85.9 % | 100 % | 98 s | 121 s |
| 100 drones, state to all | 96.6 % | 99.96 % | 7 s | 15 s |
| 100 drones, state to one tower | 84.9 % | 99.90 % | 108 s | 120 s |

With the state to all, the operator hardly notices. The neighbours were already listening.

## When does a drone think that it is alone

Each tower says BEACON every 10 s. This is the longest that any drone heard **nothing** from any tower, in an hour of simulation:

| 10 drones | 30 | 60 | 100 | 100, with one tower dead |
|---|---|---|---|---|
| 11 s | 11 s | 20 s | 21 s | 39 s |

So Ave waits **30 s** before it counts the link as lost. With all the towers alive it never happened. With one dead it did, and the drone waits where it is and then goes on.

## Only one Centinela has internet

The order enters through one tower, crosses the backbone by LoRa, and the others say it on the flock layer:

| Drones | Orders to all | p50 / p95 | Backbone in use |
|---|---|---|---|
| 10 | 100 % | 166 / 328 ms | 13 % |
| 30 | 100 % | 172 / 332 ms | 19 % |
| 60 | 100 % | 225 / 677 ms | 33 % |
| 100 | 100 % | 0.3 / 1.0 s | 64 % |

**What this does not cover:** the way back. The backbone cannot carry the state of everybody. Calculated: 100 states of some 100 bytes on air take about 17 s of LoRa SF7.
A tower without internet keeps the last state of each drone and sends only alerts and replies over the backbone. The screen must show those drones as *not seen lately*.

At 100 drones the backbone is 57 % full **even without orders**: they are the HELLOs of the 20 Plus and Pro and the 6 towers. It is the first thing that will break.

## How obstructed the port is

30 drones. The exponent says how fast the signal fades: 2.7 open water, 3 a normal port, 3.5 among high stacks.

| Exponent | Calculated range at 14 dBm | States, 6 towers | States, 12 towers | Orders to all, 6 | Orders to all, 12 |
|---|---|---|---|---|---|
| 2.7 | 2200 m | 99.4 % | 99.7 % | 100 % | 100 % |
| 3.0 | 1020 m | 99.4 % | 99.7 % | 100 % | 100 % |
| 3.3 | 540 m | 91.9 % | 99.6 % | 98.58 % | 100 % |
| 3.5 | 380 m | 58.3 % | 97.8 % | 84.81 % | 99.97 % |

This is the number that decides how many towers a client needs, and the one that we know least. **Measure it on the site, with two modules, before giving a price.**

## Two radios in a drone

Mini, Plus and Pro use the backbone [when the flock does not work](../spec/TRINO.md#drones-with-two-radios). Here 11 of each 18 drones have two radios, as in the port of the demo. An order to one Mini every 5 s, and one of each five is urgent.
HELLO every 60 s. Counted during 10 minutes, after the trouble begins. Three seeds.

| | Orders to one | p95 | Longest silence of a Mini | Backbone in use |
|---|---|---|---|---|
| 18 drones, Mini with one radio | 100 % | 0.4 s | 11 s | 9 % |
| **18 drones, two radios** | 100 % | 0.4 s | 10 s | 15 % |
| 18, flock jammed, Mini with one radio | **0 %** | | all the time | 7 % |
| **18, flock jammed, two radios** | **99.7 %** | 3.5 s | 43 s | 44 % |
| 18, obstructed (3.5), Mini with one radio | 77 % | 37 s | 202 s | 10 % |
| **18, obstructed (3.5), two radios** | 100 % | 10 s | 39 s | 34 % |
| 60 drones, Mini with one radio | 100 % | 0.5 s | 15 s | 27 % |
| **60 drones, two radios** | 100 % | 0.4 s | 11 s | **43 %** |
| 60, flock jammed, two radios | 92 % | 18 s | 69 s | 79 % |
| 60, obstructed (3.5), two radios | 93 % | 18 s | 67 s | 85 % |

* **Nothing is sent twice by rule.** 1.24 sends for each order at 60 drones, and 1 of each 5 orders is urgent and goes by both layers.
* **What fills the backbone is not the orders: it is HELLO.** At 60 drones, 71 % with HELLO every 30 s and 43 % with 60 s. So the installer sets 60 s.
* Jamming the flock leaves Nano and Micro without orders. They come home by themselves.
* If both layers are jammed, nothing arrives.

### Where it breaks

| Drones | Table of 128: orders to one | Backbone | Table of 240: orders to one | Backbone |
|---|---|---|---|---|
| 60 | 100 % | 43 % | 100 % | 43 % |
| **70** | **100 %** | 52 % | 100 % | 52 % |
| 80 | **74 %** | 99 % | 100 % | 62 % |
| 100 | 10 % | 100 % | 99.7 % | 81 % |

**The limit is 70 drones in one place with this mix.** The peer table of the module counts each neighbour once for each layer. With 70 drones, a module with two radios has up to 124 entries. With 80 it needs 142, and only 128 fit. Then nodes push each other out, and each one that comes back asks again.

* With other mixes: drones + drones with two radios + 2 x towers must stay under 128.
* With the flock jammed, fewer fit: 92 % of the orders at 60 drones, 85 % at 70.
* With a table of 240, 100 drones work: [asked of ARIS](../docs/ARIS-REQUESTS.md#1-table-of-128-nodes-in-the-f411-and-of-240-with-two-radios).

**The backbone first, for a drone whose flock is weak: tried and not used.** Weak = fewer than 6 states by the flock in 60 s, or an order that it did not confirm in 60 s. Averages of three seeds, option `-w 1`:

| Case | Orders to one, flock first | Backbone first | Backbone in use, flock first | Backbone first |
|---|---|---|---|---|
| 60 drones | 100 % | 100 % | 43 % | 44 % |
| 60, obstructed 3.5 | 93 % | 89 % | 85 % | 88 % |
| 60, flock jammed | 92 % | 88 % | 79 % | 77 % |
| 18, obstructed 3.5 | 100 % | 99 % | 34 % | 35 % |
| 70 drones | 100 % | 100 % | 52 % | 50 % |

With three seeds the small differences may be chance. But nothing gets better, so the server keeps the flock first.

The rules of the drone, the tower and the server are written again in small in [`bench/two.c`](bench/two.c). It is not the program of the drone.

## Corrections to a drone that lands

A camera in the Nest could look up and tell the drone by radio where it is. Tried: 14 bytes from the nearest tower, 400 m away, on the flock layer, 30 s for each landing. 60 drones, three seeds of 20 minutes counted (`-g` corrections a second, `-G` landings at a time, `-P` seconds of rest).

| Landings | Corrections a second | Arrive | Delay p50 / p95 | Longest gap | Air of the tower |
|---|---|---|---|---|---|
| One every 5 minutes | 2 | 74 % | 16 / 2904 ms | 5.0 s | 1.04 % |
| One every 5 minutes | 5 | 36 % | 16 / 5967 ms | 9.7 s | 1.02 % |
| One after another | 5 | 11 % | 4629 / 6109 ms | 13.8 s | 1.05 % |
| Four at a time | 5 | 3 % | 4635 / 6479 ms | a whole landing | 1.08 % |
| Flock jammed | 5 | 0 % | | | |

**It does not work.** With free air a correction takes 16 ms, but the law gives a tower 1 % of the time. The tower spends it in a few seconds, and ARIS holds the rest. So the drone has to see its Nest by itself.

## Beyond 100

State every 10 s, table of 240:

| Drones | States | Orders to all | Orders to one | Flock channel | Backbone |
|---|---|---|---|---|---|
| 100 | 98.5 % | 100 % | 99.4 % | 39 % | 53 % |
| 150 | 96.9 % | 100 % | 98.1 % | 60 % | 90 % |
| 200 | 94.0 % | 99.35 % | 93.3 % | 79 % | 99 % |

**With one channel, the architecture as it is does not hold more than about 150 drones in one place.** Orders still arrive at 200, but the backbone is full.

What to change to go further, in this order:

1. A table of 240 in the module.
2. Split the port into sectors, each with its own flock network and frequency. The band 868.0-868.6 MHz has room for few: check the rules.
3. Ask ARIS for HELLOs that a node without forwarding can space out.

## What to ask of ARIS and of Pluma

* `ARISR_MAX_PEERS` of 128 in every module. The ARIS firmware for the RAK4631 and the Heltec V3 already has it. The F411, that of Pluma, still has 64, and the F103 24. Each node takes 80 bytes of RAM.
* So a Pluma with an STM32F103 is not enough for a swarm. An F411 has to be checked with a table of 128: calculated, not compiled here.

## How it was done

| | |
|---|---|
| Port | 2500 × 1500 m, 6 Centinelas in two rows. The tables with 12 use three rows |
| Drones | All in the air, at 10 m/s towards random points. One in five is a Plus or a Pro, with two radios |
| Flock | FSK50, 14 dBm, 1 % |
| Backbone | LoRa SF7, 17 dBm, 10 % |
| Traffic | State of 40 bytes. An order to one drone every 10 s and one to all every 30 s, with replies. A BEACON of 6 bytes from each tower every 10 s |
| Time | 2 minutes to settle, 20 to measure. Three seeds for each row: percentages and percentiles are their average, the longest is the longest. The full tables: `build/tables.md` after `python3 bench/run.py > build/tables.md` |
| Duty cycle | Nodes start without their saved allowance, so that a short run does not look better than a long one |
| Air | Path loss by distance, noise, ±4 dB of fading, collisions with 6 dB of capture, listen before talk. While one radio of a node transmits, its other one is deaf |

What the model leaves out: walls and ships that hide a drone for seconds, height, antennas that point badly, other people on the same band, interference of motors and video. **All of them make it worse.**

```bash
make bench                      # everything, about 15 minutes
python3 bench/run.py kill loss  # only some tables
python3 bench/run.py two two-size
```

All the numbers of each table end up in `build/results.json`.
