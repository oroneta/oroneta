# Centinela

The tower. A lamp post that hears and speaks to the drones by ARIS radio, sees all around, and is joined to the site's network. Its forked tail is the swallow's: an antenna on each tip.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Head](render/head_three_quarter.png)

| | |
|---|---|
| Mast | Steel tube 76.1 x 5 mm, 5 m |
| Radios | ARIS Classic with two radios: backbone and flock |
| Camera | 360 degrees, looking down. The mast hides about 15 degrees |
| Video link | Replaceable module. First version: 2.4 GHz, 100 mW |
| Supply | PoE++, or 24 V. Battery of 256 Wh |
| Mass | 81 kg with the mast |
| Parts, one unit | about 3068 EUR, without the concrete |
| Computer check | PASS |

## Look before you make it

* **An engineer must sign mast and foundation for each site.** Our figures are in [CALCULATIONS.md](../CALCULATIONS.md): a first check with 150 km/h.
* The box is at hand height. It has a lock, but in an open place put it at 3 m.
* The two radios are deaf while the other one sends. See [INTERFACES.md](../INTERFACES.md).
* The arresters protect from near lightning, not from a direct hit. The site's risk study decides if it needs a rod.
* Cameras need signs and a data protection study. See `docs/regulation`.
* **Heat in the box, calculated and not measured**: the computer and the boards give about 28 W. In the shade the air inside is about 11 C warmer than outside; in full sun about 15 C with the sun shield and 27 C without it. At 35 C in the sun that is 50 C with the shield and over 60 C, too much for the battery, without. **Never leave the sun shield out**, and let the computer go to its low power mode over 55 C inside.
* The computer has its own 19 V converter. First look in the data sheet of its carrier: it may take the battery voltage directly.
* The lamp must not dazzle ships or road users: it can be dimmed or left out.

## Metal and printed parts

Cut parts:

* mast_cap: welded: laser-cut 8 mm S235 plate and tube 88.9x4.0 mm, hot-dip galvanised
* base_adapter: welded: 12 mm S235 plate, 8 mm gussets, tube 88.9x4.0 mm, hot-dip galvanised
* spine_plate: aluminium 5083-H111 8 mm, laser or water cut, violet powder coat, bare metal under the antenna nuts
* sun_shield: aluminium 2 mm, night-blue powder coat; keeps sun and stones off the door
* box_bracket: welded from 6 mm S235 strip, galvanised

Files: `dxf/base_gusset_8mm.dxf`, `dxf/base_plate_12mm.dxf`, `dxf/mast_cap_plate_8mm.dxf`, `dxf/spine_plate_8mm.dxf`, `dxf/sun_shield_2mm.dxf`

Hot-dip galvanise the steel after welding, and clear the holes. Powder coat the aluminium.

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `canopy_rear.stl` | 1 | ASA night blue | 188 x 220 x 61 | 96 g | ASA, 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips |
| `canopy_middle.stl` | 1 | ASA night blue | 192 x 242 x 67 | 143 g | ASA, 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips |
| `canopy_front.stl` | 1 | ASA night blue | 195 x 242 x 66 | 132 g | ASA, 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips |
| `logo_inlay.stl` | 1 | ASA white | 190 x 128 x 16 | 5 g | second colour, printed together with the canopy, cut at the joints |
| `belly_rear.stl` | 1 | ASA pearl | 188 x 220 x 40 | 78 g | ASA, 2.4 mm wall |
| `belly_middle.stl` | 1 | ASA pearl | 192 x 242 x 58 | 137 g | ASA, 2.4 mm wall |
| `belly_front.stl` | 1 | ASA violet | 195 x 242 x 58 | 185 g | ASA, 2.4 mm wall |
| `box_badge.stl` | 1 | ASA white | 170 x 114 x 1 | 6 g | ASA white, glued; or white vinyl |
| `board_tray.stl` | 1 | PETG | 132 x 66 x 11 | 35 g | PETG, 3 mm |

The six shell pieces need tree supports inside. Join them with ASA strips of 20 mm and epoxy or MEK. For series, use two moulded pieces.

## Parts to buy

