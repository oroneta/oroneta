# Halt switch 6S, Micro only

The battery of the Micro goes through this board to the ESC. [Halt](../halt) opens it.

> **Revision A, never built. Only for the Micro.** It does **not** carry the current of the Plus or the Pro. They need [another one](../docs/SWITCH-PLUS-PRO.md).

![Switch](renders/switch-6s.png)

| | |
|---|---|
| Size | 24 x 24 mm, 1.0 mm board, 3.6 mm in all |
| Battery | 6S, 18 to 25.2 V |
| Current without end | 33 to 39 A in still air for 60 C more than the air (calculated, assumed 25 to 35 K/W). The Micro hovers at 11 A: 0.19 W |
| Short time | 60 A for 10 s: 43 C more (calculated) |
| Resistance | 0.94 mohm cold, 1.58 mohm hot and worst (calculated) |
| How it cuts | Two places in series, each with two BSC007N04LS6 in parallel, its own driver (LM74502), latch and supply. One place is enough to cut |
| Without Halt | It keeps its last state. With a new battery it starts **on** |

## Pads

BAT + and ESC + on both sides, 14 AWG. BAT - for a thin wire: only a few mA. ON, OFF, SNS, GND and CHG go to J1 of Halt in the same order.

There is **no protection against a battery connected the wrong way round**. Use a connector that cannot be turned.

## First power-on

1. **Look**, and measure without supply: BAT + to ESC + and each one to BAT -, more than 1 kohm.
2. **12 V, limit 0.1 A**, no load. ESC + follows BAT + in a few ms. 3.7 to 4.1 V on the bar side of D7 and of D8.
3. **Gates.** Between gate and source of Q1 and of Q2: 10 to 14 V.
4. **Cut from a generator**, 20 kHz, 3 V, through 100 ohm. On OFF for 2 ms: ESC + falls. **Pin 1 of U3 and of U4 must reach 2.2 V or more.** 2.47 V is calculated and 2.0 V is needed: this is the narrowest margin of the board. On ON for 2 ms: it returns.
5. **One pulse of 3 V on OFF**: nothing may happen.
6. **25.2 V.** Repeat. SNS: 2.6 V when on, about 1.1 V when cut, with a load of 2 kohm.
7. **One place at a time.** Bridge Q1, cut, take the bridge off, bridge Q2, cut. It must cut both times.
8. **Load.** 5, 11, 20 and 30 A, 10 minutes each, with a thermal camera. No part over 100 C. Write down the voltage between BAT + and ESC +.
9. **Cut at 30 A** with the real battery and wires, oscilloscope on both sides: under 40 V always.
10. With Halt, then in the drone without propellers.
