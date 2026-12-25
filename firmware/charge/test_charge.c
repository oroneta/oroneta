/* SPDX-License-Identifier: MIT */
#include "../test.h"
#include "charge.h"
static charge_t c; static charge_in_t in;
static int supply, cutoff;                                         /* mV of the Nest; the hardware cut-off has acted */
/* When the switch conducts, the feet follow the battery: the Nest is then a source of current. */
static int run(uint32_t ms) {
    int on = c.on;
    for (uint32_t i = 0; i < ms; i += 10) { in.now += 10; in.feet = (uint16_t)(on && !cutoff && supply > in.bat ? in.bat + 50 : supply); on = charge_step(&c, &in); }
    return on;
}
static void nest(void) { charge_init(&c, 6); in = (charge_in_t){ 0xfffff000u, 0, 22000, 500 }; supply = cutoff = 0; run(1000); supply = 25200; }

static void normal(void) {
    nest(); EQ(run(500), 0); EQ(c.state, CHARGE_WAIT); EQ(run(1000), 1); EQ(run(60000), 1); EQ(c.state, CHARGE_ON);
    in.bat = 25150; EQ(run(100), 1); EQ(c.state, CHARGE_FULL); supply = 0; EQ(run(30), 0); EQ(c.state, CHARGE_OFF_FEET);
}
static void opened(void) {
    nest(); EQ(run(1500), 1); charge_command(&c, 'O'); EQ(run(10), 0); EQ(run(60000), 0); EQ(c.state, CHARGE_OPENED);
    supply = 0; run(100); supply = 25200; EQ(run(5000), 0);          /* a bounce of the feet does not undo it */
    supply = 0; run(5000); supply = 25200; EQ(run(3000), 1);
    charge_command(&c, 'O'); run(10); charge_command(&c, 'G'); EQ(run(3000), 1);
}
static void faults(void) {
    static const struct { uint16_t bat, ntc; uint8_t why; } t[] = { { 22000, 760, CHARGE_COLD }, { 22000, 1000, CHARGE_COLD }, { 22000, 228, CHARGE_HOT }, { 22000, 0, CHARGE_HOT }, { 12000, 500, CHARGE_BATTERY }, { 0, 500, CHARGE_BATTERY }, { 25500, 500, CHARGE_BATTERY } };
    for (unsigned i = 0; i < sizeof t / sizeof *t; i++) {
        nest(); EQ(run(3000), 1); in.bat = t[i].bat; in.ntc = t[i].ntc; EQ(run(20), 0); EQ(c.state, CHARGE_FAULT); EQ(c.why, t[i].why); EQ(run(60000), 0);
        in.bat = 22000; in.ntc = 500; EQ(run(3000), 1);
    }
    nest(); supply = 51000; EQ(run(60000), 0); EQ(c.why, CHARGE_FEET);                          /* Nest of a Pro */
    nest(); run(1500); cutoff = 1; EQ(run(1000), 0); EQ(c.why, CHARGE_CUTOFF); EQ(run(60000), 0); supply = 0; run(100); supply = 25200; cutoff = 0; EQ(run(3000), 1);
}
static void celsius(void) { EQ(charge_celsius(500), 25); EQ(charge_celsius(742), 0); EQ(charge_celsius(230), 60); for (uint16_t v = 1; v < 1000; v++) CHECK(charge_celsius(v) <= charge_celsius((uint16_t)(v - 1))); }
static void percent(void) {
    nest(); run(3000); EQ(charge_percent(&c, 500), 100); EQ(charge_percent(&c, 291), 100); EQ(charge_percent(&c, 259), 50); EQ(charge_percent(&c, 230), 0); EQ(charge_percent(&c, 760), 0);
    in.ntc = 259; EQ(run(5000), 1); in.ntc = 230; EQ(run(20), 0); in.ntc = 245; EQ(run(5000), 0); in.ntc = 260; EQ(run(5000), 1);      /* it does not open and close round the limit */
    supply = 0; run(100); EQ(charge_percent(&c, 500), 0);
}
static void line(void) {
    char s[44]; nest(); run(1500); in.feet = 25200; int n = charge_line(&c, &in, s); CHECK(!strncmp(s, "$C,2,0,25200,22000,25,100*", 26)); EQ(n, 29);
    in = (charge_in_t){ 0, 65535, 65535, 990 }; CHECK(charge_line(&c, &in, s) < 44);
}
int main(void) { RUN(normal); RUN(opened); RUN(faults); RUN(celsius); RUN(percent); RUN(line); DONE(); }
