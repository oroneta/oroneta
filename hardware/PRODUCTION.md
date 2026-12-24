# Production

How to go from files to a first aircraft, and from there to a batch of 20.

> **State today: nothing has been built.** There are models, parts lists and calculations. Times and prices are estimates. The gates below say what must be true before each step.

## The gates

Do not pass a gate because of a date. Each one needs a signed record.

| Gate | What you build | You pass when |
|---|---|---|
| **0. Paper** | Nothing | A second engineer reviews models, wiring and calculations. The checks in each `verification.txt` say PASS |
| **1. Loose parts** | One printed set and one cut plate per model | Everything fits by hand. Real mass is within 5 % of the table, or the table is corrected |
| **2. Bench** | One Mini, without propellers | Autopilot, radio, identification and pilot link work together for one hour |
| **3. Motor stand** | One motor of each type | Thrust, amps and temperature are written in `CALCULATIONS.md` as *measured* |
| **4. Tethered** | Mini, then Micro | Ten hovers of 2 minutes, no alarm, vibration inside the limits of ArduPilot |
| **5. Free flight, in sight** | The same | 10 hours and 50 landings. Each failsafe tested. Legal permission in hand |
| **6. Halt** | Micro, Plus, Pro | 50 cuts on the bench and one real cut over soft ground, with a sacrificed airframe |
| **7. Prototype 3** | Three equal aircraft | Built from these pages by a person who did not design them. Every doubt corrects the page |
| **8. Batch of 5** | One model | 100 hours in total, no unexplained fault |
| **9. Batch of 20** | One model | Radio and EMC tests by a laboratory, legal declarations, ARIS verification if it is to carry the seal |

Start with the **Mini**: it is cheap, light and proves the radio, Ave and the Nest. Then the Micro. The Pro comes last.

## Tools

| For | Tool | About |
|---|---|---|
| Printing | Closed printer, 256 x 256 mm bed, hardened 0.4 and 0.6 mm nozzles; filament dryer | 900 EUR |
| Carbon plates | Outside service with the DXF files. If you cut in house: wet, with extraction and an FFP3 mask. **Carbon dust harms lungs and shorts electronics** | 40-150 EUR per plate |
| Tubes | Diamond wheel, 1 mm; jig with stops | 80 EUR |
| Screws | Torque screwdriver 0.1-1.2 Nm, torque wrench 2-60 Nm, bits | 220 EUR |
| Inserts | Soldering iron with insert tips, small drill press as guide | 60 EUR |
| Electronics | Iron of 90 W, microscope, laboratory supply with current limit, multimeter | 500 EUR |
| Radio | Network analyser to 3 GHz, 50 ohm loads, attenuators | 150 EUR |
| Weight and balance | Scales of 5 kg / 0.1 g and 15 kg / 1 g, balance rod, propeller balancer | 150 EUR |
| Batteries | Charger, fire-safe cabinet, sand, gloves, smoke alarm | 400 EUR |
| Thrust | Thrust stand to 7 kg behind a screen | 500 EUR |

## Stations

One tray per aircraft goes through the seven stations, with its record sheet.

| Station | Does | Checks before passing it on |
|---|---|---|
| 1. Reception | Counts, weighs 1 in 10, writes supplier and lot | Motors turn freely, boards without damage, cells within 0.02 V |
| 2. Print and cut | Prints, removes supports, sands plate edges, seals them with thin CA glue | Size of 3 dimensions per part, no split layers, mass within 5 % |
| 3. Inserts and glue | Heat inserts, epoxy in tube joints, 24 h at 20 C | Pull test on 1 in 20: 100 N for M2, 300 N for M3 |
| 4. Electronics | Solders, coats boards, loads firmware | First power with 0.5 A limit. No smoke, right voltages |
| 5. Assembly | Mounts everything in the order of the README | Every screw torqued and marked with paint. Mass and centre of gravity |
| 6. Marking and identity | Plate, ARIS address, public key, registration of the serial number | Plate, label of the box and database say the same |
| 7. Test | Bench test, then tethered flight | All the results in the record. A second person signs |

### Torque

| Screw | Into plastic insert | Into metal | Thread lock |
|---|---|---|---|
| M1.6 | by hand | - | - |
| M2 | 0.15 Nm | 0.25 Nm | Blue, only in motors |
| M2.5 | 0.3 Nm | 0.5 Nm | Blue in metal |
| M3 | 0.5 Nm | 1.0 Nm | Blue in metal |
| M4 | 1.0 Nm | 2.2 Nm | Blue in metal |
| M5 | - | 4.5 Nm | Blue |
| M10 (tower) | - | 40 Nm; set screws 25 Nm | - |

These are usual values for steel screws, not tests of our parts. Never put thread lock near ABS, ASA or polycarbonate: it cracks them.

## Identity of each unit

Three things that are not the same:

| | What | Example | Secret |
|---|---|---|---|
| **Marking plate** (what QN001 answered to the command `DIC`) | Model with revision, `ARIS v3`, band, maker, serial | `QN050 rev A`, `S/N 2601-0007` | No |
| **ARIS address** | Unique address of its radio | written in the database, not on the plate | No |
| **Keys** | Site key of the ARIS network, and the signing keys of Halt | never written | **Yes** |

**Serial number**: year and week, a dash, and four digits that never repeat inside a model: `2601-0007`. The same number goes in the plate, the box, the autopilot parameters, the remote identification and the database.
`tools/provision/provision.py serial QN050 --rev A` gives the next number and records it. The week is the ISO one. The count goes on from one year to the next. A Centinela is `CENTINELA`.

