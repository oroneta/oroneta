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
| Closest true distance | 10.5 m | 9.6 m |
| Pieces of patrol per hour | 1306 | 2164 |

The site is invented, 6 × 4 km, with 2.5 drones for each one in the air. `pnpm stress` repeats it. The server refuses more than 100: nobody has tried.

**What HOME costs.** Real ARIS code, the same engine with and without it. `Order to yes`: from the first message to the answer of the drone.

| Drones | Flock layer, sum of all | Backbone, sum of all | Busiest Centinela | Order to yes, median |
|---|---|---|---|---|
| 18, without HOME | 4.6 % | 10.1 % | 0.13 % | 0.6 s |
| 18, with HOME | 4.9 % | 10.8 % | 0.15 % | 1.2 s |
| 60, without | 14.1 % | 34.2 % | 0.25 % | 0.6 s |
| 60, with | 14.9 % | 36.0 % | 0.38 % | 1.2 s |
| 100, without | 51.9 % | 99.9 % | 0.22 % | 0.6 s |
| 100, with | 53.2 % | 99.9 % | 0.25 % | 1.2 s |

With 100 drones the backbone is full, with HOME or without it. The slowest 5 % of the orders then take from 3 to 7 s.

**The port has 18 drones: the quays all the time, both perimeters every 20 minutes and the high watch every 30.**
Continuous watch on all four is an option, with 23 to 27 drones.
If the four were continuous: time with a drone on its line and in contact, lowest of 3 runs of 8 quiet hours. Calculated flight and charge times, nothing measured:

| Fleet | North | South | Quays | High watch |
|---|---|---|---|---|
| 18 drones, 20 C | 56 % | 69 % | 98 % | 79 % |
| 18 drones, 35 C | 46 % | 44 % | 96 % | 54 % |
| 23 drones, 20 C: 4 Plus and 1 Pro more | 98 % | 98 % | 99 % | 95 % |
| 27 drones, 35 C: 7 Plus and 2 Pro more | 98 % | 97 % | 99 % | 98 % |

23 and 27 are the smallest fleets found, not proven to be the smallest. They leave no spare drone for repairs, nor for the daily charge that balances the cells (the hour at full voltage is not simulated).

**What 18 drones keep of that plan.** Six runs of 8 hours for each line. In turns: an intruder, a fire, a Centinela down. A person decides 2 minutes after the proposal. Simulated, nothing measured:

| Incidents | Quays covered, worst run | Longest gap | North rounds kept | South | High watch |
|---|---|---|---|---|---|
| none, 20 C | 99.8 % | 0.4 min | 100 % | 100 % | 100 % |
| none, 35 C | 99.4 % | 1.9 min | 100 % | 99.3 % | 96.8 % |
| every 60 min, 20 C | 99.2 % | 1.8 min | 99.3 % | 97.9 % | 100 % |
| every 60 min, 35 C | 97.2 % | 4.4 min | 92.3 % | 85.0 % | 90.2 % |
| every 30 min, 20 C | 98.2 % | 2.1 min | 98.6 % | 98.6 % | 100 % |
| every 30 min, 35 C | 96.0 % | 6.6 min | 88.9 % | 65.7 % | 71.6 % |
| every 11 min, 20 C | 91.7 % | 6.4 min | 68.7 % | 71.3 % | 64.4 % |
| every 11 min, 35 C | 77.4 % | 14.2 min | 50.0 % | 44.3 % | 30.8 % |

The fishing dock and the warehouse kept every round in all of them.

**With 30 days of 8 hours**, one incident every 30 minutes, measured on 25 December 2026 after the change to two radios:

| | Quays, mean | Quays, worst day | Days under 95 % | Longest gap | Rounds kept, mean of the worst patrol | Worst day of one patrol |
|---|---|---|---|---|---|---|
| 20 C | 99.0 % | 97.9 % | 0 | 2.1 min | 97.2 % | 87.5 % |
| 35 C | 95.4 % | 92.0 % | 12 | 12.6 min | 52.2 % | 41.7 % |

Six runs were too few for 35 C: the 96.0 % above was luck.

**The figure to promise, up to 20 C and one incident every 30 minutes:** the quays 97 % of each day, and 95 % of the rounds as the mean of a month. At 35 C promise only the quays: 90 % of each day, 95 % as a mean. Who needs the rounds in that heat needs more drones: 27 kept continuous watch in quiet hours, but they were not measured with incidents.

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
