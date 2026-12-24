"""Nest charge board for 6S: from the metal feet to the battery. Micro and Plus."""
from oro.kit import *
NAME, TITLE, REV, DATE = "charge-6s", "Oroneta Nest charge board 6S", "A", "2026-12-24"
W, H, R = 25.0, 20.0, 1.5


def schematic():
    text("Feet of the drone. RID tells the Nest which drone it is: 4.7k Micro, 10k Plus", 20, 18)
    bare("P1", "", 30, 35, ["FEET"], "Wire_3x3.6mm_1side", "FEET +"); bare("P2", "", 50, 35, ["GND"], "Wire_3x3.6mm_1side", "FEET - and BATTERY -"); bare("P3", "", 70, 35, ["BAT"], "Wire_3x3.6mm_1side", "BATTERY +")
    tvs28("D1", 95, 35, "FEET"); rbig("R1", "4.7k", 110, 35, "FEET", "GND")
    text("Load switch: closed only when the controller says so and no cell is too full", 130, 18)
    lm74502("U1", 165, 40, "VS", "VCAP", "EN_S", "OV", "GATE", "SRC"); r("R2", "10", 190, 35, "FEET", "VS"); row(c, 203, 35, [("C1", "100n", "VS"), ("C2", "100n", "VCAP", "VS")])
    r("R3", "10k", 230, 35, "EN", "EN_S"); r("R4", "100k", 243, 35, "EN_S", "GND"); r("R5", "47", 190, 58, "SRC", "MID"); r("R6", "10", 203, 58, "GATE", "G1"); r("R7", "100", 216, 58, "GATE", "DV"); c("C3", "10n", 229, 58, "DV"); r("R8", "1M", 242, 58, "GATE", "SRC")
    fet("Q1", 280, 45, "FEET", "G1", "MID", v40=False)
    text("Ideal diode: the battery can never feed the feet", 310, 18)
    comp("U2", "Power_Management:LM74700", "LM74700-Q1", 330, 45, {"6": "MID", "4": "BAT", "3": "MID", "2": "GND", "5": "G2", "1": "VCAP2"}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="LM74700QDBVRQ1", lcsc="C2941042", origin=US)
    c("C4", "100n", 355, 35, "VCAP2", "MID"); c("C5", "100n", 368, 35, "BAT"); fet("Q2", 385, 60, "BAT", "G2", "MID", v40=False)
    text("Over-voltage cut-off, 4.275 V in any cell, without the controller", 20, 78)
    v = {"3": "B6F", "4": "B6F", "5": "B6F", "6": "B6F", "7": "B6F", "8": "B6F", "9": "B6F", "10": "B6F", "11": "B6F", "12": "B6F", "13": "B6F", "14": "B5F", "17": "B4F", "18": "B3F", "19": "B2F", "20": "B1F"}
    comp("U3", "oro:BQ77216", "BQ7721606", 60, 115, {**v, "2": "BQV", "21": "GND", "22": "COUT", "23": None, "24": "TS", "*": None}, fp="Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", mpn="BQ7721606PWR", lcsc="C2980997", origin=US)
    r("R9", "300", 95, 95, "B6", "BQV"); c("C6", "100n", 108, 95, "BQV"); r("R10", "10k", 121, 95, "TS", "GND"); r("R11", "100k", 134, 95, "COUT", "OV"); r("R12", "47k", 147, 95, "OV", "GND")
    for i in range(1, 7):
        r("R%d" % (12 + i), "1k", 95 + 13 * (i - 1), 118, "B%d" % i, "B%dF" % i); c("C%d" % (6 + i), "100n", 95 + 13 * (i - 1), 138, "B%dF" % i, "B%dF" % (i - 1) if i > 1 else "GND")
    bare("J1", "", 185, 110, ["GND_B"] + ["B%d" % i for i in range(1, 7)], "Pads_1x07_P2.00mm", "BALANCE"); r("R19", "10", 200, 95, "GND_B", "GND")
    text("Balancer: one per cell, from 4.20 V", 215, 78)
    for i in range(1, 7):
        x = 230 + 30 * (i - 1); lo = "B%d" % (i - 1) if i > 1 else "GND"; u = "U%d" % (3 + i)
        r("R%d" % (19 + i), "100", x, 95, "B%d" % i, "BV%d" % i); c("C%d" % (12 + i), "100n", x + 12, 95, "BV%d" % i, lo)
        comp(u, "oro:HY2213", "HY2213-BB3A", x, 118, {"2": "BV%d" % i, "3": lo, "6": "BG%d" % i, "*": None}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="HY2213-BB3A", lcsc="C113632", origin=TW)
        rbig("R%d" % (25 + i), "100", x, 140, "B%d" % i, "BD%d" % i)
    for k, (a, b) in enumerate(((1, 2), (3, 4), (5, 6))):
        lo = lambda i: "B%d" % (i - 1) if i > 1 else "GND"
        comp("Q%d" % (3 + k), "oro:BSS138DW", "BSS138DW", 245 + 60 * k, 162, {"2": "BG%d" % a, "1": lo(a), "6": "BD%d" % a, "5": "BG%d" % b, "4": lo(b), "3": "BD%d" % b}, fp="Package_TO_SOT_SMD:SOT-363_SC-70-6", mpn="BSS138DW-7-F", lcsc="C154900", origin=US)
    text("Controller: temperature, voltages, line to the drone computer", 20, 160)
    mcu("U10", 75, 205, {"VDD": "+3V3", "7": "FEET_M", "8": "BAT_M", "9": "NTC", "10": "EN", "19": "LINE_D", "29": "LED_G", "30": "LED_R", "24": "SWDIO", "25": "SWCLK", "6": "NRST"})
    comp("D2", "Device:D", "1N4148WS", 140, 180, {"2": "FEET", "1": "VZ"}, fp="Diode_SMD:D_SOD-323", mpn="1N4148WS", lcsc="C2128", origin=CN); comp("D3", "Device:D_Zener", "BZT52C10", 160, 180, {"1": "VZ", "2": "VR"}, fp="Diode_SMD:D_SOD-323", mpn="BZT52C10S", lcsc="C19334", origin=CN)
    comp("U11", "Regulator_Linear:HT75xx-1-SOT89", "HT7533-1", 190, 180, {"1": "GND", "2": "VR", "3": "V33"}, fp="Package_TO_SOT_SMD:SOT-89-3", mpn="HT7533-1", lcsc="C14289", origin=TW)
    comp("D4", "Diode:BAT54C", "BAT54C", 215, 200, {"1": "V33", "2": "EXT", "3": "+3V3"}, fp="Package_TO_SOT_SMD:SOT-23", mpn="BAT54C,215", lcsc="C37704", origin="NL brand")
    row(c, 135, 200, [("C19", "1u", "VR"), ("C20", "4.7u", "V33"), ("C21", "4.7u", "+3V3"), ("C22", "100n", "+3V3"), ("C23", "100n", "NRST")])
    row(r, 135, 222, [("R32", "1M", "FEET", "FEET_M"), ("R33", "100k", "FEET_M", "GND"), ("R34", "1M", "BAT", "BAT_M"), ("R35", "100k", "BAT_M", "GND"), ("R36", "10k", "+3V3", "NTC"), ("R37", "1k", "LINE_D", "LINE"), ("R38", "47k", "+3V3", "LINE_D")])
    row(c, 135, 242, [("C24", "10n", "FEET_M"), ("C25", "10n", "BAT_M"), ("C26", "10n", "NTC")])
    bare("J2", "", 245, 200, ["LINE", "GND", "EXT"], "Pads_1x03_P2.00mm", "DRONE COMPUTER"); bare("J3", "", 270, 200, ["NTC", "GND"], "Pads_1x02_P2.00mm", "NTC 10k"); bare("J4", "", 295, 200, ["+3V3", "SWDIO", "SWCLK", "NRST", "GND"], "Pads_1x05_P1.70mm", "SWD")
    for ref, rr, net, col, code, x in (("D5", "R39", "LED_G", "KT-0603G", "C12624", 240), ("D6", "R40", "LED_R", "KT-0603R", "C2286", 280)):
        r(rr, "1k", x, 235, net, net + "A"); comp(ref, "Device:LED", {"G": "GREEN", "R": "RED"}[net[-1]], x + 15, 235, {"2": net + "A", "1": "GND"}, rot=90, fp="LED_SMD:LED_0603_1608Metric", mpn=col, lcsc=code, origin=CN)
    flags(320, 200, "GND", "FEET", "VS", "+3V3", "BQV", "VR"); flags(320, 230, *["BV%d" % i for i in range(1, 7)], first=7); flags(320, 245, "MID", *["B%d" % i for i in range(1, 6)], first=13)


