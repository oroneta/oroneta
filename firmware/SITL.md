# Ave against the real ArduCopter, simulated

ArduPilot SITL is the code of the autopilot with simulated motors, sensors and air. **Nothing here has flown.** It shows that Ave and ArduCopter understand each other, not how a drone of ours flies.

| | |
|---|---|
| Program | ArduCopter **4.7.3**, stable, for Linux x86-64 |
| sha256 | `37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e` |
| Computer | A Mac with Apple silicon, so the processor is emulated. One group at a time. The twelve groups in the night of 25 to 26 December 2026, all with the same build. After it, the state got the fields `time` and `pilot`: `flight` and `link` passed again with that build, the other ten were not repeated |
| Container | `oroneta-sitl`: without network, 1.5 GB of memory at most, read only, removed at the end |
| Clock | All the times are those of the simulator. It went at 0.983 to 0.999 of a real one. Below 0.95 a run does not count, for good or for bad: `link` (0.929) and `zone` (0.850) were flown again for that reason |
| Simulated drone | The `+` quadcopter of ArduPilot, without wind. In `level`, `wind` and `wind-alone`, one with the calculated mass, speed and consumption of the Mini QN060, and 12 m/s of wind |

```bash
make sitl SITL=/path/to/arducopter                                       # every group, about 2 hours, two at a time
python3 ave/test/sitl.py build/ave_san --bin /path/to/arducopter --only zone      # one
```

It downloads nothing. The whole conversation is left in `build/sitl-GROUP.log`.

## What was tried and what ArduPilot did

| Group | What | Result |
|---|---|---|
| flight | Takes off with GO, 100 m away | Arrives, and holds |
| | GO outside the fence | Ave refuses it with 4. Nothing moves |
| | HOLD in flight | It brakes and stays where it stopped |
| | LOOK | ArduCopter accepts the place to look at |
| | ROUTE of 4 points | Uploads the mission and passes less than 6 m from each point |
| | RETURN, without a reserved way | Climbs to 90 m, comes home at 90 m, lands on its nest and disarms |
| link | The towers go silent in a route without end | It holds, and 60 s later it climbs to 90 m and comes home |
| link-often | The link is lost at six moments of a route, between corners and near them | It stops within 6 s each time, also from its full speed, and stays |
| battery | The battery falls in flight, 100 m away | It comes back alone with 73 %, climbs to 90 m and lands with 36 %. The reserve is 25 % |
| zone | GO across a no-fly zone, or into it | Refused with 4 |
| | RETURN with the zone in the middle | Flies 311 m to come home from 244 m, at 90 m. No position inside the zone |
| zone-battery | The same, because the battery falls | It goes round and lands with 20 % or more |
| alone | **Ave is killed behind the zone** | After 10 s without Ave, ArduCopter comes home by itself, without waiting for the battery alarm: it climbs to 90 m and goes round the real zone. It enters the margin, 15 m wide, which ArduPilot does not know |
| level | **A Mini at 733 m, 12 m/s against. Ave is killed, and the return after 10 s is off on purpose**: only the battery alarm is left | The alarm sounds at 23 %. It climbs to 90 m, comes home and lands 0.1 m from its nest with 580 mAh, 12 %. It used 11 % |
| wind | **The normal return: a Mini at 733 m, 12 m/s against,** waits there until its battery says that it is time | It comes back with 42 % and lands with 33 %. The rule is 15 % |
| wind-alone | **The worst that is allowed:** the same, and Ave is killed when it was time to come back | ArduPilot brings it home and it lands with 32 %. The rule is 10 % |
| climb | From 6 m to 40 m with GO, ORBIT and ROUTE | Up first: 0.3 m sideways, at most, before it is at its height |
| reserved | The radio dies after a flight with a [reserved way home](../spec/HOME.md). The straight way home is free, and is not the reserved one | It comes home by the reserved lines, never more than 1.5 m from them, and never higher than 25.6 m on a way at 25 m. The straight way is up to 81 m away |

