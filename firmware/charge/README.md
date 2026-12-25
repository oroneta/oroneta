# Firmware of the charge board

The program of the [charge board](../../hardware/boards/charge-6s). It decides if the feet are joined to the battery. The Nest limits current and voltage, and the cut for too much voltage is hardware.

> 1,079 checks pass on a computer. The program for the STM32G031 compiles and **has never run on a chip**.

```bash
make test
make board      # needs arm-none-eabi-gcc
```

It opens under 0 C, at 60 C, with a battery outside 3.0 to 4.23 V per cell, with too much voltage on the feet, or when it orders to conduct and nothing flows. Once a second it writes `$C,state,reason,feet mV,battery mV,C,percent*xx`; `percent` is the part of the full current that the battery may take. Letters it obeys: `O` opens, `G` allows again.
