/* SPDX-License-Identifier: MIT */
/**
 * Talks to an ARIS module over its serial port (115200 8N1). Written from the public description of the host interface:
 * aris-radio/documentation, "The host interface, byte by byte". It contains no code of ARIS.
 * Portable C99, no dynamic memory. The caller moves the bytes and owns the clock.
 */
#ifndef ARIS_HOST_H
#define ARIS_HOST_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* The longest frame that we keep: the answer to PEERS with 128 nodes (3712 bytes) or a message of 2048 */
#ifndef ARIS_RX_MAX
#define ARIS_RX_MAX 3800u
#endif
#define ARIS_FRAME_EXTRA 6u                 /* A5, length, type and CRC around a payload */

enum { ARIS_INFO = 0x01, ARIS_SET_CONFIG, ARIS_SAVE, ARIS_GET_CONFIG, ARIS_SEND = 0x10, ARIS_PEERS = 0x20, ARIS_STATS, ARIS_MONITOR = 0x30,
       ARIS_IS_INFO = 0x81, ARIS_IS_SENT = 0x90, ARIS_IS_PEERS = 0xA0,
       ARIS_MESSAGE = 0xC0, ARIS_RESULT, ARIS_PEER, ARIS_CHUNK, ARIS_READY, ARIS_KEY_RESULT, ARIS_TYPED, ARIS_OK = 0xF0, ARIS_ERROR };
enum { ARIS_RELIABLE = 1, ARIS_URGENT = 2, ARIS_WITH_TYPE = 8 };
enum { ARIS_ERR_NO_RESOURCES = 17 };

extern const uint8_t ARIS_ALL[6];           /* FF:FF:FF:FF:FF:FF */

uint16_t aris_crc(const uint8_t *p, size_t n);
/** Returns the size of the frame, 0 if it does not fit. */
size_t aris_frame(uint8_t type, const uint8_t *payload, size_t len, uint8_t *out, size_t cap);
/** An order SEND for one address, of a typed message. */
size_t aris_send_typed(uint8_t net, const uint8_t dest[6], bool reliable, uint16_t type, const uint8_t *data, size_t len, uint8_t *out, size_t cap);

typedef void (*aris_frame_fn)(void *ctx, uint8_t type, const uint8_t *payload, size_t len);
typedef struct {
    aris_frame_fn on_frame;
    void    *ctx;
    size_t   n;
    uint32_t last;                          /* ms of the last byte */
    uint32_t bad;                           /* frames thrown away */
    uint8_t  buf[ARIS_RX_MAX + 8];
} aris_rx_t;

void aris_rx_init(aris_rx_t *r, aris_frame_fn fn, void *ctx);
void aris_rx(aris_rx_t *r, const uint8_t *p, size_t n, uint32_t now);
/** Call it now and then: a frame that stopped in the middle is given up after 0.3 s. */
void aris_rx_idle(aris_rx_t *r, uint32_t now);

typedef struct { uint8_t net, hops; bool authenticated, typed; uint8_t origin_net[4], origin[6], dest[6]; uint16_t type, len; const uint8_t *data; } aris_msg_t;
bool aris_message(uint8_t type, const uint8_t *p, size_t len, aris_msg_t *m);       /* MESSAGE and TYPED */

typedef struct { uint8_t state, role, mac[6]; uint16_t max_len; } aris_info_t;
bool aris_info(const uint8_t *p, size_t len, aris_info_t *i);

typedef struct { uint8_t net, metric; bool route, neighbour, authenticated; int8_t snr; uint8_t mac[6]; } aris_peer_t;
size_t aris_peers(size_t len);                                                      /* how many there are in an answer to PEERS */
void   aris_peer(const uint8_t *p, size_t i, aris_peer_t *q);

#ifdef __cplusplus
}
#endif
#endif
