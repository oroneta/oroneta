# make          tests on this computer, with sanitizers
# make board    program for the STM32G031K8 of hardware/boards/charge-6s. Compiled, never run. MODEL=CHARGE_NANO, _MICRO, _MINI (as it is), _PLUS or _PRO
CC ?= cc
CFLAGS = -std=c99 -Wall -Wextra -Wpedantic -Wshadow -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined
MODEL ?= CHARGE_MINI
CROSS = arm-none-eabi-
P = ../halt/port/stm32g031
test:
	mkdir -p build && $(CC) $(CFLAGS) -o build/test_charge test_charge.c charge.c && ./build/test_charge
board:
	mkdir -p build && $(CROSS)gcc -std=gnu99 -mcpu=cortex-m0plus -mthumb -Os -Wall -Wextra -Wshadow -ffreestanding -fno-tree-loop-distribute-patterns -ffunction-sections -Wl,--gc-sections -nostartfiles -nostdlib -DMODEL=$(MODEL) -T $(P)/flash.ld -o build/charge.elf port/main.c charge.c $(P)/start.c -lgcc
	$(CROSS)objcopy -O binary build/charge.elf build/charge.bin && $(CROSS)size build/charge.elf
clean:
	rm -rf build
.PHONY: test board clean
