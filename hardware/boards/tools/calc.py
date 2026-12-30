#!/usr/bin/env python3
"""calc.py   The numbers in the documents of these boards, from data sheet values. Nothing here is measured."""
import math
par = lambda *r: 1 / sum(1 / x for x in r)
print("== switch-6s: losses")
RT, RM = .55e-3, .70e-3                                        # BSC007N04LS6 at 10 V, 25 C: typical and maximum
hot = 1.45                                                     # at about 90 C
cu = 1.68e-8 / 35e-6                                           # ohm per square, 1 oz outer copper; inner copper is half as thick
path = cu / (2 + 2 * .5) * (6.5 / 6.0 + 2 * 4.0 / 6.0)         # the band is 6.9 mm high: about 2.4 squares outside the transistors, four layers
for n, r in (("typical, cold", RT + path), ("worst, hot", (RM + path) * hot)):
    print("  %s: %.2f mohm" % (n, r * 1e3) + "".join("  %g A %.2f W" % (i, i * i * r) for i in (11, 18, 30, 45, 60, 120)))
r = (RM + path) * hot
for th in (25, 35): print("  still air %g K/W (assumed): 60 K hotter at %.0f A" % (th, math.sqrt(60 / th / r)))
E = lambda i, t: i * i * r * t
C = .45 * 1.6 + .6                                             # J/K: 4 transistors and 24 x 7 mm of board and copper, rough
print("  60 A for 10 s: %.0f J, %.0f K hotter without cooling (heat capacity %.1f J/K, rough)" % (E(60, 10), E(60, 10) / C, C), "; 120 A for 10 s: %.0f K" % (E(120, 10) / C))
print("== Plus and Pro switch: four transistors at each place, schematic only. The board is assumed: 5 squares, four layers of 2 oz outside and 1 oz inside")
sq = cu / 6 * 5                                                # ohm: 2 oz outside twice and 1 oz inside twice are 6 times 1 oz
def big(name, typ, worst, k, cap, area, lines):
    lo, hi = 2 * typ / 4 + sq, (2 * worst / 4 + sq) * k; print("  %s: %.2f mohm cold, %.2f mohm hot and worst" % (name, lo * 1e3, hi * 1e3))
    for i, t in lines:
        w = i * i * hi
        print("    %g A: %.2f W" % (i, w) + (", %.0f to %.0f K hotter at 12 to 20 K/W (assumed, some air)" % (12 * w, 20 * w) if not t else ", %g s: %.0f J, %.0f K hotter without cooling (%.0f J/K, rough)" % (t, w * t, w * t / cap, cap)))
    print("    needs %s" % area)
big("Plus, 8 x BSC007N04LS6", .55e-3, .70e-3, 1.45, 8 * .11 * 1.0 + 2.6, "about 24 x 31 mm; the space in the drone is 26 x 24", ((18, 0), (30, 0), (60, 0), (120, 10)))
big("Pro, 8 x IPT015N10N5", 1.3e-3, 1.5e-3, 1.6, 8 * .75 + 9, "50 x 40 mm with the transistors on both sides, not laid out", ((22, 0), (60, 0), (150, 10)))
print("  Pro: the surge diode SMDJ54A lets 87.1 V through at its limit; transistors of 100 V, 13 %% of margin. Start: %.1f V/ms, %.1f A into 1000 uF for %.0f ms" % ((12 - 4) / 100e3 / 20e-9 / 1e3, (12 - 4) / 100e3 / 20e-9 * 1e-3, 52.2 / ((12 - 4) / 100e3 / 20e-9) * 1e3))
print("== switch-6s: start and cut")
ig, cdv = 60e-6, 10e-9 + 2 * 60e-12
print("  output rises %.1f V/ms: %.1f A into 470 uF, %.1f A into 1000 uF, %.1f ms to 25 V" % (ig / cdv / 1e3, 470e-6 * ig / cdv, 1000e-6 * ig / cdv, 25 * cdv / ig * 1e3))
print("  gate of the pair: 2 x 94 nC at 10 V; drained by 2 A in about %.1f us after the latch" % (2 * 94e-9 / 2 * 1e6))
for i, l in ((30, .15e-6), (60, .15e-6), (120, .15e-6)): print("  cut at %g A with %.2f uH of battery wire: %.0f mJ into the diode SMF28A (200 W for 1 ms: 200 mJ)" % (i, l * 1e6, .5 * l * i * i * 1e3 * 45 / (45 - 25)))


