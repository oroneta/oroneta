# Order for a Nest

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Choose the size of your drone: S Nano, Micro and Mini, M Plus, L Pro. **Order size S first**, after the table test of the landing sensor. For a Nest S indoors leave out the antenna on a post, its cable and the sealing. **Do not order L yet**: it will get the flat deck of size S, see [README.md](README.md#plan-for-size-l).

## Size S, flat deck, about 924 EUR

| File | Pieces | Material |
|---|---|---|
| `s/dxf/deck_4mm.dxf` | 1 | HPL compact laminate or glass-epoxy, 4 mm, outdoor, dark. **Not metal, not carbon** |
| `s/dxf/base_plate_3mm.dxf` | 1 | Aluminium composite panel, 3 mm |
| `s/dxf/strip_flat_0p8mm.dxf` | 12 and 2 spare | Brass CW508L, 0.8 mm. Bend both ends 90 degrees, 14 mm. Bead blast matt. Then 5 um nickel and 0.5 um hard gold |

Ask for three spare strips without gold, only nickel: compare them for a month outdoors. If nickel is enough, gold is not needed.

* Frame: aluminium profile 20 x 20 mm, 2 pieces of 548 mm and 2 of 505 mm, 4 corner brackets, 4 levelling feet M12 x 130, stainless, with a pad of 30 mm.
* Controller box: `s/dxf/controller_box_lid_2mm.dxf`, aluminium 5754, 2 mm, 1 piece, and `s/dxf/controller_box_seal_1p5mm.dxf`, EPDM foam 1.5 mm, 1 piece.
* Screws, stainless: 24 x M3x8, 8 x M3x12 countersunk, 6 x M5x40 with nuts, 4 x M4x35 with nuts (fan), 4 x M4x16 with nuts and spacers of 4 mm (controller box), 4 x M4x12 with nuts (charger cover), 2 thumb screws M4x12 with heat inserts (drawer), 4 x M3x8 (charger), for plastic 9 of 3 x 12 mm with sealing washer (lid) and 8 of 3 x 6 mm (boards). Neutral silicone, foam strip 10 x 2 mm, 3M VHB tape.
* Two boards are our own: [strip switch](../boards/nest-strips/README.md) and [controller](../boards/nest-controller/README.md). Drawn, never built. Until they are tested, test with a laboratory supply and a person present.

| File | Pieces | Settings |
|---|---|---|
| **PETG black, FDM** | | |
| `s/stl/terminal_bar.stl` | 4 | solid: holds and insulates the ends of the strips |
| `s/stl/controller_box.stl` | 1 | 5 walls, solid roof: no board heat goes through a fan. Test it with a hose before the boards go in |
| `s/stl/charger_cover.stl` | 1 | 4 walls: rain and splash cover of the charger, and the way of its air to the fan |
| `s/stl/charger_drawer.stl` | 1 | 4 walls: tray, front and hood of the air inlet in one piece. Drill the four holes with the charger as a guide |
| `s/stl/cable_collar.stl` | 2 | glued on the base plate: keeps the water out of the cable hole |
| `s/stl/fan_collar.stl` | 1 | glued on the base plate: the water runs to the drains and not into the fan |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `s/stl/rim_side.stl` | 4 | 4 walls, 30 % infill; tape 3M VHB and silicone |
| `s/stl/rim_end.stl` | 4 | 4 walls, 30 % infill; tape 3M VHB and silicone |
| **ASA white, FDM** | | |
| `s/stl/logo_inlay.stl` | 1 | glued; or white paint |

* Bought parts:

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 12 | Contact strip 37x0.8 mm, 506 mm flat length with the two ends that are folded, brass CW508L, 5 um nickel and 0.5 um hard gold, holes and folds as in the drawing | 9 EUR | any | to choose |
| 1 | 868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck | 12 EUR | any | unknown |
| 1 | Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm. First version: 2.4 GHz Wi-Fi access point limited to 100 mW EIRP. The same as in the Centinela | 90 EUR | any | unknown |
| 1 | 2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck | 18 EUR | any | unknown |
| 1 | Coaxial cable, low loss, 3 m, N and SMA, outdoor | 16 EUR | any | unknown |
| 1 | Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C | 55 EUR | any | unknown |
| 5 | Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series | 4 EUR | any | to choose |
| 1 | Charger module Sinilink XY-6020L, 6 to 70 V in, 60 V and 20 A out, orders by Modbus, with its own fan; 109x72x42 mm and a panel of 79x43x27 mm. It stands in its own cover beside the fan, on a drawer | 25 EUR | [shop or maker](https://laskakit.cz/user/related_files/xy6020l.pdf) | China |
| 1 | DC supply 36 V 480 W, Mean Well HLG-480H-36A, IP65, 262x125x44 mm | 118 EUR | [shop or maker](https://www.meanwell.com/webapp/product/search.aspx?prod=HLG-480H) | Taiwan |
| 1 | Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots | 16 EUR | any | unknown |
| 2 | Green and amber status light strip, 12 V, IP67 | 6 EUR | any | unknown |
| 1 | Aluminium profile 20x20 mm with corner brackets and four levelling feet M12 x 130, stainless, pad of 30 mm | 40 EUR | any | unknown |
| 1 | Cable, connectors, 24 ring terminals | 12 EUR | any | unknown |
| 1 | EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips | 8 EUR | any | unknown |
| 1 | Cable glands IP68, polyamide: 7 x M20, six of them with an insert of four holes, 3 x M16, one with four holes, 3 x M12, and one M12 vent with a membrane | 30 EUR | any | unknown |
| 1 | EPDM foam 1.5 mm, one sheet for the seal of the controller box and the joints of the charger cover, and stainless mesh of 1 mm, 75 x 25 mm | 6 EUR | any | unknown |

## Size M, flat deck, about 1046 EUR

| File | Pieces | Material |
|---|---|---|
| `m/dxf/deck_5mm.dxf` | 1 | HPL compact laminate or glass-epoxy, 5 mm, outdoor, dark. **Not metal, not carbon** |
| `m/dxf/base_plate_3mm.dxf` | 1 | Aluminium composite panel, 3 mm |
| `m/dxf/strip_flat_0p8mm.dxf` | 13 and 2 spare | Brass CW508L, 0.8 mm. Bend both ends 90 degrees, 14 mm. Bead blast matt. Then 5 um nickel and 0.5 um hard gold |

Ask for three spare strips without gold, only nickel: compare them for a month outdoors. If nickel is enough, gold is not needed.

* Frame: aluminium profile 20 x 20 mm, 2 pieces of 668 mm and 2 of 675 mm, 4 corner brackets, 4 levelling feet M12 x 130, stainless, with a pad of 30 mm.
* Controller box: `m/dxf/controller_box_lid_2mm.dxf`, aluminium 5754, 2 mm, 1 piece, and `m/dxf/controller_box_seal_1p5mm.dxf`, EPDM foam 1.5 mm, 1 piece.
* Screws, stainless: 26 x M3x8, 12 x M3x12 countersunk, 6 x M5x45 with nuts, 4 x M4x35 with nuts (fan), 4 x M4x16 with nuts and spacers of 4 mm (controller box), 4 x M4x12 with nuts (charger cover), 2 thumb screws M4x12 with heat inserts (drawer), 4 x M3x8 (charger), for plastic 9 of 3 x 12 mm with sealing washer (lid) and 8 of 3 x 6 mm (boards). Neutral silicone, foam strip 10 x 2 mm, 3M VHB tape.
* Two boards are our own: [strip switch](../boards/nest-strips/README.md) and [controller](../boards/nest-controller/README.md). Drawn, never built. Until they are tested, test with a laboratory supply and a person present.

| File | Pieces | Settings |
|---|---|---|
| **PETG black, FDM** | | |
| `m/stl/terminal_bar.stl` | 4 | solid: holds and insulates the ends of the strips |
| `m/stl/terminal_bar_mid.stl` | 2 | solid: holds and insulates the ends of the strips |
| `m/stl/controller_box.stl` | 1 | 5 walls, solid roof: no board heat goes through a fan. Test it with a hose before the boards go in |
| `m/stl/charger_cover.stl` | 1 | 4 walls: rain and splash cover of the charger, and the way of its air to the fan |
| `m/stl/charger_drawer.stl` | 1 | 4 walls: tray, front and hood of the air inlet in one piece. Drill the four holes with the charger as a guide |
| `m/stl/cable_collar.stl` | 2 | glued on the base plate: keeps the water out of the cable hole |
| `m/stl/fan_collar.stl` | 1 | glued on the base plate: the water runs to the drains and not into the fan |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `m/stl/rim_side.stl` | 4 | 4 walls, 30 % infill; tape 3M VHB and silicone |
| `m/stl/rim_side_mid.stl` | 2 | 4 walls, 30 % infill; tape 3M VHB and silicone |
| `m/stl/rim_end.stl` | 6 | 4 walls, 30 % infill; tape 3M VHB and silicone |
| **ASA white, FDM** | | |
| `m/stl/logo_inlay.stl` | 1 | glued; or white paint |

* Bought parts:

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 13 | Contact strip 47x0.8 mm, 626 mm flat length with the two ends that are folded, brass CW508L, 5 um nickel and 0.5 um hard gold, holes and folds as in the drawing | 13 EUR | any | to choose |
| 1 | 868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck | 12 EUR | any | unknown |
| 1 | Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm. First version: 2.4 GHz Wi-Fi access point limited to 100 mW EIRP. The same as in the Centinela | 90 EUR | any | unknown |
| 1 | 2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck | 18 EUR | any | unknown |
| 1 | Coaxial cable, low loss, 3 m, N and SMA, outdoor | 16 EUR | any | unknown |
| 1 | Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C | 55 EUR | any | unknown |
| 5 | Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series | 4 EUR | any | to choose |
| 1 | Charger module Sinilink XY-6020L, 6 to 70 V in, 60 V and 20 A out, orders by Modbus, with its own fan; 109x72x42 mm and a panel of 79x43x27 mm. It stands in its own cover beside the fan, on a drawer | 25 EUR | [shop or maker](https://laskakit.cz/user/related_files/xy6020l.pdf) | China |
| 1 | DC supply 36 V 480 W, Mean Well HLG-480H-36A, IP65, 262x125x44 mm | 118 EUR | [shop or maker](https://www.meanwell.com/webapp/product/search.aspx?prod=HLG-480H) | Taiwan |
| 1 | Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots | 16 EUR | any | unknown |
| 2 | Green and amber status light strip, 12 V, IP67 | 6 EUR | any | unknown |
| 1 | Aluminium profile 20x20 mm with corner brackets and four levelling feet M12 x 130, stainless, pad of 30 mm | 44 EUR | any | unknown |
| 1 | Cable, connectors, 26 ring terminals | 18 EUR | any | unknown |
| 1 | EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips | 8 EUR | any | unknown |
| 1 | Cable glands IP68, polyamide: 7 x M20, six of them with an insert of four holes, 3 x M16, one with four holes, 3 x M12, and one M12 vent with a membrane | 30 EUR | any | unknown |
| 1 | EPDM foam 1.5 mm, one sheet for the seal of the controller box and the joints of the charger cover, and stainless mesh of 1 mm, 75 x 25 mm | 6 EUR | any | unknown |

## Size L, about 911 EUR

| File | Pieces | Settings |
|---|---|---|
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `l/stl/cone_a.stl` | 2 | 4 walls, 12 % infill, no supports; polish the slope or line it with PTFE tape |
| `l/stl/cone_b.stl` | 2 | 4 walls, 12 % infill, no supports; polish the slope or line it with PTFE tape |
| **PETG black, FDM** | | |
| `l/stl/contact_holder.stl` | 4 | solid |
| **ASA white, FDM** | | |
| `l/stl/tag_plate.stl` | 1 | matt; print the real tag36h11 pattern |
| `l/stl/logo_inlay.stl` | 1 | glued; or white paint |

* Deck: `l/dxf/deck_4mm.dxf`, 1 piece, HPL compact laminate or glass-epoxy, 4 mm, outdoor, dark blue or black. **Not metal, not carbon.**
* Frame: aluminium profile 20 x 20 mm, 2 pieces of 574 mm and 2 of 308 mm, 4 corner brackets, 4 levelling feet M6 with a foot of 30 mm.
* Screws: 12 x M3x10, 12 x M3 heat insert (5.7 mm long, 4.2 mm outside), 4 x M5x16 with slot nuts, 4 x M3 with nut for the fan (35 mm long).
* Colour of the cones: the two at the front violet, the two at the back pearl. That is one of each file in each colour.
* Bought parts:

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | Spring contact with gold-plated button, 22 A or more by itself, spring softer than a quarter of the drone's weight, M3 or M4 thread | 14 EUR | any | unknown |
| 1 | CC/CV charger module, 50.4 V, 22 A, current set per drone by the controller | 160 EUR | any | unknown |
| 1 | DC supply 54 V 1500 W, outdoor, with ventilation or on a heat sink | 420 EUR | any | unknown |
| 1 | Fan 120x120 mm, 12 V, IP67 or better, blows up at the drone | 24 EUR | any | unknown |
| 2 | Green and amber status light strip, 12 V, IP67 | 6 EUR | any | unknown |
| 1 | Aluminium profile 20x20 mm with corner brackets and levelling feet | 42 EUR | any | unknown |
| 1 | Cable, glands, connectors | 25 EUR | any | unknown |

## For all

* Size L, visual tag: print the real `tag36h11` on matt outdoor vinyl. Take the files from the [AprilTag](https://github.com/AprilRobotics/apriltag-imgs) project.
* PTFE tape, 0.13 mm, for the slopes.
* The controller is our own board and is not drawn. Until then, test the contacts with a laboratory supply and a person present.
