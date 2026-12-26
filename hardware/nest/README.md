# Nest

Where a drone lands and charges. Size S has a flat deck of twelve contact strips: the drone may come down off centre, and the Nest finds which strips its feet touch. The other sizes still have four cones. Nothing moves.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Nest S](s/render/three_quarter.png)

| Size | For | Deck | Foot may miss by | Mass | Parts, one unit | Check |
|---|---|---|---|---|---|---|
| XS | Nano | cones | 22 mm | 1.3 kg | 186 EUR | PASS |
| S | Micro, Mini | **flat strips** | 160 mm | 8.5 kg | 767 EUR | PASS |
| M | Plus | cones, strips planned | 63 mm | 5.9 kg | 485 EUR | PASS |
| L | Pro | cones, strips planned | 85 mm | 11.1 kg | 911 EUR | PASS |

`python nest/model.py S all` makes the flat deck from `flat.py`. The same with XS, M and L makes the cones.

## Why a flat deck

A drone in the wind does not come down in the same place each time. **Calculated** by [landing.py](../calc/landing.py) with assumed gusts and gains, sensor in the drone, first try:

| Share of landings that charge | Cones of 31 mm | Flat deck, 160 mm |
|---|---|---|
| Micro, 3 m/s | 25 % | 100 % |
| Micro, 8 m/s | 7 % | 88 % |
| Mini, 3 m/s | 28 % | 100 % |
| Mini, 8 m/s | 12 % | 96 % |

