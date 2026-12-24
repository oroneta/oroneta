/* SPDX-License-Identifier: MIT */
#include "keep.h"
#define EMPTY 0xffffffffffffffffull
/* word: session in the high half; fired in bit 0; the rest is a check of both */
static uint64_t pack(uint32_t s, int f) { uint32_t low = (uint32_t)(f ? 1 : 0); return (uint64_t)s << 32 | ((s * 2654435761u + low * 0x5bd1e995u) & 0xfffffffeu) | low; }

static void add(keep_t *k) {
    if (k->next >= k->words) {
        int old = k->now;
        k->now ^= 1; k->next = 0; k->erase(k->now);
        k->write(k->now, k->next++, pack(k->session, k->fired));    /* first the new page, then the old one goes */
        k->erase(old);
    } else k->write(k->now, k->next++, pack(k->session, k->fired));
}

void keep_start(keep_t *k) {
    int last[2] = { -1, -1 }; k->session = 0; k->fired = 0; k->now = 0;
    for (int p = 0; p < 2; p++) for (int i = 0; i < k->words; i++) {
        uint64_t w = k->page[p][i]; uint32_t s = (uint32_t)(w >> 32); int f = (int)(w & 1);
        if (w != EMPTY) last[p] = i;                                /* a half written word is skipped, but its place is used */
        if (w != EMPTY && w == pack(s, f) && s >= k->session) { k->session = s; k->fired = f; k->now = p; }
    }
    k->next = last[k->now] + 1; k->session++;
    add(k);
}
void keep_fired(keep_t *k, int fired) { if (k->fired != fired) { k->fired = fired; add(k); } }
