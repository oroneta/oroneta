# Hardware

Five drones, one tower and one landing pad. They share a radio, a program and a look: night-blue back, pearl belly, violet throat, and the swallow's forked tail. The tail is not decoration: it holds the antennas away from carbon and motors.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

| | Nano | Mini | Micro | Plus | Pro |
|---|---|---|---|---|---|
|  | ![](qn020/render/three_quarter.png) | ![](qn035/render/three_quarter.png) | ![](qn050/render/three_quarter.png) | ![](qn100/render/three_quarter.png) | ![](qn210/render/three_quarter.png) |
| Code | [QN020](qn020/README.md) | [QN035](qn035/README.md) | [QN050](qn050/README.md) | [QN100](qn100/README.md) | [QN210](qn210/README.md) |
| Propeller | 2 in | 3.5 in | 5 in | 10 in | 21 in |
| For | Indoors: holds, warehouses, containers | Fast first look between obstacles | Rounds and alarm checks | 360 perimeter patrol | Long watch, zoom and radio link from above |
| Mass | 174 g | 243 g | 1053 g | 2572 g | 9160 g |
| Hover, 20 % kept | 6 min | 13 min | 20 min | 25 min | 44 min |
| Wind limit proposed | 3 m/s | 8 m/s | 12 m/s | 12 m/s | 14 m/s |
| ARIS radios | 1 | 1 | 1 | 2 | 2 |
| Sees | camera, tof, optical flow | camera, gnss | camera, thermal, gnss, light | camera360, thermal, gnss rtk, light, speaker | camera360, zoom, thermal, lidar, gnss rtk, light, speaker, parachute |
| Ends the flight without the autopilot | no | no | yes | yes | yes, with parachute |
| Remote identification | place kept | yes | yes | yes | yes |
| Nest | XS | S | S | M | L |
| Parts, one unit | 284 EUR | 394 EUR | 901 EUR | 1924 EUR | 7344 EUR |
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
| [nest](nest/README.md) | The landing pad, four sizes |
| [pluma](pluma/README.md) | Our small ARIS radio board |
| `marking` | Artwork of the marking plates for prototypes |
| `common`, `calc` | The scripts |

## Make it again

```bash
python3.12 -m venv .venv
.venv/bin/pip install build123d trimesh manifold3d embreex ezdxf scipy pillow
.venv/bin/python qn050/model.py check    # web model, checks, parts list
.venv/bin/python qn050/model.py all      # also STEP and pictures
.venv/bin/python calc/calc.py --fleet    # calculations, and spec/fleet.json
.venv/bin/python calc/readmes.py         # these pages
```

One product takes from 2 to 10 minutes.

## What is missing

* Boards: Pluma Duo and the Nest controller are not designed. Halt, its switch and the charge board are being designed in `boards`. None has been built.
* A path for the heat from the battery of the Plus and Pro to the outside. It would shorten the charge in summer.
* A camera that looks down for Mini and Micro, so that they land on their own.
* A parachute for the Plus.
* Every measurement.

