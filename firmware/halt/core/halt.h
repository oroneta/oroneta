/* SPDX-License-Identifier: MIT */
/* Halt: ends a flight without the autopilot. This is the part that decides. It touches no hardware, so it is tested on a computer.
 *
 * Rules, in this order:
 *  1. Only two messages with a valid signature, ARM and then HALT within 3 s, cut. Nothing else does: no lost link, no low cell, no restart.
 *  2. The cut is never undone by radio, nor by a restart.
 *  3. The self-test cuts for a moment. So it needs two proofs that the drone is on the ground: a battery that Halt saw arrive, and a TEST message.
 *  4. Any doubt takes READY away. In the air that is only an alarm. */
#ifndef HALT_H
#define HALT_H
#include <stdint.h>

#define HALT_FRAME      24      /* bytes on the air */
#define HALT_AIR_MS     65u     /* one message on the air: 62 ms with LoRa SF7, 125 kHz */
#define HALT_ARM_MS     3000u
#define HALT_LINK_MS    5000u   /* without a message for this long, the link is lost */
#define HALT_FRESH_MS   3000u   /* the switch must be seen without power this long before a self-test */
#define HALT_TEST_MAX   1500u   /* the ESC capacitors must be empty by then */
#define HALT_PARA_MS    300u    /* from the cut to the parachute */
#define HALT_PARA_LEN   1000u
#define HALT_CELL_OK    3700u   /* mV, to become ready */
#define HALT_CELL_LOW   3550u   /* mV, to stop being ready */

enum { HALT_BEACON = 1, HALT_ARM = 2, HALT_CUT = 3, HALT_TEST = 4, HALT_STATUS = 0x81 };
enum { HALT_DRIVE_NONE, HALT_DRIVE_OFF, HALT_DRIVE_ON };
typedef enum { TEST_NEVER, TEST_RUNNING, TEST_GOOD, TEST_Q1_SHORT, TEST_Q2_SHORT, TEST_NO_CUT, TEST_NO_RETURN } halt_test_t;

/* status bits, in the STATUS message */
enum { HALT_S_READY = 1, HALT_S_FIRED = 2, HALT_S_TESTED = 4, HALT_S_WIRE = 8, HALT_S_CELL = 16, HALT_S_POWER = 32, HALT_S_ARMED = 64 };

typedef struct { uint8_t key[16]; uint16_t pair; } halt_key_t;

typedef struct {
    uint32_t now;               /* ms, may wrap */
    uint16_t cell;              /* mV of the own cell */
    uint16_t sense;             /* mV on the SENSE wire: 0.104 of the battery when both transistors conduct */
    uint8_t  open;              /* 1 if any wire to the switch is broken */
} halt_in_t;

typedef struct {
    uint8_t drive;              /* pulses on the OFF or the ON wire, or none */
    uint8_t ready;              /* to the autopilot */
    uint8_t para;               /* contact of the parachute */
    uint8_t fired;              /* keep it in flash as soon as it is 1 */
} halt_out_t;

typedef struct {
    halt_key_t k;
    uint32_t session, counter, heard, armed_at, fired_at, dark_since, test_at, test_ok_since;
    uint16_t ref;
    uint8_t  linked, armed, fired, dark, fresh, wire, cell_ok, power, test, want_test, step;
    halt_out_t out;
} halt_t;

/* session: a number that this drone has never used before. The port counts its restarts in flash. fired: what was kept in flash. */
void halt_init(halt_t *h, const halt_key_t *k, uint32_t session, int fired);
/* Call it every 1 to 20 ms. */
const halt_out_t *halt_step(halt_t *h, const halt_in_t *in);
/* A frame from the radio. Returns its type if it was good, 0 if not. */
int  halt_receive(halt_t *h, const uint8_t *f, int len, uint32_t now);
/* STATUS for the handset. */
void halt_status(const halt_t *h, uint16_t cell, uint8_t f[HALT_FRAME]);
/* After a cut, on the ground, with the pads of the board pressed for 3 s. */
void halt_clear(halt_t *h);

/* ---- handset of the flight observer ---- */
typedef struct {
    halt_key_t k;
    uint32_t session, counter, heard, sent, arm_until;
    uint8_t linked, last, status, cell;       /* cell of the drone, in units of 20 mV */
} handset_t;
void handset_init(handset_t *h, const halt_key_t *k);
int  handset_receive(handset_t *h, const uint8_t *f, int len, uint32_t now);
/* Buttons as they are now. Returns 1 if f has to be sent. */
int  handset_step(handset_t *h, int arm, int cut, int test, uint32_t now, uint8_t f[HALT_FRAME]);

/* frame: A1, type, pair (2), counter (4), session (4), status, cell, 0, 0, first 8 bytes of the CMAC. Little endian */
void halt_frame(const halt_key_t *k, uint8_t type, uint32_t counter, uint32_t session, uint8_t status, uint8_t cell, uint8_t f[HALT_FRAME]);
#endif