## Landing on the nest

A Mini comes home and lands on Nest S with the infrared sensor. [How it lands](README.md#how-it-lands-on-its-nest). The sensor is a pretend one, with the figures of the [design](../hardware/INTERFACES.md#landing-beacon-of-the-nest-s): 50 Hz, 40 ms late, 0.3 degrees of noise, up to 1 degree crooked, 78 mm left of the centre, and it sees 50 degrees to each side. The beacon is off for 0.1 s in every second. **None of that is measured.**

The nest needs the drone within **160 mm** of the centre, and turned by **15 degrees** at most.

Flown in the night of 26 December 2026. 30 landings that count for each case.

| Case | Wind, with gusts | GNSS wrong by up to | On the nest | At the first try | Safe place | Furthest from the centre | Turned, at most |
|---|---|---|---|---|---|---|---|
| `land-calm` | 0 | 0 | 30 of 30 | 30 | 0 | 38 mm | 1.1 degrees |
| `land-wind` | 8 m/s | 0 | 30 of 30 | 30 | 0 | 45 mm | 1.8 degrees |
| `land-gnss` | 8 m/s | 1.5 m | 30 of 30 | 30 | 0 | 38 mm | 1.0 degrees |
| `land-worst` | 12 m/s | 2.5 m | 30 of 30 | 29. One went up again once | 0 | 38 mm | 1.0 degrees |
| `land-blind`, flown before: beacon off from the start, or at 2 m | 0 | 0 | None of 2, as it has to be | 0 | 2, after three tries | 10 m away | |

* **All the wind down to the ground** (`SIM_WIND_T` 1). By itself, the simulator leaves a third of it at 6 m. Checked in the drone: it leans about 4.5 degrees at 8 m/s and 7 at 12 m/s, down to the deck.
* **A landing does not count, good or bad, if the computer stopped for more than 0.3 s.** Ave uses a real clock, and takes that for a lost beacon. The rule was written before these flights. The log has all of them.
* **17 did not count**: 5 in `land-calm`, 11 in `land-gnss`, 1 in `land-worst`. The Mac was busy with other work. All 17 also landed on the nest, at 38 mm at most, but 6 of them went up again once. **With them: 137 of 137 on the nest, 130 at the first try, 95 %.** The clock of the simulator went at 0.987 to 0.999 of a real one.
* **The design counts on 96 % at the first try for a Mini in 8 m/s.** Here it was 60 of 60 in the two cases with that wind. That agrees with 96 % and does not prove it: with 60 landings, the true figure can be as low as 95 %.
* The simulator says where the drone is in steps of 11 mm.
* Not tried: the real sensor, the sun and its reflections, rain, a dirty beacon, the wash of the propellers near the deck, the Micro.

```bash
LANDINGS=30 python3 ave/test/sitl.py build/ave_san --bin /path/to/arducopter --only land-calm,land-wind,land-gnss,land-worst --jobs 2
```

## Open rings

The Nano, with [its script](README.md#open-rings) and the parameters that `tools/provision` writes. The simulated drone is the standard one, not a Nano, with GNSS. The test plays the sensor that looks down. 27 December 2026.

| Group | What | ArduCopter alone (`rings-bare`) | With the script |
|---|---|---|---|
| `rings-hit` | A soft push, 0.2 m/s | | Goes on flying |
| | A hard one, 1 m/s in 20 ms, in flight | Goes on flying | Order to stop in 0.05 s. It falls |
| `rings-climb` | The same while Ave takes off | | 0.10 s. Ave orders the motors again, and they stay off |
| `rings-tilt` | A motor fails, 5 m high | **Falls over and does not stop the motors in 40 s**, also on the floor | 0.35 s, at 67 degrees |
| `rings-held` | In a hand, 0.8 m high, with an order to fly | | No motors |
| | Just put down, or trembling at 6 degrees a second | | No motors |
| | Lifted while the motors turn slowly | | Motors off |
| | On the floor, still | | Flies, lands, and can fly again |
| `rings-fly` | 3 m/s with 3 m/s of wind and gusts, braking three times | | It leans 20 degrees at most, and the script does nothing |
| `rings-lost` | The script is not in the card | | It does not arm |

* The crash check of ArduCopter waits for 2 s of tilt without acceleration. A drone that bounces on the floor does not give it that. Its vibration failsafe changes how it flies, and does not stop the motors. It has no check for a person who holds it.
* The times are to the order, not to a propeller that stands still.

**Only a real drone can prove:**

* That the shaking of its own propellers never looks like a touch, and what a real wall gives. 30 m/s2 is assumed. First in a net, on a cord, with the log.
* How long a propeller turns after the order.
* What its sensor says on its feet, over a Nest and over a dark or shiny floor. Under 2 cm it may say nothing: then the drone does not arm.
* That a steady hand trembles more than 2 degrees a second. A hand under the sensor looks like a floor: then only this is left, and the 10 s.
* That the program keeps its pace in the real autopilot, and that its card does not come loose.
* All of it without GNSS.

```bash
python3 ave/test/sitl.py build/ave_san --bin /path/to/arducopter --only rings-fly,rings-held,rings-hit,rings-climb,rings-tilt,rings-bare,rings-lost --jobs 2
```

## What it found, and is now corrected in Ave

| It happened | Now |
|---|---|
| HOLD took the position of that moment. At speed the drone went past, and came back | It brakes with BRAKE and holds where it stops |
| `PLND_CAM_POS_X` and `_Y` did almost nothing here. With the sensor 95 mm from the centre, the drone landed 45 to 89 mm beside it | Ave says where the nest is from the centre of the drone |
| The battery sum believed that landing was quick. ArduCopter waits 5 s over the nest and does the last 10 m at 0.5 m/s. It landed with 0 % | 1.5 m/s to come down, and 20 s more to land |
| The position stopped for 2 s. On the way home, Ave gave up its way for good and left the drone to ArduPilot, which climbed 6 m more. While stopping, it went back to an old place | It waits up to 6 s for the position. It brakes meanwhile, and goes on by its way |

In the first run the simulated battery was also badly set. Both things were corrected, and the check of the test is the same.

## Parameters

They are in [`ave/test/copter.parm`](ave/test/copter.parm). A test reads each one back from ArduCopter 4.7.3 and compares it. Frame, motors and battery are those of the simulator: each real model needs its own.

| Parameter | Value | Why |
|---|---|---|
| `RTL_ALT_M` | 90 here | If Ave stops, it first climbs over the obstacles, and then comes home. [Each drone has its own](../spec/HOME.md#off-the-reserved-way) |
| `RTL_CLIMB_MIN_M` | 6 here, 9 at a site | If it is already higher: half of the distance between two heights of the server |
| `PLND_ENABLED`, `PLND_TYPE` | 1, 1 | Only with the sensor that looks down: Ave says where the nest is |
| `PLND_STRICT` | 0 | Ave decides when to go up again. ArduCopter only centres the drone |
| `PLND_LAG` | 0.05 | Seconds from what the sensor sees to ArduCopter |
| `PLND_CAM_POS_X`, `PLND_CAM_POS_Y` | 0 | Ave corrects the place of the sensor. In this simulator, these two moved the landing about 10 mm when they had to move it 90 |
| `RTL_CONE_SLOPE` | 0 | It always climbs. With the cone, near its nest it would cross at the height of others |
| `FENCE_ENABLE`, `FENCE_TYPE`, `FENCE_ACTION` | 1, 5, 1 | Height and polygons. If it goes out, it returns |
| `FENCE_ALT_MAX` | 120 | The height limit of the site |
| `OA_TYPE` | 2 | Without it, ArduPilot alone comes home straight through a no-fly zone |
| `BATT_FS_LOW_ACT` | 2 | Low battery: RTL |
| `MAV_GCS_SYSID`, `FS_GCS_ENABLE`, `FS_GCS_TIMEOUT` | 1, 1, 10 | If Ave is silent for 10 s, ArduPilot comes home alone |
| `BATT_LOW_MAH` | 150 here | The last barrier. [One for each model](#battery-levels) |
| `BATT_CRT_MAH`, `BATT_FS_CRT_ACT` | 100 here, 1 | It comes down where it is, before it falls |
| `RTL_SPEED_MS` | 10 | How fast ArduPilot comes home alone. One for each model |
| `BATT_CAPACITY`, `BATT_MONITOR` | 5000, 4 | Those of each battery. Without them there is no percentage |
| `DISARM_DELAY` | 20 | Seconds on the ground. Time for the take-off to arrive after arming |
| `FS_THR_ENABLE` | 0 | Only because the simulator has no transmitter. A drone with a pilot: 1 |

The fence and the no-fly zones have to be loaded in ArduPilot too, with any ground station. The test does it with the same messages.
`sitl.parm` only has the calibration of the simulated sensors, without which ArduCopter rightly refuses to arm. No arming check is off.

## Battery levels

ArduPilot's own, for when Ave does nothing. `tools/provision` writes them for each drone. **Calculated, not measured**: from [`fleet.json`](../spec/fleet.json), to climb to its height, come home against the wind limit, and land.

| Model | Low: comes home | Critical: comes down where it is | Low is enough from | Speed home |
|---|---|---|---|---|
| Nano | 23 % | 6 % | 480 m | 5 m/s |
| Micro | 23 % | 11 to 12 % | 190 to 270 m | 10 m/s |
| Mini (QN060) | 23 % | 6 to 7 % | 1850 to 2110 m | 10 m/s |
| Plus | 23 % | 6 % | 2140 to 2240 m | 8 m/s |
| Pro | 23 % | 4 % | 2770 to 2830 m | 6 m/s |

### Three barriers, and what each one leaves

| | When | Lands with |
|---|---|---|
| 1. **The normal return**, by Ave | The battery reaches 25 % plus the way home. Ave counts more than the way costs against the wind limit | 25 % by calculation. The rule is 15 % or more |
| 2. **Ave stops.** The worst that is allowed | ArduPilot comes home after 10 s, with what Ave was keeping | The same, less 10 s. The rule is 10 % or more |
| 3. **Ave stops and ArduPilot does not notice.** The last resort: two failures at once | 23 % | Anything over 0 %. Only from the distances of the table |

* The 4 % of earlier runs was the third case, by design: the test turns the second barrier off. It is not how a drone comes home.
* **Low is 23 %**, under the 25 % that Ave keeps. Higher, and ArduPilot would take a healthy drone off its reserved way. If its sum fails by a little, that happens at the end of the way, next to the nest.
* **So it cannot be enough from every place.** The port is up to 2.3 km across. A Micro would need more than its reserve.
* **Cold:** if the charge board says that the battery is under 5 C, Ave keeps 30 % instead of 25 %. With 20 % left, a Mini lifts 1.9 times its weight at 25 C and 1.09 times at -10 C (calculated). ArduPilot's own levels do not change with the cold.
* `BATT_CAPACITY` is 5 % less than the label, for the age of the battery (assumed).
* **It needs a drone that is strong enough.** The standard one of the simulator, which is slower, was carried away by the same wind and never got home. Measure the top speed of each model before trusting its wind limit.
* Critical can put a drone down on water or near people. It is better than a fall, and it belongs in the risk analysis.
* ArduPilot counts from 100 % when it is switched on. **A drone that starts with a half-empty battery does not know it.** The nest has to charge it before, or tell it.

## Not tried

* Wind, except in `level`, `wind`, `wind-alone`, `rings-fly` and the landings. Gusts. A wrong position, a bad compass, a motor that fails.
* The real weight, speed and consumption of any Oroneta drone.
* A return from below the lowest height, and landing in a place that is not the nest.
* Other versions of ArduCopter. After changing it, all this has to run again.
* Two or more drones at the same time. That was done [with a simple copter](../spec/HOME.md#why).
