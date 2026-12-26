# HOME: the reserved way home

Status: built in the firmware (`firmware/`) and in the server (`apps/server`), and tested together in simulation. Never by a real radio. It adds to [Trino v1](TRINO.md) and changes nothing in it: an order without it is the same as before, byte for byte.

## Why

The server gives each flight its own lines in the air, and a way home from every corner. Two reservations at one height never come close.
Until now, Ave came home by a way of its own. That way may cross another drone that also lost the radio.

| 14 drones of the port lose the radio at the same time, at 31 different moments. Simulated with a simple copter, no wind, no position error | Closest two drones at one height |
|---|---|
| Each one chooses its own way home | 0.2 m |
| Each one follows its reserved way | 16.0 m |

So the reserved way travels to the drone before the flight. Ave does not work it out: the same rule on both sides could choose differently for one centimetre, and nobody would know.

## The message

Type `0xFF15`, Centinela → drone, big endian. 20 + 7 × nodes bytes, 174 at most.

| Bytes | Field |
|---|---|
| 1 | version = 1 |
| 2 | short id of the drone |
| 2 | way id, 1-65535 |
| 2 | CRC of the whole way, the same in every part |
| 1 | part, from 0 |
| 1 | total parts, 1-8 |
| 1 | corners of the flight, 2 or more |
| 1 | corner where the part that repeats begins, or 255 if nothing repeats |
| 1 | nodes in this part, 1-22. Every part has 22, except the last |
| 4, 4 | base latitude and longitude, e7. The same in every part |
| 7 × n | each node: latitude − base (3), longitude − base (3), both signed; next (1) |

* The nodes are counted through all the parts, up to 176.
* The first ones are the **corners** of the flight in order. Corner 0 is where it begins. They include the extra corners of long legs, because the server gives back air there.
* The rest are the turns of the ways home.
* `next` is the node that follows on the way home. 255: this one is the landing place.
* When something repeats, the last corner is the same place as the corner where it begins, and there is at least one leg between them. A flight done once has 255, even if it ends where it began.
* The same place with another `next` is another node.
* CRC-16/CCITT-FALSE of: corners (1), loop (1), base (8), and the 7 bytes of every node in order.

GO, ORBIT and ROUTE may end with 2 more bytes: the **way id**, never 0. That order is only good with that HOME.

## What the drone does

| Situation | What it does |
|---|---|
| HOME not authenticated, from somebody who may not give orders, or for another drone | Ignores it. A Plus or a Pro that repeats says it again, like an ORDER |
| A part with another id, CRC, total, corners, loop or base | Forgets the unfinished one and starts again. **Old and new parts never mix** |
| All the parts, but the CRC is wrong, or a way goes round and never ends | Forgets all of it |
| Order whose way is missing or incomplete | 9. Send the parts again, and the order with a new id |
| The way does not start within 10 m of the drone, does not end within 10 m of its landing place, or a line touches a no-fly zone or leaves the fence | 4 |
| A point of the order is not a corner (2 m), or the corners between two points leave the straight line | 4 |
| Any refused order | The flight and the way that it had do not change |
| Order accepted | Its way is the good one from now on. The old one is forgotten |
| Order without way id | Comes home by its own way, as in Trino v1. **Only for a drone that is alone at its height** |

**Coming home** (RETURN, no link, low battery, no GNSS): along its leg to one of the two corners next to it, the one from where home is closer. Then `next`, `next`, and it lands.
Both corners are reserved, so if both cost the same, either is right. After a HOLD on the way home, it goes on to the same node.

**The radio is lost before the way is complete:**

| Where it is | What happens |
|---|---|
| In its nest | It has no flight. It stays |
| In the air | It never started the new flight. It comes home by the old way. The server keeps the old lines until the drone says that it obeys the new order |

## When it leaves its lines

* A drone more than 25 m from its leg, because a pilot moved it or the wind did, chooses its own way.
* If it does not come 5 m closer in 30 s, or it has no position for 6 s, ArduPilot comes home alone.
* If Ave stops, ArduPilot does not know the reserved lines.

## Off the reserved way

Then the height is all that keeps it away from the others, and from the cranes. So it **first climbs, and then comes home**. If the height that it has already clears every obstacle (`clear_altitude_m`), it stays there: a climb would cross the heights of others for nothing.

| Rule | Port |
|---|---|
| 8 m or more over the highest obstacle | 72 m, so 80 m |
| Halfway between two heights of the server, so nobody travels there | 9 m from each |
| Its highest error stays under the limit of the site | 120 m |
| Neighbours do not have the same one | 87 and 105 m, in turns |

`tools/provision` works it out and gives the same height to Ave (`home_altitude_m`) and to ArduPilot (`RTL_ALT_M`).
A different height for each of the 18 drones would need 324 m. It does not fit.

14 drones, 28 flights, true distance in a pretend flight:

| Off their way | At the height that they have | With their own height |
|---|---|---|
| 1 | 17.2 m | 11.2 m |
| 2 | 17.2 m | 11.2 m |
| All 14 | 9.4 m | **0.7 m** |

With layers 18 m apart, the height that they have keeps the drones further from each other. They climb because of the cranes, which they do not know.

**It is less likely that they meet, not impossible.**

* 9 m is half of the distance that the server keeps. The worst errors of two barometers can take most of it.
* While it climbs, it goes through the heights of others.
* Two drones can share the same height. If many lose their way at once, this does not solve it.
* The choice is deliberate: a crane is always there, another drone almost never.
* The same if Ave stops: ArduPilot does not know the reserved lines. Different heights still keep them apart; at one height nothing does.

## For the server

* Send HOME after the HOLD, if the drone had to stop, and before the ORDER.
* What repeats goes in two orders on one reservation. Each one has its own HOME, cut from the same track.
* ORBIT: radius of 8 m or more. The corners say where the circle begins and in which direction.
* Refuse a flight with more than 176 nodes. The largest one of the port has 72.
* Standby plans for the Centinelas: each drone of `crew` gets `wayId` and `home` (the parts in hexadecimal). `centinela.py` already takes them. That order does one lap, so its loop is 255.
* HOME takes airtime: 1 to 4 parts for each flight. Measure it with `pnpm stress` before using it with 100 drones.

## Vectors

[`home-vectors.json`](home-vectors.json): 120 flights of the port with their HOME, and 1404 places with the way home from each. Also 14 flights that fit in the air together.
`make -C firmware homes` writes it again, from the real reservations of `apps/server`. The places never have two ways that cost the same.
