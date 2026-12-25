"""Halt switch of the Pro, 12S: SCHEMATIC ONLY, no layout yet.

The idea of switch-6s (two places in series, each with its own latch, supply and driver) with 100 V transistors, four in parallel at each place,
and a driver for 135 V, because a full 12S battery is 52.2 V and its surge diode lets 87 V through."""
from oro.kit import *
NAME, TITLE, REV, DATE = "switch-pro", "Oroneta Halt switch 12S for the Pro, schematic only", "A", "2026-12-24"


def channel(k, y, d, s, fets, u, l, dz, pump, r0):
    n = lambda x: "%s_%s" % (x, k); R_ = lambda i: "R%d" % (r0 + i); C_ = lambda i: "C%d" % (r0 + i)
    text("Channel %s: latch, driver and transistors" % k, 20, y - 22)
    bat54s(pump[0], 40, y, "GND", n("S"), n("OFFC")); bat54s(pump[1], 40, y + 24, "GND", n("R"), n("ONC"))
    row(c, 62, y, [(C_(7), "100n", "OFF", n("OFFC")), (C_(8), "470n", n("S"))]); r(R_(9), "47k", 90, y, n("S"), "GND")
    row(c, 62, y + 24, [(C_(9), "100n", "ON", n("ONC")), (C_(10), "470n", n("R"))]); r(R_(10), "47k", 90, y + 24, n("R"), "GND")
    comp(l, "oro:74LVC2G02", "SN74LVC2G02", 128, y + 5, {"8": n("VL"), "1": n("S"), "2": n("Q"), "5": n("R"), "6": n("QN"), "4": "GND", "7": n("QN"), "3": n("Q")}, fp="Package_SO:VSSOP-8_2.3x2mm_P0.5mm", mpn="SN74LVC2G02DCUR", lcsc="C133589", origin=US)
    r(R_(8), "47k", 158, y, n("VG"), n("VL")); comp(dz, "Device:D_Zener", "BZT52C3V9", 172, y, {"1": n("VL"), "2": "GND"}, rot=270, fp="Diode_SMD:D_SOD-323", mpn="BZT52C3V9S", lcsc="C22609", origin=CN)
    row(c, 186, y, [(C_(4), "1u", n("VL")), (C_(5), "10n", n("Q")), (C_(6), "10n", n("VL"), n("QN"))])
    # 12 V for the driver: 10k from the battery and a Zener diode. The data sheet asks for 3.5 to 15 V
    rbig(R_(1), "10k", 158, y + 24, "BAT", n("VG")); comp(dz + "0", "Device:D_Zener", "BZT52C12", 172, y + 24, {"1": n("VG"), "2": "GND"}, rot=270, fp="Diode_SMD:D_SOD-323", mpn="BZT52C12S", lcsc="C14643", origin=CN)
    c(C_(1), "1u", 186, y + 24, n("VG")); r(R_(6), "10k", 212, y + 24, n("QN"), n("EN"))
    comp(u, "oro:LTC7001", "LTC7001", 245, y + 2, {"1": n("VG"), "2": None, "4": n("EN"), "5": "GND", "3": "GND", "11": "GND", "9": n("BST"), "7": n("UP"), "6": n("DN"), "8": n("TS"), "10": None}, fp="Package_SO:MSOP-10-1EP_3x3mm_P0.5mm_EP1.68x1.88mm", mpn="LTC7001EMSE#TRPBF", lcsc="C690092", origin=US)
    comp(dz + "1", "Diode:BAS21", "BAS21", 270, y - 16, {"1": n("VG"), "2": None, "3": n("BST")}, fp="Package_TO_SOT_SMD:SOT-23", mpn="BAS21", lcsc="C68963", origin=CN)
    c(C_(2), "1u", 272, y + 24, n("BST"), n("TS")); r(R_(2), "47", 285, y + 24, n("TS"), s)
    r(R_(5), "100k", 272, y, n("UP"), n("GATE")); r(R_(11), "10", 285, y, n("DN"), n("GATE")); r(R_(12), "100", 298, y, n("GATE"), n("DV")); c(C_(3), "10n 100V", 311, y, n("DV")); c(C_(11), "10n 100V", 324, y, n("DV")); r(R_(7), "1M", 337, y, n("GATE"), s)
    for i, q in enumerate(fets):
        g = "G%s" % q[1:]; r("R%d" % (r0 + 13 + i), "10", 298 + 13 * i, y + 24, n("GATE"), g)
        comp(q, "Transistor_FET:IPT015N10N5", "IPT015N10N5", 355 + 24 * (i % 2), y + 6 + 24 * (i // 2), {"1": g, "2": s, "3": d}, fp="Package_TO_SOT_SMD:Infineon_PG-HSOF-8-1", mpn="IPT015N10N5", lcsc="C108964", origin=DE)


def schematic():
    channel("A", 40, "BAT", "MID", ("Q1", "Q3", "Q5", "Q7"), "U1", "U3", "D7", ("D1", "D2"), 0)
    channel("B", 105, "MID", "OUT", ("Q2", "Q4", "Q6", "Q8"), "U2", "U4", "D8", ("D3", "D4"), 20)
    text("Power wires, surge diodes, state, cell charge and parachute", 20, 158)
    for i, (ref, net, v) in enumerate((("P1", "BAT", "BATTERY +"), ("P2", "OUT", "ESC +"))): bare(ref, "", 40 + 30 * i, 175, [net], "Wire_4x6mm", v)
    bare("P3", "", 100, 175, ["GND"], "Wire_2x3mm", "BATTERY -")
    for ref, x, net in (("D5", 130, "BAT"), ("D6", 145, "OUT")): comp(ref, "Device:D_Zener", "SMDJ54A", x, 175, {"1": net, "2": "GND"}, rot=270, fp="Diode_SMD:D_SMC", mpn="SMDJ54A", lcsc="C438170", origin=CN)
    bare("J1", "", 40, 205, ["ON", "OFF", "SENSE", "GND", "CHG"], "Pads_1x05_P2.40mm", "HALT"); r("R47", "1k", 75, 205, "ON", "GND"); r("R48", "1k", 88, 205, "OFF", "GND")
    row(r, 170, 175, [("R46", "100k", "BAT", "MID"), ("R43", "330k", "MID", "SENSE"), ("R44", "680k", "OUT", "SENSE"), ("R45", "12k", "SENSE", "GND")]); c("C41", "10n", 222, 175, "SENSE")
    for i, (a, b) in enumerate((("OUT", "CHG1"), ("CHG1", "CHG2"), ("CHG2", "CHG"))): rbig("R%d" % (49 + i), "2.2k", 170 + 20 * i, 205, a, b)
    bare("J2", "", 250, 175, ["PARA_A", "PARA_LO"], "Pads_1x02_P2.00mm", "HALT PARACHUTE"); bare("J3", "", 330, 175, ["PARA_1", "PARA_2"], "Pads_1x02_P2.00mm", "PARACHUTE")
    comp("U5", "Relay_SolidState:CPC1017N", "CPC1017N", 290, 175, {"1": "PARA_A", "2": "PARA_LO", "4": "PARA_1", "3": "PARA_2"}, fp="Package_SO:SOP-4_3.8x4.1mm_P2.54mm", mpn="CPC1017NTR", lcsc="C81521", origin=US)
    flags(120, 205, "GND", "BAT", "VG_A", "VG_B", "VL_A", "VL_B")
