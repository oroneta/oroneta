# Hardware

Five drones, one tower and one landing pad. They share a radio and a program. They show one look: dark glass, one violet line of light, and antennas hidden in wing tips, fins and rings.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

| | Nano | Micro | Mini | Plus | Pro |
|---|---|---|---|---|---|
|  | ![](qn020/render/three_quarter.png) | ![](qn035/render/three_quarter.png) | ![](qn060/render/three_quarter.png) | ![](qn100/render/three_quarter.png) | ![](qn210/render/three_quarter.png) |
| Code | [QN020](qn020/README.md) | [QN035](qn035/README.md) | [QN060](qn060/README.md) | [QN100](qn100/README.md) | [QN210](qn210/README.md) |
| Propeller | 2 in | 3.5 in | 6 in | 10 in | 21 in |
| For | Indoors: holds, warehouses, containers | Fast first look between obstacles | Rounds and alarm checks | 360 perimeter patrol | Long watch, zoom and radio link from above |
| Mass | 153 g | 227 g | 990 g | 2924 g | 8416 g |
| Hover, 20 % kept | 8 min | 12 min | 24 min | 26 min | 46 min |
| Wind limit proposed | 3 m/s | 8 m/s | 12 m/s | 12 m/s | 14 m/s |
| ARIS radios | 1 | 1 | 2 | 2 | 2 |
| Sees | camera, tof, optical flow | camera, gnss | camera, thermal, gnss, light | camera360, thermal, gnss rtk, light, speaker | camera360, zoom, thermal, lidar, gnss rtk, light, speaker, parachute |
| Ends the flight without the autopilot | no | no | yes | yes | yes, with parachute |
| Remote identification | place kept | yes | yes | yes | yes |
| Nest | S, indoors | S | S | M | L |
| Parts, one unit | 321 EUR | 469 EUR | 986 EUR | 3000 EUR | 8394 EUR |
| Computer check | PASS | PASS | PASS | PASS | PASS |

Masses, times and prices are calculated or estimated on 2026-12-24. Nothing is measured.

## What is where

| | |
|---|---|
| [CALCULATIONS.md](CALCULATIONS.md) | Mass, thrust, time, wind, arms, tower |
| [INTERFACES.md](INTERFACES.md) | Plugs, sizes, voltages, rules between parts |
| [PRODUCTION.md](PRODUCTION.md) | Gates, tools, stations, tests, serial numbers, keys, ARIS seal |
| `ORDER.md`, in each folder | What to send to a workshop and what to buy |
| [centinela](centinela/README.md) | The tower |
| [nest](nest/README.md) | The landing pad, three sizes, and [its post and shell](nest/post/README.md) |
| [pluma](pluma/README.md) | Our small ARIS radio board |
| `marking` | Artwork of the marking plates for prototypes |
| `common`, `calc` | The scripts |

## Make it again

```bash
python3.12 -m venv .venv
.venv/bin/pip install build123d trimesh manifold3d embreex ezdxf scipy pillow
.venv/bin/python qn060/model.py check    # web model, checks, parts list
.venv/bin/python qn060/model.py all      # also STEP and pictures
.venv/bin/python calc/calc.py --fleet    # calculations, and spec/fleet.json
.venv/bin/python calc/readmes.py         # these pages
```

One product takes from 2 to 10 minutes.

## What is missing

* Boards: Pluma Duo is not designed, and the Halt switch of the Plus has no layout yet. The others are drawn and checked: [state of each one](boards). None has been built.
* Landing on a Nest: beacon and sensor are in the models of Nano, Micro, Mini, Plus and the Nests S and M. The strip switch board, the controller and the shell board are drawn, never built. Nest L still has cones.
* The parachute of the Plus: a pod is drawn as an option, no product is chosen.
* Every measurement.

