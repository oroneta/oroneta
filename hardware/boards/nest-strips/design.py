"""Strip switch of the Nest: joins the charger to the strips under the feet of the drone, and to no other. 13 strips, 13.5 A."""
from oro.kit import *
from oro import kit, sch
sch.PAPER = '"User" 620 710'
sch.MODELS.update({"PowerPAK_SO-8_Single": "POWERPAK_SO8", "SOT-89-5": "SOT89_5", "Fuse_1812_4532Metric": "FUSE_1812"})
NAME, TITLE, REV, DATE = "nest-strips", "Oroneta Nest strip switch", "A", "2026-12-26"
W, H, R, THICK = 100.0, 80.0, 2.0, 1.6
N = 13
ORDER = (1, 13, 2, 12, 3, 11, 4, 10, 5, 9, 6, 8, 7)                          # the strips by columns, from the left: short tracks. The table of bits is in the README
kit.RES.update({"15k": ("0402WGF1502TCE", "C25756"), "22k": ("0402WGF2202TCE", "C25768"), "36k": ("0402WGF3602TCE", "C43676"), "2.2k": ("0402WGF2201TCE", "C25879"), "1.5k": ("0402WGF1501TCE", "C25867")})
kit.BIG.update({"15": ("1206W4F150JT5E", "C17918"), "0.3": ("RL12FTNR300", "C160919")})
kit.CAP["10n"] = ("CC0402KRX7R9BB103", "C60133", kit.C4, TW, "50V")          # the usual one had no stock on 2026-12-26
S = "Package_TO_SOT_SMD:SOT-23"
SMB, SMA = "Diode_SMD:D_SMB", "Diode_SMD:D_SMA"


def tvs(ref, x, y, net, part="SMBJ26A", code="C123820"): comp(ref, "Device:D_Zener", part, x, y, {"1": net, "2": "GND"}, rot=270, fp=SMB, mpn=part, lcsc=code, origin=CN)
def ss34(ref, x, y, a, k): comp(ref, "Device:D_Schottky", "SS34", x, y, {"1": k, "2": a}, rot=270, fp=SMA, mpn="SS34", lcsc="C8678", origin=CN)
def two(ref, x, y, g1, s1, d1, g2, s2, d2): comp(ref, "oro:BSS138DW", "BSS138DW", x, y, {"2": g1, "1": s1, "6": d1, "5": g2, "4": s2, "3": d2}, fp="Package_TO_SOT_SMD:SOT-363_SC-70-6", mpn="BSS138DW-7-F", lcsc="C154900", origin=US)
def bss84(ref, x, y, g, s, d): comp(ref, "Transistor_FET:BSS84", "BSS84", x, y, {"1": g, "2": s, "3": d}, fp=S, mpn="BSS84LT1G", lcsc="C82079", origin=US)
def ring(ref, x, y, net, value): comp(ref, "Connector_Generic:Conn_01x01", value, x, y, {"1": net}, fp="MountingHole:MountingHole_3.2mm_M3_Pad_Via", bom=False)
def xh(ref, n, x, y, nets, value): comp(ref, "Connector_Generic:Conn_01x%02d" % n, value, x, y, {str(i + 1): q for i, q in enumerate(nets)}, fp="Connector_JST:JST_XH_B%dB-XH-A_1x%02d_P2.50mm_Vertical" % (n, n), mpn="XH-%dA" % n, lcsc={2: "C2908600", 3: "C2908601", 4: "C2908602", 5: "C2908603"}[n], origin=CN)
def big10(ref, x, y, a, b="GND"): cap(ref, "10u 50V", x, y, a, b, fp="Capacitor_SMD:C_1206_3216Metric", mpn="CL31B106KBHNNNE", lcsc="C89632", origin=KR)


