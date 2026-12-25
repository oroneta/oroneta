#!/usr/bin/env python3
"""check.py <netlist> <board>   Reads the exported netlist, not the generator, and compares it with the pin tables of the data sheets and with the firmware. Fails if something differs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from oro.ksym import get, parse
root = parse(open(sys.argv[1], encoding="utf-8").read()); q = lambda s: s.strip('"'); net = {}
for n in get(root, "nets")[1:]:
    for x in n:
        if x[0] == "node": net[q(get(x, "ref")[1]), q(get(x, "pin")[1])] = q(get(n, "name")[1]).lstrip("/")
WANT = {}


def sw(u, l, k, d, s, fets):
    WANT.update({(u, 1): "EN_" + k, (u, 2): "GND", (u, 4): "VCAP_" + k, (u, 5): "VS_" + k, (u, 6): "GATE_" + k, (u, 7): "GND", (u, 8): "SRC_" + k,                     # TI SNOSDE5A, table 5-1
                 (l, 1): "S_" + k, (l, 2): "Q_" + k, (l, 7): "QN_" + k, (l, 5): "R_" + k, (l, 6): "QN_" + k, (l, 3): "Q_" + k, (l, 4): "GND", (l, 8): "VL_" + k})       # 74LVC2G02 DCU
    for f in fets: WANT.update({(f, 1): s, (f, 2): s, (f, 3): s, (f, 4): "G" + f[1:], (f, 5): d})


b = sys.argv[2]
m = 2 if b == "switch-6s" else 4; A, B = ("Q1", "Q3", "Q5", "Q7")[:m], ("Q2", "Q4", "Q6", "Q8")[:m]
if b.startswith("switch"): sw("U1", "U3", "A", "BAT", "MID", A); sw("U2", "U4", "B", "MID", "OUT", B)
if b == "switch-pro":
    for u, k, d, s, fets in (("U1", "A", "BAT", "MID", A), ("U2", "B", "MID", "OUT", B)):                 # LTC7001, pin list of its data sheet as quoted by two distributors
        for key in [x for x in WANT if x[0] == u or x[0] in fets]: del WANT[key]
        WANT.update({(u, 1): "VG_" + k, (u, 3): "GND", (u, 4): "EN_" + k, (u, 5): "GND", (u, 6): "DN_" + k, (u, 7): "UP_" + k, (u, 8): "TS_" + k, (u, 9): "BST_" + k, (u, 11): "GND"})
        for f in fets: WANT.update({(f, 1): "G" + f[1:], (f, 2): s, (f, 3): d})                           # HSOF-8: 1 gate, 2 to 8 source, tab drain
if b == "halt":                                                       # names of the pins from design.py against the numbers of DS12992, HopeRF, TI and Toshiba
    G = "GND"; V = "+3V0"
    for u, m in {"U1": {4: V, 5: G, 33: G, 6: "NRST", 7: "SENSE_F", 8: "VCELL", 22: "ON_D", 23: "OFF_D", 11: "NSS", 12: "SCK", 13: "MISO", 14: "MOSI", 15: "DIO0", 16: "RADIO_RST", 17: "READY_D", 18: "PARA_HI", 20: "PARA_LO", 24: "SWDIO", 25: "SWCLK", 26: "BTN_ARM", 27: "BTN_HALT", 28: "ROLE", 29: "LED_G", 30: "LED_R", 31: "BTN_TEST"},
                 "U2": {1: G, 2: "MISO", 3: "MOSI", 4: "SCK", 5: "NSS", 6: "RADIO_RST", 8: G, 9: "ANT", 10: G, 13: V, 14: "DIO0"}, "U3": {1: G, 2: V, 3: "CELL"}, "U4": {1: "READY_A", 2: G, 3: "GND_AP", 4: "READY"}, "J6": {1: "PARA_A", 2: "PARA_LO"},
                 "U6": {1: "CELL", 2: G}, "D1": {1: "CELL", 2: "CHG"}, "D2": {1: G, 2: "READY_V", 3: "PUMP"}, "J1": {1: "ON", 2: "OFF", 3: "SENSE", 4: G, 5: "CHG"}, "J2": {1: "READY", 2: "GND_AP"}}.items(): WANT.update({(u, p): n for p, n in m.items()})
    if {n for (r, p), n in net.items() if n == "GND_AP"} and any(r[0] in "CR" for (r, p), n in net.items() if n in ("GND_AP", "READY")): sys.exit("the side of the autopilot touches something else")
if b == "charge-6s":
    G = "GND"; f = "B6F"
    M = {"U1": {1: "EN_S", 2: G, 4: "VCAP", 5: "VS", 6: "GATE", 7: "OV", 8: "SRC"}, "Q1": {1: "MID", 2: "MID", 3: "MID", 4: "G1", 5: "FEET"}, "Q2": {1: "MID", 2: "MID", 3: "MID", 4: "G2", 5: "BAT"},
         "U2": {1: "VCAP2", 2: G, 3: "MID", 4: "BAT", 5: "G2", 6: "MID"},                                             # TI SNOSD17
         "U3": {2: "BQV", **{p: f for p in range(3, 14)}, 14: "B5F", 17: "B4F", 18: "B3F", 19: "B2F", 20: "B1F", 21: G, 22: "COUT", 24: "TS"},      # TI SLUSE43
         "U10": {4: "+3V3", 5: G, 33: G, 6: "NRST", 7: "FEET_M", 8: "BAT_M", 9: "NTC", 10: "EN", 19: "LINE_D", 24: "SWDIO", 25: "SWCLK", 29: "LED_G", 30: "LED_R"}, "U11": {1: G, 2: "VR", 3: "V33"}, "D4": {1: "V33", 2: "EXT", 3: "+3V3"}, "J1": {1: "GND_B", **{i + 1: "B%d" % i for i in range(1, 7)}}}
    for i in range(1, 7):
        lo = "B%d" % (i - 1) if i > 1 else G; M["U%d" % (3 + i)] = {2: "BV%d" % i, 3: lo, 6: "BG%d" % i}
        M.setdefault("Q%d" % (3 + (i - 1) // 2), {}).update({2: "BG%d" % i, 1: lo, 6: "BD%d" % i} if i % 2 else {5: "BG%d" % i, 4: lo, 3: "BD%d" % i})
    for u, m in M.items(): WANT.update({(u, p): n for p, n in m.items()})
bad = ["%s.%s is %s, expected %s" % (r, p, net.get((r, str(p))), n) for (r, p), n in WANT.items() if net.get((r, str(p))) != n]
print(b, "pins", "\n  ".join(["DIFFER"] + bad) if bad else "ok (%d checked)" % len(WANT)); sys.exit(bool(bad))