def pump(cin, cout, load, f, vdd=3., vd=.25, rs=1100., t=.05, on=None):
    """Two diodes and two capacitors, stepped in time. Returns when it passes 2.6 V (0.7 x 3.7 V) and the final value."""
    dt = .2e-6; vc = vo = 0.; hit = None; k = int(t / dt)
    for n in range(k):
        a = vdd if (n * dt * f) % 1 < .5 and (on is None or n * dt < on) else 0.
        x = a - vc                                              # the middle of the two diodes
        i = 0.
        if x > vo + vd: i = (x - vo - vd) / rs; vo += i * dt / cout
        elif x < -vd: i = (x + vd) / rs
        vc += i * dt / cin; vo -= vo / load * dt / cout
        if hit is None and vo > 2.0: hit = n * dt
    return hit, vo


print("== wires ON and OFF")
hit, end = pump(100e-9, 470e-9, 47e3, 20e3, rs=100., t=.02)
print("  20 kHz: the latch input passes 2.0 V after %s, ends at %.2f V" % ("%.2f ms" % (hit * 1e3) if hit else "never", end), "; threshold of the latch at 3.9 V supply: 1.2 to 2.7 V")
q = 100e-9 * (3 - .5) / (100e-9 + 470e-9); print("  one single edge gives %.2f V: not enough. After the last pulse it falls below 1.2 V in %.0f ms" % (q, 47e3 * 470e-9 * math.log(end / 1.2) * 1e3))
print("== SENSE, part of the value with both transistors on")


def sense(bat, q1, q2, load=2e3, cap=0.):
    """Mesh by relaxation: battery - (Q1 or 100k) - MID - (Q2) - OUT with its load; 330k and 150k to SENSE, 12k to ground."""
    m = o = s = 0.
    for _ in range(4000):
        gm = [(bat, 1e3 if q1 else 1 / 100e3), (o, 1e3 if q2 else 1 / 1e9), (s, 1 / 150e3)]; m = sum(v * g for v, g in gm) / sum(g for _, g in gm)
        go = [(m, 1e3 if q2 else 1 / 1e9), (0, 1 / load), (s, 1 / 330e3)]; o = sum(v * g for v, g in go) / sum(g for _, g in go)
        gs = [(m, 1 / 150e3), (o, 1 / 330e3), (0, 1 / 12e3)]; s = sum(v * g for v, g in gs) / sum(g for _, g in gs)
        if q1 and q2: m = o = bat; s = (bat / 150e3 + bat / 330e3) / (1 / 150e3 + 1 / 330e3 + 1 / 12e3); break
    return s


ref = sense(25.2, 1, 1); print("  on: %.2f V at 25.2 V, %.2f V at 18 V" % (ref, sense(18, 1, 1)))
for n, a, b in (("cut, both good", 0, 0), ("Q1 shorted", 1, 0), ("Q2 shorted", 0, 1)): print("  %-15s %.2f with a load of 2 k, %.2f with 20 k" % (n, sense(25.2, a, b) / ref, sense(25.2, a, b, 20e3) / ref))
print("== Halt: current and cell")
use = 12. + 2.5 + 1.0 + .5; idle = 2.5 + .3 / 2 * 12 + .062 / 2 * 28; give = (24 - 4) / 3000 * 1e3
print("  listening %.1f mA, saving %.1f mA, fed with %.1f mA while the switch is on (%.0f mW in each resistor)" % (use, idle, give, (24 - 4) ** 2 / 3000 / 2 * 1e3))
print("  100 mAh: %.1f h without the switch, %.0f h in flight, and in the Nest it fills" % (80 / use, 80 / (use - give)))
print("  READY: %.2f mA through the LED at 400 Hz" % (400 * 1e-6 * (3 - .5 - 1.2 - .33 * .4) * 1e3))
print("== radio, 434.4 MHz")
ts = 128 / 125e3; n = 8 + math.ceil((8 * 24 - 28 + 28 + 16) / 28) * 5; air = (12.25 + n) * ts; print("  24 bytes: %.1f ms on the air; handset %.1f %% of the time, drone %.1f %%" % (air * 1e3, air / 1 * 100, air / 2 * 100))
sens = -174 + 10 * math.log10(125e3) + 6 - 7.5
for km in (.5, 1, 2):
    fs = 20 * math.log10(km * 1e3) + 20 * math.log10(434.4e6) - 147.55
    print("  %.1f km free sight: %.0f dB of margin (10 dBm, two short antennas of -5 dBi, 10 dB of noise from the drone)" % (km, 10 - 5 - 5 - fs - 10 - sens))
