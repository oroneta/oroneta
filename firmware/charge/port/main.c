/* SPDX-License-Identifier: MIT */
/* Charge board (hardware/boards/charge-6s, revision A). It compiles; it has never run on a chip. */
#include "../charge.h"
#include "../../halt/port/stm32g031/regs.h"
enum { A, B };
#ifndef MODEL
#define MODEL CHARGE_MINI       /* the Plus has the same limits. For another model: make board MODEL=CHARGE_MICRO, on a board made for its volts */
#endif
extern volatile uint32_t ticks;
#define USART(o) REG(0x40013800u + (o))

static uint32_t adc(int ch) {
    uint32_t s = 0;
    ADC_ISR = 1u << 13; ADC_CHSELR = 1u << ch; for (int i = 0; i < 1000 && !(ADC_ISR >> 13 & 1); i++) { }
    for (int k = 0; k < 8; k++) { ADC_CR |= 4; for (int i = 0; i < 1000 && !(ADC_ISR & 4); i++) { } s += ADC_DR; }
    return s / 8;
}
int main(void) {
    charge_t c; charge_in_t in; char line[44]; uint32_t said = 0; int n = 0, at = 0;
    RCC_IOPENR = 3; RCC_APBENR2 = 1u << 14 | 1u << 20; (void)RCC_APBENR2;
    pin_set(A, 3, 0); pin_mode(A, 3, 1); pin_mode(B, 5, 1); pin_mode(B, 6, 1);
    SYST_RVR = 16000 - 1; SYST_CVR = 0; SYST_CSR = 7;
    REG(GPIO(A) + 0x24) = 1u << 4; REG(GPIO(A) + 0x04) = 1u << 9; pin_mode(A, 9, 2);             /* one wire, open drain: both ends can speak */
    USART(0x0C) = 16000000 / 9600; USART(0x08) = 1u << 3; USART(0x00) = 0xD;
    ADC_CCR = 1u << 22; ADC_CR = 1u << 28; wait_us(50); ADC_CR |= 1u << 31; while (ADC_CR >> 31) { }
    wait_us(5); ADC_CR |= 1; while (!(ADC_ISR & 1)) { }
    ADC_SMPR = 7;
    IWDG_KR = 0xCCCC; IWDG_KR = 0x5555; IWDG_PR = 3; IWDG_RLR = 1000; while (IWDG_SR) { }
    charge_init(&c, MODEL);
    for (;;) {
        uint32_t ref = adc(13), v = ref ? 3000u * VREFINT_CAL / ref : 0;
        in.now = ticks; in.feet = (uint16_t)(adc(0) * v / 4095 * 11); in.bat = (uint16_t)(adc(1) * v / 4095 * 11); in.ntc = (uint16_t)(adc(2) * 1000 / 4095);
        pin_set(A, 3, charge_step(&c, &in));
        uint32_t st = USART(0x1C); USART(0x20) = 0xF;
        if (st & 1u << 5) { char l = (char)USART(0x24); if (at >= n && in.now - said > 100) charge_command(&c, l); }        /* what it says itself is not an order */
        if (in.now - said >= 1000) { said = in.now; n = charge_line(&c, &in, line); at = 0; }
        if (at < n && st & 1u << 7) USART(0x28) = (uint8_t)line[at++];
        pin_set(B, 5, c.state == CHARGE_FULL || (c.state == CHARGE_ON && in.now % 1000 < 500)); pin_set(B, 6, c.state == CHARGE_FAULT);
        IWDG_KR = 0xAAAA; wait_us(300);
    }
}
