# Firmware of Halt

The program of the [Halt board](../../hardware/boards/halt), for the drone and for the handset of the observer. C99, no libraries.

> 64,349 checks pass on a computer. The program for the STM32G031 compiles and **has never run on a chip**.

```bash
make test       # on this computer, with sanitizers
make board      # build/halt.bin, needs arm-none-eabi-gcc
```

| | |
|---|---|
| `core/halt.c` | Decides: messages, self-test, cut. It touches no hardware |
| `core/keep.c` | What survives a loss of power: number of restarts, and if it has cut |
| `core/cmac.c` | AES-128 and CMAC, checked with the examples of RFC 4493 |
| `port/stm32g031` | Radio, ADC, flash, watchdog |

Rules, in this order:

1. Only two signed messages cut: ARM, and HALT within 3 s. Not a lost link, nor a low cell, nor a restart.
2. Nothing takes the cut back by radio.
3. The self-test cuts for a moment, so it needs a battery just connected and a TEST from the handset.
4. Any doubt takes READY away. In the air that is only an alarm.

The key goes to the flash at 0x0800E800: `HA`, pair number (2 bytes), key (16 bytes). One key for each drone. Turn read protection on (level 1), or anybody with the board can read it.

Missing: 915 MHz, a tool to write the keys, and every test on hardware. What happens on each failure: [FAILURES.md](../../hardware/boards/halt/docs/FAILURES.md).
