/* SPDX-License-Identifier: MIT */
/* Halt against a model of the switch, with one failure at a time. */
#include "../../test.h"
#include "../core/cmac.h"
#include "../core/halt.h"
#include "../core/keep.h"
#include <setjmp.h>

static const halt_key_t K = { { 0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6, 0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c }, 0x0102 };

static void hex(const char *s, uint8_t *o) { for (; *s; s += 2) { unsigned v; sscanf(s, "%2x", &v); *o++ = (uint8_t)v; } }

static void vectors(void) {                                          /* FIPS 197 C.1, RFC 4493 section 4 */
    uint8_t k[16], in[16], out[16], want[16], m[64];
    hex("000102030405060708090a0b0c0d0e0f", k); hex("00112233445566778899aabbccddeeff", in); hex("69c4e0d86a7b0430d8cdb78070b4c55a", want);
    aes128(k, in, out); CHECK(!memcmp(out, want, 16));
    hex("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e5130c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710", m);
    static const struct { int n; const char *mac; } v[] = { { 0, "bb1d6929e95937287fa37d129b756746" }, { 16, "070a16b46b4d4144f79bdd9dd04a287c" }, { 40, "dfa66747de9ae63030ca32611497c827" }, { 64, "51f0bebf7e3b9d92fc49741779363cfe" } };
    for (int i = 0; i < 4; i++) { hex(v[i].mac, want); cmac128(K.key, m, (size_t)v[i].n, out); CHECK(!memcmp(out, want, 16)); }
}

/* ---- the world: battery, two transistors with their latches, load, wires, both ends of the radio ---- */
typedef struct {
    halt_t h; handset_t o; uint32_t now;
    double bat, out; int plugged, q1, q2, q1_short, q2_short, open, off_open, air, para_ms, stuck_off; uint16_t cell; int arm, cut, test, fell;
} world_t;

static void start(world_t *w) {
    memset(w, 0, sizeof *w); w->bat = 24; w->q1 = w->q2 = 1; w->cell = 4000; w->air = 1; w->now = 0xffff0000u;       /* the clock wraps during the tests */
    halt_init(&w->h, &K, 7, 0); handset_init(&w->o, &K);
}
static uint16_t sense(const world_t *w) {
    double b = w->plugged ? w->bat : 0; int a = w->q1 || w->q1_short, c = w->q2 || w->q2_short;
    double mid = a ? b : c ? w->out : b * .62;
    return (uint16_t)(w->open ? 0 : 1000 * .104 * (.6875 * mid + .3125 * w->out));
}
static void run(world_t *w, uint32_t ms) {
    for (uint32_t i = 0; i < ms; i++) {
        uint8_t f[HALT_FRAME]; w->now++;
        if (!w->plugged) w->q1 = w->q2 = 1;                           /* the latches wake up on */
        int on = w->plugged && (w->q1 || w->q1_short) && (w->q2 || w->q2_short);
        if (on) w->out = w->bat; else w->out *= .98;                  /* 50 ms: capacitors and autopilot */
        halt_in_t in = { w->now, w->cell, sense(w), (uint8_t)w->open };
        const halt_out_t *o = halt_step(&w->h, &in);
        if (o->drive == HALT_DRIVE_OFF && !w->off_open) w->q1 = w->q2 = 0;
        if (o->drive == HALT_DRIVE_ON) w->q1 = w->q2 = 1;
        w->para_ms += o->para;
        if (handset_step(&w->o, w->arm, w->cut, w->test, w->now, f) && w->air) halt_receive(&w->h, f, HALT_FRAME, w->now);
        if (w->now % 1000 == 0 && w->air) { halt_status(&w->h, w->cell, f); handset_receive(&w->o, f, HALT_FRAME, w->now); }
    }
}
static int power(const world_t *w) { return w->out > 15; }
static void ready(world_t *w) { start(w); run(w, 4000); w->plugged = 1; run(w, 3000); w->test = 1; run(w, 600); w->test = 0; run(w, 4000); }

static void normal_day(void) {
    world_t w; start(&w); run(&w, 4000); w.plugged = 1; run(&w, 5000);
    CHECK(power(&w)); CHECK(!w.h.out.ready);                          /* without a test there is no take-off */
    w.test = 1; run(&w, 600); w.test = 0; run(&w, 4000);
    EQ(w.h.test, TEST_GOOD); CHECK(w.h.out.ready); CHECK(power(&w)); CHECK(w.o.status & HALT_S_READY);
    run(&w, 1800000); CHECK(w.h.out.ready); CHECK(power(&w));         /* half an hour */
    w.arm = 1; run(&w, 300); w.arm = 0; run(&w, 500); CHECK(power(&w));
    w.cut = 1; run(&w, 1200); w.cut = 0; CHECK(!power(&w)); CHECK(w.h.out.fired); run(&w, 5000);
    EQ(w.para_ms, HALT_PARA_LEN); CHECK(!w.h.out.ready); CHECK(!power(&w));
    w.test = 1; run(&w, 5000); CHECK(!power(&w));                     /* nothing by radio undoes it */
}

