/* SPDX-License-Identifier: MIT */
/* Shell board of the Nest (hardware/boards/nest-shell, revision A). It compiles; it has never run on a chip. */
#include "../../core/post.h"
#include "../../../halt/port/stm32g031/regs.h"
enum { A, B, C };
extern volatile uint32_t ticks;
#define USART(o) REG(0x40013800u + (o))
#define DIVIDER  115u / 15u             /* 100 k and 15 k: battery, 12 V and the line of the lights */

/* The pins of the board, by port and number */
enum { M1_1 = 5, M1_2 = 6, M2_1 = 7, M2_2 = 8, BYPASS = 9, BUTTON = 3, FAULT = 4, SHUT1 = 0, SHUT2 = 1, CLEAR1 = 2 };       /* port B */
enum { CLEAR2 = 8, LINE = 9, WAKE = 10, LED_G = 11, LED_R = 12, CHARGE = 15 };                                                /* port A. LOOK is PC6 */

static uint32_t adc(int ch) {
    uint32_t s = 0;
    ADC_ISR = 1u << 13; ADC_CHSELR = 1u << ch; for (int i = 0; i < 1000 && !(ADC_ISR >> 13 & 1); i++) { }
    for (int k = 0; k < 4; k++) { ADC_CR |= 4; for (int i = 0; i < 1000 && !(ADC_ISR & 4); i++) { } s += ADC_DR; }
    return s / 4;
}
static void output(int p, int n) { pin_set(p, n, 0); pin_mode(p, n, 1); }

int main(void) {
    static post_t post; static post_in_t in; static post_out_t out;
    static uint8_t say[LINE_ANSWER], heard[4];
    uint8_t n = 0, at = 0;
    RCC_IOPENR = 7; RCC_APBENR2 = 1u << 14 | 1u << 20; (void)RCC_APBENR2;
    output(B, M1_1); output(B, M1_2); output(B, M2_1); output(B, M2_2); output(B, BYPASS); output(A, WAKE); output(A, LED_G); output(A, LED_R); output(A, CHARGE); output(C, 6);
    pin_mode(B, SHUT1, 0); pin_mode(B, SHUT2, 0); pin_mode(B, CLEAR1, 0); pin_mode(B, BUTTON, 0); pin_mode(B, FAULT, 0); pin_mode(A, CLEAR2, 0);        /* their resistors are on the board */
    SYST_RVR = 16000 - 1; SYST_CVR = 0; SYST_CSR = 7;
    REG(GPIO(A) + 0x24) = 1u << 4; REG(GPIO(A) + 0x04) = 1u << LINE; pin_mode(A, LINE, 2);        /* one wire, open drain: both ends can speak */
    USART(0x0C) = 16000000 / 9600; USART(0x08) = 1u << 3; USART(0x00) = 0xD;
    ADC_CCR = 1u << 22; ADC_CR = 1u << 28; wait_us(50); ADC_CR |= 1u << 31; while (ADC_CR >> 31) { }
    wait_us(5); ADC_CR |= 1; while (!(ADC_ISR & 1)) { }
    ADC_SMPR = 5;
    IWDG_KR = 0xCCCC; IWDG_KR = 0x5555; IWDG_PR = 3; IWDG_RLR = 200; while (IWDG_SR) { }           /* 0.2 s */
    post_init(&post, ticks);
    for (uint32_t was = ticks;;) {
        /* the wire, as often as it goes: a byte is 1 ms */
        const uint32_t st = USART(0x1C);
        USART(0x20) = 0xF;
        if (st & 1u << 5) { const uint8_t x = (uint8_t)USART(0x24); if (in.heard_n < sizeof heard) heard[in.heard_n++] = x; }
        if (at < n && st & 1u << 7) USART(0x28) = say[at++];
        if (ticks == was) continue;
        was = in.now = ticks;
        const uint32_t ref = adc(13), v = ref ? 3000u * VREFINT_CAL / ref : 0;
        uint32_t mv[7];
        for (int i = 0; i < 7; i++) mv[i] = adc(i) * v / 4095;
        in.m_mv[0] = (uint16_t)mv[0]; in.m_mv[1] = (uint16_t)mv[1];
        in.vb_mv = (uint16_t)(mv[2] * DIVIDER); in.v12_mv = (uint16_t)(mv[3] * DIVIDER); in.lm_mv = (uint16_t)(mv[4] * DIVIDER); in.lo_mv = (uint16_t)(mv[5] * DIVIDER);
        in.ntc = v ? (uint16_t)(mv[6] * 1000 / v) : 1000;
        in.shut[0] = pin_get(B, SHUT1); in.shut[1] = pin_get(B, SHUT2);
        in.sees[0] = pin_get(B, CLEAR1); in.sees[1] = pin_get(A, CLEAR2);
        in.fault = pin_get(B, FAULT); in.button = pin_get(B, BUTTON);
        in.heard = heard;
        post_step(&post, &in, &out);
        in.heard_n = 0;
        if (out.say_n) { for (n = 0, at = 0; n < out.say_n; n++) say[n] = out.say[n]; }
        if (!out.wake) pin_set(A, WAKE, 0);
        pin_set(B, M1_1, out.in1[0]); pin_set(B, M1_2, out.in2[0]); pin_set(B, M2_1, out.in1[1]); pin_set(B, M2_2, out.in2[1]);
        if (out.wake) pin_set(A, WAKE, 1);
        pin_set(C, 6, out.look); pin_set(A, CHARGE, out.charge); pin_set(B, BYPASS, out.bypass); pin_set(A, LED_G, out.green); pin_set(A, LED_R, out.red);
        IWDG_KR = 0xAAAA;
    }
}
