# SPDX-License-Identifier: MIT
# make        the programs for this computer (build/)
# make test   every test, with the address and undefined behaviour sanitizers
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
HEAD   := $(wildcard trino/*.h ave/core/*.h ave/test/*.h *.h) Makefile
ARM    ?= arm-none-eabi

all: $(B)/ave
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

test: $(B)/test_trino $(B)/test_ave $(B)/test_pulses $(B)/test_way $(B)/ave_san $(B)/fake_copter
	python3 ave/test/mav_check.py
	$(B)/test_trino
	$(B)/test_ave
	$(B)/test_pulses
	$(B)/test_way
	python3 centinela/test_centinela.py
	python3 ave/test/test_port.py $(B)/ave_san $(B)/fake_copter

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
.PHONY: all test homes chain sitl sitl-dry size clean
