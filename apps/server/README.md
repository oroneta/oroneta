# Server

It shares out the work of the swarm (**Bandada**), simulates the port (**Cielo**) and serves the panel (**Mirador**). It runs at the customer's site.

```bash
pnpm install
make -C radio                          # optional: the real ARIS radio code. Without it, a simple model
pnpm --filter @oroneta/server dev      # http://127.0.0.1:4100
pnpm --filter @oroneta/server test     # half a minute
pnpm --filter @oroneta/server test:long  # 30 simulated hours at the port, and 60 and 100 drones at once
```

The first start makes up the passwords of three demo users and the key of the black box, and writes them in `apps/server/.env`:
`admin@llevant.example`, `operator@llevant.example` and `viewer@llevant.example`. Settings: [`.env.example`](.env.example).

## How it works

```
order -> bytes (Trino) -> Centinela -> radio -> drone checks and obeys -> reply -> panel
```

The server knows only what the radio brings. A drone moves when the bytes arrive, not before.

| File | Does |
|---|---|
| `bandada.ts` | Patrols, handovers, alerts, the limit of drones per pilot, rehearsal |
| `dispatch.ts` | Sends orders, repeats them and closes them with the drone's answer |
| `corridors.ts`, `separation.ts` | Which lines in the air belong to whom, and how far apart they are |
| `airspace.ts` | Paths around no-fly zones and obstacles |
| `cielo.ts`, `ave.ts` | The simulated port and each simulated drone |
| `radio.ts`, `aris.ts` | The air: simple model, or the real ARIS code in another process |
| `gateway.ts` | Real Centinelas instead of the simulator, by WebSocket. The messages are at the top of the file |
| `store.ts`, `second.ts`, `people.ts` | Users, passwords, sessions, the second factor and the black box |
| `engine.ts` | The engine alone, for a browser: `@oroneta/server/engine`. Nothing of Node can be reached from it |
| `node.ts` | What the engine needs from Node: the files of `spec/` and the ARIS process |

**Why two drones do not meet.** A drone flies only on lines reserved for it, like a train on its track.
The reservation has the way there, the work and the way home from every corner. If the radio fails, the drone can still come back without asking.
**The way home travels to the drone before it leaves**, in the message [HOME](../../spec/HOME.md). Every GO, ORBIT and ROUTE names its HOME, and a drone that does not have it whole refuses: it does not take off.
In a change, the new HOME goes first, then the order. The old lines are free only when the drone says that it obeys the new one. If the radio fails in between, the old way is still whole and still reserved.
Lines at one height are 16 m apart; heights are 12 m apart. Both come from the error of the GNSS and the barometer, in [`separation.ts`](src/separation.ts). Those errors are assumed, not measured.
The server sends every corner. The drone flies straight between them and chooses nothing, so it cannot take another way than the reserved one.
To get a new order, a drone in flight stops first. That costs a few seconds, and then nobody has to guess where it is.
An order that is still on the air counts as movement: ARIS repeats a message for seconds and keeps no order between two. Before, a replaced "return" could move a drone after its next lines were chosen. One was 13 m away from them.

| Simulated, one hour | 60 drones in the air | 100 in the air |
|---|---|---|
| Closest true distance | 8.7 m | 8.6 m |
| Pieces of patrol per hour | 1243 | 2069 |

The site is invented, 6 × 4 km, with 2.5 drones for each one in the air. `pnpm stress` repeats it. The server refuses more than 100: nobody has tried.

**What the radio carries.** The port, and invented sites with 60 and 100 drones, for 15 to 30 minutes. ARIS code of the firmware 2.4.2, HELLO every 60 s as the installer sets it. `Order to yes`: from the first message to the answer of the drone.

| Drones | Flock layer, sum of all | Backbone, sum of all | Busiest Centinela | Order to yes, median | Slowest 5 % |
|---|---|---|---|---|---|
| 18 | 4.7 % | 9.9 % | 0.11 % | 1.4 s | 2.8 s |
| 60 | 13.1 % | 35.7 % | 0.40 % | 1.4 s | 1.8 s |
| 100 | 64.4 % | 100 % | 0.29 % | 1.2 s | 2.4 s |

