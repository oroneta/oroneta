# Firmware of the charge board

The program of the [charge board](../../hardware/boards/charge-6s). It decides if the feet are joined to the battery. The Nest limits current and voltage, and the cut for too much voltage is hardware.

> 1,528 checks pass on a computer. The program for the STM32G031 compiles and **has never run on a chip**.

```bash
make test
make board      # needs arm-none-eabi-gcc
```

**The program is built for one model:** `make board MODEL=CHARGE_MICRO`. Without it, for the Mini, and the Plus has the same limits. The number of cells does not tell a Pro from two Minis, so nothing is guessed. The board of this folder is only for 6 cells: Nano, Micro and Pro need their own.

| Model | Cells | Full cell | Full current up to | Opens at | Closes again under |
|---|---|---|---|---|---|
| Nano, Micro | 3, 4 LiHV | 4.35 V | 40 C | 45 C | 41 C |
| Mini, Plus | 6 | 4.20 V | 50 C | 60 C | 56 C |
| Pro | 2 x 6 | 4.20 V | 40 C | 45 C | 41 C |

At 41 C the current is still limited to 80 %, so the heat falls before it opens again. Ave lets a Micro fly at 38 C: it charges fully before that.

It opens under 0 C, at the limit of the table, with a battery under 3.0 V per cell or 0.03 V over a full cell, with too much voltage on the feet, or when it orders to conduct and nothing flows. Once a second it writes `$C,state,reason,feet mV,battery mV,C,percent*xx`; `percent` is the part of the full current that the battery may take. Letters it obeys: `O` opens, `G` allows again.
