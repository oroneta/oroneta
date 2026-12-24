"""Halt switch for 6S: solid-state switch between the battery and the ESC. Micro and Plus.

Two MOSFETs in series, each with its own driver, latch and supply, so one shorted transistor or one dead driver does not stop the cut.
Each of the two is a pair in parallel. Top side: channel A. Underside: channel B."""
from oro.kit import *
NAME, TITLE, REV, DATE = "switch-6s", "Oroneta Halt switch 6S", "A", "2026-12-24"
W, H, R = 24.0, 21.0, 1.5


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
    for i, q in enumerate(fets): r(R_(3 + i), "10", 293 + 13 * i, y + 24, n("GATE"), "G%s" % q[1:]); fet(q, 340 + 40 * i, y + 8, d, "G%s" % q[1:], s)


def schematic():
    channel("A", 40, "BAT", "MID", ("Q1", "Q3"), "U1", "U3", "D7", ("D1", "D2"), 0)
    channel("B", 105, "MID", "OUT", ("Q2", "Q4"), "U2", "U4", "D8", ("D3", "D4"), 20)
    text("Power wires, surge diodes, state and cell charge", 20, 158)
    for i, (ref, net, v) in enumerate((("P1", "BAT", "BATTERY +"), ("P2", "OUT", "ESC +"))): bare(ref, "", 40 + 30 * i, 175, [net], "Wire_4x6mm", v)
    bare("P3", "", 100, 175, ["GND"], "Wire_2x3mm", "BATTERY -"); tvs28("D5", 130, 175, "BAT"); tvs28("D6", 145, 175, "OUT")
    bare("J1", "", 40, 205, ["ON", "OFF", "SENSE", "GND", "CHG"], "Pads_1x05_P2.00mm", "HALT")
    r("R47", "1k", 75, 205, "ON", "GND"); r("R48", "1k", 88, 205, "OFF", "GND")
    row(r, 170, 175, [("R46", "100k", "BAT", "MID"), ("R43", "150k", "MID", "SENSE"), ("R44", "330k", "OUT", "SENSE"), ("R45", "12k", "SENSE", "GND")]); c("C41", "10n", 222, 175, "SENSE")
    rbig("R41", "1.5k", 170, 205, "OUT", "CHG1"); rbig("R42", "1.5k", 190, 205, "CHG1", "CHG")
    flags(120, 205, "GND", "BAT", "VS_A", "VS_B", "VL_A", "VL_B")


Q1X, Q2X, QY = 19.28 - 3.58 + .02, 8.54, 3.6
PLACE = {"P1": (21.5, QY, 0), "P2": (2.5, QY, 0), "Q1": (Q1X, QY, 0), "Q2": (Q2X, QY, 0), "Q3": (Q1X, QY, 180, "B"), "Q4": (Q2X, QY, 180, "B"),
         "J1": (12, 19.3, 0), "P3": (22.3, 19, 0), "D5": (20.9, 8.9, 0), "D6": (3.1, 8.9, 180),
         "R41": (2.4, 11.6, 0), "R42": (2.4, 13.9, 0), "R43": (6.0, 16.6, 90), "R44": (4.9, 16.6, 90), "R45": (3.8, 16.6, 90), "C41": (2.7, 16.6, 90), "R46": (13.9, 8.3, 0), "R47": (8.0, 17.3, 0), "R48": (10.6, 17.3, 0),
         # channel A, top side
         "U1": (15.8, 11.1, 0), "R1": (19.2, 11.2, 90), "C1": (18.2, 11.2, 90), "C2": (20.2, 11.2, 90), "R6": (15.6, 13.4, 0), "R2": (13.2, 9.6, 90), "R7": (12.2, 9.6, 90), "R3": (11.2, 9.6, 90), "R4": (10.2, 9.6, 90), "R5": (9.2, 9.6, 90), "C3": (8.2, 9.6, 90),
         "U3": (11.2, 13.2, 0), "R8": (21.6, 12.9, 90), "D7": (18.9, 13.85, 0), "C4": (15.6, 14.5, 0), "C5": (8.7, 12.4, 90), "C6": (13.6, 14.9, 90),
         "D1": (18.9, 16.6, 0), "C7": (21.5, 14.6, 0), "C8": (21.5, 15.6, 0), "R9": (15.4, 15.8, 0), "D2": (6.6, 13.2, 90), "C9": (9.0, 15.0, 90), "C10": (10.2, 15.9, 0), "R10": (12.6, 16.3, 0),
         # channel B, underside
         "U2": (8.6, 11.1, 0, "B"), "R21": (5.2, 11.2, 90, "B"), "C21": (6.2, 11.2, 90, "B"), "C22": (4.2, 11.2, 90, "B"), "R26": (8.8, 13.4, 0, "B"), "R22": (10.8, 9.6, 90, "B"), "R27": (11.8, 9.6, 90, "B"), "R23": (12.8, 9.6, 90, "B"), "R24": (13.8, 9.6, 90, "B"), "R25": (14.8, 9.6, 90, "B"), "C23": (15.8, 9.6, 90, "B"),
         "U4": (13.4, 13.5, 0, "B"), "R28": (17.2, 9.6, 90, "B"), "D8": (6.0, 13.85, 0, "B"), "C24": (8.8, 14.5, 0, "B"), "C25": (15.7, 12.4, 90, "B"), "C26": (10.8, 14.9, 90, "B"),
         "D3": (4.0, 16.9, 0, "B"), "C27": (6.8, 15.6, 0, "B"), "C28": (6.8, 16.7, 0, "B"), "R29": (9.0, 15.8, 0, "B"), "D4": (18.4, 13.4, 90, "B"), "C29": (15.4, 15.0, 90, "B"), "C30": (14.2, 15.9, 0, "B"), "R30": (11.8, 16.3, 0, "B")}
import sys
if "pcbnew" in sys.modules:
    import pcbnew
    ALL = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
    box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    POURS = [("/BAT", ALL, box(14.2, .4, 23.6, 7.3)), ("/MID", ALL, box(7.0, .4, 13.3, 7.3)), ("/OUT", ALL, box(.4, .4, 6.2, 7.3))]
    STUBS = [("/G3", [(12.82, 1.695), (13.75, 1.695), (13.75, 7.8)], pcbnew.B_Cu, .2), ("/G4", [(5.64, 1.695), (6.6, 1.695), (6.6, 7.8)], pcbnew.B_Cu, .2)]
FORCED = [("/BAT", x, y) for x in (20.2, 21.5, 22.8) for y in (1.4, 2.9, 4.4, 5.9)] + [("/OUT", x, y) for x in (1.2, 2.5, 3.8) for y in (1.4, 2.9, 4.4, 5.9)] + \
         [("/MID", x, y) for y in (.95, 6.4) for x in (7.7, 8.6, 9.5, 10.4, 11.3)] + [("/BAT", x, y) for y in (.95, 6.4) for x in (14.9, 15.8, 16.7, 17.6, 18.5)]
NOPLACE = [(0, 0, 24, 7.5)]
WIDE, RAILS = (), ("GND",)
TRACK, CLEAR, STITCH, RIPS = .15, .15, 2.0, 60
SWALLOW = []; WORDS = []


def ART(b):
    import pcbnew
    pass
