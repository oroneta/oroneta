# SPDX-License-Identifier: GPL-2.0-or-later
# Nothing is written in ARIS_HOME: it belongs to another team.
ARIS_HOME ?= $(HOME)/aris/lib-protoarisr-c
B         := build
CFLAGS    ?= -O2 -g
# Table sizes of the STM32F411 module, but for PEERS: that one brings 64, and RESULTS.md shows why Oroneta needs 128
PEERS     ?= 128
LIMITS    := -DARISR_MAX_PEERS=$(PEERS) -DARISR_TX_SLOTS=4 -DARISR_RX_SLOTS=6 -DARISR_AIRQ=12
ALL_C     := -std=gnu11 -Wall -Wextra $(LIMITS) -I$(ARIS_HOME)/include -Isrc $(CFLAGS)
ARIS      := $(patsubst %,$(ARIS_HOME)/source/%.c,arisr_frame arisr_node arisr_region arisr_sec lib_arisr lib_arisr_aes lib_arisr_crypt)

all: $(B)/aris-air
$(B)/aris-air: src/main.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -o $@ src/main.c src/air.c $(ARIS) -lm
$(B)/bench: bench/bench.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -o $@ bench/bench.c src/air.c $(ARIS) -lm
$(B)/two: bench/two.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -o $@ bench/two.c src/air.c $(ARIS) -lm
$(B)/two240: bench/two.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -UARISR_MAX_PEERS -DARISR_MAX_PEERS=240 -o $@ bench/two.c src/air.c $(ARIS) -lm
$(B)/bench64: bench/bench.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -UARISR_MAX_PEERS -DARISR_MAX_PEERS=64 -o $@ bench/bench.c src/air.c $(ARIS) -lm
$(B)/bench240: bench/bench.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -UARISR_MAX_PEERS -DARISR_MAX_PEERS=240 -o $@ bench/bench.c src/air.c $(ARIS) -lm
$(B)/aris-air-san: src/main.c src/air.c src/air.h Makefile $(ARIS) | $(B)
	$(CC) $(ALL_C) -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -o $@ src/main.c src/air.c $(ARIS) -lm
$(B):
	mkdir -p $@

test: $(B)/aris-air $(B)/aris-air-san
	python3 test/test_air.py $(B)/aris-air
	python3 test/test_air.py $(B)/aris-air-san
bench: $(B)/bench $(B)/bench64 $(B)/bench240 $(B)/two $(B)/two240
	python3 bench/run.py
clean:
	rm -rf $(B)
.PHONY: all test bench clean
