# Oroneta

Drones and towers that watch large sites together. A Centinela sees first, a drone goes to check, a person decides. Orders travel by ARIS radio, without internet.

![The five drones](docs/images/family.jpg)

**State:** it runs in simulation and the hardware is drawn. Nothing has been built or flown. Details in [docs/status](docs/status).

## Where things are

| Folder | What |
|---|---|
| [`apps/mirador`](apps/mirador) | Control panel |
| [`apps/live`](apps/live) | Public page: <https://oroneta.github.io/live/> |
| [`apps/server`](apps/server) | Server, flock engine and simulator |
| [`packages`](packages) | What the apps share |
| [`firmware`](firmware) | Programs of the drones, the Centinela, the Nest and the charge board |
| [`hardware`](hardware) | Drones, Centinela, Nests and boards |
| [`radio`](radio) | Radio simulator, with the code of ARIS |
| [`vision`](vision) | Detection |
| [`spec`](spec) | The agreements between the parts. **Start with [ARCHITECTURE.md](spec/ARCHITECTURE.md)** |
| [`docs`](docs) | Manual, compliance, regulation, business |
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
