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
| State | **All** (ARIS broadcast). Any Centinela takes it; the server drops the copies | flock, and [backbone if it has two radios](#drones-with-two-radios) |
| ORDER for one drone | That drone, with ARIS acknowledgement, from the Centinela that heard it last | flock, and [backbone if it has two radios](#drones-with-two-radios) |
| ORDER for all or a group | All, 3 copies one second apart, from every Centinela | flock, and backbone |
| REPLY to an order for one | The Centinela that sent the order, with acknowledgement. If it came by a repeater, all, once | the same |
| REPLY to an order for all | All (any Centinela takes it) | flock, or backbone while the flock does not work |
| ALERT | The best Centinela, with acknowledgement. If it does not answer, all, 3 times | flock. With two radios, those 3 go by the backbone |
| ROUTE | That drone, with acknowledgement | flock |
| BEACON | All, from every Centinela | flock every 10 s, backbone every 20 s |

* **No node forwards for others** (`relay` 0 in ARIS, towers included). With 100 drones, forwarding uses up the 1 % that the law allows.
  Instead, a Centinela without internet says again on the flock layer the orders that it hears on the backbone. So does a Plus or a Pro, once, and only those of its own list.
* State every 5 s in flight, never less than 3 s. In the nest, every 30 s.
* A Centinela without airtime left says so, and the server sends the order through another one that hears the drone.
* A Plus or a Pro does not say again an order that is for itself alone.
* ARIS HELLO every 60 s. **The peer table of a module counts each neighbour once for each layer.** With the table of 128 of ARIS, no more than 70 drones in one place, if 11 of each 18 have two radios. [Why](../radio/RESULTS.md#two-radios-in-a-drone).

### Drones with two radios

Mini, Plus and Pro hear both layers. The flock is the first one. **The backbone is for when the flock does not work**, not a second copy of everything.

A drone counts its flock as **bad** if one of these is true:

* It has heard no Centinela on the flock for 25 s.
* The Centinela that it hears best says *deaf* in its BEACON: nobody reaches it on the flock. Ignored in the nest.
* A new order for it alone came by the backbone in the last 60 s. The server only does that if the flock fails.

| Message | Flock works | Flock is bad |
|---|---|---|
| State, flock | Every 5 s | The same: that is how everybody knows that it works again |
| State, backbone | Every 5 min, to prove that this radio is alive | Every 20 s, or 0.7 s for each neighbour on the backbone if that is more. A new mode or order brings it forward, never less than 5 s after the last one |
| ORDER for it | Flock first. If nobody confirms, the other layer, and so on | Backbone first, if the server has not heard it on the flock for 30 s |
| HOLD or RETURN of a person | Both at once | Both at once |
| REPLY | By the layer of the order. If nobody confirms, once by the other | The same |
| ALERT | Flock. If nobody confirms, backbone | Backbone, 3 times |

* **Every copy of an order has the same id.** The drone obeys the first one and answers 3 to the second.
* The server drops the second copy of an alert by drone and alert id.
* The server calls a drone in the air that the flock has not brought for 30 s, with a LOOK that has already expired, every 50 s by the backbone. The drone answers 2 and changes nothing, and it knows that its flock is bad.
* With both layers jammed nothing arrives, and the drone does [what it does without a link](../firmware/README.md).

## State (ARIS Data)

`position`(48) 8 bytes, `altitude`(49) above the take-off point, `speed`(15), `direction`(16), `battery`(4), and private ones:

| Code | Name | Value |
|---|---|---|
| 192 | `mode` | 0 in nest, 1 taking off, 2 en route, 3 holding, 4 observing, 5 returning, 6 landing, 7 no link, 8 fault |
| 193 | `short_id` | 1-65534 |
| 194 | `last_order` | id of the last order accepted, always 4 bytes, unsigned |
| 195 | `no_fly` | version of the no-fly zones on board, 1-65535. Only in the nest (`mode` 0) |
| 196 | `eyes` | the camera program: 0 does not see, 1 sees, 2 sees but slower because it is hot, 3 is not looking (starting or on standby) |
| 197 | `charge` | the charge board, only in the nest: 0 not on the feet, 1 waiting, 2 charging, 3 full, 4 opened by Ave. It does not charge because: 11 battery cold, 12 hot, 13 battery wrong, 14 voltage of the feet wrong, 15 cut-off. Any other value is an error |
| 198 | `charge_pct` | 0-100: how much of the full current the battery takes now. Always together with `charge` |
| 199 | `time` | the low 16 bits of the Unix second when the state was made. Always 2 bytes, unsigned. 0 is a time like any other |
| 200 | `pilot` | 1: a person flies it with a hand controller. Any other value is an error. Nobody flies it: left out |
| 201 | `off_mm` | 0-1000: how far from the middle of its Nest it stands, in mm, by its own landing sensor. Only in the nest. Not known, for example because a person put it there: left out. [The shell](NEST.md#the-shell-on-a-post) does not close without it |

* ARIS Data writes signed numbers in as few bytes as possible. `short_id` 40000 takes 3 bytes, because in 2 it would be negative.
* `last_order` is read as unsigned: keep the low 32 bits.
* A drone without a clock leaves out `time`. Nobody repeats a state, but with two radios the older one can arrive last. So the server compares: `d` = (newest accepted − this) mod 65536. With `d` from 1 to 32767 it drops the content of this one, but it still counts as heard by that radio. Two exceptions, for a clock that jumped:
  * this one agrees with the clock of the server (15 s behind at most, 5 s ahead at most) and the newest did not;
  * nothing was accepted from that drone for 60 s, and this one came by the flock layer, which does not keep messages for minutes.
* A state without `time` is accepted in the order in which it arrives.
* `pilot` is there while the autopilot is in a flight mode that neither Ave nor ArduPilot chooses by itself, such as LOITER. If the pilot chooses GUIDED, AUTO, RTL, SMART_RTL, LAND or BRAKE it is not there: Ave cannot tell them from its own. The drone says it at once when a person takes it, and when they give it back. Meanwhile it refuses orders with 6, and the server lets go of it.
* A drone that does not know where it is leaves out `position`. One that has not accepted any order leaves out `last_order`.
* A drone in its nest that has no no-fly zones on board leaves out `no_fly`. The server compares it with its own version: a drone that is missing it or has another one must not take off until it is loaded again.
* `altitude` can be negative.
* While it waits, charges or is full, a drone in its nest says its state every 10 s: the nest lowers the current if it hears nothing for 30 s.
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

The last one needs a change in ARIS.

## REPLY

version (1), short id (2), order id (4), result (1), data (1).

Result: 0 accepted, 1 finished, 2 expired, 3 repeated, 4 outside limits, 5 not enough battery, 6 not supported, 7 no clock or a slow one, 8 malformed, 9 the route or one of its parts is missing. A reply to an order for all waits a random 0-3 s.

| Result | `data` | Means |
|---|---|---|
| 1, after RETURN | 1 | It could not land on its nest, and landed on the safe place. The nest is empty: somebody has to fetch it |
| 3 | 0-9 | What it answered to the first copy |
| 5 | 0 | Not enough battery, or its cells are too hot, or nobody can read them |
| 7 | 0 | No clock, or a slow one |
| 7 | 1-255 | It was asleep and is waking up. The **same order, with the same id**, is good after so many seconds. Give it a validity of 120 s |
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

version (1), time (4), flags (1). Flags: bit 0, this Centinela has internet. Bit 1, *deaf*: it has heard no state on the flock layer for 30 s.

It says *here I am*. A drone that hears nothing from any Centinela for 30 s has lost its link. Without BEACON it would only notice when the ARIS routes expire, after more than a minute.
A drone without a clock of its own (Nano) takes the time from here. One with GNSS ignores it. A Centinela without a good clock sends time 0.

Examples in hexadecimal to test any program: [`trino-vectors.json`](trino-vectors.json).
