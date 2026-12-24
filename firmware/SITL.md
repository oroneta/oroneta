# Ave against the real ArduCopter, simulated

ArduPilot SITL is the code of the autopilot with simulated motors, sensors and air. **Nothing here has flown.** It shows that Ave and ArduCopter understand each other, not how a drone of ours flies.

| | |
|---|---|
| Program | ArduCopter **4.7.3**, stable, for Linux x86-64 |
| sha256 | `37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e` |
| Computer | A Mac with Apple silicon, so the processor is emulated. One group at a time, on 24 December 2026 |
| Container | `oroneta-sitl`: without network, 1.5 GB of memory at most, read only, removed at the end |
| Clock | All the times are those of the simulator. It went at 0.954 to 0.997 of a real one. Below 0.95 a run does not count, for good or for bad |
| Simulated drone | The `+` quadcopter of ArduPilot. No wind |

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
| alone | **Ave is killed behind the zone** | ArduCopter stays where it is, in GUIDED, without moving. When its own battery alarm sounds, it climbs to 90 m, comes home and goes round the real zone. It enters the margin, 15 m wide, which ArduPilot does not know |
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
| `BATT_LOW_MAH` | 150 here | The last barrier if Ave stops. **It must be enough to climb and to come home from the furthest place of the site**, or the drone falls on the way. And less than the reserve of Ave (25 %), or ArduPilot takes a healthy drone off its reserved way |
| `BATT_CAPACITY`, `BATT_MONITOR` | 5000, 4 | Those of each battery. Without them there is no percentage |
| `DISARM_DELAY` | 20 | Seconds on the ground. Time for the take-off to arrive after arming |
| `FS_THR_ENABLE` | 0 | Only because the simulator has no transmitter. A drone with a pilot: 1 |
| `FS_GCS_ENABLE` | 0 | Ave looks after the link, not ArduPilot |

The fence and the no-fly zones have to be loaded in ArduPilot too, with any ground station. The test does it with the same messages.
`sitl.parm` only has the calibration of the simulated sensors, without which ArduCopter rightly refuses to arm. No arming check is off.

## Not tried

* Wind, a wrong position, a bad compass, a motor that fails.
* The real weight, speed and consumption of any Oroneta drone.
* A return from below the lowest height, and landing in a place that is not the nest.
* Other versions of ArduCopter. After changing it, all this has to run again.
* Two or more drones at the same time. That was done [with a simple copter](../spec/HOME.md#why).
