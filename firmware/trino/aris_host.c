/* SPDX-License-Identifier: MIT */
#include "aris_host.h"
#include "bytes.h"
#include <string.h>

#define START 0xA5u
#define PEER_LEN 29u
const uint8_t ARIS_ALL[6] = { 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF };

uint16_t aris_crc(const uint8_t *p, size_t n)
{
    uint16_t c = 0xFFFF;
    while (n--) {
        c = (uint16_t)(c ^ *p++ << 8);
        for (int i = 0; i < 8; i++) c = (uint16_t)(c & 0x8000 ? c << 1 ^ 0x1021 : c << 1);
    }
    return c;
}

size_t aris_frame(uint8_t type, const uint8_t *payload, size_t len, uint8_t *out, size_t cap)
{
    if (len > 0xFFFE || cap < len + ARIS_FRAME_EXTRA) return 0;
    out[0] = START;
    put_u16(out + 1, (uint16_t)(len + 1));
    out[3] = type;
    if (len) memmove(out + 4, payload, len);
    put_u16(out + 4 + len, aris_crc(out + 1, len + 3));
    return len + ARIS_FRAME_EXTRA;
}

size_t aris_send_typed(uint8_t net, const uint8_t dest[6], bool reliable, uint16_t type, const uint8_t *data, size_t len, uint8_t *out, size_t cap)
{
    if (cap < len + 11 + ARIS_FRAME_EXTRA) return 0;
    uint8_t *p = out + 4;                   /* built in place, where aris_frame() will want it */
    if (len) memmove(p + 11, data, len);
    p[0] = (uint8_t)(ARIS_WITH_TYPE | (reliable ? ARIS_RELIABLE : 0));
    p[1] = net;
    p[2] = 1;
    memcpy(p + 3, dest, 6);
    put_u16(p + 9, type);
    return aris_frame(ARIS_SEND, p, len + 11, out, cap);
}

void aris_rx_init(aris_rx_t *r, aris_frame_fn fn, void *ctx)
{
    r->on_frame = fn;
    r->ctx = ctx;
    r->n = 0;
    r->last = r->bad = 0;
}

static void drop(aris_rx_t *r, size_t k) { r->n -= k; memmove(r->buf, r->buf + k, r->n); }

/* Takes out of the buffer every frame that is complete. After a bad one it moves on by one byte: what looked like
 * a start may have been data. `give_up`: the rest of an unfinished one will not come. */
static void scan(aris_rx_t *r, bool give_up)
{
    for (;;) {
        size_t k = 0;
        while (k < r->n && r->buf[k] != START) k++;
        if (k) drop(r, k);
        if (r->n < 3 && !(give_up && r->n)) return;
        size_t len = r->n < 3 ? 0 : get_u16(r->buf + 1);
        bool bad = len < 1 || len > ARIS_RX_MAX + 1;
        if (!bad && r->n < len + 5) {
            if (!give_up) return;
            bad = true;
        }
        if (bad || aris_crc(r->buf + 1, len + 2) != get_u16(r->buf + 3 + len)) {
            r->bad++;
            drop(r, 1);
            continue;
        }
        r->on_frame(r->ctx, r->buf[3], r->buf + 4, len - 1);
        drop(r, len + 5);
    }
}

void aris_rx(aris_rx_t *r, const uint8_t *p, size_t n, uint32_t now)
{
    aris_rx_idle(r, now);
    r->last = now;
    while (n) {
        size_t k = sizeof r->buf - r->n;    /* never 0: scan() leaves less than the longest frame */
        if (k > n) k = n;
        memcpy(r->buf + r->n, p, k);
        r->n += k;
        p += k;
        n -= k;
        scan(r, false);
    }
}

void aris_rx_idle(aris_rx_t *r, uint32_t now)
{
    if (r->n && now - r->last > 300) scan(r, true);
}

bool aris_message(uint8_t type, const uint8_t *p, size_t len, aris_msg_t *m)
{
    size_t head = type == ARIS_TYPED ? 21 : 19;
    if ((type != ARIS_MESSAGE && type != ARIS_TYPED) || len < head || len - head > 0xFFFF) return false;
    m->net = p[0];
    m->authenticated = p[1] == 1;
    m->hops = p[2];
    memcpy(m->origin_net, p + 3, 4);
    memcpy(m->origin, p + 7, 6);
    memcpy(m->dest, p + 13, 6);
    m->typed = type == ARIS_TYPED;
    m->type = m->typed ? get_u16(p + 19) : 0;
    m->data = p + head;
    m->len = (uint16_t)(len - head);
    return true;
}

bool aris_info(const uint8_t *p, size_t len, aris_info_t *i)
{
    if (len < 23) return false;
    i->state = p[1];
    i->role = p[3];
    memcpy(i->mac, p + 4, 6);
    i->max_len = get_u16(p + 21);
    return true;
}

size_t aris_peers(size_t len) { return len / PEER_LEN; }

void aris_peer(const uint8_t *p, size_t i, aris_peer_t *q)
{
    p += i * PEER_LEN;
    q->net = p[0];
    q->route = p[1] & 1;
    q->neighbour = p[1] >> 1 & 1;
    q->authenticated = p[1] >> 2 & 1;
    q->metric = p[3];
    q->snr = (int8_t)(p[4] < 128 ? p[4] : p[4] - 256);
    memcpy(q->mac, p + 9, 6);
}