print("  time from the button: wait for the message before %.0f ms at worst + %.0f ms on the air + loop 5 ms + latch 2 ms = %.0f ms; each lost message adds 200 ms" % (air * 1e3, air * 1e3, 2 * air * 1e3 + 7))
print("== charge-6s")
rq = 1.45e-3 * 1.3
for i in (7.5, 13.5, 15): print("  %g A: %.2f W in the two transistors, %.2f W in the copper" % (i, 2 * rq * i * i, i * i * cu / 1.5 * 2))
print("  balance: %.0f mA per cell, %.2f W with the six working" % (4.2 / (100 + 4) * 1e3, 6 * 4.2 ** 2 / 104))
for n, rid in (("4.7k", 4.7e3), ("10k", 10e3)):
    v = lambda x: 3.3 * x / (x + 10e3); lo, hi = v(par(rid, 1.1e6, 1e6) * .99), v(rid * 1.01); print("  ID %s: %.3f V, %.3f to %.3f with 1 %% parts, dividers and leakage; %.0f mW at 25.2 V" % (n, v(rid), lo, hi, 25.2 ** 2 / rid * 1e3))
print("  cut-off: 6 V of COUT gives %.2f V on OV (threshold 1.17 to 1.33 V)" % (6 * 47 / 147))
print("== nest-strips")
hot = 1.3                                                             # the copper of the board: tools/copper.py
for n, i, rs in (("Nest S", 7.5, 5e-3), ("Nest M", 13.5, 3e-3)):
    p, q, k = i * i * 3.6e-3 * hot, i * i * 1.4e-3 * hot, i * i * 1.4e-3 * hot
    print("  %s, %g A: %.2f W in the + transistor of the strip, %.2f W in the - one, %.2f W in the common one, %.2f W in the shunt: %.2f W" % (n, i, p, q, k, i * i * rs, p + q + k + i * i * rs))
    print("    limit %.1f to %.1f A, fast trip at %.0f to %.0f A within 1.2 us; current reading %.1f mA for each step, up to %.1f A" % (48.5e-3 / rs, 61.5e-3 / rs, 80e-3 / rs, 130e-3 / rs, 5 / 4096 / 50 / rs * 1e3, 4.9 / 50 / rs))
