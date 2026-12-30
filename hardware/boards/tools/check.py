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
if b == "nest-strips":
    G, V, T = "GND", "+5V", "+3V3"; n = 13; at = lambda u, p: net.get((u, str(p)))
    M = {"U28": {1: "SNS", 2: "VIN", 3: "UV", 4: "OV", 5: G, 6: "TIM", 7: "PLIM", 8: "GOOD", 9: "PWR", 10: "GM"}, "Q34": {1: "PWR", 2: "PWR", 3: "PWR", 4: "GM", 5: "SNS"},      # TI SNVS452G
         "U29": {1: G, 2: G, 3: V, 4: "VIN", 5: "SNS", 6: "ISENSE"}, "U24": {1: G, 2: "BEAT5", 3: V, 4: G, 5: "ALIVE", 6: "WC", 7: "WRC", 8: V}, "U31": {1: "LSW", 2: G, 3: "BEACON", 4: "LEDA", 5: "+12V"}, "U30": {1: G, 2: "+12V", 3: V},
         "Q36": {1: "UVG", 2: "VIN", 3: "UVS"}, "Q35": {2: "MAIN", 1: "UVX", 6: "UVD", 5: "ALIVE", 4: G, 3: "UVX"}, "Q40": {1: "PB", 2: "PWR", 3: "PE"}, "Q41": {1: "PE", 2: "VIN", 3: "PB"}, "Q39": {1: "FANG", 2: G, 3: "FAN_D"}, "Q38": {1: "SG", 2: "+12V", 3: "SD"},
         "J1": dict(enumerate((T, G, "SCK", G, "MOSI", "MISO", "CS1", "CS2", "CS3", "LATCH", "BEAT", "CHAIN", "GOOD", G), 1)), "U23": {1: G, 4: G, 10: G, 13: G, 7: G, 14: V, 2: "SCK", 3: "SCK5", 5: "MOSI", 6: "MOSI5", 9: "LATCH", 8: "LATCH5", 12: "BEAT", 11: "BEAT5"}}
    for u in ("U25", "U26", "U27"): M[u] = {1: "CS%d" % (int(u[1:]) - 24), 2: V, 3: G, 12: G, 13: T, 14: "MOSI", 15: "DOUT", 16: "SCK"}
    for u in ("U19", "U20", "U21", "U22"): M[u] = {8: G, 10: "ALIVE", 11: "SCK5", 12: "LATCH5", 13: "ALIVE", 16: V}
    for i in range(1, n + 1): M["Q%d" % i] = {1: "PWR", 2: "PWR", 3: "PWR", 4: "GP%d" % i, 5: "S%d" % i}; M["Q%d" % (n + i)] = {1: G, 2: G, 3: G, 4: "GN%d" % i, 5: "S%d" % i}; M["P%d" % i] = {1: "S%d" % i}; M["D%d" % i] = {1: "S%d" % i, 2: G}
    for u, m in M.items(): WANT.update({(u, p): x for p, x in m.items()})
    # the gates, solved from the netlist alone: no order of any kind may put + and - on one strip or on neighbours
    import itertools
    out = {at("U%d" % u, y): ("and", [at("U%d" % u, p) for p in a]) for u in range(1, 14) for a, y in (((1, 2, 4, 5), 6), ((9, 10, 12, 13), 8))}
    out.update({at("U%d" % u, y): ("not", [at("U%d" % u, a)]) for u in range(14, 19) for a, y in ((1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)) if at("U%d" % u, a) != G})
    gate = {}
    for i in range(1, n + 1):
        q = next(r for (r, p), x in net.items() if x == "DP%d" % i and r[0] == "Q"); half = next(int(p) for (r, p), x in net.items() if x == "DP%d" % i and r == q); gate["+", i] = at(q, {6: 2, 3: 5}[half])
        r_ = next(r for (r, p), x in net.items() if x == "GN%d" % i and r[0] == "R" and any(net.get((r, k), "").startswith("LS") for k in "12")); gate["-", i] = next(net[r_, k] for k in "12" if net[r_, k].startswith("LS"))
    def value(x, bits): return x == V if x in (V, G) else bits[x] if x in bits else all(value(a, bits) for a in out[x][1]) if out[x][0] == "and" else not value(out[x][1][0], bits)
    names = ["C%s%d" % (k, i) for i in range(1, n + 1) for k in "PN"]; wrong = 0; tried = 0
    for i in range(1, n + 1):
        near = [j for j in (i - 2, i - 1, i, i + 1, i + 2) if 1 <= j <= n]
        for v in itertools.product((0, 1), repeat=2 * len(near)):
            bits = dict.fromkeys(names, 0); bits.update({"C%s%d" % (k, j): v[2 * a + (k == "N")] for a, j in enumerate(near) for k in "PN"}); tried += 1
            up = value(gate["+", i], bits); want = bits["CP%d" % i] and not any(bits.get("CN%d" % j) for j in (i - 1, i, i + 1)); down = value(gate["-", i], bits); want2 = bits["CN%d" % i] and not any(bits.get("CP%d" % j) for j in (i - 1, i, i + 1))
            wrong += bool(up) != bool(want) or bool(down) != bool(want2) or (up and any(value(gate["-", j], bits) for j in (i - 1, i, i + 1) if 1 <= j <= n))
    print("orders tried on the gates:", tried, "wrong:", wrong)
    if wrong: sys.exit(1)
