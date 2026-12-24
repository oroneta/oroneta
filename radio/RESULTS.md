# Does the radio hold a swarm?

> [!IMPORTANT]
> **All of this is simulated.** The code of the nodes is the real one of ARIS; the air is a model. Nothing was measured on a real radio, and nothing has flown.

## The answer

**Yes, up to 100 drones over a port of 2.5 × 1.5 km with six Centinelas, but only with these settings:**

| Setting | Value | If not |
|---|---|---|
| Forwarding (`relay`) | Nobody, towers included | If only the towers forward, orders to one drone take 18 s and 7 out of 10 are lost |
| State | To all, every 5 s | To a single tower, a dead tower hides a drone for up to 154 s |
| Peer table of the ARIS module | 128 nodes | With the 64 of today's module, 100 drones **collapse**: 17 % of the states arrive |
| HELLO | Every 30 s | Every 15 s fills the backbone and takes from the towers what they need for orders. Every 60 s is lighter, but routes take 3 minutes to notice a dead tower |
| A tower that has spent its allowance | It says so, and the server sends the order through another | In a busy hour, 100 drones lose 26 % of the orders to one (15 s HELLO, no second tower) |
| BEACON of each tower | Every 10 s | Every 5 s it takes a tower to 0.9 %, its limit |
| Replies to an order for all | To all, spread over 3 s | To a single tower, 27 % are lost |
| Distance between towers | About 900 m, or 550 m among tall containers | At exponent 3.5, six towers lose 43 % of the states |

With them:

| Drones | States that arrive | Orders to all (3 copies) | p50 / p95 | Orders to one, first try | p50 / p95 | Flock channel in use | Busiest drone (law: 1 %) |
|---|---|---|---|---|---|---|---|
| 10 | 99.8 % | 100 % | 42 / 92 ms | 99.7 % | 17 / 311 ms | 7 % | 0.46 % |
| 30 | 99.3 % | 100 % | 42 / 117 ms | 98.6 % | 17 / 162 ms | 16 % | 0.49 % |
| 60 | 98.8 % | 100 % | 42 / 125 ms | 99.7 % | 17 / 280 ms | 31 % | 0.55 % |
| 100 | 97.4 % | 100 % | 48 / 173 ms | 98.1 % | 17 / 728 ms | 53 % | 0.63 % |