static void how_fast(void) {
    world_t w; uint32_t worst = 0;
    for (int i = 0; i < 40; i++) {
        ready(&w); run(&w, xs() % 1000); w.arm = 1; run(&w, 300); w.arm = 0; w.cut = 1; uint32_t t = 0;
        while (!w.h.out.fired && t < 1000) { run(&w, 1); t++; }
        if (t > worst) worst = t;
    }
    printf("     from the button to the order on the wire: %u ms at worst, without time on the air\n", (unsigned)worst); CHECK(worst <= HALT_AIR_MS);
}

static void what_must_not_cut(void) {
    world_t w; ready(&w);
    w.cut = 1; run(&w, 5000); w.cut = 0; CHECK(power(&w));            /* HALT without ARM: the handset does not send it */
    uint8_t f[HALT_FRAME]; halt_frame(&K, HALT_CUT, w.h.counter + 1, w.h.session, 0, 0, f); EQ(halt_receive(&w.h, f, HALT_FRAME, w.now), HALT_CUT); w.o.counter += 5; run(&w, 2000); CHECK(power(&w));   /* and if it did */
    w.arm = 1; run(&w, 300); w.arm = 0; run(&w, 3500); halt_frame(&K, HALT_CUT, w.h.counter + 9, w.h.session, 0, 0, f); halt_receive(&w.h, f, HALT_FRAME, w.now); run(&w, 1000); CHECK(power(&w));      /* late */
    w.air = 0; run(&w, 600000); CHECK(power(&w)); CHECK(!w.h.out.ready);                    /* lost link */
    w.cell = 0; run(&w, 5000); CHECK(power(&w)); CHECK(!w.h.out.ready);                     /* dying cell */
}

static void attacker(void) {
    world_t w; ready(&w); uint8_t rec[2][HALT_FRAME], f[HALT_FRAME];
    halt_frame(&K, HALT_ARM, w.h.counter + 1, w.h.session, 0, 0, rec[0]); halt_frame(&K, HALT_CUT, w.h.counter + 2, w.h.session, 0, 0, rec[1]);
    halt_t before = w.h; halt_init(&w.h, &K, 8, 0);                   /* what was recorded yesterday */
    for (int i = 0; i < 2; i++) EQ(halt_receive(&w.h, rec[i], HALT_FRAME, w.now), 0);
    w.h = before; EQ(halt_receive(&w.h, rec[0], HALT_FRAME, w.now), HALT_ARM); EQ(halt_receive(&w.h, rec[0], HALT_FRAME, w.now), 0);
    for (int bit = 0; bit < HALT_FRAME * 8; bit++) { memcpy(f, rec[1], sizeof f); f[bit / 8] ^= (uint8_t)(1 << bit % 8); EQ(halt_receive(&w.h, f, HALT_FRAME, w.now), 0); }
    halt_key_t other = K; other.key[3] ^= 1; halt_frame(&other, HALT_CUT, w.h.counter + 5, w.h.session, 0, 0, f); EQ(halt_receive(&w.h, f, HALT_FRAME, w.now), 0);
    for (int i = 0; i < 200000; i++) { uint8_t junk[40]; int n = (int)(xs() % 40); for (int j = 0; j < n; j++) junk[j] = (uint8_t)xs(); if (n) junk[0] = 0xA1; if (halt_receive(&w.h, junk, n, w.now)) { CHECK(0); break; } }
    CHECK(!w.h.fired);
}

static void restarts(void) {
    world_t w; ready(&w);
    halt_init(&w.h, &K, 8, 0); run(&w, 5000); CHECK(power(&w)); CHECK(!w.h.out.ready);      /* Halt restarts in the air: the drone flies on */
    w.test = 1; run(&w, 5000); w.test = 0; CHECK(power(&w));          /* even if somebody asks for a test */
    w.arm = 1; run(&w, 300); w.arm = 0; w.cut = 1; run(&w, 1500); w.cut = 0; CHECK(!power(&w));      /* and it still cuts */
    int p = w.para_ms; halt_init(&w.h, &K, 9, 1); run(&w, 3000); CHECK(!power(&w)); EQ(w.para_ms, p);      /* restarts after the cut: goes on cut, one parachute */
    w.plugged = 0; run(&w, 4000); w.plugged = 1; run(&w, 1500); CHECK(!power(&w));          /* battery bounces in the crash: the latch wakes up on, Halt cuts it again */
    handset_init(&w.o, &K); ready(&w); handset_init(&w.o, &K); run(&w, 3000); CHECK(w.h.out.ready);        /* the handset restarts */
    w.arm = 1; run(&w, 300); w.arm = 0; w.cut = 1; run(&w, 1500); CHECK(!power(&w));
}

