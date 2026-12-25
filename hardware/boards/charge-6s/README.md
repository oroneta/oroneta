# Charge board 6S

It joins the metal feet of the drone to its battery, only when it is on a Nest and all is well. One board for the Micro and the Plus: only the resistor R1 changes.

> **Revision A, never built.** Lithium batteries burn. Do the first charges outside, on sand, with somebody watching.

![Charge board](renders/charge-6s.png)

| | |
|---|---|
| Size | 32 x 20 mm, 1.0 mm board |
| Current | Micro 7.5 A. Plus **13.5 A, not 15**, until one has been measured |
| Heat | About 0.3 W at 7.5 A, 0.8 W at 13.5 A in the power path, and 1.0 W more while it balances (calculated) |
| Balance | 40 mA for each cell. Enough only with one full charge a day, held at 25.2 V for 1 hour |
| Who limits the current and the voltage | **The Nest.** This board only opens and closes |

## What it does

1. The Nest reads R1 between the feet, with the power off: 4.7 kohm Micro, 10 kohm Plus. No resistor, no power.
2. The board sees the voltage of the feet, waits 1 second and joins them (Q1).
3. Q2 works as an ideal diode: the battery never comes out through the feet, so they are not live in flight.
4. It opens under 0 C and at 60 C. Every second it sends the drone computer the temperature and the **percentage of the current allowed**: 100 up to 50 C, then down to 0 at 60 C. The computer passes it to the Nest. If the Nest hears nothing for 30 s, it goes down to 0.2 C-rate.
5. **Hardware only, without the program:** if one cell passes the limit of U3 (BQ77216), Q1 opens.

`J2` LINE: serial, 9600 baud, one wire. `$C,state,reason,feet mV,battery mV,C,percent*xx`. The letter `O` opens the board, `G` lets it charge again.

## Pads

The square pad is number 1. There was no room to print the names of the small ones.

| Pads | From the square one |
|---|---|
| FEET +, BAT +, GND | Power. GND takes both the wire of the feet and the wire of the battery |
| J1, underside | Balance: GND, then + of cell 1 to + of cell 6. **Check the order twice before joining the battery** |
| J2 | LINE, GND, EXT (3.3 V from the drone computer, to talk away from the Nest) |
| J3 | NTC, GND |
| J4 | 3V3, SWDIO, SWCLK, NRST, GND |

## What to know

* The board cannot lower the current. If the Nest does not obey the percentage, the only defence is to open at 60 C.
* If Q1 fails in short circuit, only the voltage limit of the Nest is left. The Nest must check that the current stops when the board says "open".
* **Before ordering**, read pins 4 to 6 of the HY2213-BB3A in its own data sheet. Here they come from the HY2212, of the same family.
* Pads BAT +, FEET + and GND carry all the current: 18 AWG on the Micro, 14 AWG on the Plus.

## First power-on

1. **No supply.** FEET + to BAT + and each one to GND: no short circuit. FEET + to GND: 4.7 or 10 kohm.
2. **Instead of a battery**: six resistors of 1 kohm in series over a supply of 22 V, limit 0.1 A, joined to J1. BAT + from the same supply. 3.25 to 3.35 V on the pad 3V3.
3. **Load** `firmware/charge` (`make board`). The NTC of 10 kohm on J3. Read the line on J2.
4. **Feet** from a second supply, 25.2 V, limit 0.2 A. After 1 s, Q1 conducts. Take it off: FEET + falls to zero, although BAT + has voltage.
5. **Temperature.** Resistors instead of the NTC: 28.8 kohm (0 C), 4.1 kohm (50 C) and 3.0 kohm (60 C). Compare with the line.
6. **Too much voltage.** Raise one cell slowly with a separate supply. Q1 must open near 4.275 V in that cell. **Do it for each of the six cells, and with the program stopped too.**
7. **Balance.** Cell at 4.22 V: 40 mA through its resistor. The six at once for 1 hour: no part over 90 C.
8. **Real battery**, half full, outside: 1 A, then 3, then 7.5, measuring the temperature. For the Plus, go up to 13.5 A only if at 10 A the board stays under 75 C.
