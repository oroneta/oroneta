# Pluma

**Pluma** (*feather*) is the small radio of the Nano, Mini and Micro drones. It speaks [ARIS](https://github.com/aris-radio), the open radio created for this project. The smallest ARIS board, the Nano, is 54.5 mm long and does not fit in them.

> **Revision A, never built.** Tools checked the design. Nobody has soldered, powered or measured one. An RF engineer must review it before you order. Build five, and follow [the bring-up](docs/BRING-UP.md).

![Pluma](renders/pluma.png)

The pictures are computer renders.

| | |
|---|---|
| Size | 30 x 30 mm, corners R3, 4 x M2 on 25.5 x 25.5 mm. About 4 mm high with the connector |
| Weight | 4 to 4.5 g, estimate (limit 6 g) |
| Radio | One, RFM95W (SX1276). Same board for 868 and 915 MHz: only the module changes |
| Processor | STM32F411CEU6, 8 MHz crystal, ARIS pin map: runs the published `arisr-stm32f411` firmware unchanged |
| Supply | 4.5 to 5.5 V from the flight stack. 41 mA receiving, 151 mA at 20 dBm (calculated) |
| Host | Serial, 3.3 V, 115200 baud, JST-SH of 6 pins |
| Antenna | U.FL |

## Connector J1

| Pin | Mark | What |
|---|---|---|
| 1 | 5V | Supply in |
| 2 | GND | |
| 3 | TX | Pluma speaks: to the RX of the host |
| 4 | RX | Pluma listens: to the TX of the host. 3.3 V |
| 5 | RST | Leave open, or pull to GND to reset |
| 6 | BT | Leave open, or 3.3 V during a reset to load firmware through TX and RX |

Four wires are enough to fly. With six, the host can update the radio.

## Rules

* **Never transmit without an antenna.** It can destroy the radio.
* Tick the band of the module on the underside, 868 or 915 MHz, and use the matching antenna. Write the serial number or the date in the white field.
* Screw heads and collars: 4 mm at most, or soft rubber of 4.8 mm. No metal, battery or cable near the antenna whip.
* The JST-SH and the U.FL do not lock. Put a drop of neutral silicone on both plugs, and tie each cable to the frame within 30 mm.

## Which set to order

Both have the same copper, holes and parts. Only the white ink of the underside changes.

| Set | On the underside | When |
|---|---|---|
| `outputs/prototype` | PROTOTYPE, NOT VERIFIED | **Now.** Tests and development. Not for sale |
| `outputs/verified` | Seal of the ARIS Alliance | **Not yet.** Only after the ARIS Alliance has verified `PLUMA rev A` and put it in its public list. Today it verifies nobody |

The seal means *verified*. Putting it on a board that is not would be false, also on a sample or in a photo for a customer. Until then you may say "works with ARIS", once the tests show it.

Each set has gerbers and drill, positions, and its ERC and DRC reports. `renders/pluma-verified-bottom.png` shows how the seal will look: do not publish it before then.

## Files

| | |
|---|---|
| `pluma.kicad_pro` | Open it with KiCad 8 |
| `outputs/` | Schematic (PDF), parts list, STEP, and the two sets below |
| [ARIS-COMPLIANCE.md](ARIS-COMPLIANCE.md) | The ARIS requirements, point by point: by design, to test, missing |
| `renders/` | Pictures and `pluma.glb` |
| [docs/DESIGN.md](docs/DESIGN.md) | Why it is like this: parts, supply, antenna line, and the two-radio question |
| [docs/BRING-UP.md](docs/BRING-UP.md) | First five boards, step by step |
| `tools/` | The scripts that write the board. `build.sh` overwrites hand edits |

## Licence and marks

[CERN-OHL-S-2.0](LICENSE). Derived from the ARIS Nano, (c) ARIS Alliance, <https://github.com/aris-radio/hardware>. Changed by Oroneta on 2026-12-24: size, supply, connectors, pads, module position, marks. If you distribute it changed, publish your sources under the same licence. The lettering is Plus Jakarta Sans (SIL OFL).

The Oroneta swallow and the seal of the ARIS Alliance are not under that licence. If you make your own version, take both off.

Pluma has no CE, FCC or other approval.
