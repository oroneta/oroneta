/* SPDX-License-Identifier: MIT */
#include "line.h"
#include "shell.h"
#include <string.h>

static uint16_t crc(const uint8_t *b, size_t n)
{
    uint16_t c = 0xFFFF;                /* CRC-16/CCITT-FALSE */
    while (n--) {
        c ^= (uint16_t)(*b++ << 8);
        for (int i = 0; i < 8; i++) c = (uint16_t)(c & 0x8000 ? c << 1 ^ 0x1021 : c << 1);
    }
    return c;
}
static size_t seal(uint8_t *b, size_t n)
{
    const uint16_t c = crc(b, n);
    b[n] = (uint8_t)(c >> 8);
    b[n + 1] = (uint8_t)c;
    return n + 2;
}
static uint8_t cut(uint32_t v) { return (uint8_t)(v > 255 ? 255 : v); }

size_t line_ask(uint8_t *b, uint8_t orders) { b[0] = 0xA5; b[1] = orders; return seal(b, 2); }

size_t line_answer(uint8_t *b, const line_answer_t *a)
{
    b[0] = 0x5A;
    b[1] = a->state;
    b[2] = a->news;
    b[3] = cut(a->ma[0] / 32u);
    b[4] = cut(a->ma[1] / 32u);
    b[5] = cut(a->battery_mv / 100u);
    b[6] = (uint8_t)a->battery_c;
    return seal(b, 7);
}

/* The last n bytes that came: when they start well and the sum is right, it is a word. Rubbish before it, as the start of the ESP32 writes, only shifts through */
static bool word(line_rx_t *r, uint8_t byte, uint8_t first, uint8_t n)
{
    if (r->n == n) { for (uint8_t i = 1; i < n; i++) r->b[i - 1] = r->b[i]; r->n--; }
    r->b[r->n++] = byte;
    if (r->n < n || r->b[0] != first) return false;
    const uint16_t c = crc(r->b, n - 2u);
    if (r->b[n - 2] != (uint8_t)(c >> 8) || r->b[n - 1] != (uint8_t)c) return false;
    r->n = 0;
    return true;
}
bool line_heard_ask(line_rx_t *r, uint8_t byte, uint8_t *orders)
{
    if (!word(r, byte, 0xA5, LINE_ASK)) return false;
    *orders = r->b[1];
    return true;
}
bool line_heard_answer(line_rx_t *r, uint8_t byte, line_answer_t *a)
{
    if (!word(r, byte, 0x5A, LINE_ANSWER) || r->b[1] <= SHELL_NONE || r->b[1] > SHELL_STUCK) return false;
    *a = (line_answer_t){ r->b[1], r->b[2], { (uint16_t)(r->b[3] * 32u), (uint16_t)(r->b[4] * 32u) }, (uint16_t)(r->b[5] * 100u), (int8_t)r->b[6] };
    return true;
}

void line_init(line_t *l, uint32_t now) { memset(l, 0, sizeof *l); l->at = l->asked = now; }
void line_rx(line_t *l, const uint8_t *b, size_t n, uint32_t now)
{
    while (n--) if (line_heard_answer(&l->rx, *b++, &l->last)) { l->known = true; l->at = now; }
}
size_t line_step(line_t *l, uint8_t orders, uint32_t now, uint8_t *b)
{
    if (l->known && now - l->at > LINE_LOST_MS) l->last.state = SHELL_STUCK;            /* also when the clock goes round */
    if (now - l->asked < LINE_ASK_MS) return 0;
    l->asked = now;
    return line_ask(b, orders);
}
uint8_t line_state(const line_t *l, bool fitted, uint32_t now)
{
    if (!l->known) return fitted ? SHELL_STUCK : SHELL_NONE;
    return now - l->at > LINE_LOST_MS ? SHELL_STUCK : l->last.state;
}
