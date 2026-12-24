/* SPDX-License-Identifier: MIT */
/* The smallest thing that can be called a test framework. */
#ifndef TEST_H
#define TEST_H
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks, fails;
static uint32_t test_seed = 2463534242u;
static inline uint32_t xs(void) { test_seed ^= test_seed << 13; test_seed ^= test_seed >> 17; test_seed ^= test_seed << 5; return test_seed; }
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("  FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)
#define EQ(a, b) do { long long a_ = (long long)(a), b_ = (long long)(b); checks++; if (a_ != b_) { fails++; printf("  FAIL %s:%d  %s = %lld, not %lld\n", __FILE__, __LINE__, #a, a_, b_); } } while (0)
#define RUN(f) do { int b_ = fails; f(); printf("%s %s\n", fails == b_ ? "ok  " : "FAIL", #f); } while (0)
#define DONE() do { printf("%d checks, %d failures\n", checks, fails); return fails != 0; } while (0)
#endif