if b == "nest-controller":
    G, V, X, A = "GND", "+3V3", "RGND", "3V3A"; at = lambda u, p: net.get((u, str(p)))
    import re
    # the pins of spec/NEST.md, read from the page itself, against the numbers of the pads in the data sheet of the ESP32-S3-WROOM-1
    pad = {1: 39, 2: 38, 4: 4, 5: 5, 6: 6, 7: 7, 8: 12, 9: 17, 10: 18, 11: 19, 12: 20, 13: 21, 14: 22, 15: 8, 16: 9, 17: 10, 18: 11, 19: 13, 20: 14, 21: 23, 35: 28, 36: 29, 37: 30, 38: 31, 39: 32, 40: 33, 41: 34, 42: 35, 43: 37, 44: 36, 47: 24, 48: 25}
    page = open(os.path.dirname(os.path.abspath(__file__)) + "/../../../spec/NEST.md", encoding="utf-8").read().split("## Pins of the ESP32-S3")[1].split("TX and RX are seen")[0]; gpio = {}
    for a, p_, _, c_, d_ in re.findall(r"^\| ([^|]*)\| ([^|]*)\| ([^|]*)\| ([^|]*)\| ([^|]*)\|$", page, re.M):
        for name, nums in ((a, p_), (c_, d_)):
            if re.match(r"[\d, ]+$", nums.strip() or "x"): gpio[name.strip()] = [int(x) for x in nums.split(",")]
    names = {"Shell board, one wire": ["SHELL_"], "Strips SCK": ["SCK_"], "Strips MOSI": ["MOSI_"], "Strips MISO": ["MISO"], "Strips CS1, CS2, CS3": ["CS1", "CS2", "CS3"], "LATCH": ["LATCH"], "BEAT": ["BEAT"], "CHAIN": ["CHAIN"], "GOOD": ["GOOD"], "Light green, amber": ["LGREEN", "LAMBER"], "Board temperature": ["TEMP"], "Network SCK": ["NSCK"], "Network MOSI": ["NMOSI"], "Network MISO": ["NMISO"], "Network CS": ["NCS"], "Network INT, RST": ["NINT", "NRST"],
             "Radio TX, RX, RST": ["RADIO_TX", "RADIO_RX", "RADIO_RST"], "Charger TX, RX": ["CHG_TX", "CHG_RX"], "Charger switch A, B": ["SW_A", "SW_B"], "MID, OUT: what is live behind A, behind B": ["MID_N", "OUT_N"], "36 V reading": ["VSUP_M"], "USB D-, D+: program and log": ["USB_DM", "USB_DP"]}
    if set(names) != set(gpio): sys.exit("the page and the check do not name the same signals: %s" % sorted(set(names) ^ set(gpio)))
    M = {"U11": {pad[g]: n for k, q_ in names.items() for g, n in zip(gpio[k], q_, strict=True)}}; print("pins read from spec/NEST.md:", len(M["U11"]))
    M["U11"].update({1: G, 40: G, 41: G, 2: V, 3: "EN", 27: "BOOT"})
    M.update({"U1": {1: "SNS", 2: "VSUP", 3: "UV", 4: "OV", 5: X, 6: "TIM", 7: "PLIM", 9: "MID", 10: "GA"}, "Q1": {1: "MID", 2: "MID", 3: "MID", 4: "GA", 5: "SNS"}, "Q2": {1: "VCHG", 2: "VCHG", 3: "VCHG", 4: "GB", 5: "MID"},                       # TI SNVS452G
        "U2": {1: "LA", 2: G, 3: "UVS", 4: "VSUP"}, "U3": {1: "LB", 2: G, 3: "VCHG", 4: "GB"}, "U4": {1: "D3A", 2: X, 3: G, 4: "MID_N"}, "U5": {1: "D4A", 2: X, 3: G, 4: "OUT_N"}, "U6": {1: X, 2: "MVCC", 3: "R3V3"},
        "U7": {1: V, 2: "CHG_RX", 3: "CHG_TX", 4: G, 5: X, 6: "MRXI", 7: "MTXI", 8: "R3V3"}, "U8": {1: X, 2: "VI", 3: "+12V", 5: G}, "U9": {1: "+5V", 2: "+12V", 3: "+12V", 4: G, 5: "SW5", 6: "BST"}, "U10": {1: G, 2: V, 3: "VL"},                  # YLPTEC sheet of 2024; Diodes DS41326
        "U12": {1: G, 2: "BEAT", 3: "SW_A", 4: G, 5: "RUN_A", 6: "WC_A", 7: "WR_A", 8: V}, "U13": {1: G, 2: "BEAT", 3: "SW_B", 4: G, 5: "RUN_B", 6: "WC_B", 7: "WR_B", 8: V}, "U14": {1: "DP", 6: "USB_DP", 3: "DM", 4: "USB_DM", 2: G, 5: "VBUS"},
        "U15": {1: "TXN", 2: "TXP", 5: "RXN", 6: "RXP", 10: "EXR", 20: "TOC", 22: "V12O", 23: G, 25: "NLINK", 27: "NACT", 28: V, 29: G, 30: "XI", 31: "XO", 32: "NCS", 33: "NSCK", 34: "NMISO", 35: "NMOSI", 36: "NINT", 37: "NRST", **{p: A for p in (4, 8, 11, 15, 17, 21)}, **{p: G for p in (3, 9, 14, 16, 19, 48, 38, 39, 40, 41, 42)}},
        "U16": {1: "TXP", 2: G, 3: "TXN", 4: "RDP", 5: V, 6: "RDN"}, "U17": {1: "TXP", 2: "TCT", 3: "TXN", 6: "RDP", 7: "RCT", 8: "RDN", 9: "LRN", 10: "CMT2", 11: "LRP", 14: "LTN", 15: "CMT1", 16: "LTP"}, "J9": {1: "LTP", 2: "LTN", 3: "LRP", 4: "L45", 5: "L45", 6: "LRN", 7: "L78", 8: "L78", "SH": "EARTH"},
        "J1": {1: X, 2: "VSUP"}, "J2": {1: X, 2: "VCHG"}, "J3": {1: "SG", 2: "MTX", 3: "MRX", 4: "MVCC", 6: "CHG_OUT"}, "J4": {1: "+12V", 2: G, 3: G}, "J10": {1: "+12V", 2: G, 3: G, 4: "LINE"}, "J6": {1: "LV", 2: "GREEN_K", 3: "LV", 4: "AMBER_K"}, "J7": {1: "+5V", 2: G, 3: "RADIO_RX", 4: "RTX", 5: "RADIO_RST"},
        "J5": dict(enumerate((V, G, "SCK", G, "MOSI", "MISO", "CS1", "CS2", "CS3", "LATCH", "BEAT", "CHAIN", "GOOD", G), 1))})
    # the plug to the strip board, against the netlist of that board
    other = os.path.dirname(os.path.abspath(__file__)) + "/../nest-strips/work/board.net"
    if os.path.exists(other):
        there = {q(get(x, "pin")[1]): q(get(n, "name")[1]).lstrip("/") for n in get(parse(open(other, encoding="utf-8").read()), "nets")[1:] for x in n if x[0] == "node" and q(get(x, "ref")[1]) == "J1"}
        diff = [p for p in there if there[p] != at("J5", p)]; print("plug of the strip board:", "the same" if not diff else "DIFFERS at %s" % diff)
        if diff: sys.exit(1)
    # three sides that may touch only through the parts named here: supply, logic, cable
    side = {}; bridge = {"U2", "U3", "U4", "U5", "U7", "U8", "C13", "U17", "R58", "C47"}; parts = {}
    for (r, p), n in net.items(): parts.setdefault(r, set()).add(n)
    parts["R31"] = {"VSUP"}; parts["R32"] = {"VSUP_M"}                                         # 940 k: the reading of the supply
    todo = [("supply", X), ("logic", G), ("cable", "EARTH")]
    while todo:
        s, n = todo.pop()
        if n in side:
            if side[n] != s: sys.exit("%s is on the %s side and on the %s side" % (n, side[n], s))
            continue
        side[n] = s; todo += [(s, m) for r, ns in parts.items() if n in ns and r not in bridge for m in ns]
    print("sides apart:", {s: sum(v == s for v in side.values()) for s in ("supply", "logic", "cable")}, "nets")
    for r in ("U2", "U3", "U4", "U5"):
        one, two = {side[at(r, 1)], side[at(r, 2)]}, {side[at(r, 3)], side[at(r, 4)]}
        if len(one) != 1 or len(two) != 1 or one == two: sys.exit("%s does not cross the gap" % r)
    for u, m in M.items(): WANT.update({(u, p): x for p, x in m.items()})
