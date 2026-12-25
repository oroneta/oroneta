# Ave against the real ArduCopter, simulated

ArduPilot SITL is the code of the autopilot with simulated motors, sensors and air. **Nothing here has flown.** It shows that Ave and ArduCopter understand each other, not how a drone of ours flies.

| | |
|---|---|
| Program | ArduCopter **4.7.3**, stable, for Linux x86-64 |
| sha256 | `37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e` |
| Computer | A Mac with Apple silicon, so the processor is emulated. One group at a time. `flight`, `alone`, `level` and `reserved` on 25 December 2026, with the code of today. `link`, `battery`, `zone`, `zone-battery` and `climb` on the 24th, before the camera program and the restart of the radio were added |
| Container | `oroneta-sitl`: without network, 1.5 GB of memory at most, read only, removed at the end |
| Clock | All the times are those of the simulator. It went at 0.954 to 0.998 of a real one. Below 0.95 a run does not count, for good or for bad |
| Simulated drone | The `+` quadcopter of ArduPilot, without wind. In `level`, one with the mass, speed and battery of a Mini, and 12 m/s of wind |

```bash
make sitl SITL=/path/to/arducopter                                       # every group, about 35 minutes, one by one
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
| battery | The battery falls in flight, 100 m away | It comes back alone with 73 %, climbs to 90 m and lands with 36 %. The reserve is 25 % |
| zone | GO across a no-fly zone, or into it | Refused with 4 |
| | RETURN with the zone in the middle | Flies 311 m to come home from 244 m, at 90 m. No position inside the zone |
| zone-battery | The same, because the battery falls | It goes round and lands with 20 % or more |
| alone | **Ave is killed behind the zone** | After 10 s without Ave, ArduCopter comes home by itself, without waiting for the battery alarm: it climbs to 90 m and goes round the real zone. It enters the margin, 15 m wide, which ArduPilot does not know |
| level | **A Mini at 733 m, 12 m/s against. Ave is killed, and the return after 10 s is off on purpose**: only the battery alarm is left | The alarm sounds at 20 %. It climbs to 90 m, comes home and lands 0.1 m from its nest with 200 mAh, 4 %. It used 16 % |
| climb | From 6 m to 40 m with GO, ORBIT and ROUTE | Up first: 0.3 m sideways, at most, before it is at its height |
| reserved | The radio dies after a flight with a [reserved way home](../spec/HOME.md). The straight way home is free, and is not the reserved one | It comes home by the reserved lines, never more than 1.5 m from them, and never higher than 25.6 m on a way at 25 m. The straight way is up to 81 m away |

## What it found, and is now corrected in Ave

| It happened | Now |
|---|---|
| HOLD took the position of that moment. At speed the drone went past, and came back | It brakes with BRAKE and holds where it stops |
| The battery sum believed that landing was quick. ArduCopter waits 5 s over the nest and does the last 10 m at 0.5 m/s. It landed with 0 % | 1.5 m/s to come down, and 20 s more to land |

In the first run the simulated battery was also badly set. Both things were corrected, and the check of the test is the same.

## Parameters

They are in [`ave/test/copter.parm`](ave/test/copter.parm). A test reads each one back from ArduCopter 4.7.3 and compares it. Frame, motors and battery are those of the simulator: each real model needs its own.

| Parameter | Value | Why |
|---|---|---|
| `RTL_ALT_M` | 90 here | If Ave stops, it first climbs over the obstacles, and then comes home. [Each drone has its own](../spec/HOME.md#off-the-reserved-way) |
| `RTL_CLIMB_MIN_M` | 6 | If it is already higher: half of the distance between two heights of the server |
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
| Nano | 20 % | 7 % | 250 m | 5 m/s |
| Micro | 20 % | 10 to 11 % | 170 to 270 m | 10 m/s |
| Mini | 20 % | 7 to 8 % | 750 to 940 m | 10 m/s |
| Plus | 20 % | 6 to 7 % | 1010 to 1190 m | 8 m/s |
| Pro | 20 % | 4 % | 2260 to 2320 m | 6 m/s |

* **Tried in SITL for one, the Mini** (group `level`): 16 % from 733 m, where the calculation says 19 % from 940 m. The simulated Mini has [our calculated figures](ave/test/mini.json), so this checks the sum, not the drone. It passed its critical level in the last metres, when it was already landing.
* **It needs a drone that is strong enough.** The standard one of the simulator, which is slower, was carried away by the same wind and never got home. Measure the top speed of each model before trusting its wind limit.
* **Low is 20 %**, under the 25 % that Ave keeps. Higher, and ArduPilot would take a healthy drone off its reserved way.
* **So it cannot be enough from every place.** The port is up to 2.3 km across. A Micro would need more than its reserve.
* That is why the first barrier is another one: **if Ave stops, ArduPilot comes home after 10 s**, with the battery that Ave was keeping for that. Low only counts if both fail.
* Critical can put a drone down on water or near people. It is better than a fall, and it belongs in the risk analysis.
* ArduPilot counts from 100 % when it is switched on. **A drone that starts with a half-empty battery does not know it.** The nest has to charge it before, or tell it.

## Not tried

* Wind, except in `level`. A wrong position, a bad compass, a motor that fails.
* The real weight, speed and consumption of any Oroneta drone.
* A return from below the lowest height, and landing in a place that is not the nest.
* Other versions of ArduCopter. After changing it, all this has to run again.
* Two or more drones at the same time. That was done [with a simple copter](../spec/HOME.md#why).