PLACE = {"P1": (2.1, 2.5, 0), "Q1": (7.45, 3.4, 180), "Q2": (14.75, 3.4, 0), "P3": (20.2, 2.5, 0), "P2": (23.2, 7.0, 0),
         "U1": (5.7, 8.3, 0), "R2": (1.4, 10.0, 0), "C1": (3.6, 10.8, 0), "C2": (3.6, 11.6, 0), "R3": (6.2, 10.8, 0), "R4": (6.2, 11.6, 0), "R5": (8.4, 7.6, 90), "R6": (9.4, 7.6, 90), "R7": (10.4, 7.6, 90), "C3": (11.4, 7.6, 90), "R8": (9, 9.5, 0),
         "U2": (14.4, 8.25, 0), "C4": (17.2, 7.0, 90), "C5": (20.4, 5.4, 0), "D1": (1.65, 6.95, 270), "R1": (23.3, 11.6, 90),
         "U10": (18.4, 13.2, 0), "U11": (3.0, 14.4, 0), "D2": (8.0, 12.9, 0), "D3": (8.0, 14.8, 0), "D4": (12.6, 12.4, 0), "C19": (6.6, 15.8, 0), "C20": (11, 14.8, 0), "C21": (14, 14.8, 0), "C22": (15.0, 11, 90), "C23": (16.6, 6.9, 0),
         "R32": (18, 9.3, 0), "R33": (20, 9.3, 0), "C24": (19, 8.2, 0), "R34": (22.6, 14.9, 0), "R35": (18, 10, 0), "C25": (23.8, 13.6, 90, "B"), "R36": (11.4, 16.3, 0, "B"), "C26": (14.0, 16.3, 0, "B"), "R37": (3.4, 16.3, 0, "B"), "R38": (8.6, 16.3, 0, "B"),
         "J2": (4.0, 18.3, 0), "J3": (10.0, 18.3, 0), "J4": (16.6, 18.6, 0), "D5": (23.1, 16.5, 0), "D6": (23.1, 18.6, 0), "R39": (21.8, 13.2, 0, "B"), "R40": (21.8, 14.2, 0, "B"),
         "J1": (8.0, 18.2, 0, "B"), "U3": (20.4, 8.0, 0, "B"), "R19": (16.2, 18.4, 90, "B"), "R9": (17.35, 1.2, 0, "B"), "C6": (19.45, 1.2, 0, "B"), "R10": (23.2, 1.2, 0, "B"), "R11": (21.3, 1.2, 0, "B"), "R12": (19.3, 2.3, 0, "B")}