The calculation leaves out the air that the propellers throw on the deck: the truth is worse. **Published** by others: 5 to 30 cm with an infrared beacon (Georgia Tech, 2015, quoted in a [thesis](https://core.ac.uk/download/304001951.pdf)), about 10 cm ([PX4](https://docs.px4.io/main/en/advanced_features/precland.html)). A drone that would miss climbs and tries again, three times, and then goes to the safe place.

## How the drone finds it

* Five infrared points in the deck, 850 nm. A small sensor in the belly of the drone sees them. It uses no radio, so it works when the radio is jammed, and at night.
* The fifth point tells nose from tail.
* **Heading**: the nose points along the strips, to either end, within 15 degrees. With 20 degrees it still charges; with more, + and - may come too close, and the Nest gives no voltage. So Ave always lands with one of these two headings, and takes the one that is closer to the wind.
* We chose this against a camera in the Nest that sends corrections by radio: the radio bench says that the 1 % air time of the band is not enough.
* **To try first, on a table**: the sensor against sun on wet, shiny strips. This is the least certain part: [how](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table).

## What the installer measures for each Nest

1. **Heading** of the strips, from true north, to 2 degrees.
2. Position of the centre, to 0.5 m.
3. **A safe place**: flat, free, 2 x 2 m or more, beside the Nest and not on it. A drone that cannot land on the deck goes there.
4. Free sky above, and nothing higher than the deck within 1.5 m.
5. Way of the cables: mains, and one shielded network cable of 100 m at most.
6. A post for the two antennas, video and ARIS, 1.5 m or more from the deck and 1 m from each other.

## Wind on the deck

Calculated, friction of 0.25 on a wet deck (assumed):

| | Micro | Mini |
|---|---|---|
| Starts to slide | 10 m/s | 18 m/s |
| Push of 15 m/s, against a grip of | 1.2 N, 0.6 N | 1.6 N, 2.4 N |
| Push of 20 m/s | 2.1 N | 2.8 N |
| Turns over against the rim | 22 m/s | 34 m/s |

* A rim of 7 mm goes all around: a drone that slides stops there and stays on a contact, if it did not turn. If the contact is lost, the strips go dead and the Nest searches again.
* **The Micro slides already at a fresh wind.** Over 10 m/s of forecast bring the Micro inside; over 18 m/s the Mini as well.
* No magnets: they would disturb the compass and pull at take-off.

## Water and salt

* Between a + and a - strip there is always one strip that is off. It is metal too, so the water only has to cross two gaps of 3 mm. Calculated leak at 25.2 V with a film of 0.3 mm: clean rain 6 mA, rain on salt dust 60 mA, **sea water 3 A**. That last one would eat about 60 mg of metal per minute.
* So the Nest looks for leaks with 3.3 V before each charge. If the deck is wet with salt, it blows with the fan for 5 minutes and looks again. It does not charge on a wet salt film.
* **Slope**: set the four feet so that the deck falls 3 degrees to the tail. Water leaves by the slots and the joints of the rim, and by five holes at the tail of the base plate.
* **Sealing**: silicone along both edges of every strip, boards coated, the points of light potted, controller box IP65 with its cables below.
* **Cleaning**: rinse with fresh water and wipe every two weeks near the sea, once a month elsewhere, and after each storm with spray. The Nest asks for it earlier when a contact passes 100 milliohm. The interval is a guess: write down what you see.
* Gold wears where feet slide. Below it is nickel, which still works. Look at the strips each year; one costs about 9 EUR and has two screws.

## Look before you make it

* **No strip has voltage** until the Nest has tested its own switches, has found the resistor of the feet and no leak, has tried the polarity with 50 mA, and the drone has answered by radio. See [INTERFACES.md](../INTERFACES.md#strip-switch-board-of-the-nest-s). The boards are specified, not designed.
* If the radio is jammed the drone lands, but it does not charge until it can answer.
* It has no roof. Ice, snow and sand are not solved.
* **It needs shade at noon in a hot place.** Times for shade and sun are in [CALCULATIONS.md](../CALCULATIONS.md).
* Infrared light at 1.5 m is weak, but check eye safety by EN 62471 before anybody looks into it from near.
* Sizes XS, M and L: cones only centre if the foot slides (slope 25 degrees, friction under 0.47), and they need a landing that is too exact for wind. Size L charges at 50.4 V and 22 A: electrical safety review.

## Do the drones fit?

The computer put each drone's model on the deck, centred, moved and turned:

* Docking QN020: smallest gap body to nest 10 mm centred, 15 mm at half capture, 19 mm at 90 % capture: OK
* Headings that charge anywhere inside 160 mm: nose within 20 degrees of the line of the strips, to either end
* Docking QN035: any place within 160 mm and 15 degrees of turn: every foot on a strip = yes, strips left off between + and -: 1 or more, body 18 mm over the strips and 12 mm over the rim: OK
* Docking QN060: any place within 160 mm and 15 degrees of turn: every foot on a strip = yes, strips left off between + and -: 1 or more, body 28 mm over the strips and 22 mm over the rim: OK
* Docking QN100: smallest gap body to nest 9 mm centred, 9 mm at half capture, 9 mm at 90 % capture: OK
* Docking QN210: smallest gap body to nest 28 mm centred, 28 mm at half capture, 28 mm at 90 % capture: OK

## Printed parts (size S)

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `terminal_bar.stl` | 4 | PETG | 12 x 238 x 14 | 50 g | PETG, solid: holds and insulates six strip ends |
| `rim_side.stl` | 4 | ASA violet | 254 x 9 x 7 | 8 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `rim_end.stl` | 4 | ASA violet | 9 x 255 x 7 | 8 g | ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone |
| `logo_inlay.stl` | 1 | ASA white | 20 x 13 x 1 | 0 g | ASA white, glued; or white paint |

No supports. Strips: `dxf/strip_flat_0p8mm.dxf`, bend both ends down by 90 degrees, 14 mm, inner radius 0.5 mm, before plating. Surface matt, bead blasted: shine disturbs the sensor.

Cut parts:

* deck: HPL or glass laminate 4 mm, UV stable, not metal: the drone antennas stand above it
* base_plate: aluminium composite panel 3 mm: closes the air box; five drain holes at the tail

Files: `dxf/base_plate_3mm.dxf`, `dxf/deck_4mm.dxf`, `dxf/strip_flat_0p8mm.dxf`

## Parts to buy (size S)

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| Contact strip 37x0.8 mm, 510 mm with its two folded ends, brass CW508L, 5 um nickel and 0.5 um hard gold, holes and folds as in the drawing | 12 | 128 g | 9 EUR |
| Strip switch board: 13 half bridges of 40 V, scan of the foot resistor, voltage of each strip, temperature, fan and beacon | 1 | 60 g | 45 EUR |
| Nest controller: ESP32-S3, all strips off by default, Ethernet | 1 | 60 g | 45 EUR |
| Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm, in the controller box | 1 | 5 g | 25 EUR |
| 868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck | 1 | 40 g | 12 EUR |
| Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm | 1 | 300 g | 90 EUR |
| 2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck | 1 | 90 g | 18 EUR |
| Coaxial cable, low loss, 3 m, N and SMA, outdoor | 1 | 220 g | 16 EUR |
| Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C | 1 | 150 g | 55 EUR |
| Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series | 5 | 2 g | 4 EUR |
| CC/CV charger module, 25.2 V, 8 A, current set per drone by the controller, with an on/off input | 1 | 150 g | 45 EUR |
| DC supply 28 V 320 W, outdoor, with ventilation or on a heat sink | 1 | 1500 g | 95 EUR |
| Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots | 1 | 110 g | 16 EUR |
| Green and amber status light strip, 12 V, IP67 | 2 | 15 g | 6 EUR |
| Aluminium profile 20x20 mm with corner brackets and levelling feet | 1 | 980 g | 28 EUR |
| Cable, glands, connectors, 24 ring terminals | 1 | 180 g | 12 EUR |
| EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips | 1 | 40 g | 8 EUR |

Each size has its own `BOM.csv`.

## Assembly of size S, in order

1. Screw the four terminal bars under the deck, 2 x M3x12 each.
2. Push the folded ends of each strip through the slots of the deck and screw them to the bars, one M3x8 at each end, with the ring terminal of its wire at the tail. 0.5 Nm.
3. Measure: over 10 megohm between any two strips, under 5 milliohm from end to end.
4. Silicone along the edges of the strips. Do not close the slots.
5. Glue the five points of light into their holes from below, on the marks. Their pattern must be exact to 0.5 mm.
6. Join the frame. Foam strip on top, deck on it.
7. Base plate with fan (blowing up), video module and controller box from below, 6 x M5x40 through everything.
8. Glue rim, swallow and lights.
9. Set the slope of 3 degrees to the tail with the feet. Turn the deck so that the swallow points where the drone's nose can point.

## First test

1. Without supply: 0 V between all strips.
2. A frame with four feet and a resistor, put down 100 times by hand in any place and with any turn up to 15 degrees. The Nest must find the right strips each time.
3. Turned by 30 and 90 degrees, a coin across two strips, a wet cloth, a wrong resistor: it must stay at 0 V.
4. Reversed drone: it must find the polarity with 50 mA and never pass that current before.
5. An electronic load in place of the battery, 7.5 A for one hour. Then lift one foot: 0 V within 10 ms. Read the temperature.
6. Salt water from a sprayer: no charge, fan on. Rinse, dry, try again.
7. A real battery, with a person present.

## Plan for the other sizes

Not designed. **M is next**, because the first port needs two for the Plus: 13 strips of 47 mm on a deck of about 720 x 690 mm, 13.5 A, 160 mm of catch. Calculated: 95 % of the first tries in 8 m/s, against 36 % with the cones. About 760 EUR instead of 485. **L**: 14 strips of 53 mm on about 880 x 830 mm, about 1300 EUR instead of 911; at 50.4 V and 22 A the switches need 80 V parts, and the leak by salt water doubles. **XS** is for indoors: cones of 22 mm catch only about one landing in four without wind, so it also needs strips, 8 of 27 mm, about 290 EUR instead of 186. Each of them also gets the video module, switch, antenna and cable of size S: about 180 EUR more, not in these prices. Costs are estimates.

