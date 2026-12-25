# Halt switch for the Plus and the Pro

The switch of the Micro does not carry their current. These two are **schematics with a thermal calculation. There is no layout, and so nothing to order.**

| | Plus | Pro |
|---|---|---|
| Folder | [`switch-plus`](../switch-plus) | [`switch-pro`](../switch-pro) |
| Battery | 6S, 25.2 V | 12S, 52.2 V |
| Transistors at each of the two places | 4 x BSC007N04LS6 (40 V) | 4 x IPT015N10N5 (100 V) |
| Driver | LM74502 | LTC7001: the LM74502 is only for up to 60 V |
| Surge diode | SMF28A | SMDJ54A: lets 87 V through at its limit, 13 % under the 100 V of the transistors |
| Resistance, hot and worst | 1.09 mohm | 1.84 mohm |
| Hover | 18 A: 0.4 W, 4 to 7 C more | 22 A: 0.9 W, 11 to 18 C more |
| 60 A without end | 3.9 W: 47 to 78 C more | **6.6 W: 79 to 132 C more. Too hot in air: it needs metal to the frame** |
| 10 s | 120 A: 45 C more | 150 A: 28 C more |
| Space needed, estimate | About 24 x 31 mm. **The drone has 26 x 24** | 50 x 40 mm, parts on both sides |

Calculated with `tools/calc.py`. The board is assumed (5 squares of 2 oz and 1 oz copper, 12 to 20 K/W). A real layout can change it by half.

## To decide or to check before the layout

1. **Plus:** give the switch 24 x 31 mm, or accept less than 60 A without end.
2. **Pro:** a metal path of 9 K/W or better from the board to the frame, for 60 A without end.
3. **LTC7001:** its data sheet could not be opened from here. The pin numbers come from the text of a distributor and agree with a second one. Read VCC, VCCUV, OVLO and the current of its charge pump in the original before drawing. Few in stock (41 at LCSC on 2026-12-24). LCSC also sells an "LTC7001EMSE-JSM" of another maker in another package: it is **not** this part.
4. **Pro, start:** one transistor alone may take all the power while the output rises: about 4 A for 13 ms into 1000 uF. Compare it with the safe area in the data sheet of the IPT015N10N5.
5. **Pro, parachute:** its relay (CPC1017N, 60 V, 0.1 A) is here and Halt only gives it light. The maker of the parachute gives the pulse that it needs.
