# Nest

Where a drone lands and charges. Sizes S and M have a flat deck of twelve or thirteen contact strips: the drone may come down off centre, and the Nest finds which strips its feet touch. L still has four cones.

**Outdoors the Nest S stands [on a post](post/README.md), like a street lamp, under a shell that opens in two halves.** Indoors, and in size M for now, the same deck stands low on four feet. This page is about the deck.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Nest S on its post, open](post/render/open.png)

![Nest S](s/render/three_quarter.png)

![Nest M](m/render/three_quarter.png)

| Size | For | Deck | Foot may miss by | Mass | Parts, one unit | Check |
|---|---|---|---|---|---|---|
| S | Nano, Micro, Mini | **flat strips** | 160 mm | 11.1 kg | 924 EUR | PASS |
| M | Plus | **flat strips** | 160 mm | 14.9 kg | 1046 EUR | PASS |
| L | Pro | cones, strips planned | 85 mm | 11.1 kg | 911 EUR | PASS |

`python nest/model.py S all`, or `M all`, makes the flat deck from `flat.py`. The same with L makes the cones.

**Indoors, for the Nano: the same Nest S, about 882 EUR.** It needs no antenna on a post with its cable, and no sealing against weather. The video module then uses its own small antenna. The deck and the rest are the same.

## Why a flat deck

A drone in the wind does not come down in the same place each time. **Calculated** by [landing.py](../calc/landing.py) with assumed gusts and gains, sensor in the drone, first try:

| Share of landings that charge | Cones, 31 mm | Flat deck, 160 mm |
|---|---|---|
| Nano, indoors, air of 0.5 m/s | 33 % | 100 % |
| Micro, 3 m/s | 25 % | 100 % |
| Micro, 8 m/s | 7 % | 88 % |
| Mini, 3 m/s | 28 % | 100 % |
| Mini, 8 m/s | 12 % | 96 % |
| Plus, 3 m/s (cones of 63 mm) | 74 % | 100 % |
| Plus, 8 m/s (cones of 63 mm) | 36 % | 95 % |