for i in range(6):                                               # one column for each pair of cells, on the underside
    x, y = 2.65 + 5.3 * (i // 2), 2.35 + 3.8 * (i % 2)
    PLACE["U%d" % (4 + i)] = (x, y, 0, "B"); PLACE["R%d" % (20 + i)] = (x + 2.6, y - .95, 90, "B"); PLACE["C%d" % (13 + i)] = (x + 2.6, y + .95, 90, "B"); PLACE["R%d" % (26 + i)] = (x + .3, 9.22 + 2.35 * (i % 2), 0, "B")
    PLACE["R%d" % (13 + i)] = (17.6 + 1.2 * i, 15.6, 90, "B"); PLACE["C%d" % (7 + i)] = (17.6 + 1.2 * i, 18.0, 90, "B")
    if i % 2 == 0: PLACE["Q%d" % (3 + i // 2)] = (x, 14.2, 0, "B")
import sys
if "pcbnew" in sys.modules:
    import pcbnew
    L = (pcbnew.F_Cu, pcbnew.In2_Cu); box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    POURS = [("/FEET", L, [(.4, .4), (9.6, .4), (9.6, 6.3), (2.9, 6.3), (2.9, 6.6), (.4, 6.6)]), ("/MID", L, box(9.9, .4, 12.6, 6.3)), ("/BAT", L, box(12.9, .4, 21.8, 6.3))]
FIXED = tuple("R%d" % i for i in range(20, 32)) + tuple("C%d" % i for i in range(13, 19))
NOPLACE = [(17.2, 12.0, 19.6, 14.4, "B")]
EPAD = (("U10", .75),)
WIDE, RAILS = (), ("GND",)
TRACK, CLEAR, STITCH, GAP, RIPS = .13, .13, 2.0, .08, 60
SWALLOW = []; WORDS = []


def ART(b): pass
