# SPDX-License-Identifier: MIT
# make        the programs for this computer (build/)
# make test   every test, with the address and undefined behaviour sanitizers
# make nest-server  the pretend Nest against the real server. Needs node
# make shell-board  the program of the shell board, for its STM32
# make homes  writes spec/home-vectors.json again, with the code of the server. Needs node
# make chain  the whole chain with the real server. Needs node
# make sitl   against the real ArduCopter, simulated: make sitl SITL=/path/to/arducopter. It downloads nothing
# make sitl-dry  the same script with the pretend copter: only tests the script
# make size   what the core takes in a Cortex-M4
B      := build
CFLAGS ?= -O2 -g
WARN   := -std=c99 -Wall -Wextra -Wpedantic -Wshadow
SAN    := -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined
TRINO  := trino/trino.c trino/aris_host.c
CORE   := ave/core/ave.c ave/core/geo.c ave/core/way.c ave/core/mav.c ave/core/conf.c $(TRINO)
NEST   := $(wildcard nest/core/*.c)
HEAD   := $(wildcard trino/*.h ave/core/*.h ave/test/*.h *.h) Makefile
ARM    ?= arm-none-eabi

all: $(B)/ave $(B)/nest
$(B)/ave: ave/port/host/main.c $(CORE) $(HEAD) | $(B)
	$(CC) $(WARN) $(CFLAGS) -o $@ $< $(CORE) -lm
$(B)/fake_copter: ave/test/copter_udp.c $(CORE) $(HEAD) | $(B)
	$(CC) $(WARN) $(CFLAGS) -o $@ $< $(CORE) -lm
$(B)/vectors.h: ../spec/trino-vectors.json trino/vectors/to_c.py | $(B)
	python3 trino/vectors/to_c.py $< > $@
$(B)/test_trino: trino/test/test_trino.c $(B)/vectors.h $(TRINO) $(HEAD)
	$(CC) $(WARN) $(SAN) -I$(B) -o $@ $< $(TRINO)
$(B)/test_ave: ave/test/test_ave.c $(CORE) $(HEAD) | $(B)
	$(CC) $(WARN) $(SAN) -o $@ $< $(CORE) -lm
$(B)/homes.h: ../spec/home-vectors.json ave/test/homes_to_c.py | $(B)
	python3 ave/test/homes_to_c.py $< > $@
$(B)/test_way: ave/test/test_way.c $(B)/homes.h $(CORE) $(HEAD)
	$(CC) $(WARN) $(SAN) -I$(B) -o $@ $< $(CORE) -lm
$(B)/test_pulses: ave/test/test_pulses.c ave/port/pulses.h charge/charge.c charge/charge.h $(CORE) $(HEAD) | $(B)
	$(CC) $(WARN) $(SAN) -o $@ $< charge/charge.c $(CORE) -lm
$(B)/ave_san: ave/port/host/main.c $(CORE) $(HEAD) | $(B)
	$(CC) $(WARN) $(SAN) -o $@ $< $(CORE) -lm
$(B):
	mkdir -p $@

# The pretend deck is only a tool: without sanitizers it is ten times faster. The program of the Nest has them
$(B)/nest: nest/port/host/main.c $(NEST) $(wildcard nest/core/*.h) $(TRINO) $(HEAD) | $(B)
	$(CC) $(WARN) $(CFLAGS) -o $@ $< $(NEST) $(TRINO) -lm
$(B)/deck.o: nest/test/board.c nest/test/board.h nest/core/xy6020.h charge/charge.h Makefile | $(B)
	$(CC) $(WARN) -O2 -g -c -o $@ $<
$(B)/test_nest: nest/test/test_nest.c $(B)/deck.o $(NEST) $(wildcard nest/core/*.h) charge/charge.c charge/charge.h $(TRINO) $(HEAD)
	$(CC) $(WARN) $(SAN) -o $@ $< $(B)/deck.o $(NEST) charge/charge.c $(TRINO) -lm

$(B)/test_post: nest/test/test_post.c nest/core/post.c nest/core/line.c nest/core/shell.c $(wildcard nest/core/*.h) test.h | $(B)
	$(CC) $(WARN) $(SAN) -o $@ $< nest/core/post.c nest/core/line.c nest/core/shell.c -lm
# The program of hardware/boards/nest-shell, STM32G031K8. Compiled, never run
STM := halt/port/stm32g031
shell-board: | $(B)
	$(ARM)-gcc -std=gnu99 -mcpu=cortex-m0plus -mthumb -Os -Wall -Wextra -Wshadow -ffreestanding -fno-tree-loop-distribute-patterns -ffunction-sections -Wl,--gc-sections -nostartfiles -nostdlib -T $(STM)/flash.ld -o $(B)/shell.elf nest/port/stm32g031/main.c nest/core/post.c nest/core/line.c nest/core/shell.c $(STM)/start.c -lgcc
	$(ARM)-objcopy -O binary $(B)/shell.elf $(B)/shell.bin && $(ARM)-size $(B)/shell.elf

# Every part alone, several at once. JOBS=1 if you want to read them in order
JOBS ?= 6
WAYS  := $(addprefix way-,1 2 3 4 5 6 7 8 9 10 11 12)
DECKS := $(addprefix nest-,land why shell break rain long)
test:
	@$(MAKE) --no-print-directory -j$(JOBS) $(WAYS) $(DECKS) t-mav t-trino t-ave t-pulses t-post t-centinela t-port
	@echo "all good"
$(WAYS): way-%: $(B)/test_way
	$(B)/test_way $*
$(DECKS): nest-%: $(B)/test_nest
	$(B)/test_nest $*
t-mav:
	python3 ave/test/mav_check.py
t-trino t-ave t-pulses t-post: t-%: $(B)/test_%
	$<
t-centinela:
	python3 centinela/test_centinela.py
t-port: $(B)/ave_san $(B)/fake_copter
	python3 ave/test/test_port.py $^

# the pretend Nest against the door of the real server. Needs node
nest-server: $(B)/test_nest
	node nest/test/door.mts $<

homes:
	node ave/test/homes.mts

chain: $(B)/ave_san $(B)/fake_copter
	python3 ave/test/test_chain.py $^

sitl: $(B)/ave_san
	@test -f "$(SITL)" || { echo "SITL=/path/to/arducopter is missing. See 'ArduPilot SITL' in README.md"; exit 1; }
	python3 ave/test/sitl.py $< --bin $(SITL)
sitl-dry: $(B)/ave_san $(B)/fake_copter
	python3 ave/test/sitl.py $< --fake $(B)/fake_copter

size: | $(B)
	mkdir -p $(B)/arm
	cd $(B)/arm && $(ARM)-gcc -std=c99 -Wall -Wextra -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 -Os -ffunction-sections -fdata-sections -c $(addprefix ../../,$(CORE)) ../../ave/test/ram.c
	$(ARM)-size -t $(filter-out %ram.o,$(addprefix $(B)/arm/,$(notdir $(CORE:.c=.o))))
	@$(ARM)-nm -S $(B)/arm/ram.o | awk '{ printf "RAM of ave_t: %d bytes\n", ("0x" $$2) + 0 }' | grep -v ' 0 ' || $(ARM)-nm -S $(B)/arm/ram.o

clean:
	rm -rf $(B)
.PHONY: all test $(WAYS) $(DECKS) t-mav t-trino t-ave t-pulses t-post t-centinela t-port shell-board nest-server homes chain sitl sitl-dry size clean
