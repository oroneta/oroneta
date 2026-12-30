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
| [`charge`](charge) | The board in the drone that joins its battery to the feet | C99 |
| [`nest`](nest) | The controller of a Nest: finds the drone on its strips and charges it | C99, no dynamic memory |
| [`nest/port/esp32s3`](nest/port/esp32s3) | The same, on its board | C, ESP-IDF 5.0 |
| [`nest/port/stm32g031`](nest/port/stm32g031) | The shell of a Nest on a post, on its [own board](../hardware/boards/nest-shell/README.md) | C99, 4.7 KB |
| [`centinela`](centinela) | The bridge between the server and the radio of a tower | Python 3.9, nothing to install |

```bash
make            # build/ave and build/nest for this computer
make test       # everything, with the address and undefined behaviour sanitizers. Six parts at once: JOBS=1 to read them in order
make shell-board    # the program of the shell board. Needs arm-none-eabi-gcc
make nest-server    # the program of the Nest, with a pretend deck, against the real server. Needs node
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
| Battery at what the way back needs, plus the reserve: 25 %, or 30 % if its charge board said that it is under 5 C | Returns |
| Goes out of the fence, or into a no-fly zone | Returns |
| A pilot takes the sticks | Ave leaves the drone alone. It refuses orders with result 6 until the flight mode is back to one of its own. It tells the server at once, with [`pilot`](../spec/TRINO.md#state-aris-data) in its state |
| Its cells reach 43 C (`hot_cells_c` 40, only the Nano and the Micro) | Returns |
| 45 s on the ground (`rest_s`, only the Micro) | Switches off camera, video and GNSS. The radio of the orders stays on. An order to fly wakes it up: it answers 7, with the seconds to wait |
| The camera sees something | Sends an ALERT. It **never** changes the flight |

### What it refuses

| Case | Answer |
|---|---|
| An order from an address that is not in its list of towers and repeaters | None |
| A leg of GO, ROUTE or ORBIT that leaves the fence or touches a no-fly zone | 4 |
| LOOK outside the fence, or into a no-fly zone | 4 |
| A place without a way home | 4 |
| Not enough battery to go and to come back **by the real way** | 5 |
| To take off with the cells over 40 C, until they are at 38 C, or when nobody can read them (`hot_cells_c`) | 5 |
| An order with a [reserved way home](../spec/HOME.md) that has not arrived whole | 9 |
| A reserved way that does not begin here, does not end in its nest, or is not that of the flight | 4 |

The no-fly zones and the list are part of the [configuration](ave/drone.example.conf). The drone says the version of its zones in its nest, so the server can see an old one.

### How it lands on its nest

For a drone with the infrared sensor that looks down (`nest_target`, Nano, Micro and Mini). The nest has a [beacon](../hardware/INTERFACES.md#nest-and-feet) of five points.

| Step | |
|---|---|
| 1 | Stops 6 m over its nest and turns along the strips, to the end that is nearer to the wind |
| 2 | Waits until it sees the beacon for 1 s. 8 s without it: that was one try |
| 3 | Goes down. Ave passes what the sensor sees to ArduCopter, and ArduCopter centres the drone |
| 4 | Goes up again if it loses the beacon for 0.7 s, or if under 0.35 m it is more than 0.15 m from the centre |
| 5 | Each new try looks from 4 m higher, where it sees more ground |
| 6 | After three tries it lands on the **safe place** and says so. It never lands blind on its nest |

* The pilot, the critical battery and ArduPilot alone do not wait for the beacon.
* If Ave stops, ArduPilot lands where the GNSS says: some metres from the nest are possible.
* **The program that reads the sensor is not written yet.** It gives Ave a line: `target X Y METRES AGE_MS`. It has to throw away the points that do not blink with the beacon.
* Without `nestSensor` in the site, the installer leaves all this off, and the drone lands with its GNSS.

### Open rings

The Nano has rings round its propellers and nothing above them. [`rings.lua`](../tools/provision/rings.lua) runs inside ArduCopter, so it also works when a pilot flies or Ave has stopped. The installer writes it, its limits and its checksum. **Without it, or with another version, ArduPilot does not arm.**

| Case | It does |
|---|---|
| A push of more than 30 m/s2 that does not come from the propellers: about 0.5 m/s against a wall | Motors off at once. The drone falls |
| It leans more than 40 degrees for 0.1 s. ArduPilot may lean it 20 at most | Motors off |
| After either of them | The motors stay off until a person looks at it and restarts it. Ave asks again while it takes off, and is refused |
| Its sensor does not see the ground at 6 cm or less, it leans, or it trembles: somebody holds it | No motors |
| Less than 10 s on the floor, still | No motors: time to take the hand away |
| Somebody lifts it while the motors turn slowly | Motors off |

* ArduCopter's own crash check stays on. Alone it is not enough: [what it did](SITL.md#open-rings).
* **It does not see a hand.** A hand that comes from above in flight is only noticed when it touches. Keep everybody at arm's length.
* All the limits are assumed. [What only a real flight can prove](SITL.md#open-rings).

### How it moves

* **Up first.** To a place that is higher, it climbs where it is, and then it moves.
* **Stops before it holds.** HOLD in the middle of a leg brakes, and stays where it stops.
* **Home by its reserved way**, if the order brought one. It never takes a short cut: that air may belong to another drone.
* **If not, up first, and home by a way that is allowed.** It climbs to its own height (`home_altitude_m`), over every obstacle and between two heights of the server. Then it goes round the no-fly zones by the shortest way, and comes down over its nest.
* **If Ave stops**, ArduPilot does the same with `RTL_ALT_M`. The installer gives both the same height.
* **The last resort.** Without a position for 6 s, without a way, or after 30 s without coming closer, ArduPilot does it alone. That is why it also needs the fence and the zones: [the parameters](SITL.md#parameters).

### Before a real flight

* It has only flown in a simulator: [what ArduPilot did](SITL.md).
* **Load the fence and the zones in ArduPilot too.** Ave does not do it. They are the barrier for when Ave fails.
* **Load the ArduPilot parameters that `tools/provision` writes for each drone.** With them, if Ave stops, it comes home after 10 s. Its [battery levels](SITL.md#battery-levels) are the last barrier, and are not enough from every place.
* **The [reserved way home](../spec/HOME.md) has only been simulated.** Outside it, when a drone is more than 25 m off its line or when Ave stops, it comes home [at a height of its own](../spec/HOME.md#off-the-reserved-way). That makes a crossing less likely. It does not rule it out.
* Going down is still diagonal.
* The fence cannot cross the 180° meridian.
* Set the clock from GNSS. With a clock more than 5 s slow, a drone only obeys HOLD and RETURN.
* Mount the camera so that its program talks to Ave: [how](#the-camera-program).

### The camera program

A program of its own finds people, boats and fire. It reports to Ave, and **never changes the flight**. If it hangs, everything else goes on.

| Line | From, to | What |
|---|---|---|
| `alert CLASS CONFIDENCE LAT LON SENSOR ERROR_M` | Camera, Ave | Something was seen. Goes by radio as [ALERT](../spec/TRINO.md) |
| `eyes STATE FPS TEMP_C` | Camera, Ave | Every second. `starting`, `ready`, `standby`, `hot` or `fault`. -1 is unknown |
| `pose T_MS LAT LON ALT_M YAW PITCH ROLL ARMED` | Ave, camera | 10 times a second: where the drone is and how it leans, at the time `T_MS` of Ave's clock |

* With `eyes = yes` in its configuration, the drone says in its state if it sees. **3 s of silence, and it says that it does not.** That is also what it says if the program never started.
* No position, or one older than 1 s: no `pose`. An alert in the wrong place is worse than none.
* On a computer: UDP, only on that machine, with `--alerts PORT` and `--pose PORT`. On an ESP32-S3: the same lines, each with its line end, by a serial port of its own, 115200 baud and 3.3 V. **Never by USB**: that port is to configure Ave, and it would also feed it.
* Angles in degrees: yaw from the true north, pitch up and roll to the right are positive. Height above the take-off point.

### If the radio module restarts

It says READY, also when a radio that was missing appears. Ave and the Centinela then ask who it is, and say again what nobody had confirmed. An order can arrive twice, and is obeyed once: it has a number.
A frame cut in half costs at most 0.3 s. Neither of them uses the monitor of the module.

### ArduPilot SITL

`make sitl SITL=/path/to/arducopter` flies Ave against the real ArduCopter, simulated, in a container without network. It downloads nothing: the program is on [firmware.ardupilot.org](https://firmware.ardupilot.org/Copter/). `make sitl-dry` tries the script with the pretend copter, and proves nothing about ArduPilot.
What it tries, what happened and what it needs: **[SITL.md](SITL.md)**.

### ESP32-S3

It **builds** with ESP-IDF 5.0 (270 KB). It has never run on a board.

```bash
cd ave/port/esp32s3 && idf.py -B ../../../build/esp32s3 build
```

**In the Mini, the Plus and the Pro, Ave runs alone on this board**, never on the computer of the cameras. If that computer hangs, gets hot, restarts or has no power, radio, orders and way home go on.

| Port | XIAO ESP32S3 | Goes to |
|---|---|---|
| Radio, 115200 | D0 sends, D1 receives | Pluma or Pluma Duo |
| Autopilot, 921600 | D4 sends, D5 receives | TELEM2 |
| Camera computer, 115200 | D6 sends, D7 receives, 1 k in each wire | A serial port of 3.3 V. Three wires: no power |
| Charge board, 9600 | D8, one wire for both ways, 1 k | [The board on the drone](charge) that joins the battery to the feet. Ave opens it before the motors turn |
| USB | | Only to install. Not connected in flight |

It takes its 5 V from the rail of the autopilot, not from that of the computer. The resistors stop a computer without power from being fed through its pins.
Other pins: `idf.py menuconfig`, menu *Ave*. The configuration goes in by USB: `conf`, the lines of the file, and a line with only a dot. `show` prints it.

## Nest

The agreement is [spec/NEST.md](../spec/NEST.md). **It has never run on a board: there is none yet.**

```
ARIS module ──serial──┐
strip switch board ──SPI──> nest_step(), every millisecond ──> orders, charger, lights, beat
charger ──serial──────┘                 └──text──> server
```

| File | What |
|---|---|
| [`core/nest.c`](nest/core/nest.c) | States, tests, limits, beacon |
| [`core/shell.c`](nest/core/shell.c) | The two halves of the [shell](../spec/NEST.md#the-shell-on-a-post), for its own board. `nest.c` says when |
| [`core/scan.c`](nest/core/scan.c) | Tests the transistors and finds the feet, with 1.2 mA. Through rain, with 43 mA |
| [`core/xy6020.c`](nest/core/xy6020.c) | The charger. Its registers come from documents: nobody has read a real one |
| [`core/text.c`](nest/core/text.c) | [Configuration](nest/nest.example.conf) and messages with the server |
| [`core/line.c`](nest/core/line.c) | The [wire](../spec/NEST.md#the-line-of-the-shell) between the controller and the shell board, both ends |
| [`core/post.c`](nest/core/post.c) | The shell board around `shell.c`: switches, light barriers, motor drivers, battery and the 12 V in a power cut |
| [`port/esp32s3`](nest/port/esp32s3) | The board. One core has only the safety loop, the other the network and the USB |
| [`test`](nest/test) | A pretend deck |

* **The beat comes out of the safety loop**, and no timer or interrupt touches it. If the loop stops, the strip board is dark in 82 ms.
* Without server or network, it charges the same.
* **The pretend deck** solves all the wires every millisecond: gates, transistors, diodes, resistors, water, the charger with its registers, and a drone that stands anywhere with the real program of its [charge board](charge). It breaks one part at a time. It is made by us from the drawings: a real board can still differ.
* **It charges in the rain**, up to 30 mA of leak: [how, and with which water](../spec/NEST.md#rain).
* The network only accepts `wss://`, and checks the name of the server. The dates of its certificate are not checked: the board has no clock.

```bash
idf.py -C nest/port/esp32s3 -B "$PWD/build/nest-esp32s3" -D SDKCONFIG="$PWD/build/nest-esp32s3.sdkconfig" build
```

The configuration goes in by USB, as in Ave: `conf`, the lines, and a line with only a dot. `show` prints it without the token.

## Centinela

```bash
python3 centinela/centinela.py --module /dev/ttyUSB0 --server wss://server.example.com --token-file /etc/oroneta/token
```

The server knows each tower by its token: `ORONETA_CENTINELAS`, in `apps/server`. The messages are at the top of `apps/server/src/gateway.ts`. A tower that has spent its airtime answers so at once, and the server uses another. Without TLS it only connects to this same computer.

| With the server | Without it |
|---|---|
| Passes everything between the server and the radio | Keeps the alerts and answers, up to 5000, and the last state of each drone. They go up when it comes back |
| Says BEACON with *I have internet*, and with *deaf* if no state comes by the flock | Says it without. Sends its alerts over the backbone, in case another tower has a server |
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
