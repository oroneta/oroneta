# Oroneta demo

The panel of Mirador with a simulated port, running wholly in the visitor's browser. No sign-in, no server, nothing kept and nothing sent anywhere.

| Part | Where it comes from |
|---|---|
| Every screen, the map, the 360 view, the styles | `packages/ui`, the same as Mirador |
| What only the demo has | `src/App.tsx` puts it in the places that `packages/ui/src/panel/host.ts` offers: the mark, the welcome, "Try it", "One order, byte by byte" and "Discover" |
| The way to the engine | `src/client.ts` gives `setTransport` a worker where Mirador has a server. `src/engine/host.ts` answers the same paths |
| Example people | `src/engine/visitor.ts` |
| The radio | `radio/src` and the C code of [ARIS](https://github.com/aris-radio), compiled to WebAssembly, in a worker of its own |
| The engine | `@oroneta/server/engine`, the same code as the server, in another worker |
| Pictures | Smaller copies of `docs/images/product`, listed in `src/sections/Pictures.tsx`. The photographs of the sign-in are not used here |
| 3D models | `hardware/`, copied by `scripts/models.mjs` when building |
| Figures of the drones | `spec/fleet.json`: calculated, and the same ones that the simulator flies with |

Waves, flight, weather and port are simulated, and the page says so in its header.

`data-keep="nothing"` in `index.html` makes the panel keep its settings in memory only, so a reload starts from zero.

## Run it

From the root of the repository:

```sh
pnpm install
pnpm --filter ./apps/live dev          # http://127.0.0.1:5175
```

## Build and check

```sh
pnpm --filter ./apps/live build         # writes dist/, the root of the site, which works from any folder of any web server
pnpm --filter ./apps/live preview       # shows dist/ on http://127.0.0.1:5175
pnpm --filter ./apps/live test          # engine and radio together, in Node
pnpm --filter ./apps/live test:browser  # every scenario in the built page, in Chrome without a window
```

`SHOTS=/some/folder` in front of the last one also saves pictures. It takes about five minutes.

## The radio file

`public/aris-air.wasm` is kept in the repository, so that nobody needs a C compiler to build the page.
Build it again after changing `radio/src`, `wasm/` or the version of ARIS: `ZIG=/path/to/zig pnpm --filter ./apps/live wasm`.
It is GPL-2.0-or-later. It stays in its own worker, and its licence and sources are published next to it. Keep it that way.
`build.sh` writes the commit of ARIS in `wasm/ARIS-COMMIT`. Put the same one in `PUBLIC.md`: the licence asks for the exact sources.

## A new Pluma model

`scripts/models.mjs` leaves Pluma out until a person has looked at both sides of the new model and written its hash there.
It may not show the symbol of ARIS Radio, nor the seal of the ARIS Alliance before it has been verified (`brand/README.md`, "ARIS marking").

## Publish

`tools/publish-live.sh` tests and builds the page, adds the documentation in `docs/`, and pushes only the result to the branch `gh-pages`, which GitHub Pages serves at <https://oroneta.github.io/oroneta/>.