### Keys: at the installation, not at the factory

ARIS requires that no unit leaves the factory with a network key shared with others. So:

1. **Factory.** Load the firmware and the unit's own address. Load **no site key**. For the bench test use a test key made for that day, and erase it. Test: the unit must refuse to join any network.
2. **Record.** The database keeps serial number, address and firmware version. It never keeps keys.
3. **Installation.** [`provision.py`](../tools/provision/provision.py) creates the keys of the site on the installer's computer, one for the flock and one for the backbone. The installer connects each unit by cable, one by one, and the program loads them. They are not shown on screen, not sent by mail and not printed. Steps: [the manual](../docs/MANUAL.md#join-a-network).
4. **Check.** Each unit exchanges one signed message with one Centinela. Cut the power and repeat: the message counter must not go back.
5. **If a unit is lost or sold**, the site changes its key in all the others the same day: `provision.py rekey --lost`. Then the lost one is out.
6. **A repaired unit** goes out without a key and comes back as if it were new.

### The seal of the ARIS Alliance

The seal says *Certified*. **None of our models is verified, so no unit carries it.**

| When | Plate | Who |
|---|---|---|
| Prototypes and first batches | `marking/*-prototype.svg`. The place of the seal is empty | Station 6 |
| The ARIS Alliance verifies model **and** revision, in writing | We make the `verified` artwork, with the file `alliance-seal.svg`, 12 mm wide or more, whole and in one colour | The person in charge of compliance, who keeps the letter |
| From then on | Station 6 fits verified plates, **only** in units built with that revision | Station 6 checks the revision |
| Units already sold | They keep their plate, unless the Alliance says in writing that they are the same as the verified model | Compliance |
| Radio, antenna, power, protocol or security change | New revision letter, back to the empty plate, verify again | Compliance |

* Our own boards do not carry the symbol of ARIS Radio. That one belongs to the boards of the ARIS project.
* The seal does not replace CE, FCC or the class mark of the drone.
* If the drone has to carry other marks (CE, class, registration of the operator), they go on their own label, not on this plate.

## Test record

One sheet per unit. Without all the values, it does not leave.

| Test | Value | Passes when |
|---|---|---|
| Mass, ready to fly | g | Within 5 % of the table. **Mini: under 250 g on a checked scale** |
| Centre of gravity | mm | Within 5 mm of the drawing |
| Resistance between battery + and - without battery | ohm | No short |
| Current at rest | A | Within 20 % of the first good unit |
| Motor order and direction | 1-4 | Right, **without propellers** |
| Match of each 868 MHz antenna | dB | -10 or better |
| ARIS: 1000 messages at 100 m | % received | 99 or better, video on |
| Remote identification | - | A telephone reads the right serial |
| Halt: 5 cuts, and 1 with the autopilot disconnected | ms | Under 200 each |
| Compass, with motors at half power | degrees | Error under 10 |
| Water: 10 l/min for 5 min, from above. Micro and larger | - | Dry inside. This is not an IP certificate |
| Tethered flight, 3 min | m/s2 | Vibration under 30, no clipping |
| Temperatures after it | C | Motors under 80, ESC under 90 |
| Firmware, parameters and photographs | version | Saved with the serial number |

### Centinela and Nest

| Test | Passes when |
|---|---|
| Earth to every metal part | Under 0.1 ohm |
| Main supply cut | It goes on for 4 h, and warns the server |
| Match of the antennas, measured at the box | -14 dB or better |
| Water, 10 min | Dry box |
| Nest: 100 landings by hand, dropped from 50 mm at different points | 100 charging contacts made |
| Nest: wrong resistor, wet contacts, reversed polarity | No voltage |

## Time and cost of one unit

Parts at the price of one unit, calculated from the `BOM.csv` files. Work is an estimate.

<!-- cost -->
| | Parts | Printing | Work by hand |
|---|---|---|---|
| Nano | 284 EUR | 6 h | 3 h |
| Mini | 394 EUR | 9 h | 3 h |
| Micro | 901 EUR | 16 h | 6 h |
| Plus | 1924 EUR | 55 h | 12 h |
| Pro | 7291 EUR | 130 h | 20 h |
| Centinela | 2567 EUR | 45 h | 14 h, and 1 day to install |
| Nest XS, S, M, L | 174, 263, 394, 657 EUR | 5, 9, 28, 50 h | 3 to 6 h |

Tests, spoiled parts, tax and transport are not included. Add 30 % for the first five.
<!-- /cost -->

## Suppliers

* `BOM.csv` has a column `origin`. *Unverified* means that we read it somewhere or suppose it. Ask the seller for a certificate of origin.
* Most motors, propellers, ESC, batteries and small cameras come from China. Some public customers and the United States do not accept that. The column `non_chinese_alternative` gives the option when we found one. For motors of these sizes we have not looked for one in detail.
* Buy motors and cells for the whole batch at once, from one lot, plus 10 %.

## Batteries

* Charge with a person present, on a surface that does not burn, until a type of battery has 50 cycles without trouble.
* Store at 3.8 V per cell. Take out of use at 80 % of the capacity, or if it is swollen or has been hit.
* The packs of the Micro and the Plus are built of welded cells. Order them from a pack maker with transport tests UN 38.3. Do not solder on cells.
* The Pro carries 977 Wh in two packs of 488 Wh. Both go as dangerous goods: ask the carrier first.
