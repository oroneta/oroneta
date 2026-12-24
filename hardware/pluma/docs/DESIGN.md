# Design notes

Revision A, never built. Every figure is calculated or from a datasheet, unless it says otherwise.

## What comes from ARIS and what is new

| Same as the ARIS Nano | New in Pluma |
|---|---|
| Processor, crystal, radio module and pins | 5 V input for a drone: surge protection, filter, tougher regulator |
| Light colours and meaning | No USB: SWD pads, or the host loads the firmware |
| Antenna line of 0.38 mm | 1.0 mm board instead of 1.6: about 1 g less |

PB5 stays open. The firmware pulls it up and reads "no SX126x here", as [its source](https://github.com/aris-radio/firmware-core) says. The SPI host port is not brought out.

## Which radio module

| Module | Size | Result |
|---|---|---|
| **HopeRF RFM95W** (SX1276) | 16 x 16 mm | **Chosen.** ARIS uses it on all its boards. Switches its antenna by itself. One footprint, two bands |
| [Seeed Wio-SX1262](https://files.seeedstudio.com/products/SenseCAP/Wio_SX1262/Wio-SX1262_Module_Datasheet.pdf) | 11.6 x 11 mm | Smaller, and a candidate for revision B. Its `RF_SW` pin needs a control signal that the firmware does not have. The datasheet is ambiguous about tying it high |
| [Heltec HT-RA62](https://resource.heltec.cn/download/HT-RA62/HT-RA62(Rev1.1).pdf) (SX1262) | 16 x 17 mm | No size gain, and it has RXEN and TXEN pins, which ARIS advises against |

An SX1276 may send at 20 dBm only 1 % of the time. Above that the firmware lowers it to 17 dBm.

## Supply

`5 V -> reverse diode -> surge diode -> ferrite -> 10 uF -> 3.3 V regulator -> planes`

* **Surges.** Motor controllers put spikes on the 5 V rail. The SMF5.0A holds them to 9.2 V at 21.7 A. The TLV767 stands 18 V, while the regulator of the ARIS Nano stands 6.5 V.
* **Noise.** The ferrite (600 ohm at 100 MHz) and 10 uF take the high part. The regulator rejects 70 dB at 1 kHz and 46 dB at 1 MHz ([datasheet](https://www.ti.com/lit/gpn/tlv767)).
* **Reversed supply.** The first diode blocks it.
* **Sustained voltage.** 5.5 V at most: above about 6.4 V the surge diode conducts all the time and burns.

| At 3.3 V | Receiving | Sending, 17 dBm | Sending, 20 dBm |
|---|---|---|---|
| Radio ([datasheet](https://cdn.sparkfun.com/assets/learn_tutorials/8/0/4/RFM95_96_97_98W.pdf)) | 10 to 12 mA | 87 to 90 mA | 120 mA |
| Processor at 96 MHz (estimate) | 27 mA | 27 mA | 27 mA |
| Lights | 2 mA | 4 mA | 4 mA |
| **Total** | **41 mA** | **121 mA** | **151 mA** |
| Heat in the regulator, 4.6 V at its input | 0.05 W | 0.16 W | 0.20 W |

* **Heat.** 0.20 W without a pause is some 16 C above the air (77.7 C/W, on the larger test board of the maker). At the 1 % duty cycle of EU868 it is about 4 C. ESC heat matters more: keep Pluma out of the stack above the ESC, or leave 5 mm of moving air.
* **Lowest input.** About 3.9 V at 151 mA (0.35 V in the diode, 0.21 V in the regulator, scaled from its value at 1 A). So the rail can dip 1 V without a reset. Measure it.

## Antenna line, 50 ohm

Stack: 4 layers, 1.0 mm. Outer copper 35 um, **7628 prepreg of 0.21 mm between layers 1 and 2**, er 4.4, ground on layer 2, 3.3 V on layer 3.

| | |
|---|---|
| Line | 0.38 mm wide, 0.20 mm to the ground at its sides |
| Impedance | **49.6 ohm** (coplanar over ground), 49.4 ohm (microstrip formula). Solder mask takes off 1 to 2 ohm |
| All tolerances against it | 43 to 57 ohm: return loss of 23 dB or better |
| Length | 7.5 mm, 0.04 of a wavelength. Ground vias along both sides |

Run `tools/impedance.py` to repeat it. We did not find the factory's published drawing for a 1.0 mm stack. **Ask the factory to confirm the 0.21 mm**, and order controlled impedance. With another value, recalculate the width.

Other care for the radio: solid ground on layer 2 with no slots, only ground on top under the module, supply and connector in the corner opposite the antenna.

## Marks on the underside

* Seal, `PLUMA rev A` and `ARIS v3`, as ARIS asks. No symbol of ARIS Radio.
* White ink is enough: at 13 mm the thinnest line of the seal is 0.20 mm, and the factory asks for 0.15. Copper with ENIG would need the mask open over the ground plane, for no gain.
* `tools/export.sh` makes the second set by replacing the text PROTOTYPE with the seal. Nothing else changes.
* No stitching vias under the letters of the seal. Some covered vias remain under its middle.

## Order

* 4 layers, 1.0 mm, ENIG, black mask, white ink. Track 0.15 mm, gap 0.13 mm, hole 0.3 mm.
* Parts on one side. The underside is flat: insulate it if it lies on metal or carbon.
* LCSC/JLCPCB stock seen on 2026-12-24: every part in stock **except the radio module** (0 for both bands). [Farnell](https://uk.farnell.com/hoperf/rfm95w-868s2/transceiver-868mhz-fsk-ook/dp/2759294) showed 1,073 units of the 868. Send the modules to the assembler, or solder them by hand.
* `bom.csv` gives the country of each **brand**. The country of manufacture can differ: ask the seller for it.
* The radio module is Chinese. That can close some public tenders, and the United States: see `docs/regulation`.

| Main part | Link |
|---|---|
| STM32F411CEU6 | [C60420](https://jlcpcb.com/partdetail/C60420) |
| TLV76733DRVR | [C2848334](https://jlcpcb.com/partdetail/C2848334) |
| SM06B-SRSS-TB | [C160405](https://jlcpcb.com/partdetail/C160405) |
| U.FL-R-SMT-1(10) | [C88373](https://jlcpcb.com/partdetail/C88373) |
| ABM8AIG-8.000MHZ-8-V1R-T | [C5366745](https://jlcpcb.com/partdetail/C5366745) |
| RFM95W-868S2 / 915S2 | [C22365863](https://jlcpcb.com/partdetail/C22365863) / [C7598791](https://jlcpcb.com/partdetail/C7598791) |

## Pluma Duo: two radios, for Plus and Pro

On paper only. The question: is an ARIS Classic with a radio in its slot good enough?

**For the prototypes, yes. For series, no.**

| | ARIS Classic + slot | Pluma Duo |
|---|---|---|
| Size | 76 x 50 mm, plus the radio that sticks out | 36 x 36 mm, as already drawn in the Plus |
| Firmware | Ready: radio 2 is an SX1276 on PA2, PA1 and PB1 | The same |
| Vibration | Weak: a second board standing on a 2.54 mm socket | Good: everything soldered |
| Work | A small slot board with an RFM95W | A new board: this design plus a second module on the underside |

* The second radio **must be an SX1276**: radio 2 has no BUSY wire, so an SX1262 cannot go there. The RFM95W fits.
* **Neither board can receive on one layer while it sends on the other.** The two channels are 1.2 MHz apart. The SX1276 rejects 71 dB at 1 MHz, so a neighbour above about -35 dBm deafens it. At 20 dBm that needs 55 dB between antennas, and half a metre gives about 25 dB. Plan the traffic for it: Trino repeats what was lost.
* Two radios sending at once would take 270 mA. The regulator of Pluma can give it. That of the Classic is specified for 250 mA in its slot, not with both radios sending.
* The backbone channel allows 27 dBm. An SX1276 gives 20. More needs an amplifier and a filter: another design.

Next step: fly the Plus prototype with a Classic, measure, and then draw Duo.

## Risks for the RF engineer to look at

1. Stack thickness and impedance with the real factory.
2. The RFM95W has no shield, and it flies centimetres from motor controllers and a 2.4 GHz video transmitter. The STEP and the pictures show a metal lid that is not on every version. Measure the sensitivity with motors running.
3. No matching parts and no surge protection on the antenna line. A short whip on a 2" frame has a poor ground.
4. Harmonics at 20 dBm: only the filter inside the module.
5. Crystal start-up at the temperature limits.
6. Reset and radio clock. A long reset line can pick up the transmitter: the build refuses one over 42 mm or under the radio, and it is now 19 mm. The SPI clock is 30 mm long and passes under the module, on the underside: check that it does not raise the noise of the receiver.
