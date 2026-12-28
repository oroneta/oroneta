# Mirador

The control screen for an Oroneta site: the map, the drones, the incidents and the radio network.
It talks only to `apps/server`. It loads nothing from the internet.

## Run it

From the root of the repository:

```sh
pnpm install
pnpm --filter ./apps/server start      # the server, on port 4100
pnpm --filter ./apps/mirador dev       # Mirador, on http://127.0.0.1:5174
```

On its first start the server prints where it wrote the demo passwords.
To use another server: `ORONETA_SERVER=http://127.0.0.1:4310 pnpm --filter ./apps/mirador dev`.

## Build and check

```sh
pnpm --filter ./apps/mirador build      # writes dist/, which the server then serves by itself
pnpm --filter ./apps/mirador typecheck
pnpm --filter ./packages/ui test        # the map, the state and the panels live there
```

Every screen is in `packages/ui`, because the public demo (`apps/live`) shows the same ones. A change there reaches both.

## Screens

| Screen | What it is for |
|---|---|
| Operations | The map. Choose a drone, mark a place, read the rehearsal, send the order. Hold needs no rehearsal: one click, or the H key. |
| Incidents | What was detected, by whom, the picture, and your decision with a note. A confirmed one stays open and red until a person closes it with one line of what happened. |
| Fleet | Every drone: battery, health, link. |
| Routes | Draw a round. Once saved, Oroneta flies it on its own. |
| Network | Which towers hear each other, airtime, and whether the site network and the internet are up. |
| Black box | Everything that happened. "Check the chain" proves nobody changed it. |
| Simulator | Causes faults in the simulated port. |

**A decision can be undone for 5 seconds.** It is sent after that, not before. If the page closes, the connection drops or the server does not answer, the panel says that it was not sent, on the incident and in a notice, also when it is opened again.

**A false alarm can be taken back.** The card of a dismissed incident has "Open again", for whoever may decide. The black box keeps who opened it and when. If two people decide different things, the difference stays on the card until it is read.

**The end of a session is said before it comes**, at 15 and at 5 minutes. "Stay signed in" asks for the password, and for the second factor if the account has one. Everything stays where it was. If the session ends, the sign-in says why.

Press `?` for the keyboard shortcuts.

## Good to know

- **Swallows on the map** are the radio hops the server reported, slowed down so they can be followed.
- **Every picture is drawn, not filmed.** It is made from the site plan and always says "Simulated image".
- **"No connection to the server"**: the data goes grey, orders are blocked, and it reconnects by itself.
- Viewers can look at everything but cannot give orders or decide.

## Where things are

| Path | Contents |
|---|---|
| `src/SignIn.tsx`, `src/assets` | The sign-in, its pictures and the one of the calm card. Only Mirador has them |
| `packages/ui/src/panel` | The panel: `Panel.tsx`, and one file per screen. `host.ts` says what the page around it can fill in |
| `packages/ui/src/screens` | The larger parts that the screens are made of |
| `packages/ui/src/map` | The map, drawn on canvas |
| `packages/ui/src/view` | The simulated 360 view (three.js, loaded when first opened) |
| `packages/ui/src/lib` | Logic without a screen, tested in `packages/ui/test`. `api.ts` is the way to the server |
| `packages/ui/src/i18n/en.ts` | Every text. To add a language, copy it and translate |
