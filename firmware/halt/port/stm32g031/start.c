/* SPDX-License-Identifier: MIT */
/* Vectors and start. Every fault ends in the watchdog: the board starts again, and a cut that was kept goes on. */
#include <stdint.h>
extern uint32_t _stack, _data, _edata, _load, _bss, _ebss;
int main(void);
volatile uint32_t ticks;
void reset(void) {
    uint32_t *s = &_load;
    for (uint32_t *d = &_data; d < &_edata;) *d++ = *s++;
    for (uint32_t *d = &_bss; d < &_ebss;) *d++ = 0;
    main();
    for (;;) { }
}
static void stop(void) { for (;;) { } }
static void tick(void) { ticks++; }
__attribute__((section(".vectors"), used)) void (*const vectors[16])(void) = { (void (*)(void))(uintptr_t)&_stack, reset, stop, stop, 0, 0, 0, 0, 0, 0, 0, stop, 0, 0, stop, tick };
void *memcpy(void *d, const void *s, __SIZE_TYPE__ n) { unsigned char *a = d; const unsigned char *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, __SIZE_TYPE__ n) { unsigned char *a = d; while (n--) *a++ = (unsigned char)c; return d; }