static void shorted_transistor(void) {
    world_t w;
    for (int q = 1; q <= 3; q++) {
        start(&w); w.q1_short = q & 1; w.q2_short = q >> 1; run(&w, 4000); w.plugged = 1; run(&w, 3000); w.test = 1; run(&w, 600); w.test = 0; run(&w, 5000);
        EQ(w.h.test, q == 1 ? TEST_Q1_SHORT : q == 2 ? TEST_Q2_SHORT : TEST_NO_CUT); CHECK(!w.h.out.ready); CHECK(power(&w));
        w.arm = 1; run(&w, 300); w.arm = 0; w.cut = 1; run(&w, 1500); CHECK(q == 3 ? power(&w) : !power(&w));                  /* one alone does not stop the cut */
    }
}

static void broken_wires(void) {
    world_t w; ready(&w);
    w.open = 1; run(&w, 60000); CHECK(power(&w)); CHECK(!w.h.out.ready); CHECK(w.o.status & HALT_S_WIRE);
    w.open = 0; run(&w, 5000); w.test = 1; run(&w, 5000); w.test = 0; CHECK(power(&w)); CHECK(!w.h.out.ready);          /* a loose wire looks like a new battery: it must not test itself in the air */
    w.arm = 1; run(&w, 300); w.arm = 0; w.cut = 1; run(&w, 1500); CHECK(!power(&w));
    start(&w); w.off_open = 1; run(&w, 4000); w.plugged = 1; run(&w, 3000); w.test = 1; run(&w, 600); w.test = 0; run(&w, 5000); EQ(w.h.test, TEST_NO_CUT); CHECK(!w.h.out.ready);
}

static void random_life(void) {                                       /* whatever happens, without ARM and HALT the power stays, outside a test on the ground */
    for (int n = 0; n < 300; n++) {
        world_t w; ready(&w); int bad = 0;
        for (int i = 0; i < 60; i++) {
            switch (xs() % 7) {
            case 0: w.air = !w.air; break;
            case 1: w.open = !w.open; break;
            case 2: w.cell = (uint16_t)(xs() % 4300); break;
            case 3: w.test = !w.test; break;
            case 4: w.arm = !w.arm; break;
            case 5: halt_init(&w.h, &K, w.h.session + 1, 0); break;
            case 6: w.bat = 18 + xs() % 8; break;
            }
            run(&w, xs() % 4000); bad += !power(&w);
        }
        EQ(bad, 0);
    }
}

static uint64_t mem[2][16]; static int budget; static jmp_buf dead;
static void spend(uint64_t *w, uint64_t v) { if (budget-- == 0) { *w &= v | (uint64_t)xs() << 32 | xs(); longjmp(dead, 1); } *w &= v; }          /* power goes while it writes: some bits are left as they were */
static void flash_write(int p, int i, uint64_t v) { CHECK(mem[p][i] == ~0ull); spend(&mem[p][i], v); }
static void flash_erase(int p) { for (int i = 0; i < 16; i++) { if (budget-- == 0) longjmp(dead, 1); mem[p][i] = ~0ull; } }
static void flash(void) {
    static uint32_t highest; static int fired, unsure; static keep_t k;
    memset(mem, 0xff, sizeof mem); highest = 0; fired = 0;
    for (int i = 0; i < 20000; i++) {
        k = (keep_t){ .page = { mem[0], mem[1] }, .words = 16, .write = flash_write, .erase = flash_erase }; budget = (int)(xs() % 60); unsure = 0;
        if (!setjmp(dead)) {
            keep_start(&k); CHECK(k.session > highest); CHECK(k.fired == fired); highest = k.session;
            if (xs() % 3 == 0) { unsure = 1; keep_fired(&k, !fired); fired = !fired; unsure = 0; }
        } else { budget = 1000; if (unsure) { keep_t r = { .page = { mem[0], mem[1] }, .words = 16, .write = flash_write, .erase = flash_erase }; keep_start(&r); CHECK(r.session > highest); highest = r.session; fired = r.fired; } }
    }
}

int main(void) {
    RUN(flash); 
    RUN(vectors); RUN(normal_day); RUN(how_fast); RUN(what_must_not_cut); RUN(attacker); RUN(restarts); RUN(shorted_transistor); RUN(broken_wires); RUN(random_life); DONE();
}
