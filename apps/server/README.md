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
| `store.ts` | Users, sessions and the black box |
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

**The figure to promise, up to 20 C and one incident every 30 minutes:** the quays 98 % of the time and 95 % of the rounds. At 35 C promise only the quays, 95 %. Who needs the rounds in that heat needs more drones: 27 kept continuous watch in quiet hours, but they were not measured with incidents.

**What was really kept** is in the snapshot and in each tick, as `patrols`: percent, minutes measured, and since when a line is empty. A drone on its way does not count.

**When a Centinela fails.** Without the site network, it repeats nearby the orders that it hears on the backbone radio.
If it goes down and leaves an area without radio, a Plus or a Pro goes there and repeats. Only single orders fit through a relay. A patrol does not, nor a flight with corners on its way.

**Moving a drone by steps.** `POST /api/drones/:id/step`: forward, back, left, right (5, 10 or 25 m from where the nose points), up, down (5 m), turn (15 or 45 degrees).
A step is an ordinary GO, LOOK or HOLD, with the same checks. One at a time. What does not fit is refused with the reason and the largest size that fits. `GET .../steps` says it before, without sending anything.
Hold and return always pass. `POST .../give-back` ends it, and so do 3 minutes without a step (`stepTimeoutS` in the site file).
In simulation with 18 drones, from the click until it moves, median: 7 s for the first step out of a patrol, because it stops first, and 1 s for the next ones.

**Two devices see it, but with the same kind of sensor.** After 3 minutes Oroneta proposes to confirm, says that it is not sure, and a person decides. Before, the check had no end and used up the charged drones.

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
