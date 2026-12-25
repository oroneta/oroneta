/* SPDX-License-Identifier: MIT */
/* Halt on its board (hardware/boards/halt, revision A). It compiles; it has never run on a chip.
 * One loop, no interrupts except the clock. The READY line lives only while this loop turns. */
#include "../../core/halt.h"
#include "../../core/keep.h"
#include "regs.h"

enum { A, B, C, F = 5 };
extern volatile uint32_t ticks;
#define KEY_PAGE ((const uint8_t *)0x0800E800u)         /* 'H','A', pair (2), key (16) */
#define FREQ     434400000ull                           /* EU 433.05 to 434.79 MHz, 10 mW, 125 kHz wide. For 915 MHz another modulation is needed: not done */

static void dog(void) { IWDG_KR = 0xAAAA; }

/* ---- radio, SX1278 ---- */
static uint8_t spi(uint8_t v) { SPI1_DR8 = v; for (int i = 0; i < 1000 && !(SPI1_SR & 1); i++) { } return SPI1_DR8; }
static uint8_t rd(uint8_t r) { pin_set(A, 4, 0); spi(r); r = spi(0); pin_set(A, 4, 1); return r; }
static void wr(uint8_t r, uint8_t v) { pin_set(A, 4, 0); spi(r | 0x80); spi(v); pin_set(A, 4, 1); }
static int radio_ok, sending; static uint32_t sent_at;

static void listen(void) { wr(0x40, 0x00); wr(0x12, 0xFF); wr(0x0D, 0); wr(0x01, 0x85); sending = 0; }
static void radio_sleep(void) { wr(0x01, 0x80); }
static void radio_start(void) {
    pin_set(B, 1, 0); wait_us(200); pin_set(B, 1, 1); wait_us(6000);
    radio_ok = rd(0x42) == 0x12;
    wr(0x01, 0x00); wr(0x01, 0x80); wait_us(100);
    uint32_t f = (uint32_t)((FREQ << 19) / 32000000u);
    wr(0x06, (uint8_t)(f >> 16)); wr(0x07, (uint8_t)(f >> 8)); wr(0x08, (uint8_t)f);
    wr(0x09, 0x88);                                     /* 10 dBm */
    wr(0x0E, 0); wr(0x0F, 0); wr(0x1D, 0x72); wr(0x1E, 0x74); wr(0x26, 0x04); wr(0x39, 0x4F);       /* 125 kHz, 4/5, SF7, CRC */
    listen();
}
static void send(const uint8_t *f, uint32_t now) {
    wr(0x01, 0x81); wr(0x40, 0x40); wr(0x12, 0xFF); wr(0x0D, 0);
    for (int i = 0; i < HALT_FRAME; i++) wr(0x00, f[i]);
    wr(0x22, HALT_FRAME); wr(0x01, 0x83); sending = 1; sent_at = now;
}
/* length of a new frame, 0 if there is none */
static int receive(uint8_t *f, uint32_t now) {
    if (sending) { if (pin_get(B, 0) || now - sent_at > 200) listen(); return 0; }
    if (!pin_get(B, 0)) return 0;
    uint8_t irq = rd(0x12); int n = rd(0x13); wr(0x12, 0xFF); wr(0x0D, rd(0x10));
    if (irq & 0x20 || n != HALT_FRAME) return 0;
    for (int i = 0; i < n; i++) f[i] = rd(0x00);
    return n;
}

/* ---- analog ---- */
static uint32_t adc(int ch) {
    uint32_t s = 0;
    ADC_ISR = 1u << 13; ADC_CHSELR = 1u << ch; for (int i = 0; i < 1000 && !(ADC_ISR >> 13 & 1); i++) { }
    for (int k = 0; k < 4; k++) { ADC_CR |= 4; for (int i = 0; i < 1000 && !(ADC_ISR & 4); i++) { } s += ADC_DR; }
    return s / 4;
}
static uint16_t mv(int ch) { uint32_t ref = adc(13); return ref ? (uint16_t)(adc(ch) * (3000u * VREFINT_CAL / ref) / 4095u) : 0; }

/* The switch has 1 k to ground on ON and OFF: if the weak pull-up of the pin wins, the wire is broken.
 * SENSE is charged to 3 V and released: joined to the switch it goes back in 0.2 ms to 2.7 V or less; broken, it stays up. */
static int broken(void) {
    static int bad;
    pin_mode(A, 11, 0); pin_mode(A, 12, 0); pin_pull(A, 11, 1); pin_pull(A, 12, 1);
    pin_set(A, 0, 1); pin_mode(A, 0, 1); wait_us(100); pin_mode(A, 0, 3); wait_us(1500);
    int open = pin_get(A, 11) || pin_get(A, 12) || mv(0) > 2850;
    pin_pull(A, 11, 0); pin_pull(A, 12, 0); pin_mode(A, 11, 1); pin_mode(A, 12, 1);
    bad = open ? bad + 1 : 0;
    return bad >= 3;                                    /* three seconds in a row, not one spark */
}

/* ---- flash ---- */
static void flash_do(uint32_t cr, volatile uint32_t *at, uint64_t v) {
    __asm volatile("cpsid i");
    FLASH_KEYR = 0x45670123u; FLASH_KEYR = 0xCDEF89ABu; FLASH_SR = 0xC3FB; FLASH_CR = cr;
    if (at) { at[0] = (uint32_t)v; at[1] = (uint32_t)(v >> 32); } else FLASH_CR = cr | 1u << 16;
    while (FLASH_SR & (5u << 16)) { }
    FLASH_CR = 1u << 31;
    __asm volatile("cpsie i");
}
static void flash_write(int page, int word, uint64_t v) { flash_do(1, (volatile uint32_t *)(0x0800F000u + 0x800u * (unsigned)page + 8u * (unsigned)word), v); }
static void flash_erase(int page) { dog(); flash_do(2u | (30u + (unsigned)page) << 3, 0, 0); }

