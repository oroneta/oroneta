# Oroneta

Drones and towers that watch large sites together. A Centinela sees first, a drone goes to check, a person decides. Orders travel by ARIS radio, without internet.

![The five drones](docs/images/product/family.jpg)

[**Watch the film**](docs/images/product/trailer.mp4), 67 seconds.

**Try it:** [a whole port in your browser](https://oroneta.github.io/oroneta/). **Read about it:** [the documentation](docs/guide).

Oroneta is in development. The whole system runs in a simulated port, the hardware is designed and checked by computer, and the next step is measuring on real hardware.

## Where things are

| Folder | What |
|---|---|
| [`apps/mirador`](apps/mirador) | Control panel |
| [`apps/live`](apps/live) | The demo: the same panel, without sign-in, on a simulated port in the browser: <https://oroneta.github.io/oroneta/> |
| [`apps/server`](apps/server) | Server, flock engine and simulator |
| [`packages`](packages) | What the apps share |
| [`firmware`](firmware) | Programs of the drones, the Centinela, the Nest and the charge board |
| [`hardware`](hardware) | Drones, Centinela, Nests and boards |
| [`radio`](radio) | Radio simulator, with the code of ARIS |
| [`vision`](vision) | Detection |
| [`spec`](spec) | The agreements between the parts. **Start with [ARCHITECTURE.md](spec/ARCHITECTURE.md)** |
| [`docs`](docs) | [Documentation](docs/guide), manual, compliance and regulation |
| [`tools`](tools) | Installer, remote access and publishing |

## Run it

```bash
pnpm install
pnpm --filter ./apps/mirador build
cd apps/server && node src/main.ts
```

Then open <http://127.0.0.1:4100>. More in [apps/server](apps/server/README.md).

## Test it

```bash
pnpm typecheck
cd apps/server && pnpm test
make -C firmware test
```

## Licences

| Part | Licence |
|---|---|
| [`firmware`](firmware/LICENSE) | MIT |
| [`radio`](radio/LICENSE), and the radio of the demo (`apps/live/wasm`, `aris-air`) | GPL-2.0-or-later, with the library of [ARIS](https://github.com/aris-radio) |
| [`hardware/pluma`](hardware/pluma/LICENSE) | CERN-OHL-S-2.0, derived from the ARIS Nano |
| Typeface Plus Jakarta Display | [OFL](packages/ui/src/fonts/OFL.txt) |
| Everything else, with the names, the logo and the pictures | (c) Oroneta, all rights reserved |

The seal of the ARIS Alliance belongs to the Alliance.