**The radio holds 70 drones in one place, not 100.** At 100 the backbone is full, and 29 % of the messages with a receipt were lost at the first try. Why, and what changes it: [`radio/RESULTS.md`](../../radio/RESULTS.md#where-it-breaks).
HOME, the way home, is about half of the bytes that the server sends. It adds about 0.6 s to each order, and 1 to 2 points to each layer at 60 drones. That was compared with an older ARIS library and HELLO every 30 s.

**The port has 18 drones: the quays all the time, both perimeters every 20 minutes and the high watch every 30.**
Continuous watch on all four is an option, with 24 to 28 drones.
If the four were continuous: time with a drone on its line and in contact, lowest of 10 runs of 8 quiet hours. Calculated flight and charge times, nothing measured:

| Fleet | North | South | Quays | High watch |
|---|---|---|---|---|
| 18 drones, 20 C | 63 % | 75 % | 82 % | 75 % |
| 18 drones, 35 C | 54 % | 69 % | 79 % | 49 % |
| 24 drones, 20 C: 1 Pro, 3 Plus and 2 Mini more | 98 % | 98 % | 99 % | 99 % |
| 28 drones, 35 C: 3 Pro, 4 Plus and 3 Mini more | 96 % | 97 % | 98 % | 99 % |

24 and 28 are the smallest fleets found, not proven to be the smallest, and with the Pro before 25 December. They leave no spare drone for repairs, nor for the daily charge that balances the cells (the hour at full voltage is not simulated).

**What the port keeps of its plan with an incident every 30 minutes.** 30 days of 8 hours for each line. In turns: an intruder, a fire, a Centinela down. A person decides 2 minutes after the proposal. Simulated on 25 December 2026, nothing measured:

| | Quays, mean | Quays, worst day | Days under 95 % | Longest gap | North rounds kept, mean and worst day | South | High watch |
|---|---|---|---|---|---|---|---|
| 18 drones, 20 C | 98.9 % | 97.9 % | 0 | 3.8 min | 98.1 %, 88.0 % | 96.0 %, 84.0 % | 99.2 %, 93.8 % |
| 18 drones, 35 C | 96.6 % | 91.4 % | 2 | 9.0 min | 91.1 %, 75.0 % | 83.4 %, 68.0 % | 84.1 %, 64.7 % |
| 19 drones, 35 C: 1 Mini more at the fishing dock | 99.0 % | 98.1 % | 0 | 2.4 min | 98.1 %, 91.7 % | 96.3 %, 88.5 % | 95.0 %, 81.3 % |

The warehouse and the fishing dock kept every round. With the Pro of 25 December, which charges faster in the heat (65 minutes, before 100).

**The figure to promise, with one incident every 30 minutes or fewer.** Up to 20 C: the quays 97 % of each day, and 95 % of the rounds as the mean of a month. At 35 C, 18 drones keep the quays only 90 % of each day.
**With one Mini more they are 95 % of each day, also at 35 C,** and the rounds of both perimeters 95 % as the mean of a month. That is 972 EUR of parts (`cost_parts_eur`), and a fourth place in the nest at the fishing dock, which is not in that figure. The high watch then loses one round in twenty.
Use a month of days for these figures: with two days it is easy to be lucky.

**Stage 1, the first sale.** [`port-llevant-stage1.json`](../../spec/port-llevant-stage1.json) is the same port with 3 Centinelas, 5 nests, 3 Mini and 2 Plus. The other two Mini of the offer are spares on a shelf. It comes from `node scripts/build-stage1.ts`.

* **Centinelas** at the west gate, the container terminal and the fuel terminal. No place of the fence is more than 760 m from one. The three places of the full port that looked right for this leave 1,000 m.
* **Mini nests** in the middle of each side of the fence: west, north, south. No alarm is more than 740 m from one in a straight line.
* **Plus nests** between them, at the two corners by the gates. A Plus on its round, or in its nest, also goes to an alarm.
* **Two rounds,** each every 30 minutes: the north fence with the container yard, and the south fence. The Plus fly them, and a Mini when no Plus is ready.

Alarms come at random, two of three on the fence and the rest in the yard. One of three is a person, the others are nothing. The drone leaves by itself. If the guard has to accept first, add that time. Nothing here is measured:

| Whole days, 24 hours | Drone over the alarm: median, 9 of 10, worst | In 2 min or less | No drone free | Rounds kept | Hours of rounds a day |
|---|---|---|---|---|---|
| 20 C, an alarm every 30 min, 30 days | 47 s, 79 s, 186 s | 97.3 % | 0 of 1326 | 100 % | 12.8 |
| 35 C, an alarm every 30 min, 30 days | 48 s, 82 s, 275 s | 96.8 % | 1 of 1325 | 99.9 % | 12.9 |
| 20 C, 900 alarms a year, 30 days | 45 s, 77 s, 139 s | 96.1 % | 0 of 76 | 100 % | 12.6 |
| 35 C, 900 alarms a year, 30 days | 47 s, 81 s, 131 s | 97.4 % | 0 of 76 | 100 % | 12.6 |
| Wind of 9.5 m/s, 10 days | 49 s, 84 s, 143 s | 96.4 % | 0 of 412 | 100 % | 13.5 |
| One Centinela down, the worst of the three, 10 days | 48 s, 90 s, 175 s | 96.4 % | 0 of 412 | 99 % | 13.1 |
| One Plus out, the worst of the two, 10 days | 55 s, 123 s, 613 s | 89.1 % | 1 of 412 | 99 % | 13.0 |
| One Mini out, the worst of the three, 10 days | 58 s, 127 s, 858 s | 84.5 % | 6 of 412 | 99 % | 12.9 |
| Only the Plus fly rounds, 10 days | 47 s, 72 s, 133 s | 98.5 % | 0 of 412 | **64 % and 74 %** | 10.1 |

The figures in one line of "the worst" can come from different drones or towers. The last four are at 20 C with an alarm every 30 minutes.
Hours in the air a day with that rate: each Plus 4.9, the Mini of the north and the south 4.6, the Mini of the west 1.3.
Orders answered in 5 s: 99.0 to 99.3 %. The rest took 7 s: they were for a drone on its round, which stops first. With a Centinela down, 92 to 95 %, because the backbone comes second.
**What to change first: put the two spare Mini in the nests,** one more place at the container terminal and one at the fuel terminal. Then 100 % of the alarms had a drone in 2 minutes, the slowest in 106 s, and with one Mini out still 98.8 % (10 days each, 20 C).
The Mini are already in the offer. The two places are new: at most 309 EUR of parts each, the whole [Nest S](../../hardware/nest/s/BOM.csv).
Repeat a line: `guard()` in [`test/guard.ts`](test/guard.ts).

**What was really kept** is in the snapshot and in each tick, as `patrols`: percent, minutes measured, and since when a line is empty. A drone on its way does not count.

**When a patrol cannot be kept,** `patrols` has a `warning` with a text ready to show: which one, since when, and what its drones are doing. The black box has it too.
A round counts as missed after one and a half intervals, the quays after 3 minutes with nobody. The warning stays for an hour after the last miss.

**When a drone does not see.** Ave says in its state if the camera program on board is alive. If it is not, the operator gets a warning and the black box a line.
The drone flies on as before, and nothing it passes counts as watched: not the patrol, not the round, not the map. If it was sent to check an incident, Oroneta does not call it a false alarm.
A drone that says nothing about its cameras counts as one that sees.

**Two radios.** Mini, Plus and Pro have the flock and the backbone. They speak on the flock, and every 5 minutes on the backbone, to show that it works.
If the flock fails, they say their state on the backbone every 20 s and the panel warns: "Flock lost, on the backbone". Steps then have to wait for the next report.
HOLD and RETURN go by both radios at once, with one number, and the drone obeys the first copy. The other orders go by one radio, and by the other if that fails.
A drone may hear the flock without being heard. After 30 s the server calls it by the backbone with an order that is already out of date: it changes nothing in the flight, and the drone goes on by the backbone.

**When a Centinela fails.** Without the site network, it repeats nearby the orders that it hears on the backbone radio.
If it goes down and leaves an area without radio, a Plus or a Pro goes there and repeats. Only single orders fit through a relay. A patrol does not, nor a flight with corners on its way.

**Moving a drone by steps.** `POST /api/drones/:id/step`: forward, back, left, right (5, 10 or 25 m from where the nose points), up, down (5 m), turn (15 or 45 degrees).
A step is an ordinary GO, LOOK or HOLD, with the same checks. One at a time. What does not fit is refused with the reason and the largest size that fits. `GET .../steps` says it before, without sending anything.
Hold and return always pass. `POST .../give-back` ends it, and so do 3 minutes without a step (`stepTimeoutS` in the site file).
In simulation with 18 drones, from the click until it moves, median: 7 s for the first step out of a patrol, because it stops first, and 1 s for the next ones.

**Two devices see it, but with the same kind of sensor.** After 3 minutes Oroneta proposes to confirm, says that it is not sure, and a person decides. Before, the check had no end and used up the charged drones.

**People outside the site** come through a second door, `ORONETA_REMOTE_PORT`, for the proxy of [remote access](../../docs/REMOTE-ACCESS.md). It listens only on 127.0.0.1, and without the setting it is closed.

* The proxy says which device it is, in `X-Oroneta-Remote`. Without that, the door refuses. The usual door refuses anything that comes through a proxy for outside (`X-Oroneta-Remote`, `X-Forwarded-For`, `Forwarded`): a proxy for the site network has to remove those headers.
* Everybody needs a second factor there, also to look: a code from an app (TOTP), used once, or one of 10 recovery codes.
* It is set up and reset only at the site. An administrator resets it with their own password, and the sessions of that person end.
* A session is only for that device. It ends after 30 minutes without use, and after 8 hours.
* 5 tries for each account and device, 10 for each account over all devices, in 15 minutes. The site has its own count. 600 requests a minute for each device.
* Secrets are encrypted in the database with `ORONETA_TOTP_KEY`, which is not in it. If that key is lost, everybody sets up the second factor again.
* Sign-ins, refusals, live views and the end of each session are in the black box, with the address.

The Docker setup does not carry this door.

**People.** An administrator adds them, changes roles and resets passwords, only at the site and with their own password again.

* The new password is for one time: 72 hours, given in person, and nothing works until it is changed. The server sends no email.
* Disabling somebody works from anywhere and at once: sessions, live view, and the drones that they move by steps. Nobody is deleted, because their name is in the black box.
* The site always keeps an administrator who can sign in. One who has not changed the one-time password yet does not count.
* Passwords: 12 characters or more, not a common one. No rules about capitals or signs.
* Everybody changes their own with the old one, and their other sessions end. After that, the passwords in `.env` are no longer the ones in use.

**After a restart** the server still has the incidents without a decision, the orders on their way and the routes.

**An alert that knows only the direction** opens an incident with a bearing and no place. No drone goes until another alert gives the place.

**Same decisions as the firmware.** `test/parity.test.ts` runs one script through the simulated drone and through `firmware/ave`.
It includes the way home: with the same HOME from this server, both stay on the reserved lines. `test/silence.test.ts` turns off every Centinela at once, also in the middle of changes.
Not covered: a drone more than 25 m from its leg, or without Ave, comes home straight, and meeting another one is less likely but possible: [HOME](../../spec/HOME.md), "Off the reserved way". The simulated drone does not do the climb that Ave does there.

**No-fly zones on board.** A drone says which version it carries, and without the right one it does not take off. `pnpm no-fly` prints the lines for its settings.

**Black box.** Each entry carries the hash of the one before, and the last is signed. `GET /api/log/verify` says whether anything changed.
Whoever has both the database and the key can rewrite it: keep a copy somewhere else.

## What is assumed

Climb rates and camera ranges are assumptions. Flight times and wind limits come from `spec/fleet.json`, calculated and not measured. So does the time to charge: fast up to 90 %, slow after that, in the shade with the fan on. In full sun it can be much longer. The port is invented and `spec/port-llevant.json` comes from `pnpm site`.
The limit of 10 drones per pilot assumes an authorisation, and one pilot on duty.