/* ---- start ---- */
static void board(void) {
    RCC_IOPENR = 0x27; RCC_APBENR2 = 1u << 12 | 1u << 20; (void)RCC_APBENR2;
    SYST_RVR = 16000 - 1; SYST_CVR = 0; SYST_CSR = 7;
    static const uint8_t out[][2] = { { A, 11 }, { A, 12 }, { A, 4 }, { B, 1 }, { B, 2 }, { A, 8 }, { C, 6 }, { B, 5 }, { B, 6 } }, up[][2] = { { A, 15 }, { B, 3 }, { B, 4 }, { B, 7 } };
    pin_set(A, 4, 1);
    for (unsigned i = 0; i < sizeof out / 2; i++) pin_mode(out[i][0], out[i][1], 1);
    for (unsigned i = 0; i < sizeof up / 2; i++) { pin_pull(up[i][0], up[i][1], 1); pin_mode(up[i][0], up[i][1], 0); }
    pin_mode(B, 0, 0); for (int n = 5; n <= 7; n++) pin_mode(A, n, 2);
    SPI1_CR2 = 0x1700; SPI1_CR1 = 0x354;                /* 8 bits, 2 MHz, master, own select */
    ADC_CCR = 1u << 22; ADC_CR = 1u << 28; wait_us(50); ADC_CR |= 1u << 31; while (ADC_CR >> 31) { }
    wait_us(5); ADC_CR |= 1; while (!(ADC_ISR & 1)) { }
    ADC_SMPR = 7;
    IWDG_KR = 0xCCCC; IWDG_KR = 0x5555; IWDG_PR = 3; IWDG_RLR = 500; while (IWDG_SR) { } dog();       /* half a second */
}

static void pulses(int pin) { for (int i = 0; i < 20; i++) { pin_set(A, pin, 1); wait_us(25); pin_set(A, pin, 0); wait_us(25); } }       /* 1 ms at about 20 kHz */

static void drone(const halt_key_t *key) {
    static halt_t h; static keep_t k = { .page = { (const uint64_t *)0x0800F000u, (const uint64_t *)0x0800F800u }, .words = 256, .write = flash_write, .erase = flash_erase };
    uint8_t f[HALT_FRAME]; uint32_t checked = 0, said = 0, link = 0, clear = 0; int open = 0, asleep = 0, turn = 0;
    keep_start(&k); halt_init(&h, key, k.session, k.fired);
    for (;;) {
        uint32_t now = ticks;
        if (now - checked >= 1000 && !h.out.drive) { checked = now; open = broken(); }
        if (!asleep && receive(f, now) && halt_receive(&h, f, HALT_FRAME, now)) { link = now; if (f[1] != HALT_BEACON || (turn ^= 1)) said = now - 2000; }
        halt_in_t in = { now, (uint16_t)(2 * mv(1)), mv(0), (uint8_t)open };
        const halt_out_t *o = halt_step(&h, &in);
        if (o->drive == HALT_DRIVE_OFF) pulses(12);      /* first of all */
        if (o->drive == HALT_DRIVE_ON) pulses(11);
        pin_set(A, 8, o->para); pin_set(C, 6, 0);
        if (o->fired) keep_fired(&k, 1);
        if (o->ready && radio_ok) { static int t; pin_set(B, 2, t ^= 1); } else pin_set(B, 2, 0);
        if (now - said >= 2000 && !sending) { if (asleep) { listen(); asleep = 0; } halt_status(&h, in.cell, f); send(f, now); said = now; }
        /* On the ground, not tested and with nobody listening for a minute: awake 0.3 s of every 2, so that a Nest can keep the cell full */
        if (!asleep && !sending && !h.fired && h.test != TEST_GOOD && now - link > 60000 && now - said > 300) { radio_sleep(); asleep = 1; }
        if (pin_get(A, 15) || !h.fired) clear = now; else if (now - clear > 3000) { halt_clear(&h); keep_fired(&k, 0); }
        pin_set(B, 5, o->ready || (h.linked && now % 1000 < 100)); pin_set(B, 6, o->fired || ((h.wire || !h.cell_ok || !radio_ok) && now % 500 < 100));
        dog(); wait_us(300);
    }
}

static void handset(const halt_key_t *key) {
    static handset_t h; uint8_t f[HALT_FRAME]; handset_init(&h, key);
    for (;;) {
        uint32_t now = ticks;
        if (receive(f, now)) handset_receive(&h, f, HALT_FRAME, now);
        if (!sending && handset_step(&h, !pin_get(A, 15), !pin_get(B, 3), !pin_get(B, 7), now, f)) send(f, now);
        pin_set(B, 5, h.linked && h.status & HALT_S_READY); pin_set(B, 6, !h.linked ? now % 1000 < 100 : h.status & HALT_S_FIRED ? 1 : !(h.status & HALT_S_READY) && now % 500 < 250);
        dog(); wait_us(300);
    }
}

int main(void) {
    static halt_key_t key;
    board(); radio_start();
    if (KEY_PAGE[0] != 'H' || KEY_PAGE[1] != 'A') for (;;) { dog(); pin_set(B, 6, ticks % 200 < 100); }       /* no key: never ready */
    key.pair = (uint16_t)(KEY_PAGE[2] | KEY_PAGE[3] << 8); for (int i = 0; i < 16; i++) key.key[i] = KEY_PAGE[4 + i];
    if (pin_get(B, 4)) drone(&key); else handset(&key);
    for (;;) { }
}
