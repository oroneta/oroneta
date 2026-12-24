# Order for one Centinela

**Nothing of this has been built.** Order **one** set. Do not order ten before the first one has passed gate 4 of [PRODUCTION.md](../PRODUCTION.md).

Parts cost about **2567 EUR**, without foundation, crane, tax or transport.

## 1. Before you pay

* An engineer signs the mast and the foundation for the site.
* The owner of the site says where the cable and the earth are.
* For a test on a table you only need sections 3, 5 and the box. No mast.

## 2. Metal workshop

| File | Pieces | Material and finish |
|---|---|---|
| `dxf/spine_plate_8mm.dxf` | 1 | Aluminium 5083-H111, 8 mm. Edges broken 0.5 mm. Powder coat violet, close to `#4318FF`, outdoor grade. Mask 40 mm around the four centre holes and 30 mm around the antenna holes |
| `dxf/sun_shield_2mm.dxf` | 1 | Aluminium 5754, 2 mm. Powder coat night blue `#0B0B2E`, matt |
| `step/mast_cap.step`, with `dxf/mast_cap_plate_8mm.dxf` | 1 | S235: plate 8 mm and tube 88.9 x 4 mm, 180 mm long. Weld all round, a = 3 mm. Six M10 nuts welded over the holes. Hot-dip galvanised |
| `step/base_adapter.step`, with `dxf/base_plate_12mm.dxf` and `dxf/base_gusset_8mm.dxf` | 1 plate, 4 gussets | S235: tube 88.9 x 4 mm, 240 mm long. Weld all round, a = 4 mm. Six M10 nuts. Hot-dip galvanised |
| `step/box_bracket.step` | 2 | S235, strip of 6 mm, welded. Hot-dip galvanised |
| Tube 76.1 x 5 mm, EN 10219, S235 | 1, of 5000 mm | Hot-dip galvanised. Drill the 11 mm hole for the through bolt on site, and paint it with zinc |

Tell the workshop: *after galvanising, the sleeve must slide over a tube of 76.5 mm; clear the threads.*

## 3. Print service

| File | Pieces | Settings |
|---|---|---|
| **ASA, night blue `#0B0B2E` or black, FDM** | | |
| `stl/canopy_rear.stl` | 1 | 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips |
| `stl/canopy_middle.stl` | 1 | 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips |
| `stl/canopy_front.stl` | 1 | 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips |
| **ASA white, FDM** | | |
| `stl/logo_inlay.stl` | 1 | printed together with the canopy, cut at the joints |
| `stl/box_badge.stl` | 1 | glued; or white vinyl |
| **ASA, pearl or light grey, FDM** | | |
| `stl/belly_rear.stl` | 1 | 2.4 mm wall |
| `stl/belly_middle.stl` | 1 | 2.4 mm wall |
| **ASA, violet close to `#4318FF`, FDM. No carbon, no metal pigment** | | |
| `stl/belly_front.stl` | 1 | 2.4 mm wall |
| **PETG black, FDM** | | |
| `stl/board_tray.stl` | 1 | 3 mm |

Tell the print service: *units are millimetres; parts are already turned; layers of 0.2 mm; supports inside the shells are allowed; do not scale; do not glue.* `logo_inlay` goes inside the canopy as a second colour. If the service prints one colour, leave it out and paint the recess.

## 4. Buy

| Pieces | What | Price each, estimate | Link | Origin |
|---|---|---|---|---|
| 1 | Steel tube EN 10219 S235, 76.1x5.0 mm, 5 m, hot-dip galvanised | 140 EUR | any | unknown |
| 1 | AXIS M4317-PLVE panoramic 360 camera, 6 MP, PoE, IP66, IK10 | 750 EUR | [shop or maker](https://www.axis.com/en-nz/products/axis-m4317-plve) | Swedish brand, factory unverified |
| 2 | 868 MHz fibreglass omni antenna, 3 dBi, N female, about 300 mm, outdoor | 35 EUR | any | unknown |
| 2 | 2.4 GHz omni antenna, 5 dBi, N female, outdoor | 18 EUR | any | unknown |
| 1 | Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm. First version: 2.4 GHz Wi-Fi access point limited to 100 mW EIRP | 90 EUR | any | unknown |
| 1 | Lamp ring, 12 V 10 W warm white, IP67, 226 mm, with diffuser | 35 EUR | any | unknown |
| 2 | LMR-400 class coaxial cable, 6 m, N male both ends | 38 EUR | any | unknown |
| 2 | Outdoor shielded Cat6 cable, 6 m, for camera and video module | 9 EUR | any | unknown |
| 1 | Fibox ARCA 403021 polycarbonate box 400x300x210 mm, IP66, IK10, lockable | 134 EUR | [shop or maker](https://ie.rs-online.com/web/p/wall-boxes/8697891) | Finnish brand, factory unverified |
| 1 | Mounting plate for the box, galvanised steel 2 mm | 18 EUR | any | unknown |
| 1 | Raspberry Pi 5 8 GB with 32 GB industrial card or NVMe | 125 EUR | [shop or maker](https://www.raspberrypi.com/products/raspberry-pi-5/) | UK (unverified) |
| 1 | Raspberry Pi AI HAT+ 13 TOPS (Hailo-8L) | 70 EUR | [shop or maker](https://www.raspberrypi.com/products/ai-hat/) | UK, accelerator from Israel (unverified) |
| 1 | ARIS Classic board with 868 MHz radio (backbone) and a second radio module in its slot (flock) | 60 EUR | [shop or maker](https://github.com/aris-radio) | ARIS project |
| 1 | LiFePO4 battery 12.8 V 20 Ah (256 Wh), 181x77x170 mm, with BMS | 120 EUR | [shop or maker](https://static.rapidonline.com/pdf/10-9034_v1.pdf) | unknown |
| 1 | DC UPS and charger for 12.8 V LiFePO4, DIN rail, 24 V input | 110 EUR | any | unknown |
| 1 | PoE++ splitter (802.3bt, 60 W) to 24 V, or 230 V to 24 V 60 W DIN supply | 65 EUR | any | unknown |
| 1 | Industrial 5-port PoE+ switch, 12-48 V input with boost, DIN rail | 140 EUR | any | unknown |
| 2 | Coaxial gas-tube arrester, N female bulkhead, DC-3 GHz, 90 V | 28 EUR | any | unknown |
| 1 | Surge protector for Ethernet with PoE, DIN rail | 45 EUR | any | unknown |
| 1 | M20 cable glands IP68 (4) and M12 pressure-equalising vent (1) | 14 EUR | any | unknown |
| 2 | Stainless band clamps for 76 mm mast, 20 mm wide | 6 EUR | any | unknown |
| 1 | Earth lug, 16 mm2 copper lead 6 m, heat-shrink | 30 EUR | any | unknown |
| 1 | DIN rail, fuses, terminals, pigtails, ferrules | 40 EUR | any | unknown |

## 5. Screws

* 4 x M10x35, A2, with washers and lock nuts (head)
* 12 x M10x20 set screw, 2 x M10x120 with lock nut (sleeves)
* 4 x M20 anchor, length by the engineer
* 4 x M8x30 with sealing washers (box)
* 6 x M4x30 and 6 x M4 heat insert, 8 mm long, 5.6 mm outside (shells)
* 4 x M5x30 with 12 mm spacers (shield), 4 blind rivets of 3 mm (marking plate)
* 4 x M5x20 (camera), 4 x M2.5x6 and standoffs (boards)

## 6. Of our own

* 1 x Marking plate 72x44x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive

Artwork: `../marking/CENTINELA-prototype.svg`, **without the seal**.

