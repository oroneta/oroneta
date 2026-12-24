/* SPDX-License-Identifier: MIT */
/* Only the registers that are used. STM32G031, reference manual RM0444. */
#ifndef REGS_H
#define REGS_H
#include <stdint.h>
#define REG(a)      (*(volatile uint32_t *)(a))
#define REG16(a)    (*(volatile uint16_t *)(a))
#define REG8(a)     (*(volatile uint8_t *)(a))
#define GPIO(p)     (0x50000000u + 0x400u * (p))        /* A 0, B 1, C 2, F 5 */
#define MODER(p)    REG(GPIO(p) + 0x00)
#define PUPDR(p)    REG(GPIO(p) + 0x0C)
#define IDR(p)      REG(GPIO(p) + 0x10)
#define BSRR(p)     REG(GPIO(p) + 0x18)
#define RCC_IOPENR  REG(0x40021034u)
#define RCC_APBENR2 REG(0x40021040u)
#define SPI1_CR1    REG(0x40013000u)
#define SPI1_CR2    REG(0x40013004u)
#define SPI1_SR     REG(0x40013008u)
#define SPI1_DR8    REG8(0x4001300Cu)
#define ADC_ISR     REG(0x40012400u)
#define ADC_CR      REG(0x40012408u)
#define ADC_SMPR    REG(0x40012414u)
#define ADC_CHSELR  REG(0x40012428u)
#define ADC_DR      REG(0x40012440u)
#define ADC_CCR     REG(0x40012708u)
#define VREFINT_CAL REG16(0x1FFF75AAu)                  /* reading at 3.0 V */
#define IWDG_KR     REG(0x40003000u)
#define IWDG_PR     REG(0x40003004u)
#define IWDG_RLR    REG(0x40003008u)
#define IWDG_SR     REG(0x4000300Cu)
#define FLASH_KEYR  REG(0x40022008u)
#define FLASH_SR    REG(0x40022010u)
#define FLASH_CR    REG(0x40022014u)
#define SYST_CSR    REG(0xE000E010u)
#define SYST_RVR    REG(0xE000E014u)
#define SYST_CVR    REG(0xE000E018u)

static inline void pin_set(int p, int n, int v) { BSRR(p) = 1u << (v ? n : n + 16); }
static inline int  pin_get(int p, int n) { return IDR(p) >> n & 1; }
static inline void pin_mode(int p, int n, uint32_t m) { MODER(p) = (MODER(p) & ~(3u << 2 * n)) | m << 2 * n; }     /* 0 in, 1 out, 2 other function, 3 analog */
static inline void pin_pull(int p, int n, uint32_t m) { PUPDR(p) = (PUPDR(p) & ~(3u << 2 * n)) | m << 2 * n; }     /* 0 none, 1 up, 2 down */
static inline void wait_us(uint32_t us) { for (us *= 4; us; us--) __asm volatile("nop"); }                              /* at 16 MHz, about 4 cycles a turn: a minimum, not a measure */
#endif
