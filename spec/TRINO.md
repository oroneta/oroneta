# Trino v1: Oroneta's messages over ARIS

Trino is not another radio. Its messages are ARIS *typed* messages (OPT 6). Encryption, signature, hops, retries and counters belong to ARIS.
Numbers are big endian. Times are Unix seconds, UTC.

## Types

| Type | Name | Direction |
|---|---|---|
| `0x0001` | State, in standard **ARIS Data** | drone → Centinela |
| `0xFF10` | ORDER | Centinela → drone |
| `0xFF11` | REPLY | drone → Centinela |
| `0xFF12` | ALERT | drone or Centinela → server |
| `0xFF13` | ROUTE | Centinela → drone |
| `0xFF14` | BEACON | Centinela → drones |

`0xFF00`-`0xFFFF` is the ARIS range for experiments and **must not ship in a product**. A block of our own has to be requested first in `manufacturers.json`. The value lives in one constant, `TRINO_BASE`.

## How each one is sent

Chosen with the simulator: [the numbers](../radio/RESULTS.md). Nothing here has been measured on a real radio.

| Message | To | Layer |
|---|---|---|
| State | **All** (ARIS broadcast). Any Centinela takes it; the server drops the copies | flock |
| ORDER for one drone | That drone, with ARIS acknowledgement, from the Centinela that heard it last | flock |
| ORDER for all or a group | All, 3 copies one second apart, from every Centinela | flock, and backbone |
| REPLY to an order for one | The Centinela that sent the order, with acknowledgement | the same |
| REPLY to an order for all | All (any Centinela takes it) | flock |
| ALERT | The best Centinela, with acknowledgement. If it does not answer, all, 3 times | flock |
| ROUTE | That drone, with acknowledgement | flock |
| BEACON | All, from every Centinela, every 10 s | flock |

* **No node forwards for others** (`relay` 0 in ARIS, towers included). With 100 drones, forwarding uses up the 1 % that the law allows.
  Instead, a Centinela without internet says again on the flock layer the orders that it hears on the backbone. So does a Plus or a Pro, once, and only those of its own list.
* State every 5 s in flight, never less than 3 s. In the nest, every 30 s.
* A Centinela without airtime left says so, and the server sends the order through another one that hears the drone.
* ARIS HELLO every 30 s. A module near more than 60 nodes needs a table of 128 peers.

## State (ARIS Data)

`position`(48) 8 bytes, `altitude`(49) above the take-off point, `speed`(15), `direction`(16), `battery`(4), and private ones:

| Code | Name | Value |
|---|---|---|
| 192 | `mode` | 0 in nest, 1 taking off, 2 en route, 3 holding, 4 observing, 5 returning, 6 landing, 7 no link, 8 fault |
| 193 | `short_id` | 1-65534 |
| 194 | `last_order` | id of the last order accepted, always 4 bytes, unsigned |
| 195 | `no_fly` | version of the no-fly zones on board, 1-65535. Only in the nest (`mode` 0) |
| 196 | `eyes` | the camera program: 0 does not see, 1 sees, 2 sees but slower because it is hot, 3 is not looking (starting or on standby) |

* ARIS Data writes signed numbers in as few bytes as possible. `short_id` 40000 takes 3 bytes, because in 2 it would be negative.
* `last_order` is read as unsigned: keep the low 32 bits.
* A drone that does not know where it is leaves out `position`. One that has not accepted any order leaves out `last_order`.
* A drone in its nest that has no no-fly zones on board leaves out `no_fly`. The server compares it with its own version: a drone that is missing it or has another one must not take off until it is loaded again.
* `altitude` can be negative.
* Only a drone with a camera program says `eyes`, and then always: one that never started is a 0. **It is only information.** No order is refused and no flight changes because of it.

## ORDER

| Bytes | Field |
|---|---|
| 1 | version = 1 |
| 1 | operation |
| 4 | order id, unique |
| 4 | issued at |
| 2 | validity in seconds, 1-3600 |
| 1 | addressed to: 0 all, 1 one drone, 2 a group |
| 2 | short id or group; 0 if it is for all |
| n | arguments |

| Op | Name | Arguments |
|---|---|---|
| 1 | GO | lat e7 (4), lon e7 (4), altitude m (2), speed dm/s (2) |
| 2 | HOLD | none |
| 3 | RETURN | none |
| 4 | LAND | none. Only if Ave has a valid zone below; if not, RETURN |
| 5 | ORBIT | lat, lon, altitude (2), radius m (2), turns (1) |
| 6 | ROUTE | route id (2), laps (1) |
| 7 | LOOK | lat, lon |
| 8 | SIGNAL | bit 0 light, bit 1 speaker (1), id of the recorded message (1) |

Latitude and longitude are signed. Altitude, radius and speed are not. Altitude is always above the take-off point.
`speed` 0 is the cruise speed of the model. `turns` or `laps` 0 has no end: until another order, or until the battery forces a return.
The message is exactly as long as the table says. One byte more or less, and it is malformed.

Rules of the receiver, in this order: authenticated, and from somebody who may give orders; known version; it is for me; not repeated (remembers 32 ids); good time, see below; arguments complete, inside the geofence and out of the no-fly zones; enough battery.

