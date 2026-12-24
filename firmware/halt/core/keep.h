/* SPDX-License-Identifier: MIT */
/* What must survive without power: how many times this board has started, and if it has cut. Two pages of flash, used in turn; a loss of power at any moment never brings back an old number nor forgets a cut. */
#ifndef HALT_KEEP_H
#define HALT_KEEP_H
#include <stdint.h>
typedef struct {
    const uint64_t *page[2]; int words;                             /* words of 64 bits in a page, erased: all ones */
    void (*write)(int page, int word, uint64_t v);
    void (*erase)(int page);
    uint32_t session; int fired, now, next;
} keep_t;
void keep_start(keep_t *k);                                         /* reads, adds 1 to the session and writes it */
void keep_fired(keep_t *k, int fired);
#endif
