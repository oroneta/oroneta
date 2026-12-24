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

**The 18 drones do not cover the four continuous patrols of the port.**
Time with a drone on its line and in contact, lowest of 3 runs of 8 quiet hours. Calculated flight and charge times, nothing measured:

| Fleet | North | South | Quays | High watch |
|---|---|---|---|---|
| 18 drones, 20 C | 56 % | 69 % | 98 % | 79 % |
| 18 drones, 35 C | 46 % | 44 % | 96 % | 54 % |
| 23 drones, 20 C: 4 Plus and 1 Pro more | 98 % | 98 % | 99 % | 95 % |
| 27 drones, 35 C: 7 Plus and 2 Pro more | 98 % | 97 % | 99 % | 98 % |

23 and 27 are the smallest fleets found, not proven to be the smallest. They leave no spare drone for repairs, nor for the daily charge that balances the cells (the hour at full voltage is not simulated).

**What 18 drones can keep, at 20 and at 35 C:** the quays all the time (99 % or more), both perimeters every 20 minutes, the high watch every 30, the fishing dock every 20 and the warehouse every 30. No round was missed in 6 runs of 8 quiet hours. A round goes to every point of its line.
With an incident every 11 minutes, patrols lose drones to the checks: that case was measured only with the patrols as they are now.

**What was really kept** is in the snapshot and in each tick, as `patrols`: percent, minutes measured, and since when a line is empty. A drone on its way does not count.

**When a Centinela fails.** Without the site network, it repeats nearby the orders that it hears on the backbone radio.
If it goes down and leaves an area without radio, a Plus or a Pro goes there and repeats. Only single orders fit through a relay. A patrol does not, nor a flight with corners on its way.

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
