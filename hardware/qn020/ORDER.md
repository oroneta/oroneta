# Order for one Nano (QN020)

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **321 EUR** at the price of one unit, without printing service, tax or transport. Prices were read or estimated on 2026-12-24.

## 1. Before you pay

* **Read the safety rules above.**
* The battery: GNB 850 mAh 3S 60C, long type, 73 x 24 x 18 mm, 56 g. There is a 120C pack of the same capacity that is thicker: it does not fit. **Measure the capacity of the first one**: the 7 minutes need 795 mAh or more.
* The propeller of 51 mm: its mass is an estimate. Measure it: the ring is made for 1.2 mm of space around it.
* **Do not order the board of the landing sensor** before the [table test](../PRODUCTION.md#step-one-the-landing-sensor-on-a-table) has passed. We have no full data sheet.
* Print one pair of rings first. Check that it is round and weigh it.
* No remote identification is fitted: indoors only.

## 2. Print service

| File | Pieces | Settings |
|---|---|---|
| **PA6-CF or PA12-CF, FDM. Nylon powder (SLS or MJF PA12) also works, but then recalculate the mass** | | |
| `stl/frame.stl` | 1 | solid, 4 walls; supports under arms and spokes |
| **ASA, very light grey, FDM (or night blue for the dark finish)** | | |
| `stl/rings_left.stl` | 1 | two lines of 0.3 mm, printed on its lip; never carbon filled: it holds an antenna |
| `stl/rings_right.stl` | 1 | two lines of 0.3 mm, printed on its lip; never carbon filled: it holds an antenna |
| `stl/canopy.stl` | 1 | 0.55 mm wall; one screw, for the battery |
| `stl/fin_left.stl` | 1 | holds nothing |
| `stl/fin_right.stl` | 1 | holds nothing |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/ring_edge_left.stl` | 1 | second colour of the ring: load both files together, or paint it |
| `stl/ring_edge_right.stl` | 1 | second colour of the ring: load both files together, or paint it |
| **ASA, graphite, FDM** | | |
| `stl/heel_a.stl` | 2 | solid; its tongue is glued inside the ring |
| `stl/heel_b.stl` | 2 | solid; its tongue is glued inside the ring |
| `stl/belly.stl` | 1 | 0.55 mm wall |
| `stl/mask.stl` | 1 | 0.55 mm wall: chin, eye tunnel and brow in one |
| `stl/net.stl` | 4 | one line of 0.4 mm; glued in the ring, under the propeller |
| **PETG, smoked, clear enough to guess the boards behind, FDM** | | |
| `stl/hood_left.stl` | 1 | 0.55 mm; or polycarbonate sheet formed over this part |
| `stl/hood_right.stl` | 1 | 0.55 mm; or polycarbonate sheet formed over this part |
| **PETG, clear or violet, FDM** | | |
| `stl/light_line.stl` | 1 | over a violet LED strip; glued on the hood |
| **PETG black, FDM** | | |
| `stl/battery_tray.stl` | 1 | 0.8 mm; held by the front and rear screws of the boards |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.*

## 3. Turned feet

4 pieces, brass, dome 4.4 mm with a pin of 1.5 mm for the wire, 0.3 g, shape in `step/foot_contact.step`, nickel 3 um and hard gold 0.5 um. For the first tests a plain brass domed nut or screw of the same size is enough.

## 4. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 4 | BETAFPV LAVA 1104 7200KV | 13 EUR | [shop or maker](https://betafpv.com/collections/1102-1104-motors/products/lava-series-1104-brushless-motors) | China (unverified) |
| 4 | Gemfan D51 ducted 5-blade, 51 mm, 1.5 mm shaft, 2 CW + 2 CCW | 1 EUR | [shop or maker](https://www.gfprops.com) | China (unverified) |
| 1 | MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board | 82 EUR | [shop or maker](https://micoair.com/flightcontroller_micoair743v2_aio_35a/) | China (unverified) |
| 1 | GNB 850 mAh 3S LiHV 11.4 V 60C (GNB8503S60AHV), XT30, 73x24x18 mm | 13 EUR | [shop or maker](https://www.hobbyrc.co.uk/gnb-850mah-3s-60c-lihv-battery-xt30) | China (unverified) |
| 1 | 868 MHz quarter-wave wire, 82 mm, laid under the lip of the left front ring, U.FL lead | 4 EUR | any | unknown |
| 1 | Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video) (replaceable: plugs into two 7-pin sockets) | 15 EUR | [shop or maker](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) | China (unverified) |
| 1 | 2.4 GHz video antenna, wire of 31 mm under the lip of the right front ring, U.FL lead | 3 EUR | any | unknown |
| 1 | MicoAir MTF-02P optical flow and 6 m lidar | 20 EUR | [shop or maker](https://www.rotorama.com/product/micoair-mtf-02p) | China (unverified) |
| 1 | Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave | 14 EUR | [shop or maker](https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3) | China (unverified) |
| 1 | ELRS 2.4 GHz receiver for the safety pilot | 14 EUR | [shop or maker](https://www.expresslrs.org) | unknown |
| 1 | White 0.5 W light under the eye, green strobe in the tail, violet line | 5 EUR | any | unknown |
| 1 | Wires, XT30, 220 uF 25 V capacitor, strap | 5 EUR | any | unknown |
| 1 | Epoxy, clear UV lacquer, silicone, thread lock | 4 EUR | any | unknown |

Buy one spare of each: motor, propeller set (three) and antenna.

## 5. Screws and small things

* 16 x M2x4 button screw, titanium or A2 (motors)
* 4 x M2x12 (boards and battery tray)
* 8 x M2 soft spacer, 3 to 4 mm (boards)
* 1 x M2x8 (canopy) and 1 x M2x5 (head)
* Epoxy, 10 g (rings, heels, nets, belly)
* Blue thread lock, neutral silicone, 3M 200MP tape, kapton, heat-shrink.

## 6. Boards and plates of our own

* 1 x Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm
* 1 x Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)
* 1 x Marking plate 27x18x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Order Pluma from `../pluma` first and follow its bring-up page. The state of the others is in `../boards/README.md`. Do not order them until their design has been reviewed. The marking plate goes out from `../marking/QN020-prototype.svg`, **without the seal**.

## 7. When it arrives

1. Weigh each printed part and compare it with the README.
2. Try every screw in its insert.
3. Measure the screw circle of one motor before you print the mounts.
4. Write the lot of motors, batteries and boards in the record.