def schematic():
    n = lambda k, i: "%s%d" % (k, i) if 1 <= i <= N else "+5V"
    text("13 strips, each +, - or off. The gates (AND of 4) let a strip be + only if it and its two neighbours are not asked to be -, and the other way round", 20, 14)
    for i in range(1, N + 1):
        x, y = 25 + 55 * ((i - 1) % 7), 32 + 98 * ((i - 1) // 7); s = "S%d" % i
        ring("P%d" % i, x + 34, y + 6, s, "STRIP %d" % i); tvs("D%d" % i, x + 24, y + 8, s)
        comp("Q%d" % i, "Transistor_FET:Si7141DP", "SI7155DP", x, y, {"1": "PWR", "2": "PWR", "3": "PWR", "4": "GP%d" % i, "5": s}, fp="Package_SO:PowerPAK_SO-8_Single", mpn="SI7155DP-T1-GE3", lcsc="C2927416", origin=US, ds="~")
        comp("Q%d" % (N + i), "Transistor_FET:BSC026N08NS5", "BSC010N04LS6", x, y + 22, {"1": "GND", "2": "GND", "3": "GND", "4": "GN%d" % i, "5": s}, fp="Package_TO_SOT_SMD:TDSON-8-1", mpn="BSC010N04LS6ATMA1", lcsc="C7220836", origin=DE, ds="~")
        r("R%d" % i, "10k", x - 9, y + 38, "PWR", "GP%d" % i); r("R%d" % (20 + i), "10k", x, y + 38, "GP%d" % i, "DP%d" % i)
        r("R%d" % (40 + i), "100k", x + 9, y + 38, "HS%d" % i, "GND"); r("R%d" % (60 + i), "100", x + 18, y + 38, "LS%d" % i, "GN%d" % i); r("R%d" % (80 + i), "100k", x + 27, y + 38, "GN%d" % i, "GND")
        r("R%d" % (100 + i), "100k", x - 9, y + 56, s, "A%d" % i); r("R%d" % (120 + i), "15k", x, y + 56, "A%d" % i, "GND"); c("C%d" % i, "10n", x + 9, y + 56, "A%d" % i)
    for k in range(6): two("Q%d" % (27 + k), 45 + 40 * k, 222, "HS%d" % (2 * k + 1), "GND", "DP%d" % (2 * k + 1), "HS%d" % (2 * k + 2), "GND", "DP%d" % (2 * k + 2))
    two("Q33", 285, 222, "HS13", "GND", "DP13", "TEST", "GND", "TB")
    for i in range(1, N + 1):
        comp("U%d" % i, "oro:74HC21", "74HC21", 45 + 52 * ((i - 1) % 7), 262 + 40 * ((i - 1) // 7), {"1": "CP%d" % i, "2": n("XN", i - 1), "4": "XN%d" % i, "5": n("XN", i + 1), "6": "HS%d" % i, "9": "CN%d" % i, "10": n("XP", i - 1), "12": "XP%d" % i, "13": n("XP", i + 1), "8": "LS%d" % i, "14": "+5V", "7": "GND", "3": None, "11": None},
             fp="Package_SO:TSSOP-14_4.4x5mm_P0.65mm", mpn="SN74HC21PWR", lcsc="C507237", origin=US)
    inv = [("C%s%d" % (k, i), "X%s%d" % (k, i)) for i in ORDER for k in "PN"] + [("GND", None)] * 4
    for k in range(5):
        pins = {"14": "+5V", "7": "GND"}
        for (a, y_), pi, po in zip(inv[6 * k:6 * k + 6], (1, 3, 5, 9, 11, 13), (2, 4, 6, 8, 10, 12)): pins[str(pi)], pins[str(po)] = a, y_
        comp("U%d" % (14 + k), "oro:74HC04", "74HC04", 45 + 52 * k, 345, pins, fp="Package_SO:TSSOP-14_4.4x5mm_P0.65mm", mpn="SN74HC04PWR", lcsc="C6810", origin=US)
    text("Orders: 32 bits, the last one first. The watchdog erases them all when the beat stops", 20, 372)
    bits = ["C%s%d" % (k, i) for i in ORDER for k in "PN"] + ["MAIN", "TEST", "SCAN", "FAN", "BEACON", None]
    for k in range(4):
        q = bits[8 * k:8 * k + 8]
        comp("U%d" % (19 + k), "oro:74HC594", "74HC594", 45 + 52 * k, 398, {"14": "MOSI5" if k == 0 else "CH%d" % k, "11": "SCK5", "12": "LATCH5", "10": "ALIVE", "13": "ALIVE", "8": "GND", "16": "+5V", "9": "CH%d" % (k + 1), **{p: q[j] for j, p in enumerate(("15", "1", "2", "3", "4", "5", "6", "7"))}},
             fp="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", mpn="SN74HC594DR", lcsc="C91727", origin=US)
    comp("U23", "oro:74HCT125", "74HCT125", 260, 398, {"1": "GND", "4": "GND", "10": "GND", "13": "GND", "7": "GND", "14": "+5V", "2": "SCK", "3": "SCK5", "5": "MOSI", "6": "MOSI5", "9": "LATCH", "8": "LATCH5", "12": "BEAT", "11": "BEAT5"}, fp="Package_SO:TSSOP-14_4.4x5mm_P0.65mm", mpn="74HCT125PW,118", lcsc="C131316", origin="NL brand")
    comp("U24", "oro:74LVC1G123", "74LVC1G123", 310, 398, {"1": "GND", "2": "BEAT5", "3": "+5V", "4": "GND", "5": "ALIVE", "6": "WC", "7": "WRC", "8": "+5V"}, fp="Package_SO:VSSOP-8_2.3x2mm_P0.5mm", mpn="SN74LVC1G123DCUR", lcsc="C352969", origin=US)
    r("R140", "680k", 335, 395, "+5V", "WRC"); c("C20", "100n", 348, 395, "WRC", "WC")
    comp("J1", "Connector_Generic:Conn_02x07_Odd_Even", "CONTROLLER", 385, 398, {str(i + 1): q for i, q in enumerate(("+3V3", "GND", "SCK", "GND", "MOSI", "MISO", "CS1", "CS2", "CS3", "LATCH", "BEAT", "CHAIN", "GOOD", "GND"))}, fp="Connector_IDC:IDC-Header_2x07_P2.54mm_Vertical", mpn="BH254V-14P", lcsc="C48687627", origin=CN)
    row(r, 420, 380, [("R141", "100k", "SCK", "GND"), ("R142", "100k", "MOSI", "GND"), ("R143", "100k", "LATCH", "GND"), ("R144", "100k", "BEAT", "GND"), ("R145", "47k", "+3V3", "CS1"), ("R146", "47k", "+3V3", "CS2"), ("R147", "47k", "+3V3", "CS3"), ("R148", "1.5k", "CH4", "CHAIN"), ("R149", "2.2k", "CHAIN", "GND"), ("R150", "47", "DOUT", "MISO"), ("R151", "10k", "+3V3", "GOOD")])
    text("What the board sees: 24 readings of 12 bits", 20, 440)
    ch = ["T1M", "T2M", "T3M", "T4M", "A1", "A2", "A13", "A12", "A3", "A4", "A11", "A10", "PWR_M", "VIN_M", "ISENSE", "ALIVE", "A5", "A6", "A7", "A8", "A9", "V12_M", "LED_M", "FAN_M"]
    for k in range(3):
        comp("U%d" % (25 + k), "oro:ADC128S102", "ADC128S102", 50 + 65 * k, 470, {**{str(4 + j): ch[8 * k + j] for j in range(8)}, "3": "GND", "12": "GND", "2": "+5V", "13": "+3V3", "1": "CS%d" % (k + 1), "16": "SCK", "14": "MOSI", "15": "DOUT"}, fp="Package_SO:TSSOP-16_4.4x5mm_P0.65mm", mpn="ADC128S102CIMTX/NOPB", lcsc="C179666", origin=US)
    row(r, 240, 455, [("R152", "100k", "PWR", "PWR_M"), ("R153", "15k", "PWR_M", "GND"), ("R154", "100k", "VIN", "VIN_M"), ("R155", "15k", "VIN_M", "GND"), ("R156", "100k", "+12V", "V12_M"), ("R157", "47k", "V12_M", "GND"), ("R158", "100k", "LEDK", "LED_M"), ("R159", "47k", "LED_M", "GND"), ("R160", "100k", "FAN_D", "FAN_M"), ("R161", "47k", "FAN_M", "GND")])
    row(c, 240, 475, [("C21", "10n", "PWR_M"), ("C22", "10n", "VIN_M"), ("C23", "10n", "V12_M"), ("C24", "10n", "LED_M"), ("C25", "10n", "FAN_M"), ("C26", "10n", "ISENSE")])
    for i in range(1, 5): r("R%d" % (161 + i), "10k", 240 + 40 * (i - 1), 495, "+5V", "T%d" % i); r("R%d" % (165 + i), "10k", 252 + 40 * (i - 1), 495, "T%d" % i, "T%dM" % i); c("C%d" % (26 + i), "10n", 264 + 40 * (i - 1), 495, "T%dM" % i)
    xh("J2", 5, 420, 480, ["T1", "T2", "T3", "T4", "GND"], "STRIP TEMPERATURE")
    text("The switch in the + line: opens alone at 11 A (R170 of 5 milliohm, Nest S) or 18 A (3 milliohm, Nest M), under 9.4 V and over 27.5 V. It stays open until ordered again", 20, 525)
    ring("P14", 25, 545, "VIN", "CHARGER +"); ring("P15", 25, 560, "GND", "CHARGER -"); tvs("D14", 45, 550, "VIN")
    res("R170", "5m 3W", 70, 545, "VIN", "SNS", fp="Resistor_SMD:R_2512_6332Metric", mpn="LR2512D-3W-5mR-1%", lcsc="C500739", origin=CN)
    kit.fet("Q34", 95, 550, "SNS", "GM", "PWR", v40=False)
    comp("U28", "oro:LM5069", "LM5069-1", 135, 552, {"2": "VIN", "1": "SNS", "3": "UV", "4": "OV", "7": "PLIM", "6": "TIM", "5": "GND", "10": "GM", "9": "PWR", "8": "GOOD"}, fp="Package_SO:VSSOP-10_3x3mm_P0.5mm", mpn="LM5069MM-1/NOPB", lcsc="C486026", origin=US)
    row(r, 165, 545, [("R171", "36k", "PLIM", "GND"), ("R172", "100k", "VIN", "OV"), ("R173", "10k", "OV", "GND"), ("R174", "100k", "UVS", "UV"), ("R175", "36k", "UV", "GND"), ("R176", "100k", "VIN", "UVG"), ("R177", "100k", "UVG", "UVD"), ("R178", "47k", "PWR", "GND")])
    row(c, 165, 562, [("C31", "100n", "TIM"), ("C32", "10n", "GM"), ("C33", "100n", "VIN")]); big10("C34", 215, 562, "VIN"); tvs("D15", 235, 562, "PWR"); ss34("D16", 250, 562, "GND", "PWR")
    two("Q35", 290, 555, "MAIN", "UVX", "UVD", "ALIVE", "GND", "UVX"); bss84("Q36", 325, 552, "UVG", "VIN", "UVS")
    comp("U29", "oro:INA186DCK", "INA186A2", 360, 552, {"4": "VIN", "5": "SNS", "1": "GND", "2": "GND", "3": "+5V", "6": "ISENSE"}, fp="Package_TO_SOT_SMD:SOT-363_SC-70-6", mpn="INA186A2IDCKR", lcsc="C2058238", origin=US)
    text("Test sources: SCAN gives 1.2 mA from 12 V, TEST gives 43 mA from the charger", 20, 590)
    bss84("Q38", 45, 610, "SG", "+12V", "SD"); r("R179", "100k", 65, 605, "+12V", "SG"); two("Q37", 95, 612, "SCAN", "GND", "SG", "GND", "GND", None)
    comp("D20", "Device:D", "1N4148WS", 125, 610, {"2": "SD", "1": "SK"}, fp="Diode_SMD:D_SOD-323", mpn="1N4148WS", lcsc="C2128", origin=CN); rbig("R180", "10k", 145, 610, "SK", "PWR")
    comp("Q40", "Device:Q_PNP_BCE", "MJD45H11", 190, 610, {"1": "PB", "2": "PWR", "3": "PE"}, fp="Package_TO_SOT_SMD:TO-252-2", mpn="MJD45H11", lcsc="C51886700", origin=CN); rbig("R181", "15", 170, 605, "VIN", "PE")
    comp("Q41", "Device:Q_PNP_BEC", "MMBT3906", 220, 610, {"1": "PE", "2": "VIN", "3": "PB"}, fp=S, mpn="MMBT3906LT1G", lcsc="C53444", origin=US); r("R182", "10k", 240, 605, "VIN", "PB"); rbig("R183", "10k", 255, 605, "PB", "TB")
    text("12 V from its own isolated supply: logic, fan, beacon of five infrared LED in series", 280, 590)
    xh("J3", 3, 290, 610, ["V12I", "GND", "GND"], "12 V IN"); comp("F1", "Device:Polyfuse", "2A", 312, 606, {"1": "V12I", "2": "+12V"}, fp="Fuse:Fuse_1812_4532Metric", mpn="BSMD1812-200-16V", lcsc="C883156", origin=CN); tvs("D17", 330, 610, "+12V", "SMBJ15A", "C113988"); big10("C35", 345, 610, "+12V")
    comp("U30", "Regulator_Linear:HT75xx-1-SOT89", "HT7550-1", 370, 610, {"1": "GND", "2": "+12V", "3": "+5V"}, fp="Package_TO_SOT_SMD:SOT-89-3", mpn="HT7550-1", lcsc="C16106", origin=TW); big10("C36", 395, 610, "+5V")
    comp("Q39", "Transistor_FET:AO3400A", "AO3400A", 45, 645, {"1": "FANG", "2": "GND", "3": "FAN_D"}, fp=S, mpn="AO3400A", lcsc="C20917", origin=US); r("R184", "100", 25, 645, "FAN", "FANG"); r("R185", "100k", 65, 645, "FANG", "GND"); ss34("D18", 80, 645, "FAN_D", "+12V"); xh("J4", 2, 100, 645, ["+12V", "FAN_D"], "FAN")
    comp("U31", "oro:PT4115", "PT4115", 160, 645, {"5": "+12V", "4": "LEDA", "3": "BEACON", "2": "GND", "1": "LSW"}, fp="Package_TO_SOT_SMD:SOT-89-5", mpn="PT4115B89E", lcsc="C84512", origin=CN); rbig("R186", "0.3", 135, 635, "+12V", "LEDA"); r("R187", "100k", 190, 635, "BEACON", "GND")
    comp("L1", "Device:L", "68u", 205, 645, {"1": "LEDK", "2": "LSW"}, fp="Inductor_SMD:L_Sunlord_SWPA5040S", mpn="FNR5040S680MT", lcsc="C167977", origin=CN); ss34("D19", 220, 645, "LSW", "+12V"); big10("C37", 235, 645, "+12V"); xh("J5", 4, 260, 645, ["LEDA", "LEDA", "LEDK", "LEDK"], "BEACON")
    for ref, rr, net, val, mpn, code, x in (("D21", "R188", "ALIVE", "GREEN", "KT-0603G", "C12624", 290), ("D22", "R189", "MAIN", "RED", "KT-0603R", "C2286", 325)):
        r(rr, "1.5k", x, 640, net, net + "_L"); comp(ref, "Device:LED", val, x + 15, 640, {"2": net + "_L", "1": "GND"}, rot=90, fp="LED_SMD:LED_0603_1608Metric", mpn=mpn, lcsc=code, origin=CN)
    for i in range(27): c("C%d" % (40 + i), "100n", 25 + 12.7 * i, 670, "+3V3" if i in (24, 25, 26) else "+5V")
    for i in range(4): symbol("H%d" % (i + 1), "Mechanical:MountingHole", "M3", 480 + 12.7 * i, 670, fp="MountingHole:MountingHole_3.2mm_M3", bom=False)
    flags(25, 690, "GND", "+3V3", "+12V", "VIN")


XT = [9.8 + 13.4 * i for i in range(7)]; XB = [89.5 - 12.4 * i for i in range(6)]                       # strips 1 to 7 above, 8 to 13 below from the right
CELL = [(x, 0) for x in XT] + [(x, 1) for x in XB]; Y = lambda y, b: H - y if b else y
PLACE = {}
for i, (x, b) in enumerate(CELL, 1):
    a = 270 if b else 90; s = -1 if b else 1
    PLACE.update({"P%d" % i: (x, Y(4.4, b), 0), "Q%d" % i: (x - 3.0 * s, Y(11.7, b), a), "Q%d" % (N + i): (x + 3.0 * s, Y(11.7, b), a), "D%d" % i: (x + (6.7 if not b else 6.2), Y(4.4, b), 360 - a),
                  "R%d" % i: (x - 1.0 * s, Y(17.6, b), 90), "R%d" % (20 + i): (x + .4 * s, Y(17.6, b), 90), "R%d" % (40 + i): (x + 1.6 * s, Y(19.8, b), 90), "R%d" % (60 + i): (x + 5.0 * s, Y(17.6, b), 90), "R%d" % (80 + i): (x + 6.0 * s, Y(17.6, b), 90),
                  "R%d" % (100 + i): (x - 4.6 * s, Y(19.8, b), 90), "R%d" % (120 + i): (x - 3.4 * s, Y(19.8, b), 90), "C%d" % i: (x - 2.2 * s, Y(19.8, b), 90)})
for k in range(6):
    (x0, b0), (x1, b1) = CELL[2 * k], CELL[2 * k + 1]
    PLACE["Q%d" % (27 + k)] = ((x0 + x1) / 2, Y(21.5, b0), 0) if b0 == b1 else (89.0, 22.2, 0)
PLACE["Q33"] = (35.8, 59.0, 0)
PLACE["R41"] = (14.0, 22.8, 90)                                    # out of the way of DP1
for i in range(1, 8): PLACE["U%d" % i] = (27.5 + 9.2 * (i - 1), 32.4, 90, "B")
for i in range(8, 14): PLACE["U%d" % i] = (27.5 + 9.2 * (13 - i), 50.2, 90, "B")
for k in range(5): PLACE["U%d" % (14 + k)] = (31 + 11.5 * k, 41.2, 90, "B")
PLACE.update({"U%d" % (19 + k): (31 + 12.5 * k, 46.9, 90) for k in range(4)})
PLACE.update({"U25": (30, 37.6, 0), "U26": (43, 37.6, 0), "U27": (56, 37.6, 0), "U23": (78.4, 47.4, 90), "U24": (78.6, 40.6, 0), "R140": (75.5, 39.6, 0), "C20": (75.5, 41.4, 0), "J1": (89.0, 32.8, 0),
              "J2": (25.0, 27.0, 0), "J3": (41.0, 27.0, 0), "J4": (52.0, 27.0, 0), "J5": (60.6, 27.0, 0),
              "P14": (16.4, 75.6, 0), "P15": (5.0, 75.6, 0), "D14": (10.7, 67.0, 90), "R170": (16.4, 66.2, 90), "Q34": (16.4, 57.2, 270), "U28": (6.4, 51.6, 0), "C33": (9.6, 54.6, 0), "C34": (10.2, 61.0, 90), "U29": (9.8, 56.8, 0), "C26": (9.8, 53.2, 90),
              "R171": (3.0, 49.0, 0), "C31": (3.0, 47.8, 0), "R172": (3.0, 54.6, 0), "R173": (3.0, 53.4, 0), "R174": (3.0, 46.6, 0), "R175": (3.0, 45.4, 0), "R176": (3.0, 41.0, 0), "R177": (3.0, 39.8, 0), "C32": (9.8, 49.2, 90), "Q35": (6.4, 40.6, 0), "Q36": (6.4, 44.6, 0), "R178": (3.0, 37.0, 0),
              "D15": (5.2, 33.2, 0), "D16": (5.0, 29.0, 0), "R152": (24.4, 42.0, 90), "R153": (25.4, 42.0, 90), "C21": (26.4, 42.0, 90), "R154": (24.4, 44.6, 90), "R155": (25.4, 44.6, 90), "C22": (26.4, 44.6, 90),
              "Q40": (27.8, 55.6, 0), "R181": (37.0, 54.4, 90), "Q41": (40.6, 54.4, 0), "R182": (43.4, 54.4, 90), "R183": (45.8, 54.4, 90), "Q38": (49.2, 54.4, 0), "R179": (52.0, 54.4, 90), "Q37": (54.5, 54.4, 0), "D20": (59.0, 54.4, 0), "R180": (62.0, 54.4, 90),
              "F1": (49.5, 34.3, 90), "D17": (69.3, 36.8, 90), "C35": (66.6, 33.4, 90), "U30": (64.4, 38.6, 0), "C36": (68.0, 41.4, 90), "R156": (51.0, 32.0, 90), "R157": (52.0, 32.0, 90), "C23": (53.0, 32.0, 90),
              "Q39": (55.4, 32.7, 0), "R184": (58.0, 31.2, 90), "R185": (59.0, 31.2, 90), "D18": (62.6, 33.0, 0), "R160": (60.2, 33.6, 90), "R161": (61.2, 33.6, 90), "C25": (62.2, 33.6, 90),
              "U31": (76.8, 29.4, 0), "R186": (72.6, 28.2, 90), "L1": (82.0, 36.4, 0), "D19": (75.4, 35.6, 0), "C37": (82.4, 31.6, 0), "R187": (80.8, 28.2, 90), "R158": (72.0, 24.6, 0), "R159": (74.2, 24.6, 0), "C24": (76.2, 24.6, 0),
              "D21": (82.4, 55.4, 0), "R188": (79.2, 55.4, 0), "D22": (82.4, 57.2, 0), "R189": (79.2, 57.2, 0)})
for i in range(1, 5): PLACE["R%d" % (161 + i)] = (23.4 + 3.2 * i, 31.6, 90); PLACE["R%d" % (165 + i)] = (24.4 + 3.2 * i, 31.6, 90); PLACE["C%d" % (26 + i)] = (25.4 + 3.2 * i, 31.6, 90)
for i in range(4): PLACE["R%d" % (141 + i)] = (84.6, 40.0 + 1.2 * i, 0)
for i in range(3): PLACE["R%d" % (145 + i)] = (84.6, 45.0 + 1.2 * i, 0)
PLACE.update({"R148": (84.6, 48.6, 0), "R149": (84.6, 49.8, 0), "R150": (84.6, 51.0, 0), "R151": (84.6, 52.2, 0)})
for i in range(27):                                              # one capacitor beside each chip: 13 + 5 below, 4 + 1 + 1 + 3 above
    if i < 7: q = (27.5 + 9.2 * i + 4.6, 32.4, 90, "B")
    elif i < 13: q = (27.5 + 9.2 * (12 - i) + 4.6, 50.2, 90, "B")
    elif i < 18: q = (31 + 11.5 * (i - 13) + 5.7, 41.3, 90, "B")
    elif i < 21: q = (31 + 12.5 * (i - 18) + 5.4, 46.9, 90)
    elif i < 24: q = (36.0 + 13 * (i - 21), 35.6, 90)
    else: q = (36.0 + 13 * (i - 24), 39.4, 90)
    PLACE["C%d" % (40 + i)] = q
import sys
if "pcbnew" in sys.modules:
    import pcbnew
    F, I2, B = pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu; box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    PWRC = [(1.4, 14.6), (95.6, 14.6), (95.6, 20.0), (22.0, 20.0), (22.0, 59.8), (91.6, 59.8), (91.6, 62.0), (95.6, 62.0), (95.6, 65.4), (11.4, 65.4), (11.4, 20.0)        , (1.4, 20.0)]
    POURS = [("/PWR", (I2, B), PWRC), ("/VIN", (F, I2, B), box(12.6, 67.8, 20.6, 79.4)), ("/SNS", (F,), box(12.6, 56.0, 20.4, 64.6))]
    POURS += [("/PWR", (F,), box(12.0, 22.0, 21.4, 55.4)), ("/VIN", (F,), box(9.5, 68.0, 14.0, 70.3))]      # the second one: D14, and from it the VIN side of the current reading, joined beside the shunt
    for i, (x, b) in enumerate(CELL, 1):
        s = -1 if b else 1; x0, x1 = (x - 5.9, x + 8.4 if i != 7 else x + 8.8) if not b else (x - 5.9, x + 5.9)
        if b: pts = [(x - 5.8, H - 13.4), (x - 5.8, H - .5), (x + 7.9, H - .5), (x + 7.9, H - 3.6), (x + 5.8, H - 3.6), (x + 5.8, H - 13.4)]
        else: pts = [(x - 5.9, .5), (x + 8.4, .5), (x + 8.4, 3.6), (x + 5.9, 3.6), (x + 5.9, 13.4), (x - 5.9, 13.4)]
        POURS.append(("/S%d" % i, (F,), pts))
        a0, a1 = sorted((x - 5.7 * s, x - 1.6 * s)); y0, y1 = sorted((Y(14.0, b), Y(16.6, b))); POURS.append(("/PWR", (F,), box(a0, y0, a1, y1)))
        a0, a1 = sorted((x + .4 * s, x + 4.3 * s)); POURS.append(("GND", (F,), box(a0, y0, a1, y1)))
FORCED = []
STUBS = [("/SNS", [(10.75, 56.8), (11.6, 56.8), (12.1, 57.3), (12.1, 63.2), (12.8, 63.2)], F)] if "pcbnew" in sys.modules else []      # the current reading starts at the pad of the shunt R170, not at Q34. After a new routing, check that U28 and U29 still get SNS only from here
for x, b in CELL:
    s = -1 if b else 1
    FORCED += [("/PWR", x - d * s, Y(16.1, b)) for d in (2.4, 3.2, 4.0, 4.8, 5.4)] + [("GND", x + d * s, Y(yy, b)) for d in (.8, 1.6, 2.4, 3.2, 4.0) for yy in (15.9,)]
    FORCED += [("GND", x + 6.7 + d if not b else x + 6.2 + d, Y(8.6, b)) for d in (-.4, .4)]
FORCED += [("/PWR", 12.8 + .9 * i, y) for i in range(9) for y in (52.2, 53.2)] + [("GND", 1.6 + .8 * i, 71.0) for i in range(7)]
SOLID = tuple(("Q%d" % (N + i), p) for i in range(1, N + 1) for p in "123") + tuple(("D%d" % i, "2") for i in range(1, 16)) + (("P15", "1"),)
HOLES = ((4.0, 23.0), (4.0, 59.0), (96.0, 23.0), (96.0, 59.0))
PLACE.update({"H%d" % (i + 1): (*q, 0) for i, q in enumerate(HOLES)})
NOPLACE = [(x - 3.4, y - 3.4, x + 3.4, y + 3.4) for x, y in HOLES]
WIDE, RAILS, PLANE = ("/V12I", "+12V", "/FAN_D", "/LEDA", "/LEDK", "/LSW", "/PE"), ("GND",), "+5V"      # 5 V gets tracks to every pin: signals cut its plane into islands
POWER, GRID, TURNS, INNER = .5, .1, 400, 1                    # signals also cross the 5 V layer
TRACK, CLEAR, STITCH, GAP = .16, .16, 3.0, .3
ROUND, BAR = 1, 1.6
PATCH = [("/PWR", F, .2, (91.0, 63.36), (95.1, 63.36)), ("GND", F, .2, (23.78, 16.56), (24.4, 16.56)), ("GND", F, .2, (88.92, 63.44), (88.3, 63.44))] if "pcbnew" in sys.modules else []      # three thin notches between a track and a pour
FILLS = [("+5V", (B,), (22.6, 21.0, 86.0, 59.2), 1.2)] if "pcbnew" in sys.modules else []
NOSTITCH = [(24.0, 29.0, 85.0, 56.0)]                              # there the vias join the 5 V; the ground plane is whole below
SWALLOW = [("F", 71.4, 53.1, 3.6)]
WORDS = [("ORONETA", "F", 71.4, 56.1, 1.2), ("NEST STRIPS rev A", "B", 72.0, 56.6, 1.2)]


def ART(b):
    for i, (x, q) in enumerate(CELL, 1):                          # above, between the resistors of the strip; below, beside its screw
        b.text(str(i), x + (-3.3 if q else 3.3), Y(17.7, q), 1.2); b.text(str(i), x - 5.0, Y(4.4, q), 1.5, layer=pcbnew.B_SilkS)
    b.text("CHARGER +", 16.4, 71.0, .8); b.text("CHARGER -", 5.2, 69.6, .8)
    b.text("TEMP", 30, 23.4, .8); b.text("12V IN", 43.5, 23.4, .8); b.text("FAN", 53.2, 23.4, .8); b.text("BEACON", 64.4, 23.4, .8)
