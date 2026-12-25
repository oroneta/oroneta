"""Halt switch for 6S: solid-state switch between the battery and the ESC. ONLY for the Micro: it does not carry the current of the Plus.

Two MOSFETs in series, each with its own driver, latch and supply, so one shorted transistor or one dead driver does not stop the cut.
Each of the two is a pair in parallel. Top side: channel A. Underside: channel B."""
from oro.kit import *
NAME, TITLE, REV, DATE = "switch-6s", "Oroneta Halt switch 6S, Micro only", "A", "2026-12-24"
W, H, R = 24.0, 24.0, 1.5


def channel(k, y, d, s, fets, u, l, dz, pump, r0):
    """k: A or B. The latch keeps the state: EN is high (on) until a train of pulses arrives on OFF. OFF wins over ON."""
    n = lambda x: "%s_%s" % (x, k); R_ = lambda i: "R%d" % (r0 + i); C_ = lambda i: "C%d" % (r0 + i)
    text("Channel %s: latch, driver and transistors" % k, 20, y - 22)
    bat54s(pump[0], 40, y, "GND", n("S"), n("OFFC")); bat54s(pump[1], 40, y + 24, "GND", n("R"), n("ONC"))
    row(c, 62, y, [(C_(7), "100n", "OFF", n("OFFC")), (C_(8), "470n", n("S"))]); r(R_(9), "47k", 90, y, n("S"), "GND")
    row(c, 62, y + 24, [(C_(9), "100n", "ON", n("ONC")), (C_(10), "470n", n("R"))]); r(R_(10), "47k", 90, y + 24, n("R"), "GND")
    comp(l, "oro:74LVC2G02", "SN74LVC2G02", 128, y + 5, {"8": n("VL"), "1": n("S"), "2": n("Q"), "5": n("R"), "6": n("QN"), "4": "GND", "7": n("QN"), "3": n("Q")}, fp="Package_SO:VSSOP-8_2.3x2mm_P0.5mm", mpn="SN74LVC2G02DCUR", lcsc="C133589", origin=US)
    r(R_(8), "47k", 158, y, "BAT", n("VL")); comp(dz, "Device:D_Zener", "BZT52C3V9", 172, y, {"1": n("VL"), "2": "GND"}, rot=270, fp="Diode_SMD:D_SOD-323", mpn="BZT52C3V9S", lcsc="C22609", origin=CN)
    row(c, 186, y, [(C_(4), "1u", n("VL")), (C_(5), "10n", n("Q")), (C_(6), "10n", n("VL"), n("QN"))])
    lm74502(u, 250, y + 4, n("VS"), n("VCAP"), n("EN"), "GND", n("GATE"), n("SRC"))
    r(R_(1), "10", 158, y + 24, "BAT", n("VS")); row(c, 172, y + 24, [(C_(1), "100n", n("VS")), (C_(2), "100n", n("VCAP"), n("VS"))]); r(R_(6), "10k", 200, y + 24, n("QN"), n("EN"))
    r(R_(2), "47", 280, y, n("SRC"), s); r(R_(5), "100", 293, y, n("GATE"), n("DV")); c(C_(3), "10n", 306, y, n("DV")); r(R_(7), "1M", 280, y + 24, n("GATE"), n("SRC"))
    for i, q in enumerate(fets): r(R_(3 + i if i < 2 else 9 + i), "10", 293 + 13 * i, y + 24, n("GATE"), "G%s" % q[1:]); fet(q, 340 + 40 * (i % 2), y + 8 + 26 * (i // 2), d, "G%s" % q[1:], s)


def schematic(many=2):                                           # many: transistors in parallel at each place; four in switch-plus
    channel("A", 40, "BAT", "MID", ("Q1", "Q3", "Q5", "Q7")[:many], "U1", "U3", "D7", ("D1", "D2"), 0)
    channel("B", 105, "MID", "OUT", ("Q2", "Q4", "Q6", "Q8")[:many], "U2", "U4", "D8", ("D3", "D4"), 20)
    text("Power wires, surge diodes, state and cell charge", 20, 158)
    for i, (ref, net, v) in enumerate((("P1", "BAT", "BATTERY +"), ("P2", "OUT", "ESC +"))): bare(ref, "", 40 + 30 * i, 175, [net], "Wire_4x6mm", v)
    bare("P3", "", 100, 175, ["GND"], "Wire_2x3mm", "BATTERY -"); tvs28("D5", 130, 175, "BAT"); tvs28("D6", 145, 175, "OUT")
    bare("J1", "", 40, 205, ["ON", "OFF", "SENSE", "GND", "CHG"], "Pads_1x05_P2.40mm", "HALT")
    r("R47", "1k", 75, 205, "ON", "GND"); r("R48", "1k", 88, 205, "OFF", "GND")
    row(r, 170, 175, [("R46", "100k", "BAT", "MID"), ("R43", "150k", "MID", "SENSE"), ("R44", "330k", "OUT", "SENSE"), ("R45", "12k", "SENSE", "GND")]); c("C41", "10n", 222, 175, "SENSE")
    rbig("R41", "1.5k", 170, 205, "OUT", "CHG1"); rbig("R42", "1.5k", 190, 205, "CHG1", "CHG")
    flags(120, 205, "GND", "BAT", "VS_A", "VS_B", "VL_A", "VL_B")


Q1X, Q2X, QY = 19.28 - 3.58 + .02, 8.54, 3.6
PLACE = {"P1": (21.5, QY, 0), "P2": (2.5, QY, 0), "Q1": (Q1X, QY, 0), "Q2": (Q2X, QY, 0), "Q3": (Q1X, QY, 180, "B"), "Q4": (Q2X, QY, 180, "B"),
         "J1": (11.8, 22.45, 0), "P3": (22.3, 21.9, 0), "D5": (20.9, 8.9, 0), "D6": (3.1, 8.9, 180),
         "R41": (2.4, 12.35, 0), "R42": (2.4, 15.32, 0), "R43": (20.4, 17.26, 0, "B"), "R44": (20.4, 18.8, 0, "B"), "R45": (17.6, 18.8, 0, "B"), "C41": (17.6, 18.9, 0, "B"), "R46": (13.9, 8.3, 0), "R47": (7.0, 19.1, 0), "R48": (10.4, 18.9, 0),
         # channel A, top side
         "U1": (15.8, 11.71, 0), "R1": (19.2, 11.84, 90), "C1": (18.2, 11.84, 90), "C2": (20.2, 11.84, 90), "R6": (15.6, 14.68, 0), "R2": (13.2, 9.77, 90), "R7": (12.2, 9.77, 90), "R3": (11.2, 9.77, 90), "R4": (10.2, 9.77, 90), "R5": (9.2, 9.77, 90), "C3": (8.2, 9.77, 90),
         "U3": (11.2, 14.42, 0), "R8": (21.6, 14.03, 90), "D7": (18.9, 15.26, 0), "C4": (15.6, 16.09, 0), "C5": (8.7, 13.39, 90), "C6": (13.6, 16.61, 90),
         "D1": (18.9, 18.8, 0), "C7": (21.5, 16.22, 0), "C8": (21.5, 17.51, 0), "R9": (15.4, 17.77, 0), "D2": (6.6, 14.42, 90), "C9": (9.0, 16.74, 90), "C10": (10.2, 17.9, 0), "R10": (12.6, 18.42, 0),
         # channel B, underside
         "U2": (8.6, 11.71, 0, "B"), "R21": (5.2, 11.84, 90, "B"), "C21": (6.2, 11.84, 90, "B"), "C22": (4.2, 11.84, 90, "B"), "R26": (8.8, 14.68, 0, "B"), "R22": (10.8, 9.77, 90, "B"), "R27": (11.8, 9.77, 90, "B"), "R23": (12.8, 9.77, 90, "B"), "R24": (13.8, 9.77, 90, "B"), "R25": (14.8, 9.77, 90, "B"), "C23": (15.8, 9.77, 90, "B"),
         "U4": (13.4, 14.8, 0, "B"), "R28": (17.2, 9.77, 90, "B"), "D8": (5.7, 15.26, 0, "B"), "C24": (8.8, 16.09, 0, "B"), "C25": (15.7, 13.39, 90, "B"), "C26": (10.8, 16.61, 90, "B"),
         "D3": (4.0, 19.19, 0, "B"), "C27": (6.8, 17.51, 0, "B"), "C28": (6.8, 18.93, 0, "B"), "R29": (9.0, 17.77, 0, "B"), "D4": (18.4, 14.68, 90, "B"), "C29": (15.4, 16.74, 90, "B"), "C30": (14.2, 17.9, 0, "B"), "R30": (11.8, 18.42, 0, "B")}
import sys
if "pcbnew" in sys.modules:
    import pcbnew
    ALL = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
    box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    IN = ALL[1:]; F = ALL[:1]                                      # on the top the heavy copper goes down to the surge diodes
    POURS = [("/BAT", IN, box(14.2, .4, 23.6, 7.3)), ("/MID", ALL, box(7.0, .4, 13.3, 7.3)), ("/OUT", IN, box(.4, .4, 6.2, 7.3)),
             ("/BAT", F, [(14.2, .4), (23.6, .4), (23.6, 7.3), (20.4, 7.3), (20.4, 9.7), (18.6, 9.7), (18.6, 7.3), (14.2, 7.3)]), ("/OUT", F, [(.4, .4), (6.2, .4), (6.2, 7.3), (5.4, 7.3), (5.4, 9.7), (3.6, 9.7), (3.6, 7.3), (.4, 7.3)])]
    STUBS = [("/G3", [(12.82, 1.695), (13.75, 1.695), (13.75, 6.9)], pcbnew.B_Cu, .2), ("/G4", [(5.64, 1.695), (6.6, 1.695), (6.6, 6.9)], pcbnew.B_Cu, .2)]
FORCED = [("/BAT", x, y) for x in (20.2, 21.5, 22.8) for y in (1.4, 2.9, 4.4, 5.9)] + [("/OUT", x, y) for x in (1.2, 2.5, 3.8) for y in (1.4, 2.9, 4.4, 5.9)] + \
         [("/MID", x, y) for y in (.95, 6.4) for x in (7.7, 8.6, 9.5, 10.4, 11.3)] + [("/BAT", x, y) for y in (.95, 6.4) for x in (14.9, 15.8, 16.7, 17.6, 18.5)]
NOPLACE = [(0, 0, 24, 7.5), (5.5, 20.3, 19, 21.2)]
FORCED += [("GND", x, 10.05) for x in (1.0, 1.7, 2.4, 21.6, 22.3, 23.0)]
SOLID = (("D5", "2"), ("D6", "2"), ("P3", "1"))
NOSTITCH = [(0, 0, 24, 7.6)]
WIDE, RAILS = (), ("GND",)
TRACK, CLEAR, STITCH, GAP = .13, .13, 2.0, .45
SWALLOW = [("B", 20.6, 21.7, 3.0)]
WORDS = [("ORONETA", "B", 9.0, 21.1, 1.0), ("SWITCH MICRO rev A", "B", 9.0, 22.8, 1.0)]


def ART(b):
    b.text("BAT +", 21.8, 7.5, .8); b.text("ESC +", 2.3, 7.5, .8); b.text("BAT -", 19.3, 22.4, .7)
    for i, w in enumerate(("ON", "OFF", "SNS", "GND", "CHG")): b.text(w, 7 + 2.4 * i, 20.8, .7)