100 % means that none was lost in these runs, about 40 orders in each of three. It does not mean never.
How much each node transmits, against the law, is in [its own section](#the-law-1--of-each-hour).
An order to one drone that fails is known: ARIS says so. The server must send it again through another Centinela.

## The law: 1 % of each hour

In Europe each node may transmit 1 % of any hour on the flock layer, and 10 % on the backbone. So the mean of all of them says nothing: here is **the worst node, in its worst 60 minutes in a row**.
Two hours from power on. In the second one, 4 times more orders for one drone (one every 2.5 s), twice as many for all (one every 15 s, three copies), and a dead tower.

| | Worst drone, flock | Worst tower, flock | Worst drone, backbone | Worst tower, backbone | Orders to all | Orders to one, first try | p95 |
|---|---|---|---|---|---|---|---|
| 18 drones, normal | 0.47 % | 0.50 % | 0.8 % | 2.2 % | 100 % | 99.2 % | 0.2 s |
| 18 drones, busy, one tower dead | 0.53 % | 1.00 % | 0.8 % | 3.7 % | 100 % | 98.8 % | 1.8 s |
| 60 drones, normal | 0.55 % | 0.58 % | 1.5 % | 3.0 % | 100 % | 99.2 % | 0.3 s |
| 60 drones, busy, one tower dead | 0.59 % | 1.00 % | 1.5 % | 4.4 % | 99.96 % | 98.1 % | 5.4 s |
| 100 drones, normal | 0.63 % | 0.71 % | 2.4 % | 3.8 % | 100 % | 98.6 % | 0.5 s |
| 100 drones, busy, one tower dead | 0.68 % | 1.00 % | 2.4 % | 5.3 % | 99.96 % | 95.3 % | 10.4 s |

* **No node passes the limit.** ARIS counts its own airtime and waits when it has none left: at most 10 % of the hour in one go, and 90 % spread over it.
* **But in a busy hour the towers reach it,** with any size of swarm. There is no margin left, and orders wait: 10 s is a lot for a HOLD.
* An hour that starts now can look worse. A node that has just started may send its first 10 % at once: 2 minutes later that is up to 3.9 % of *those* 2 minutes, and still 0.13 % of an hour. `stats` of `aris-air` gives `hour_pct`, which is the one to compare with the law.

What to do about it: do not send the same order from a tower that is at its limit, keep orders for all for what matters, and ask ARIS for [a reserve for urgent messages](../docs/ARIS-REQUESTS.md).

## How often can a drone say where it is

| Period | 10 drones | 30 | 60 | 100 | Busiest drone |
|---|---|---|---|---|---|
| 1 s | 46.1 % | 45.8 % | 42.7 % | 34.9 % | 0.90-0.90 %, at its limit |
| 2 s | 93.0 % | 91.1 % | 84.1 % | 67.7 % | 0.90-0.92 %, at its limit |
| **3 s** | 99.5 % | 99.1 % | 98.2 % | 96.1 % | 0.68-0.85 % |
| **5 s** | 99.8 % | 99.3 % | 98.8 % | 97.4 % | 0.46-0.63 % |
| 10 s | 99.9 % | 99.5 % | 99.1 % | 98.3 % | 0.30-0.47 % |

Two seconds cannot be sustained, whatever the size of the swarm: the limit is the 1 % of each drone. ARIS stops at 0.9 % and the rest waits.
Three seconds is the least. **Five leaves room** for replies, alerts and HELLOs.
For something smoother on the screen, the server has to draw the drone between two states. It must show the age of the last one.

## Who forwards

100 drones, state every 5 s:

| | States | Orders to one | p50 | Longest silence of a drone |
|---|---|---|---|---|
| **State to all, nobody forwards** | 97 % | 98 % | 17 ms | 20 s |
| State to the best tower, nobody forwards | 90 % | 100 % | 17 ms | 90 s |
| State to the best tower, towers forward | 77 % | 31 % | 18 s | 130 s |
| The same, and Plus and Pro too | 63 % | 31 % | 21 s | 780 s |
| The same, and everybody | 43 % | 43 % | 18 s | 763 s |

The mesh of ARIS is made for few messages. Here each relay pays for the others until its 1 % runs out.
With 30 drones it already happens: 38 % of the orders to one arrive when only the towers forward.

So the swarm does not use the mesh. The program does what is needed, once: see *How each one is sent* in [TRINO.md](../spec/TRINO.md).
The price: a drone out of reach of every tower can receive orders for all through a Plus or a Pro, but **its state does not come back**.

## A Centinela dies

One of the six, the middle one, switched off in the middle of the run:

| | States | Orders to all | First silence, p95 | Longest |
|---|---|---|---|---|
| 30 drones, state to all | 99.0 % | 100 % | 5 s | 10 s |
| 30 drones, state to one tower | 86.2 % | 100 % | 103 s | 129 s |
| 100 drones, state to all | 96.5 % | 99.91 % | 8 s | 20 s |
| 100 drones, state to one tower | 85.7 % | 99.87 % | 109 s | 154 s |

With the state to all, the operator hardly notices. The neighbours were already listening.

## When does a drone think that it is alone

Each tower says BEACON every 10 s. This is the longest that any drone heard **nothing** from any tower, in an hour of simulation:

| 10 drones | 30 | 60 | 100 | 100, with one tower dead |
|---|---|---|---|---|
| 11 s | 20 s | 20 s | 21 s | 40 s |

So Ave waits **30 s** before it counts the link as lost. With all the towers alive it never happened. With one dead it did, and the drone waits where it is and then goes on.

## Only one Centinela has internet

The order enters through one tower, crosses the backbone by LoRa, and the others say it on the flock layer:

| Drones | Orders to all | p50 / p95 | Backbone in use |
|---|---|---|---|
| 10 | 100 % | 180 / 358 ms | 13 % |
| 30 | 100 % | 175 / 375 ms | 19 % |
| 60 | 100 % | 214 / 570 ms | 34 % |
| 100 | 100 % | 0.3 / 1.3 s | 64 % |

**What this does not cover:** the way back. The backbone cannot carry the state of everybody. Calculated: 100 states of some 100 bytes on air take about 17 s of LoRa SF7.
A tower without internet keeps the last state of each drone and sends only alerts and replies over the backbone. The screen must show those drones as *not seen lately*.

At 100 drones the backbone is 59 % full **even without orders**: they are the HELLOs of the 20 Plus and Pro and the 6 towers. It is the first thing that will break.

## How obstructed the port is

30 drones. The exponent says how fast the signal fades: 2.7 open water, 3 a normal port, 3.5 among high stacks.

| Exponent | Calculated range at 14 dBm | States, 6 towers | States, 12 towers | Orders to all, 6 | Orders to all, 12 |
|---|---|---|---|---|---|
| 2.7 | 2200 m | 99.4 % | 99.7 % | 100 % | 100 % |
| 3.0 | 1020 m | 99.3 % | 99.6 % | 100 % | 100 % |
| 3.3 | 540 m | 91.9 % | 99.7 % | 99.05 % | 100 % |
| 3.5 | 380 m | 56.8 % | 97.8 % | 84.67 % | 99.89 % |

This is the number that decides how many towers a client needs, and the one that we know least. **Measure it on the site, with two modules, before giving a price.**

## Beyond 100

State every 10 s, table of 240:

| Drones | States | Orders to all | Orders to one | Flock channel | Backbone |
|---|---|---|---|---|---|
| 100 | 98.4 % | 100 % | 98.1 % | 39 % | 52 % |
| 150 | 96.8 % | 99.95 % | 98.3 % | 61 % | 91 % |
| 200 | 94.2 % | 99.23 % | 95.6 % | 80 % | 99 % |

**With one channel, the architecture as it is does not hold more than about 150 drones in one place.** Orders still arrive at 200, but the backbone is full.

What to change to go further, in this order:

1. Leave the Plus out of the backbone and keep only a few Pro in it. They fill it with HELLOs.
2. Split the port into sectors, each with its own flock network and frequency. The band 868.0-868.6 MHz has room for few: check the rules.
3. Ask ARIS for HELLOs that a node without forwarding can space out.

## What to ask of ARIS and of Pluma

* `ARISR_MAX_PEERS` of 128 in the module. Today it is 64 in the F411 and 24 in the F103. Each node takes 80 bytes of RAM.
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
```

All the numbers of each table end up in `build/results.json`.