up = lambda a, b, vt: vt * (1 + a / b)
print("  opens under %.1f to %.1f V, closes again only over %.1f V; opens over %.1f to %.1f V" % (up(100e3, 36e3, 2.45) * .99, up(100e3, 36e3, 2.55) * 1.01, up(100e3, 36e3, 2.5) + 21e-6 * 100e3, up(100e3, 10e3, 2.4) * .98, up(100e3, 10e3, 2.6) * 1.02))
print("  limits its current for %.1f to %.1f ms, then opens (100 nF); power limit of the common transistor %.0f W (S, 36k)" % (100e-9 * 3.76 / 120e-6 * 1e3, 100e-9 * 4.16 / 51e-6 * 1e3, 36e3 / (1.3e5 * 5e-3) + 1.18e-3 * 25.2 / 5e-3))
print("  the beat may stop for %.0f to %.0f ms (680k, 100 nF 10 %%)" % (680 * .1 * .89, 680 * .1 * 1.21))
print("  a strip at 25.2 V reads %.2f V, one step is %.0f mV; TEST gives %.0f mA; beacon %.0f mA, headroom at 11.4 V with 10.5 V of LED %.2f V" % (25.2 * 15 / 115, 5 / 4096 * 115 / 15 * 1e3, .65 / 15 * 1e3, .1 / .3 * 1e3, 11.4 - 10.5 - .1 - .333 * (.6 + .25)))
print("== nest-controller")
up2 = lambda a, b, lo, hi: (up(a, b, lo) * .98, up(a, b, hi) * 1.02)
print("  charger: 25.2 V out needs %.1f V in (in / 1.1 - 2); switch A opens under %.1f to %.1f V and closes again only over %.1f V; it opens when the output of the charger passes %.1f to %.1f V" % ((25.2 + 2) * 1.1, *up2(100e3, 10e3, 2.45, 2.55), up(100e3, 10e3, 2.5) + 21e-6 * 100e3, *up2(100e3, 10e3, 2.4, 2.6)))
print("  switch A: limit %.1f to %.1f A, fast trip at %.0f to %.0f A; rise %.0f V/s, %.0f ms to 36 V, %.2f A into 1000 uF; power limit %.0f W" % (48.5e-3 / 3e-3, 61.5e-3 / 3e-3, 80e-3 / 3e-3, 130e-3 / 3e-3, 16e-6 / 47e-9, 36 * 47e-9 / 16e-6 * 1e3, 16e-6 / 47e-9 * 1e-3, 15e3 / (1.3e5 * 3e-3)))
print("  after opening, the 1000 uF of the charger need %.1f s to fall from 36 to 19 V through 9.4 k" % (9400 * 1e-3 * math.log(36 / 19)))
print("  both watchdogs: the beat may stop for %.0f to %.0f ms; 36 V reads %.2f V (x %.2f)" % (680 * .1 * .89, 680 * .1 * 1.21, 36 * 68 / 1008, 1008 / 68))
for n, i, strips in (("Nest S", 7.5, 1.45), ("Nest M", 10., 2.0)):
    pin = i * 25.2 / .9; a = pin / 36; logic, p12 = 1.0, 14.; f, r_ = a * a * 1.4e-3 * 1.5, a * a * 3e-3; dc = p12 * (1 / .87 - 1); all_ = 2 * f + r_ + dc + logic
    print("  %s: the charger takes %.0f W, %.1f A at 36 V, and loses %.0f W in itself; supply %.0f W" % (n, pin, a, pin * .1, pin + p12 / .87))
    print("    here: %.2f W in each transistor, %.2f W in R1, %.1f W in U8, %.1f W in the logic: %.1f W; with the strip board %.1f W, air in the box %.0f K over the air outside, so %.0f C at 60 C (0.08 m2, 8 W/m2K)" % (f, r_, dc, logic, all_, all_ + strips, (all_ + strips) / .64, 60 + (all_ + strips) / .64))
print("== nest-shell")
for i in (1.1, 2.5, 5.0): print("  one motor at %.1f A: %.2f W in its driver, at most" % (i, i * i * 2 * .155))
print("  the driver limits at 5.5 to 7.5 A by itself; the program stops at 2.5 A, that reads %.2f V; 6.5 A read %.2f V" % (2.5 / 1100 * 470, 6.5 / 1100 * 470))
lim = lambda v: v / 1.5; print("  charger: %.1f to %.1f V, %.2f to %.2f A; %.1f W from the 12 V; the transistor takes %.1f W with a battery at 10.5 V, %.1f W at 13 V" % (.588 * (1 + 22 * .98), .612 * (1 + 22 * 1.02), lim(.55), lim(.7), 13.8 * .43 / .88, 3.3 * .43, .8 * .43))
for v in (13.3, 12.5): print("  battery at %.1f V: the 12 V have %.1f V through the four diodes, and %.1f V with Q3 on, at 1 A" % (v, v - 4 * .85, v - .45 - .02))
load = 1.0 / .85 + .2 + .33 * 12 * .9; print("  in a power cut: %.1f W with the landing lights on, %.1f h with 80 %% of 6 Ah" % (load, 12.8 * 6 * .8 / load))
pin = lambda v: 3.3 * 15 / 115 * v / 3.3; print("  divider of 100k and 15k: 14.6 V read %.2f V; the most it can read is %.1f V" % (pin(14.6), 3.3 * 115 / 15))
p12 = 14 + 13.8 * .43 / .88; print("  the converter of the controller then gives %.0f of its 40 W, and the box is %.1f K warmer while the battery fills" % (p12, (13.8 * .43 / .88 * (1 / .87 - 1)) / .64))