| The clock of the drone says | HOLD, RETURN | The rest |
|---|---|---|
| Nothing: it has no clock | Obeyed | 7, no clock |
| `issued` is more than 5 s in the future: the clock is slow | Obeyed | 7, no clock |
| `now` is after `issued + validity` | 2, expired | 2, expired |

To hold and to return are always safe, so a slow clock never blocks them. ARIS already refuses recorded messages.

An order to all is sent 3 times with the same id.

Details that avoid misunderstandings:

* Not authenticated, from somebody who may not give orders, unknown version or not for me: ignored **without a reply**.
* **Who may give orders.** Each drone has a list of ARIS addresses, written when it is commissioned: the Centinelas, and the Plus or Pro whose repeated orders it has to obey. ORDER and ROUTE from any other address are ignored. The time of a BEACON is only taken from a Centinela.
* **No-fly zones.** Up to 16 polygons, good at any height, loaded with their version when the drone is commissioned. The margin is already inside them. Result 4 if a leg of GO, ROUTE or ORBIT touches one, if LOOK points into one, or if there is no way home from the end.
* **Up first.** GO, ORBIT and ROUTE climb over the place where the drone is, and then move.
* **RETURN goes round the no-fly zones.** By its [reserved way](HOME.md), at the height that the drone has. Without one, it first climbs to [a height of its own](HOME.md#off-the-reserved-way).
* An id is remembered as soon as that order is replied to, whatever the result. Exception: 7 (no clock) is not remembered, so another copy is good once there is a good clock.
* Repeated: for a single drone the reply is 3, with the first result in `data`. For all or a group there is no reply. Otherwise the 3 copies to 100 drones would give 300 replies.
* Battery is only checked for GO, ORBIT, ROUTE and LOOK. HOLD, RETURN and LAND are never refused for battery.
* The clock comes from GNSS. The Nano has no GNSS: it takes the time from its nest or from a BEACON, and the start position from its nest.

### What the origin of an order proves

ARIS authenticates the address of the origin, with the key that the whole network shares.

| Attack | Stopped? |
|---|---|
| A radio without the key | Yes, by ARIS |
| A recorded order, sent again | Yes, by the counters of ARIS |
| A drone that somebody controls, with its radio as it was | Yes, by the list: its orders are ignored |
| A repeater of the list that somebody controls | **No.** Its orders are obeyed, inside the fence and out of the zones. List as few as possible |
| Somebody who takes the key out of a lost drone and writes the address of a Centinela | **No**, until the key is changed. That is why a lost drone means a new key the same day |

The last one needs [a change in ARIS](../docs/ARIS-REQUESTS.md#6-an-identity-for-each-node).

## REPLY

version (1), short id (2), order id (4), result (1), data (1).

Result: 0 accepted, 1 finished, 2 expired, 3 repeated, 4 outside limits, 5 not enough battery, 6 not supported, 7 no clock or a slow one, 8 malformed, 9 the route or one of its parts is missing. A reply to an order for all waits a random 0-3 s.
`data` is 0, except: with 3, the first result; with 0, a 1 if LAND was asked for and the drone does RETURN because there is no valid zone below.
An unknown operation gets a 6. An order too short to read its id gets no reply.

## ALERT

version (1), short id (2), alert id (4), class (1), confidence % (1), lat e7 (4), lon e7 (4), time (4), sensor (1), position error m (2). 24 bytes.

Class: 1 person, 2 vehicle, 3 vessel, 4 fire, 5 smoke, 6 intrusion in a zone, 7 object in the water, 8 hot spot, 9 tampering, 10 radio or GNSS interference.
Sensor: 0 camera, 1 thermal, 2 360 camera, 3 radio, 4 other.
Position error: how far from that place it can be, in metres, 0-65534. The error grows with the distance and never means that the place is certain.

**65535 means direction only: the distance is not known.** Then the place is just a point on the line of sight, not where the thing is. The bearing goes from the position of the reporter to that point. If both are the same place, the bearing is not known either.
Nobody draws it as a point, sends a drone to it or decides with it if something is inside a zone.

## ROUTE

version (1), route id (2), part (1), total parts (1), number of points (1), and for each point: lat e7 (4), lon e7 (4), altitude m (2), wait s (1).

From 1 to 12 points per part, and up to 8 parts: 96 points. `part` starts at 0. The route is only good when every part is there.
It always goes to a single drone, with ARIS acknowledgement. It gets no REPLY: the result is known when ROUTE is ordered. A part with another route id or another total starts a new route and drops the unfinished one. The route being flown does not change.

## BEACON

version (1), time (4), flags (1). Flags: bit 0, this Centinela has internet.

It says *here I am*. A drone that hears nothing from any Centinela for 30 s has lost its link. Without BEACON it would only notice when the ARIS routes expire, after more than a minute.
A drone without a clock of its own (Nano) takes the time from here. One with GNSS ignores it. A Centinela without a good clock sends time 0.

Examples in hexadecimal to test any program: [`trino-vectors.json`](trino-vectors.json).