The calculation leaves out the air that the propellers throw on the deck: the truth is worse. **Published** by others: 5 to 30 cm with an infrared beacon (Georgia Tech, 2015, quoted in a [thesis](https://core.ac.uk/download/304001951.pdf)), about 10 cm ([PX4](https://docs.px4.io/main/en/advanced_features/precland.html)). A drone that would miss climbs and tries again, three times, and then goes to the safe place.

## How the drone finds it

* Five infrared points in the deck, 850 nm. A small sensor in the belly of the drone sees them. It uses no radio, so it works when the radio is jammed, and at night.
* The fifth point tells nose from tail.
* **Heading**: the nose points along the strips, to either end, within 15 degrees. With 20 degrees (17 the Plus) it still charges; with more, + and - may come too close, and the Nest gives no voltage. So Ave always lands with one of these two headings, and takes the one that is closer to the wind.
* We chose this against a camera in the Nest that sends corrections by radio: the radio bench says that the 1 % air time of the band is not enough.
* **To try first, on a table**: the sensor against sun on wet, shiny strips. This is the least certain part: [how](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table).

## What the installer measures for each Nest

1. **Heading** of the strips, from true north, to 2 degrees.
2. Position of the centre, to 0.5 m.
3. **A safe place**: flat, free, 2 x 2 m or more, beside the Nest and not on it. A drone that cannot land on the deck goes there.
4. Free sky above, and nothing higher than the deck within 1.5 m.
5. Way of the cables: mains, and one shielded network cable of 100 m at most.
6. For a low Nest outdoors, a post for the two antennas, video and ARIS, 1.5 m or more from the deck and 1 m from each other. A Nest on a post carries them itself, below the deck.

## Wind on the deck

Calculated, friction of 0.25 on a wet deck (assumed):

| | Micro | Mini | Plus |
|---|---|---|---|
| Starts to slide | 10 m/s | 18 m/s | 20 m/s |
| Push of 15 m/s, against a grip of | 1.2 N, 0.6 N | 1.6 N, 2.4 N | 4.3 N, 7.2 N |
| Push of 20 m/s | 2.1 N | 2.8 N | 7.6 N |
| Turns over against the rim | 22 m/s | 34 m/s | 44 m/s |

* A rim of 7 mm goes all around: a drone that slides stops there and stays on a contact, if it did not turn. If the contact is lost, the strips go dead and the Nest searches again.
* **The Micro slides already at a fresh wind.** Over 10 m/s of forecast bring the Micro inside; over 18 m/s the Mini and the Plus as well.
* No magnets: they would disturb the compass and pull at take-off.

## Water and salt

* Between a + and a - strip there is always one strip that is off. It is metal too, so the water only has to cross two gaps of 3 mm. Calculated leak at 25.2 V with a film of 0.3 mm: clean rain 6 mA, rain on salt dust 60 mA, **sea water 3 A**. That last one would eat about 60 mg of metal per minute.
* So the Nest looks for leaks with 12 V and 1 mA before each charge. If the deck is wet with salt, it blows with the fan for 5 minutes and looks again. It does not charge on a wet salt film.
* **Slope**: set the four feet so that the deck falls 3 degrees to the tail. Water leaves by the slots and the joints of the rim, and by five holes at the tail of the base plate.
* **Sealing**: silicone along both edges of every strip, boards coated, the points of light potted, controller box IP65 with its cables below.
* **Cleaning**: rinse with fresh water and wipe every two weeks near the sea, once a month elsewhere, and after each storm with spray. The Nest asks for it earlier when a contact passes 100 milliohm. The interval is a guess: write down what you see.
* Gold wears where feet slide. Below it is nickel, which still works. Look at the strips each year; one costs about 9 EUR and has two screws.

## Under the deck, sizes S and M

Drawn, never built. The figures are calculated.

![Nest S from below](s/render/below.png)

| | S | M |
|---|---|---|
| Height of the deck over the ground | 138 mm | 139 mm |
| Heat of the charger | 21 W | 28 W |
| Air that the fan draws through its cover, curve of the fan assumed | 4.9 l/s | 5.0 l/s |
| That air gets warmer by | 4 C | 5 C |
| Longest wire from the board to a strip | 42 cm | 45 cm |

* **Controller box**: 200 x 200 x 34 mm, lid and seal included, made for IP65: test it with a hose. It holds the controller, the strip board and Pluma. They hang from the roof with their parts down. The aluminium lid faces the ground. Both boards alone fit in 140 x 210 mm; the rest is room for the plugs, which stand out of the controller at both ends, and for the rings of the strips. A vent with a membrane lets it breathe.
* **Charger**: it is not waterproof, so it has its own cover on the outer side of the fan. The air enters from below through a mesh, climbs 22 mm, passes the charger and goes to the fan. Large drops stay behind. No hole of the base plate is above it. It stands 66 mm over the ground: put the Nest where no deeper water stands. Coat its board, but not its plugs and its fan.
* **To change the charger, one person, nothing to lift**: supply off, two thumb screws at the side of the Nest, pull the drawer out, unscrew four wires and one plug. Leave 20 cm of spare cable in front of the drawer.
* **To open the controller box**: supply off, no drone, tip the Nest on its side, nine screws.
* **Strip wires**: strips 1 to 7 leave the box on one side and the others on the other side. They pass the base plate through two holes with a collar and run to the tail end of the strips. The fan has a collar too: the water runs to the five drain holes.
* **The supply**, 262 x 125 x 44 mm, stands on the ground beside the Nest. It is lower than the deck.

## Sun: why it has no fixed roof

The drone comes down from above, so nothing may stand over the deck or within 1.5 m of it. A fixed awning beside that free space would have to be high to throw its shade on size S, calculated for the latitude of Valencia: 7 m at noon in June, 5 m in August, 3 m two hours later. A post like that is a danger for the drone and for the camera of a Centinela. **So there is no fixed roof.** The Nest on a post has a [shell that opens](post/README.md): its drone charges in the shade. For the low Nest:

* **A light back does the work.** At 35 C in full sun, with the fan, a light Mini needs 41 min from 20 to 90 % and a dark one 66; a light Pro 125 min, and a dark one does not finish. Nano, Micro, Mini and Plus are light as drawn. The Pro is dark: for a hot place print its light version, `FINISH=light`.
* Put the Nest where a building gives shade from noon to five, on its east or north side, if the sky above stays free.

## Look before you make it

* **No strip has voltage** until the Nest has tested its own switches, has found the resistor of the feet and no leak, has tried the polarity with 50 mA, and the drone has answered by radio. See [INTERFACES.md](../INTERFACES.md#strip-switch-board-of-the-nests-s-and-m). The [switch board](../boards/nest-strips/README.md) and the [controller](../boards/nest-controller/README.md) are drawn, never built.
* If the radio is jammed the drone lands, but it does not charge until it can answer.
* The low Nest has no roof: ice, snow and sand need a person. The [shell](post/README.md) of the Nest on a post keeps them out.
* Times to charge in shade and sun are in [CALCULATIONS.md](../CALCULATIONS.md).
* Infrared light at 1.5 m is weak, but check eye safety by EN 62471 before anybody looks into it from near.
* Size L: cones only centre if the foot slides (slope 25 degrees, friction under 0.47), and they need a landing that is too exact for wind. It charges at 50.4 V and 22 A: electrical safety review.

## Do the drones fit?

The computer put each drone's model on the deck, centred, moved and turned:

* Headings that charge anywhere inside 160 mm: nose within 20 degrees of the line of the strips, to either end
* Docking QN020: any place within 160 mm and 15 degrees of turn: every foot on a strip = yes, strips left off between + and -: 1 or more, body 5 mm over the strips and 99 mm or more over the rim: OK
* Docking QN035: any place within 160 mm and 15 degrees of turn: every foot on a strip = yes, strips left off between + and -: 1 or more, body 19 mm over the strips and 46 mm or more over the rim: OK
* Docking QN060: any place within 160 mm and 15 degrees of turn: every foot on a strip = yes, strips left off between + and -: 1 or more, body 29 mm over the strips and 23 mm or more over the rim: OK
* Headings that charge anywhere inside 160 mm: nose within 17 degrees of the line of the strips, to either end
* Docking QN100: any place within 160 mm and 15 degrees of turn: every foot on a strip = yes, strips left off between + and -: 3 or more, body 17 mm over the strips and 37 mm or more over the rim: OK
* Docking QN210: smallest gap body to nest 25 mm centred, 25 mm at half capture, 25 mm at 90 % capture: OK

## Printed parts, size S

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `terminal_bar.stl` | 4 | PETG | 12 x 238 x 14 | 50 g | PETG, solid: holds and insulates the ends of the strips |
| `rim_side.stl` | 4 | ASA violet | 254 x 9 x 7 | 8 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `rim_end.stl` | 4 | ASA violet | 9 x 255 x 7 | 8 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `logo_inlay.stl` | 1 | ASA white | 20 x 13 x 1 | 0 g | ASA white, glued; or white paint |
| `controller_box.stl` | 1 | PETG | 217 x 225 x 30 | 224 g | ASA or PETG, 5 walls, solid roof: no board heat goes through a fan. Test it with a hose before the boards go in |
| `charger_cover.stl` | 1 | PETG | 143 x 183 x 51 | 146 g | ASA, 4 walls: rain and splash cover of the charger, and the way of its air to the fan |
| `charger_drawer.stl` | 1 | PETG | 135 x 50 x 158 | 95 g | ASA, 4 walls: tray, front and hood of the air inlet in one piece. Drill the four holes with the charger as a guide |
| `cable_collar.stl` | 2 | PETG | 34 x 34 x 8 | 3 g | PETG, glued on the base plate: keeps the water out of the cable hole |
| `fan_collar.stl` | 1 | PETG | 94 x 94 x 8 | 9 g | PETG, glued on the base plate: the water runs to the drains and not into the fan |

## Printed parts, size M

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `terminal_bar.stl` | 4 | PETG | 12 x 248 x 14 | 52 g | PETG, solid: holds and insulates the ends of the strips |
| `terminal_bar_mid.stl` | 2 | PETG | 12 x 150 x 14 | 31 g | PETG, solid: holds and insulates the ends of the strips |
| `rim_side.stl` | 4 | ASA violet | 207 x 9 x 7 | 6 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `rim_side_mid.stl` | 2 | ASA violet | 207 x 9 x 7 | 6 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `rim_end.stl` | 6 | ASA violet | 9 x 224 x 7 | 7 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `logo_inlay.stl` | 1 | ASA white | 20 x 13 x 1 | 0 g | ASA white, glued; or white paint |
| `controller_box.stl` | 1 | PETG | 217 x 225 x 30 | 224 g | ASA or PETG, 5 walls, solid roof: no board heat goes through a fan. Test it with a hose before the boards go in |
| `charger_cover.stl` | 1 | PETG | 143 x 183 x 51 | 146 g | ASA, 4 walls: rain and splash cover of the charger, and the way of its air to the fan |
| `charger_drawer.stl` | 1 | PETG | 135 x 50 x 158 | 95 g | ASA, 4 walls: tray, front and hood of the air inlet in one piece. Drill the four holes with the charger as a guide |
| `cable_collar.stl` | 2 | PETG | 34 x 34 x 8 | 3 g | PETG, glued on the base plate: keeps the water out of the cable hole |
| `fan_collar.stl` | 1 | PETG | 94 x 94 x 8 | 9 g | PETG, glued on the base plate: the water runs to the drains and not into the fan |

No supports. Strips: `dxf/strip_flat_0p8mm.dxf`, bend both ends down by 90 degrees, 14 mm, inner radius 0.5 mm, before plating. Surface matt, bead blasted: shine disturbs the sensor.


Size S:

Cut parts:

* deck: HPL or glass laminate 4 mm, UV stable, not metal: the drone antennas stand above it
* base_plate: aluminium composite panel 3 mm: closes the air box; five drain holes at the tail
* controller_box_lid: aluminium 5754, 2 mm: closes the controller box from below

Files: `dxf/base_plate_3mm.dxf`, `dxf/controller_box_lid_2mm.dxf`, `dxf/controller_box_seal_1p5mm.dxf`, `dxf/deck_4mm.dxf`, `dxf/strip_flat_0p8mm.dxf`


Size M:

Cut parts:

* deck: HPL or glass laminate 5 mm, UV stable, not metal: the drone antennas stand above it
* base_plate: aluminium composite panel 3 mm: closes the air box; five drain holes at the tail
* controller_box_lid: aluminium 5754, 2 mm: closes the controller box from below

Files: `dxf/base_plate_3mm.dxf`, `dxf/controller_box_lid_2mm.dxf`, `dxf/controller_box_seal_1p5mm.dxf`, `dxf/deck_5mm.dxf`, `dxf/strip_flat_0p8mm.dxf`

## Parts to buy, size S

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| Contact strip 37x0.8 mm, 506 mm flat length with the two ends that are folded, brass CW508L, 5 um nickel and 0.5 um hard gold, holes and folds as in the drawing | 12 | 126 g | 9 EUR |
| Strip switch board: 13 half bridges of 40 V, scan of the foot resistor, voltage of each strip, temperature, fan and beacon | 1 | 60 g | 75 EUR |
| Nest controller: ESP32-S3, Ethernet, isolated 12 V, switch in the line of the charger | 1 | 95 g | 65 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm, in the controller box | 1 | 5 g | 25 EUR |
| 868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck | 1 | 40 g | 12 EUR |
| Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm | 1 | 300 g | 90 EUR |
| 2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck | 1 | 90 g | 18 EUR |
| Coaxial cable, low loss, 3 m, N and SMA, outdoor | 1 | 220 g | 16 EUR |
| Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C | 1 | 150 g | 55 EUR |
| Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series | 5 | 2 g | 4 EUR |
| Charger module Sinilink XY-6020L, 6 to 70 V in, 60 V and 20 A out, orders by Modbus, with its own fan; 109x72x42 mm and a panel of 79x43x27 mm | 1 | 300 g | 25 EUR |
| DC supply 36 V 480 W, Mean Well HLG-480H-36A, IP65, 262x125x44 mm | 1 | 2500 g | 118 EUR |
| Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots | 1 | 110 g | 16 EUR |
| Green and amber status light strip, 12 V, IP67 | 2 | 15 g | 6 EUR |
| Aluminium profile 20x20 mm with corner brackets and four levelling feet M12 x 130, stainless, pad of 30 mm | 1 | 1460 g | 40 EUR |
| Cable, connectors, 24 ring terminals | 1 | 180 g | 12 EUR |
| EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips | 1 | 40 g | 8 EUR |
| Cable glands IP68, polyamide: 7 x M20, six of them with an insert of four holes, 3 x M16, one with four holes, 3 x M12, and one M12 vent with a membrane | 1 | 130 g | 30 EUR |
| EPDM foam 1.5 mm, one sheet for the seal of the controller box and the joints of the charger cover, and stainless mesh of 1 mm, 75 x 25 mm | 1 | 15 g | 6 EUR |

## Parts to buy, size M

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| Contact strip 47x0.8 mm, 626 mm flat length with the two ends that are folded, brass CW508L, 5 um nickel and 0.5 um hard gold, holes and folds as in the drawing | 13 | 198 g | 13 EUR |
| Strip switch board: 13 half bridges of 40 V, scan of the foot resistor, voltage of each strip, temperature, fan and beacon | 1 | 60 g | 75 EUR |
| Nest controller: ESP32-S3, Ethernet, isolated 12 V, switch in the line of the charger | 1 | 95 g | 65 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm, in the controller box | 1 | 5 g | 25 EUR |
| 868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck | 1 | 40 g | 12 EUR |
| Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm | 1 | 300 g | 90 EUR |
| 2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck | 1 | 90 g | 18 EUR |
| Coaxial cable, low loss, 3 m, N and SMA, outdoor | 1 | 220 g | 16 EUR |
| Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C | 1 | 150 g | 55 EUR |
| Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series | 5 | 2 g | 4 EUR |
| Charger module Sinilink XY-6020L, 6 to 70 V in, 60 V and 20 A out, orders by Modbus, with its own fan; 109x72x42 mm and a panel of 79x43x27 mm | 1 | 300 g | 25 EUR |
| DC supply 36 V 480 W, Mean Well HLG-480H-36A, IP65, 262x125x44 mm | 1 | 2500 g | 118 EUR |
| Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots | 1 | 110 g | 16 EUR |
| Green and amber status light strip, 12 V, IP67 | 2 | 15 g | 6 EUR |
| Aluminium profile 20x20 mm with corner brackets and four levelling feet M12 x 130, stainless, pad of 30 mm | 1 | 1720 g | 44 EUR |
| Cable, connectors, 26 ring terminals | 1 | 280 g | 18 EUR |
| EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips | 1 | 40 g | 8 EUR |
| Cable glands IP68, polyamide: 7 x M20, six of them with an insert of four holes, 3 x M16, one with four holes, 3 x M12, and one M12 vent with a membrane | 1 | 130 g | 30 EUR |
| EPDM foam 1.5 mm, one sheet for the seal of the controller box and the joints of the charger cover, and stainless mesh of 1 mm, 75 x 25 mm | 1 | 15 g | 6 EUR |

Each size has its own `BOM.csv`.

## Assembly of sizes S and M, in order

1. Screw the terminal bars under the deck, 2 x M3x12 each: four in size S, six in size M with the short one in the middle.
2. Push the folded ends of each strip through the slots of the deck and screw them to the bars, one M3x8 at each end, with the ring terminal of its wire at the tail. 0.5 Nm.
3. Measure: over 10 megohm between any two strips, under 5 milliohm from end to end.
4. Silicone along the edges of the strips. Do not close the slots.
5. Glue the five points of light into their holes from below, on the marks. Their pattern must be exact to 0.5 mm.
6. Join the frame. Foam strip on top, deck on it.
7. On the base plate, on a table: glue the three collars and the nuts of the boxes. Screw on the fan (blowing up), the video module, the controller box on its four spacers and the cover of the charger, with foam in its joints.
8. Boards and Pluma into the box, cables through the glands. Charger and its panel on the drawer. The EARTH wire goes to the frame.
9. Bring the strip wires through the two holes and screw the rings to the strips. Then base plate, frame and deck together, 6 screws M5 through everything (S 40 mm, M 45 mm long). Lid on, drawer in.
10. Glue rim, swallow and lights.
11. Set the slope of 3 degrees to the tail with the feet. Turn the deck so that the swallow points where the drone's nose can point.

## First test

1. Without supply: 0 V between all strips.
2. A frame with four feet and a resistor, put down 100 times by hand in any place and with any turn up to 15 degrees. The Nest must find the right strips each time.
3. Turned by 30 and 90 degrees, a coin across two strips, a wet cloth, a wrong resistor: it must stay at 0 V.
4. Reversed drone: it must find the polarity with 50 mA and never pass that current before.
5. An electronic load in place of the battery, 7.5 A (10 A for size M) for one hour. Then lift one foot: 0 V within 10 ms. Read the temperature: strips under 60 C, charger under 80 C.
6. Before the boards go in: ten minutes of water from a hose, from above and from the sides, fan on and then off. Box and drawer must be dry inside.
7. Salt water from a sprayer: no charge, fan on. Rinse, dry, try again.
8. A real battery, with a person present.

## Plan for size L

Not designed yet. **L**: 14 strips of 53 mm on about 880 x 830 mm, about 1300 EUR instead of 911; at 50.4 V and 22 A the switches need 80 V parts, and the leak by salt water doubles. It also gets the video module, switch, antenna and cable of size S: about 180 EUR more, not in this price. Costs are estimates.

