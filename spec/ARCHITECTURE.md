# Architecture (the contract between teams)

Whoever builds a part reads this first. If something here is wrong, fix it here, not in your part.

**Language: English everywhere** — documents, interface, code, comments, file names, errors. Product names stay as they are.

## The idea in one sentence

An operator gives an order in the browser. It travels over the internet to the server at the site and its towers, and from the towers to the drones **by ARIS radio, without internet**.

```
Mirador ──internet──> Server ──site net──> Centinela ──ARIS──> drone ──ARIS──> drone
(browser)          (at the site)           (tower)  <──ARIS──> Centinela
```

## Names

| Name | What it is | Folder |
|---|---|---|
| **QingNiao (QN)** | The drones. The code is the propeller diameter in tenths of an inch: QN020 is 2.0" | `hardware/qn*` |
| **Centinela** | Tower shaped like a street lamp: ARIS radio, 360 camera, internet | `hardware/centinela` |
| **Nest** | Pad where a drone lands and charges. [Its controller](NEST.md) | `hardware/nest` |
| **Pluma** | Our own small radio board, ARIS compatible | `hardware/pluma` |
| **Trino** | Oroneta's messages, carried inside ARIS | `spec/TRINO.md` |
| **Ave** | On-board program: obeys, checks limits, decides when left alone | `firmware/ave` |
| **Bandada** | Swarm engine that shares out the work. Lives in the server | `apps/server` |
| **Mirador** | The control panel in the browser | `apps/mirador` |
| **Cielo** | Simulator: drones, port and radio | `apps/server` and `radio` |

Always say what a name is the first time it appears on a page.

## Two links, because ARIS does not carry video

| | Command link | Video link |
|---|---|---|
| Carries | Orders, position, battery, alerts | Video |
| Radio | ARIS (868/869 MHz in Europe) | A replaceable module. First version: 2.4 GHz Wi-Fi, 100 mW, between drone and Centinela |
| If it fails | The drone applies its link-loss rule | It records on board. The drone keeps flying and alerts still arrive by the command link |

ARIS moves tens of bytes per message, and the law limits how long each node may transmit. No text or screen may say that video travels over ARIS.

**Why not 5 GHz Wi-Fi.** In the EU no 5 GHz Wi-Fi band is allowed at both ends: 5170-5250 MHz admits drones but not equipment fixed to an outdoor mast, and 5470-5725 MHz admits the mast but not drones ([Decision 2022/179, annex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022D0179)). 2.4 GHz is crowded, so before selling we test a licensed band or private 5G. That is why the video radio is a module and not part of the design.

## Where the server runs

**At the customer's site**, on a small computer. Mirador works on the local network. Internet only adds access from outside, so without it the port keeps its panel, its orders and its video. Each Centinela reaches the server by cable or by the site network, and keeps its standing orders if it loses it.

## Two layers of command radio

| | Backbone (network `ORNA`) | Flock (network `ORNB`) |
|---|---|---|
| Who | Centinelas, Mini, Plus and Pro | All drones and Centinelas |
| Radio | LoRa SF7, region `EU869` (869.525 MHz, 10 %) | FSK50, region `EU868` (868.3 MHz, 1 %) |
| For | Reaching far, tower to tower, and the drone when the flock does not work | A lot of traffic in a small place |

In code and data the layer ids are `troncal` (backbone) and `bandada` (flock). Regions are a setting: the product is international, and Europe is the first profile.

Centinelas, Mini, Plus and Pro carry two radios. Nano and Micro carry one, on the flock layer, and never change it in flight. A Plus or a Pro can repeat orders for all where no tower reaches.

**A drone with two radios keeps its link if one layer fails or is jammed.** The flock goes first. The backbone takes orders, states and alerts when the flock does not confirm, and HOLD and RETURN go by both. Rules: [TRINO.md](TRINO.md#drones-with-two-radios). How many drones fit: [RESULTS.md](../radio/RESULTS.md#two-radios-in-a-drone).

## Two computers on board

In the Mini, the Plus and the Pro, **Ave runs on a small board of its own** (ESP32-S3), and the cameras and the AI on another computer.

| | Ave's board | Computer of the cameras |
|---|---|---|
| Does | Radio, orders, limits, way home | Looks, and reports what it sees |
| Connected to | Pluma, autopilot | Cameras, video radio |
| Supply | The rail of the autopilot | A rail of its own |
| Between them | Three wires: a serial port. No power and no USB | The same |

If the computer of the cameras hangs, gets hot, restarts or has no power, **the drone goes on obeying and comes home**. It only says that it does not see. The other way, Ave takes nothing from it but alerts and its state: [the lines](../firmware/README.md#the-camera-program).
In the Nano and the Micro, Ave and a simple camera share one ESP32-S3.

## Safety rules that are not negotiable

1. The autopilot (ArduPilot) stabilises and flies. Ave only gives it missions. **The radio never carries live stick control.**
2. A drone without a link knows what to do: finish or wait as its mission says, return to its nest and land.
3. Every order expires. An expired or repeated order is ignored.
4. Only authenticated messages are obeyed.
5. The AI proposes and a person decides. No drone follows or acts on people by itself. No weapons.
6. The battery kept for the way back cannot be spent on a mission.
7. Geographic limits are checked on board, as well as in the server.
8. Every outdoor drone broadcasts its remote identification with a separate module.
9. Mini, Plus and Pro carry a way to end the flight that does not depend on the autopilot.
10. The server enforces how many drones one pilot may have in the air (`maxDronesPerPilot`, a site setting). The authorisation decides the number.

## Licences

- Code that **links** `lib-protoarisr-c` (GPL-2.0-or-later) is GPL-2.0-or-later: only `radio/`. It is a separate process.
- Drone and Centinela talk to the ARIS module **over a serial port**, from the public specification. They link no GPL code.
- `hardware/pluma` derives from ARIS boards: CERN-OHL-S-2.0.

## ARIS compliance

ARIS published rules for products of third parties. We design to meet all of them from the first unit; [brand/README.md](../brand/README.md) has the marking. The ones that shape the design:

- No unit leaves the factory with a network key shared with others. The site key is loaded when the system is installed.
- The key cannot be read back or shown in full. Counters never repeat, even after a power cut.
- Our messages use our own block of types before anything is sold.
- There is a way to update the firmware, and a public address to report vulnerabilities.
- Power and harmonics are measured on the finished product, with its antenna.

## Working rules

- `~/aris` belongs to another team: **read only**. `~/aris/strategy` is private: do not read or copy it.
- The old repositories in `~/oroneta/*` are not modified. No commits, no pushes.
- Measured is called measured, calculated is called calculated, assumed is called a target. Nothing is certified and nothing has flown.
