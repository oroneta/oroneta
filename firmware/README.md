# Firmware

What flies and what stands on the pole. All of it is MIT, and none of it links code from ARIS: it talks to the ARIS module by its [public serial interface](https://github.com/aris-radio).

> [!IMPORTANT]
> **Nothing here has flown.** It is tested against ArduCopter **in its simulator**, a pretend ARIS module and the real Oroneta server. It has never run on a real board.

| Folder | What it is | Language |
|---|---|---|
| [`trino`](trino) | The [Trino](../spec/TRINO.md) messages, and the driver of the ARIS module | C99, no dynamic memory |
| [`ave`](ave) | The program on board: obeys, checks the limits, decides when left alone | C99, no dynamic memory |
| [`ave/port/host`](ave/port/host) | Ave on Linux or macOS | C99 |
| [`ave/port/esp32s3`](ave/port/esp32s3) | Ave on an ESP32-S3 | C, ESP-IDF 5.0 |
| [`centinela`](centinela) | The bridge between the server and the radio of a tower | Python 3.9, nothing to install |

```bash
make            # build/ave for this computer
make test       # everything, with the address and undefined behaviour sanitizers
make chain      # server, bridge, Ave and pretend copter together. Needs node
make sitl SITL=/path/to/arducopter    # against the real ArduCopter, simulated
make size       # what it takes in a Cortex-M4. Needs arm-none-eabi-gcc
```

Size in a Cortex-M4, compiled: **28.4 KB of flash and 17 KB of RAM**, without the port.

## Ave

```
ARIS module ──serial──> Ave ──MAVLink──> ArduCopter ──> motors
```

ArduCopter flies. Ave only gives it targets, missions and flight modes. If Ave stops, ArduCopter goes on with its own failsafes.

```bash
build/ave --conf ave/drone.example.conf --aris /dev/ttyUSB0 --mav udp:14551
```

A port is a serial device, `udp:PORT` (only this computer) or `tcp:HOST:PORT`. [The example configuration](ave/drone.example.conf) explains each setting. Without a fence, a tower and numbers that make sense, Ave does not start.

### When it hears no Centinela

| Time | It does |
|---|---|
| 30 s without any authenticated message from a tower | Stops and holds. With `finish_without_link`, it first finishes the lap or the leg |
| 60 s more | Returns to its nest and lands |
| A tower speaks before that | Goes on with what it was doing |

Losing the link **never** makes it land where it is.

### What it does by itself

| Case | It does |
|---|---|
| Battery at what the way back needs, plus the reserve | Returns |
| Goes out of the fence, or into a no-fly zone | Returns |
| A pilot takes the sticks | Ave leaves the drone alone. It refuses orders with result 6 until the flight mode is back to one of its own |
| The camera sees something | Sends an ALERT. It **never** changes the flight |

### What it refuses

| Case | Answer |
|---|---|
| An order from an address that is not in its list of towers and repeaters | None |
| A leg of GO, ROUTE or ORBIT that leaves the fence or touches a no-fly zone | 4 |
| LOOK outside the fence, or into a no-fly zone | 4 |
| A place without a way home | 4 |
| Not enough battery to go and to come back **by the real way** | 5 |
| An order with a [reserved way home](../spec/HOME.md) that has not arrived whole | 9 |
| A reserved way that does not begin here, does not end in its nest, or is not that of the flight | 4 |

The no-fly zones and the list are part of the [configuration](ave/drone.example.conf). The drone says the version of its zones in its nest, so the server can see an old one.

### How it moves

* **Up first.** To a place that is higher, it climbs where it is, and then it moves.
* **Stops before it holds.** HOLD in the middle of a leg brakes, and stays where it stops.
* **Home by its reserved way**, if the order brought one. It never takes a short cut: that air may belong to another drone.
* **If not, up first, and home by a way that is allowed.** It climbs to its own height (`home_altitude_m`), over every obstacle and between two heights of the server. Then it goes round the no-fly zones by the shortest way, and comes down over its nest.
* **If Ave stops**, ArduPilot does the same with `RTL_ALT_M`. The installer gives both the same height.
* **The last resort.** Without a position, without a way, or after 30 s without coming closer, ArduPilot does it alone. That is why it also needs the fence and the zones: [the parameters](SITL.md#parameters).

### Before a real flight

* It has only flown in a simulator: [what ArduPilot did](SITL.md).
* **Load the fence and the zones in ArduPilot too.** Ave does not do it. They are the barrier for when Ave fails.
* **Set the battery alarm of ArduPilot** at what it takes to come home from the furthest place. If Ave stops in flight, the drone holds until that alarm.
* **The [reserved way home](../spec/HOME.md) has only been simulated.** Outside it, when a drone is more than 25 m off its line or when Ave stops, it comes home [at a height of its own](../spec/HOME.md#off-the-reserved-way). That makes a crossing less likely. It does not rule it out.
* Going down is still diagonal.
* The fence cannot cross the 180° meridian.
* Set the clock from GNSS. With a clock more than 5 s slow, a drone only obeys HOLD and RETURN.
* Mount the camera so that its program talks to Ave by `--alerts PORT`: one line for each alert, in UDP, only from the same computer.

### ArduPilot SITL

`make sitl SITL=/path/to/arducopter` flies Ave against the real ArduCopter, simulated, in a container without network. It downloads nothing: the program is on [firmware.ardupilot.org](https://firmware.ardupilot.org/Copter/). `make sitl-dry` tries the script with the pretend copter, and proves nothing about ArduPilot.
What it tries, what happened and what it needs: **[SITL.md](SITL.md)**.

### ESP32-S3

It **builds** with ESP-IDF 5.0 (247 KB). It has never run on a board.

```bash
cd ave/port/esp32s3 && idf.py -B ../../../build/esp32s3 build
```

The pins are in `idf.py menuconfig`, menu *Ave*. The configuration goes in by USB: `conf`, the lines of the file, and a line with only a dot. `show` prints it.

## Centinela

```bash
python3 centinela/centinela.py --module /dev/ttyUSB0 --server wss://server.example.com --token-file /etc/oroneta/token
```

The server knows each tower by its token: `ORONETA_CENTINELAS`, in `apps/server`. The messages are at the top of `apps/server/src/gateway.ts`. A tower that has spent its airtime answers so at once, and the server uses another. Without TLS it only connects to this same computer.

| With the server | Without it |
|---|---|
| Passes everything between the server and the radio | Keeps the alerts and answers, up to 5000, and the last state of each drone. They go up when it comes back |
| Says BEACON with *I have internet* | Says it without. Sends its alerts over the backbone, in case another tower has a server |
| Does not repeat orders from the backbone | Repeats them on the flock layer |
| | After 30 s without any tower connected, keeps the patrols going |

**Its own camera.** With `--alerts-port PORT --short-id ID`, a tower takes the same lines as Ave and sends them to the server, or over the backbone if it has none.

**Patrols without the server.** The server leaves them prepared. When a drone finishes its lap and waits with battery, the tower orders another one. If not, the drone comes home, and when it has landed the one with the most battery leaves.
Only the tower with the lowest ARIS address does it. If it does not know where the drone of a patrol is, it sends **nobody**: better a patrol less than two drones on the same route.

It does not measure yet: `snr` and `ms` go up as 0, because the serial interface does not give them. `dutyPct` is calculated from what it sent, without HELLOs nor acknowledgements.

## What is missing for production

* The range of message types `0xFF10`-`0xFF14` is the one of ARIS for experiments. It has to be changed for a block of our own.
* All the nodes of a network share its key. Whoever opens a lost drone has it: change the key that same day.
* Updating the firmware by air, and signed boot of the ESP32-S3.