Links and origin: [BOM.csv](BOM.csv).

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| Steel tube EN 10219 S235, 76.1x5.0 mm, 5 m, hot-dip galvanised | 1 | 43850 g | 140 EUR |
| AXIS M4317-PLVE panoramic 360 camera, 6 MP, PoE, IP66, IK10 | 1 | 860 g | 750 EUR |
| 868 MHz fibreglass omni antenna, 3 dBi, N female, about 300 mm, outdoor | 2 | 180 g | 35 EUR |
| 2.4 GHz omni antenna, 5 dBi, N female, outdoor | 2 | 90 g | 18 EUR |
| Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm | 1 | 300 g | 90 EUR |
| Lamp ring, 12 V 10 W warm white, IP67, 226 mm, with diffuser | 1 | 250 g | 35 EUR |
| LMR-400 class coaxial cable, 6 m, N male both ends | 2 | 650 g | 38 EUR |
| Outdoor shielded Cat6 cable, 6 m, for camera and video module | 2 | 300 g | 9 EUR |
| Fibox ARCA 403021 polycarbonate box 400x300x210 mm, IP66, IK10, lockable | 1 | 3200 g | 134 EUR |
| Mounting plate for the box, galvanised steel 2 mm | 1 | 1500 g | 18 EUR |
| NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD | 1 | 125 g | 650 EUR |
| DC converter 12.8 V to 19 V, 45 W, for the computer alone, screwed on the plate | 1 | 60 g | 18 EUR |
| ARIS Classic board with 868 MHz radio | 1 | 45 g | 60 EUR |
| LiFePO4 battery 12.8 V 20 Ah | 1 | 2900 g | 120 EUR |
| DC UPS and charger for 12.8 V LiFePO4, DIN rail, 24 V input | 1 | 450 g | 110 EUR |
| PoE++ splitter | 1 | 350 g | 95 EUR |
| Industrial 5-port PoE+ switch, 12-48 V input with boost, DIN rail | 1 | 450 g | 140 EUR |
| Coaxial gas-tube arrester, N female bulkhead, DC-3 GHz, 90 V | 2 | 110 g | 28 EUR |
| Surge protector for Ethernet with PoE, DIN rail | 1 | 120 g | 45 EUR |
| M20 cable glands IP68 | 1 | 90 g | 14 EUR |
| Stainless band clamps for 76 mm mast, 20 mm wide | 2 | 120 g | 6 EUR |
| Earth lug, 16 mm2 copper lead 6 m, heat-shrink | 1 | 1000 g | 30 EUR |
| DIN rail, fuses, terminals, pigtails, ferrules | 1 | 500 g | 40 EUR |
| Marking plate 72x44x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive | 1 | 4 g | 4 EUR |

## Assembly, in order

1. **On the ground.** Bolt the spine plate to the mast cap, 4 x M10, 40 Nm. Leave bare metal under the bolts.
2. Screw the video antennas (down) and the 868 MHz antennas (up), 5 Nm. Left tip backbone, right tip flock.
3. Put the video module on the plate. Lamp and camera in the lower shell, silicone around the cable holes.
4. Close the shells, 6 x M4x30, 1.0 Nm. Leave two 6 mm holes at the lowest point for water.
5. Put the cap on the mast. Tighten the six M10 set screws in turns, 25 Nm, then the bolt through.
6. Pass two coaxial cables, two network cables and the earth lead inside the mast. Leave a drip loop.
7. Prepare the box on a table: plate, rail, battery, boards. Test it for 24 h.
8. Fix the box with its two saddles and band clamps. Arresters below.
9. Fix the base plate with 4 x M20. An electrician connects the earth **before** the supply.
10. Raise the mast with two people and a tilting base or a crane. Nobody below. Wind under 8 m/s.
11. Turn the head so that the mast hides the least important direction.
12. Load the site key by cable (see [PRODUCTION.md](../PRODUCTION.md)).

## Wiring

| From | To | Note |
|---|---|---|
| PoE++ cable, type 4 | Surge protector, splitter, UPS | 90 W at the source, 71 W here. 51 W for tower and lamp, about 20 W to charge. A 60 W port is not enough |
| UPS 12.8 V | 19 V converter, PoE switch, lamp | One fuse each |
| 19 V converter | Computer (Jetson Orin Nano) | Nothing else on it |
| PoE switch | Camera, video module, site network | Shielded Cat6 |
| Computer | ARIS Classic | USB or serial, 115200 |
| ARIS radio 1 | Arrester, coaxial, left antenna | Backbone, `EU869` |
| ARIS radio 2 | Arrester, coaxial, right antenna | Flock, `EU868` |
| Arresters, box plate, mast, cap | Earth, 16 mm2 | Under 0.1 ohm |

## First power

1. Loads of 50 ohm in place of the antennas.
2. Supply with a limit of 1 A. Check each voltage.
3. Camera and server: picture and time.
4. Measure each antenna with its cable at the box: -14 dB or better. Then connect it.
5. Exchange 1000 messages with a second ARIS board, at 100 m.
6. Cut the supply. It must go on, and warn the server.

## Pictures

![From below](render/head_below.png)

![Box open](render/box_open.png)

![Base](render/base.png)

