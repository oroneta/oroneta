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
| `shells.ts` | The [shells](../../spec/NEST.md#the-shell-on-a-post) of the Nests on a post, simulated |
| `radio.ts`, `aris.ts` | The air: simple model, or the real ARIS code in another process |
| `gateway.ts` | Real Centinelas instead of the simulator, by WebSocket. The messages are at the top of the file |
| `store.ts`, `second.ts`, `people.ts` | Users, passwords, sessions, the second factor and the black box |
| `engine.ts` | The engine alone, for a browser: `@oroneta/server/engine`. Nothing of Node can be reached from it |
| `node.ts` | What the engine needs from Node: the files of `spec/` and the ARIS process |

**Why two drones do not meet.** A drone flies only on lines reserved for it, like a train on its track.
The reservation has the way there, the work and the way home from every corner. If the radio fails, the drone can still come back without asking.
**The way home travels to the drone before it leaves**, in the message [HOME](../../spec/HOME.md). Every GO, ORBIT and ROUTE names its HOME, and a drone that does not have it whole refuses: it does not take off.
In a change, the new HOME goes first, then the order. The old lines are free only when the drone says that it obeys the new one. If the radio fails in between, the old way is still whole and still reserved.
Lines at one height are 22 m apart; heights are 18 m apart. With the errors of GNSS and barometer added, 10 m are left: [`separation.ts`](src/separation.ts). Those errors are assumed, not measured.
Before 26 December it was 16 and 12 m, and two drones passed at 9.4 m, one over the other. Every close pass was at a crossing of two heights.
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
Continuous watch on all four is an option, with 25 to 28 drones.
If the four were continuous: time with a drone on its line and in contact, lowest of 10 runs of 8 quiet hours. Calculated flight and charge times, nothing measured:

| Fleet | North | South | Quays | High watch |
|---|---|---|---|---|
| 18 drones, 20 C | 63 % | 75 % | 82 % | 75 % |
| 18 drones, 35 C | 54 % | 69 % | 79 % | 49 % |
| 25 drones, 20 C: 1 Pro, 4 Plus and 2 Mini more | 97 % | 96 % | 98 % | 98 % |
| 28 drones, 35 C: 3 Pro, 4 Plus and 3 Mini more | 97 % | 96 % | 98 % | 98 % |

The rows of 25 and 28 were run again on 30 December 2026, with the shells of the Nests. With 24 at 20 C, one of the 10 runs fell to 89 % in the north. Both fleets leave no spare drone for repairs, nor for the daily charge that balances the cells (the hour at full voltage is not simulated).

**What the port keeps of its plan with an incident every 30 minutes.** 30 days of 8 hours for each line. In turns: an intruder, a fire, a Centinela down. A person decides 2 minutes after the proposal. Simulated on 26 December 2026, nothing measured:

| | Quays, mean | Quays, worst day | Days under 95 % | Longest gap | North rounds kept, mean and worst day | South | High watch |
|---|---|---|---|---|---|---|---|
| 18 drones, 20 C | 99.0 % | 97.7 % | 0 | 2.3 min | 98.1 %, 84.0 % | 99.9 %, 95.8 % | 99.6 %, 93.8 % |
| 18 drones, 35 C | 99.0 % | 98.2 % | 0 | 3.2 min | 97.6 %, 91.3 % | 99.9 %, 95.8 % | 98.6 %, 93.8 % |

The warehouse and the fishing dock kept every round. With `spec/fleet.json` of 26 December: the new Pro, Plus, Mini and Micro.

**The figure to promise, with one incident every 30 minutes or fewer, up to 35 C.** The quays 97 % of each day, and 95 % of the rounds as the mean of a month. Not of each day: in 1 of 30 the north kept only 84 %.
**The 19th drone is not needed for the heat, but the limit of the Micro is.** Over 40 C in its cells it does not take off, and it may again at 38 C. With the first rule, 34 C, it never could on a day of 35 C: the quays fell to 77 % on the worst day, and one Mini more only brought them to 87 %. Its temperatures come from [its page](../../hardware/qn035/README.md#heat-what-the-program-must-do): full sun in the air, shade and fan in the nest. Without shade this figure does not hold. The other models have no such limit here.
Use a month of days for these figures: with two days it is easy to be lucky.

**Stage 1, the first sale.** [`port-llevant-stage1.json`](../../spec/port-llevant-stage1.json) is the same port with 3 Centinelas, 5 nests, 5 Mini and 2 Plus. Two of the Mini are spares, ready in the nests of the container terminal and the fuel terminal. It comes from `node scripts/build-stage1.ts`.

* **Centinelas** at the west gate, the container terminal and the fuel terminal. No place of the fence is more than 760 m from one. The three places of the full port that looked right for this leave 1,000 m.
* **Mini nests** in the middle of each side of the fence: west, north, south. No alarm is more than 740 m from one in a straight line.
* **Plus nests** between them, at the two corners by the gates. A Plus on its round, or in its nest, also goes to an alarm.
* **Two rounds,** each every 30 minutes: the north fence with the container yard, and the south fence. The Plus fly them, and a Mini when no Plus is ready.

Alarms come at random, two of three on the fence and the rest in the yard. One of three is a person, the others are nothing. The drone leaves by itself. If the guard has to accept first, add that time. Nothing here is measured:

| Whole days, 24 hours | Drone over the alarm: median, 9 of 10, worst | In 2 min or less | No drone free | Rounds kept | Hours of rounds a day |
|---|---|---|---|---|---|
| 20 C, an alarm every 30 min, 30 days | 44 s, 65 s, 129 s | 99.8 % | 0 of 1326 | 100 % | 12.8 |
| 35 C, an alarm every 30 min, 30 days | 44 s, 65 s, 129 s | 99.8 % | 0 of 1326 | 100 % | 12.8 |
| 900 alarms a year, 20 or 35 C, 30 days | 42 s, 66 s, 74 s | 100 % | 0 of 76 | 100 % | 12.6 |
| Wind of 9.5 m/s, 10 days | 43 s, 66 s, 112 s | 100 % | 0 of 412 | 100 % | 13.5 |
| One Centinela down, the worst of the three, 10 days | 43 s, 63 s, 107 s | 100 % | 0 of 412 | 100 % | 12.8 |
| One Plus out, the worst of the two, 10 days | 46 s, 68 s, 126 s | 99.8 % | 0 of 412 | 100 % | 12.8 |
| One Mini out, the worst of the five, 10 days | 47 s, 70 s, 135 s | 98.5 % | 0 of 412 | 100 % | 12.8 |
| The pilot: 2 Centinelas, 4 Mini and 1 Plus, 10 days | 47 s, 81 s, 133 s | 98.5 % | 0 of 412 | 99.8 % | 12.8 |
| Only the Plus fly rounds, 10 days | 44 s, 68 s, 118 s | 100 % | 0 of 412 | 65 % and 71 % | 8.1 |

28 December 2026: since then the Plus charges at 10 A, 66 minutes from 20 to 90 % instead of 51. Flown again for 10 days each at 20 C, at 35 C, with one Plus out and with only the Plus on the rounds. Only the last one changed: it was 9.8 hours. The others are of 26 December 2026, with `spec/fleet.json` of that day (the new Plus, QN100). Before, with the spares on a shelf and the old Plus: 97.3 % in 2 minutes, 79 s for 9 of 10, and 84.5 % with a Mini out.
At 35 C it is the same as at 20 C: in the calculations the nest keeps Mini and Plus cool enough to charge at full speed.
The figures in one line of "the worst" can come from different drones or towers. The last five are at 20 C with an alarm every 30 minutes.
**With the shells of the Nests** a drone waits until its shell is open. 10 days at 20 C with an alarm every 30 minutes, run on 30 December 2026 with and without them: median 48 s and not 43, 9 of 10 in 68 s and not 63, the worst 123 s and not 116, and 99.8 % in 2 minutes. All rounds kept. The table is from before the shells.
Hours in the air a day with that rate: each Plus 4.7, the first Mini of the north 4.5 and of the south 3.9, the others 0.4 to 0.8.

**Orders answered in 5 s.** The simple radio model is too kind when a Centinela is down, so this is what counts, with the real ARIS code (16 hours each):

| | Simple model | Real ARIS code |
|---|---|---|
| Everything works | 99.7 % | 99.5 % |
| One Centinela down | 99.4 to 99.8 % | 93 % |
| The pilot, with 2 Centinelas | 99.1 % | 87 % |

Nearly all the late ones are drones that leave for a round: they need 4 to 6 messages before they go. Orders to come home go by both radios at once, as HOLD does, and were nearly always in time.
**It is distance.** With a Centinela down, some nests are 960 m or more from the next one. What would help: a fourth Centinela, or giving a nest its next round before the hour. Beginning everything by the backbone does not: tried by the firmware team, and slower.
Repeat a line: `guard()` in [`test/guard.ts`](test/guard.ts).

**What was really kept** is in the snapshot and in each tick, as `patrols`: percent, minutes measured, and since when a line is empty. A drone on its way does not count.

**When a patrol cannot be kept,** `patrols` has a `warning` with a text ready to show: which one, since when, and what its drones are doing. The black box has it too.
A round counts as missed after one and a half intervals, the quays after 3 minutes with nobody. The warning stays for an hour after the last miss.

**When a drone does not see.** Ave says in its state if the camera program on board is alive. If it is not, the operator gets a warning and the black box a line.
The drone flies on as before, and nothing it passes counts as watched: not the patrol, not the round, not the map. If it was sent to check an incident, Oroneta does not call it a false alarm.
A drone that says nothing about its cameras counts as one that sees.

**Two radios.** Mini, Plus and Pro have the flock and the backbone. They speak on the flock, and every 5 minutes on the backbone, to show that it works.
If the flock fails, they say their state on the backbone every 20 s and the panel warns: "Flock lost, on the backbone". Steps then have to wait for the next report.
HOLD and RETURN go by both radios at once, with one number, and the drone obeys the first copy. The other orders go by one radio, and also by the other after 1.5 s without a receipt: ARIS needs up to 8 s to say that a message was lost. At most two such copies in the whole site at a time, or a full backbone would get fuller.
The first radio is the flock. It is the backbone if the flock has not brought the drone for 30 s, or if no working Centinela is within 800 m of it.
A state says when it was made. One that is older than the last does not move the drone back, by whichever radio it comes.
A drone may hear the flock without being heard. After 30 s the server calls it by the backbone with an order that is already out of date: it changes nothing in the flight, and the drone goes on by the backbone.

**When a Centinela fails.** Without the site network, it repeats nearby the orders that it hears on the backbone radio.
If it goes down and leaves an area without radio, a Plus or a Pro goes there and repeats. Only single orders fit through a relay. A patrol does not, nor a flight with corners on its way.

**Where the picture arrives.** Every Centinela and every nest with a cable carries a video module. The 420 m of range are assumed, for both. A nest is low, so its antenna needs a post and a clear view.
An alarm in a place without a picture says so (`noPicture`), and the site lists those parts of the patrols. The drone records there, and its alerts arrive.

| Outdoor patrols without a picture | Centinelas only | With the nests | To close them all |
|---|---|---|---|
| Port, 18 drones | 6.6 km of 19.8 | 1.9 km | 3 modules: beyond the south gate, on the outer south breakwater and at the east end of the quays |
| Stage 1 | 3.9 km of 8.8 | 1.6 km | 4 modules: at the west fence, near the breakwater nest, inside the south gate and on the south breakwater |

Nobody has looked whether those places have power and a network. The modules are 90 EUR each, without antenna, post or cable.

**Moving a drone by steps.** `POST /api/drones/:id/step`: forward, back, left, right (5, 10 or 25 m from where the nose points), up, down (5 m), turn (15 or 45 degrees).
A step is an ordinary GO, LOOK or HOLD, with the same checks. One at a time. What does not fit is refused with the reason and the largest size that fits. `GET .../steps` says it before, without sending anything.
Hold and return always pass. `POST .../give-back` ends it, and so do 3 minutes without a step (`stepTimeoutS` in the site file).
In simulation with 18 drones, from the click until it moves, median: 7 s for the first step out of a patrol, because it stops first, and 1 s for the next ones.
**Taking over at once.** `POST /api/drones/:id/take` stops the drone and makes it yours, also in the middle of a round. It obeyed in 1 s in 6 of 6 runs, stood still after 5 s and did its first step after 7 s.
**With a hand controller** a pilot in sight takes the drone directly, without Oroneta. Its state says so (`pilot`), and the server lets go: no orders, no patrol, and whoever flies within 80 m stops. Tested only in simulation, with a pretend controller.
**When a drone lands beside its nest,** on the `safePlace` of the site file, it does not fly again until its state says that somebody has put it back.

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

**A confirmed incident goes on** until a person closes it: `POST /api/incidents/:id/close` with `note`, one line of what happened. It needs the same right as deciding, and the black box keeps who, when and the line. Confirming does not change what the drones do: the one above stays for its time and returns.

**After a false alarm** alerts of the same kind stay quiet for 10 minutes within 150 m. Another device, or a clearly higher confidence, breaks the silence. Fire and smoke are never silenced: if they are still seen after 2 minutes, a new incident opens. What was kept quiet is written once in the black box. `POST /api/incidents/:id/reopen` opens a dismissed incident again, with the same right as deciding. Clearing the faults of the simulator silences nothing.

**A session never gets longer by itself.** `POST /api/session/renew` with `password`, and `code` where the second factor is used, starts its time again. Both the renewals and the refusals are in the black box.
Before 28 December confirming also closed. In an old database, what was confirmed less than 12 h before the start is open again. The rest stays closed.

**After a restart** the server still has the incidents without a decision, the confirmed ones that nobody has closed, the orders on their way and the routes.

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
