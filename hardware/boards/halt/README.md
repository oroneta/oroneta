# Halt

**Halt** ends a flight without the autopilot. It has its own controller, its own radio and its own cell. When the flight observer presses ARM and then CUT within 3 seconds, it opens the [battery switch](../switch-6s) and the motors stop.

> **Revision A, never built.** Tools checked the design. The program passes its tests on a computer and has never run on a chip. **On a Micro and a Plus, the drone falls.** Read [what happens when one thing fails](docs/FAILURES.md) first.

![Halt](renders/halt.png)

| | |
|---|---|
| Size | 30 x 21 mm, 0.8 mm board. 5.8 mm high with a cell of 3.0 mm and a low antenna plug (calculated) |
| Radio | RFM98W, 434.4 MHz, LoRa SF7, 125 kHz, 10 mW. Far from the video and from ARIS. **Europe only**: the program for 915 MHz is not done |
| Processor | STM32G031K8U6 |
| Cell | 1S LiPo, about 100 mAh, at most 19.5 x 15 x 3 mm or 16 x 21 x 3 mm, under the board. Charged by the main battery through the switch |
| Current | 16 mA listening. About 5 h alone, 9 h in flight (calculated) |
| From the button to the cut | 130 ms at worst, and 200 ms more for each lost message (calculated) |
| Range | 29 dB to spare at 1 km in free sight (calculated, with assumed antennas and noise). Measure it |

The same board, with SET joined to GND, is the **handset** of the observer. Halt does not use ARIS, on purpose: it must work when everything else has failed.

## Wires

| Place | Pins |
|---|---|
| J1, JST-SH 5, to the switch | 1 ON, 2 OFF, 3 SENSE, 4 GND, 5 CHG |
| J2, JST-SH 3, to the autopilot | 1 READY (open collector), 2 GND of the autopilot, 3 empty. Isolated |
| P1, pads + and - | Cell |
| Pads P on the underside | Light of the parachute relay, only on the Pro. The relay is on its switch |
| Pads + D C R - | Programming (SWD) |
| Pads ARM CUT TEST SET GND | Buttons of the handset, to GND. On a drone, ARM to GND for 3 s takes a cut back |

## First power-on

Bench supply with current limit, multimeter, oscilloscope, ST-Link. Do steps 1 to 6 without the switch. **Stop at the first step that fails.**

1. **Look.** Bridges on U1. White dots at pin 1.
2. **No supply.** From + to GND and from + (programming) to GND: more than 1 kohm.
3. **3.8 V on P1, limit 50 mA.** Less than 25 mA. 2.95 to 3.05 V on the pad +.
4. **CHG.** Take the supply off P1, put the cell. 5 V through 1 kohm on CHG: the cell never goes over 4.15 V.
5. **Antenna on, always.** Load `firmware/halt` (`make board`) and a key: 2 bytes "HA", 2 of pair number, 16 of key at 0x0800E800. The same key on the handset, a different one for each drone. A fast red light means: no key.
6. **Link.** Two boards, one with SET to GND. The light of the drone board blinks green within 5 s.
7. **With the switch**, 12 to 25 V, limit 0.5 A and a lamp as load: follow the guide of the [switch](../switch-6s).
8. **Self-test.** Disconnect the battery 5 s, connect it, press TEST. Green on both. Then the tests of [FAILURES.md](docs/FAILURES.md), without propellers.
9. **Range.** On the ground, with the video and the ESC running. Fly only inside half of the range where no message is lost.

Radio rules, and the rules for ending a flight, change with the country. Ask before you use it.
