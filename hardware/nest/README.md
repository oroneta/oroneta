# Nest

Where a drone lands and charges. Four cones catch the four feet and lead each one to its contact. The drone's own weight centres it: there are no motors and nothing to jam.

> **Nothing has been built or flown.** This is a design checked by computer. Masses and times are calculated.

![Nest M](m/render/three_quarter.png)

| Size | For | Foot may miss by | Mass | Parts, one unit | Check |
|---|---|---|---|---|---|
| XS | Nano | 22 mm | 1.3 kg | 186 EUR | PASS |
| S | Micro, Mini | 31 mm | 3.0 kg | 309 EUR | PASS |
| M | Plus | 63 mm | 5.9 kg | 485 EUR | PASS |
| L | Pro | 85 mm | 11.1 kg | 911 EUR | PASS |

One script makes the four sizes: `python nest/model.py M all`. Change a number in `SIZES` to make another.

## Look before you make it

* **It centres only if the foot slides.** The slope is 25 degrees, so the friction must be under 0.47. Test it wet, dirty and with salt. PTFE tape on the slope helps.
* The drone must land within the distance of the table. GNSS alone does not do that: it needs the visual tag, and Micro and Mini cannot see it yet.
* The contacts are dead until the controller recognises the drone. The controller is not designed yet.
* It has no roof. In a storm the drone does not stay on it. Ice and sand are not solved.
* Size L charges at 50.4 V and 22 A: electrical safety review.
* **It needs shade at noon in a hot place.** In full sun a night-blue drone gets so warm that it hardly charges. Times for shade and sun are in [CALCULATIONS.md](../CALCULATIONS.md).
* Do not put it in a closed cabinet without a fan. The supply also needs air.
* Springs of the contacts: softer than a quarter of the drone's weight. In size S that is 0.6 N because of the Micro, and it must carry the 7.5 A of the Mini. Not tried.
* The tag in the pictures is only a drawing. Print the real `tag36h11` from the [AprilTag](https://github.com/AprilRobotics/apriltag-imgs) project, matt, one number per Nest.

## Do the drones fit?

The computer lowered each drone's model into the cones, centred and moved to twelve sides:

* Docking QN020: smallest gap body to nest 10 mm centred, 15 mm at half capture, 19 mm at 90 % capture: OK
* Docking QN035: smallest gap body to nest 7 mm centred, 5 mm at half capture, 9 mm at 90 % capture: OK
* Docking QN060: smallest gap body to nest 13 mm centred, 21 mm at half capture, 26 mm at 90 % capture: OK
* Docking QN100: smallest gap body to nest 39 mm centred, 49 mm at half capture, 29 mm at 90 % capture: OK
* Docking QN210: smallest gap body to nest 28 mm centred, 28 mm at half capture, 28 mm at 90 % capture: OK

## Printed parts (size M)

| Part | Pieces | Material | Size, mm | Mass | How |
|---|---|---|---|---|---|
| `cone_a.stl` | 2 | ASA violet | 144 x 144 x 43 | 119 g | ASA or PETG, 4 walls, 12 % infill, no supports; polish the slope or line it with PTFE tape |
| `contact_holder.stl` | 4 | PETG | 21 x 21 x 15 | 6 g | PETG, solid |
| `cone_b.stl` | 2 | ASA violet | 144 x 144 x 43 | 119 g | ASA or PETG, 4 walls, 12 % infill, no supports; polish the slope or line it with PTFE tape |
| `tag_plate.stl` | 1 | ASA white | 150 x 150 x 1 | 24 g | ASA white with black pattern, matt; print the real tag36h11 pattern |
| `logo_inlay.stl` | 1 | ASA white | 161 x 108 x 1 | 4 g | ASA white, glued; or white paint |

No supports. Four walls and 12 % infill. Sand the slope to 400 grit.

Cut parts:

* deck: HPL or glass laminate 4 mm, UV stable, not metal: the drone antennas stand above it

Files: `dxf/deck_4mm.dxf`

## Parts to buy (size M)

| Part | Pieces | Mass each | Price each |
|---|---|---|---|
| Spring contact with gold-plated button, 15 A or more by itself, spring softer than a quarter of the drone's weight, M3 or M4 thread | 4 | 9 g | 9 EUR |
| Nest controller: ESP32-S3, contact switches off by default, foot ID check, current and temperature sensing, Ethernet | 1 | 60 g | 45 EUR |
| CC/CV charger module, 25.2 V, 15 A, current set per drone by the controller | 1 | 260 g | 80 EUR |
| DC supply 28 V 600 W, outdoor, with ventilation or on a heat sink | 1 | 2500 g | 170 EUR |
| Fan 92x92 mm, 12 V, IP67 or better, blows up at the drone | 1 | 110 g | 16 EUR |
| Green and amber status light strip, 12 V, IP67 | 2 | 15 g | 6 EUR |
| Aluminium profile 20x20 mm with corner brackets and levelling feet | 1 | 1000 g | 30 EUR |
| Cable, glands, connectors | 1 | 260 g | 14 EUR |

Each size has its own `BOM.csv`.

## Assembly, in order

1. Join the frame, with a levelling foot at each corner.
2. Press three M3 inserts into the base of each cone.
3. Screw the contact holders and the cones to the deck from below, M3x10, 0.5 Nm. The drain hole points outwards.
4. Fit the spring contacts. They must rise 1 mm over the bottom of the cone and go down under a quarter of the drone's weight.
5. Screw the deck to the frame, 4 x M5.
6. Join left contacts together (+) and right contacts together (-). Screw the fan under its grille, blowing up. Fit the controller, sealed, under the deck.
7. Glue tag, swallow and lights.
8. Level it to 1 degree. Nose of the drone towards the tag.

## First test

1. Without supply, drop the drone's empty frame 100 times from 50 mm, moved to every side. It must reach the bottom each time.
2. Supply with a limit of 0.2 A. Without a drone: 0 V between contacts.
3. Wrong resistor: 0 V.
4. Right resistor and an electronic load in place of the battery. Read the temperature for one hour.
5. A real battery, with a person present.

