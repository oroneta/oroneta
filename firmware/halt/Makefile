# make          tests on this computer, with sanitizers
# make board    program for the STM32G031K8 of hardware/boards/halt. Compiled, never run
CC ?= cc
CFLAGS = -std=c99 -Wall -Wextra -Wpedantic -Wshadow -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined
CROSS = arm-none-eabi-
test: build/test_halt
	./build/test_halt
build/test_halt: test/test_halt.c $(wildcard core/*) ../test.h
	mkdir -p build && $(CC) $(CFLAGS) -o $@ test/test_halt.c core/*.c
board: build/halt.elf
build/halt.elf: $(wildcard core/* port/stm32g031/*)
	mkdir -p build && $(CROSS)gcc -std=gnu99 -mcpu=cortex-m0plus -mthumb -Os -Wall -Wextra -Wshadow -ffreestanding -fno-tree-loop-distribute-patterns -ffunction-sections -Wl,--gc-sections -nostartfiles -nostdlib -T port/stm32g031/flash.ld -o $@ port/stm32g031/*.c core/*.c -lgcc
	$(CROSS)objcopy -O binary $@ build/halt.bin && $(CROSS)size $@
clean:
	rm -rf build
.PHONY: test board clean