if b == "nest-shell":
    G, V = "GND", "+3V3"
    M = {"U1": {4: V, 5: G, 33: G, 6: "NRST", 7: "M1_M", 8: "M2_M", 9: "VB_M", 10: "V12_M", 11: "LM_M", 12: "LO_M", 13: "TEMP", 15: "SHUT1", 16: "SHUT2", 17: "CLEAR1", 18: "CLEAR2", 19: "LINE_D", 20: "LOOK", 21: "WAKE", 22: "LED_G", 23: "LED_R", 24: "SWDIO", 25: "SWCLK", 26: "CHARGE", 27: "BUTTON", 28: "FAULT", 29: "M1_1", 30: "M1_2", 31: "M2_1", 32: "M2_2", 1: "BYPASS"},      # DS12992
         "U4": {1: "BSW", 2: G, 3: "BFB", 4: "CHARGE", 5: "+12V"}, "U5": {1: G, 2: "VR", 3: V}, "U6": {1: "SH1", 2: G, 3: "SH2", 4: "BM1", 5: V, 6: "BM2"},
         "Q1": {1: "RPG", 2: "BF", 3: "VB"}, "Q3": {1: "VB", 2: "VB", 3: "VB", 4: "BYG", 5: "BYD", 8: "BYD"}, "Q6": {1: "CS", 2: "CS", 3: "CS", 4: "CG", 5: "VB", 8: "VB"}, "Q5": {1: "CB", 2: "VC", 3: "CG"}, "Q8": {1: "EMG", 2: "VS", 3: "EMIT"},
         "Q4": {1: "BYPASS", 2: G, 3: "BYN"}, "Q7": {1: "CHARGE", 2: G, 3: "CN"}, "Q9": {1: "LOOK", 2: G, 3: "EMN"}, "D7": {1: "+12V", 2: "BYD"}, "D8": {1: "VC", 2: "BSW"},
         "J1": {1: G, 2: "BT"}, "J4": {1: "V12P", 2: G, 3: G, 4: "LINE"}, "J5": {1: "SH1", 2: G, 3: "LIN", 4: "LMID"}, "J6": {1: "SH2", 2: G, 3: "LMID", 4: "LOUT"}, "J7": {1: "VS", 2: G, 3: "BM1", 4: "EMIT"}, "J8": {1: "VS", 2: G, 3: "BM2", 4: "EMIT"}, "J9": {1: "LIN", 2: "LOUT", 3: "LEDK", 4: "LEDK"}}
    for u, m in (("U2", "M1"), ("U3", "M2")): M[u] = {1: m + "V5", 2: "FAULT", 3: m + "V5", 6: m + "V5", 7: m + "_1", 8: m + "_2", 9: G, 10: m + "_I", 11: "WAKE", 12: m + "_I", 13: "VB", 14: m + "B", 15: m + "B", 16: G, 17: G, 18: m + "A", 19: m + "A", 20: "VB", 21: m + "CP", 22: m + "CH", 23: m + "CL", 24: G, 25: G}       # TI SLVSET1
    M["J2"], M["J3"] = {1: "M1B", 2: "M1A"}, {1: "M2B", 2: "M2A"}
    for u, m in M.items(): WANT.update({(u, p): x for p, x in m.items()})
    other = os.path.dirname(os.path.abspath(__file__)) + "/../nest-controller/work/board.net"
    if os.path.exists(other):
        there = {q(get(x, "pin")[1]): q(get(n, "name")[1]).lstrip("/") for n in get(parse(open(other, encoding="utf-8").read()), "nets")[1:] for x in n if x[0] == "node" and q(get(x, "ref")[1]) == "J10"}
        if {p: n.replace("+12V", "V12P") for p, n in there.items()} != {p: net["J4", p] for p in "1234"}: sys.exit("the plug of the controller differs")
        print("plug of the controller: the same")
    # the pins of the program against the numbers of the chip: PA0 is pin 7, PB0 is pin 15, PC6 is pin 20
    import re
    src = open(os.path.dirname(os.path.abspath(__file__)) + "/../../../firmware/nest/port/stm32g031/main.c").read(); pb = {0: 15, 1: 16, 2: 17, 3: 27, 4: 28, 5: 29, 6: 30, 7: 31, 8: 32, 9: 1}; pa = {8: 18, 9: 19, 10: 21, 11: 22, 12: 23, 15: 26}
    for line, pins in zip(re.findall(r"^enum \{ (\w+ = .*?) \};", src, re.M), (pb, pa), strict=True):
        for name, k in re.findall(r"(\w+) = (\d+)", line):
            if net["U1", str(pins[int(k)])] != {"LINE": "LINE_D"}.get(name, name): sys.exit("the program has %s on %s" % (name, net["U1", str(pins[int(k)])]))
    # the landing lights: with a switch open, what is on this board may let through only a current that no LED shows
    ohm = lambda v: float(v.split()[0].replace("k", "")) * (1e3 if "k" in v else 1); vals = {q(get(c, "ref")[1]): q(get(c, "value")[1]) for c in get(root, "components")[1:]}
    at = {}
    for (r, p), n in net.items(): at.setdefault(n, []).append((r, p))
    for n, may in (("LIN", {"J5", "J9"}), ("LEDK", {"J9"}), ("LMID", {"J5", "J6", "R24", "R25"}), ("LOUT", {"J6", "J9", "R27"})):
        if {r for r, _ in at[n]} != may: sys.exit("%s touches %s" % (n, sorted({r for r, _ in at[n]})))
    print("landing lights: through this board at most %.2f mA with a switch open" % max(14.4 / ohm(vals["R24"]) * 1e3, 12.6 / (ohm(vals["R27"]) + ohm(vals["R28"])) * 1e3))
bad = ["%s.%s is %s, expected %s" % (r, p, net.get((r, str(p))), n) for (r, p), n in WANT.items() if net.get((r, str(p))) != n]
print(b, "pins", "\n  ".join(["DIFFER"] + bad) if bad else "ok (%d checked)" % len(WANT)); sys.exit(bool(bad))
