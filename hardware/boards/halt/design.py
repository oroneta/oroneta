"""Halt: ends a flight without the autopilot. Own controller, own radio, own cell. Micro, Plus and Pro. The same board is the handset of the flight observer."""
from oro.kit import *
NAME, TITLE, REV, DATE = "halt", "Oroneta Halt", "A", "2026-12-24"
W, H, R, THICK = 30.0, 21.0, 1.5, .8
PINS = {"PA0": "SENSE_F", "PA1": "VCELL", "PA2": "ON_D", "PA3": "OFF_D", "PA4": "NSS", "PA5": "SCK", "PA6": "MISO", "PA7": "MOSI", "PB0": "DIO0", "PB1": "RADIO_RST", "PB2": "READY_D", "PA8": "PARA_HI", "PC6": "PARA_LO",
        "PA13": "SWDIO", "PA14": "SWCLK", "PA15": "BTN_ARM", "PB3": "BTN_HALT", "PB4": "ROLE", "PB5": "LED_G", "PB6": "LED_R", "PB7": "BTN_TEST", "PF2": "NRST"}


def schematic():
    text("Controller", 20, 18)
    mcu("U1", 75, 70, {**{NUM[k]: v for k, v in PINS.items()}, "VDD": "+3V0"})
    row(c, 25, 118, [("C1", "100n", "+3V0"), ("C2", "4.7u", "+3V0"), ("C3", "100n", "NRST")])
    text("Radio, 433 MHz", 130, 18)
    comp("U2", "RF_Module:RFM95W-868S2", "RFM98W", 170, 50, {"1": "GND", "8": "GND", "10": "GND", "2": "MISO", "3": "MOSI", "4": "SCK", "5": "NSS", "6": "RADIO_RST", "13": "+3V0", "14": "DIO0", "9": "ANT", "*": None}, fp="RF_Module:HOPERF_RFM9XW_SMD", mpn="RFM98W-433S2 (EU) or RFM95W-915S2 (US)", lcsc="C19078268 (433) or C7598791 (915)", origin=CN)
    comp("J3", "Connector:Conn_Coaxial", "U.FL", 210, 40, {"1": "ANT", "2": "GND"}, fp="Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", mpn="U.FL-R-SMT-1(10)", lcsc="C88373", origin=JP)
    row(c, 205, 70, [("C4", "100n", "+3V0"), ("C5", "10u", "+3V0")])
    text("Cell and supply", 250, 18)
    comp("D1", "Device:D_Schottky", "B5819W", 270, 35, {"1": "CELL", "2": "CHG"}, fp="Diode_SMD:D_SOD-123", mpn="B5819W SL", lcsc="C8598", origin=CN)
    comp("U6", "Reference_Voltage:LM4040DBZ-4.1", "LM4040-4.1", 300, 40, {"1": "CELL", "2": "GND", "*": None}, rot=270, fp="Package_TO_SOT_SMD:SOT-23", mpn="LM4040C41IDBZR", lcsc="C701883", origin=US)
    bare("P1", "", 330, 35, ["CELL", "GND"], "Pads_1x02_P2.00mm", "1S CELL")
    comp("U3", "Regulator_Linear:MCP1700x-300xxTT", "MCP1700-3002", 290, 65, {"3": "CELL", "2": "+3V0", "1": "GND"}, fp="Package_TO_SOT_SMD:SOT-23", mpn="MCP1700T-3002E/TT", lcsc="C62244", origin=US)
    row(c, 260, 85, [("C6", "1u", "CELL"), ("C7", "4.7u", "+3V0")]); r("R1", "220k", 290, 85, "CELL", "VCELL"); r("R2", "220k", 303, 85, "VCELL", "GND"); c("C8", "100n", 316, 85, "VCELL")
    text("To the switch", 20, 145)
    sh("J1", 5, 40, 165, ["ON", "OFF", "SENSE", "GND", "CHG"], "SWITCH")
    row(r, 65, 165, [("R3", "100", "ON_D", "ON"), ("R4", "100", "OFF_D", "OFF"), ("R5", "1k", "SENSE", "SENSE_F")]); c("C9", "10n", 105, 165, "SENSE_F")
    text("READY to the autopilot: only while the program keeps moving the pin", 130, 145)
    c("C10", "1u", 140, 165, "READY_D", "PUMP"); bat54s("D2", 160, 165, "GND", "READY_V", "PUMP"); c("C11", "4.7u", 180, 165, "READY_V"); r("R6", "330", 193, 165, "READY_V", "READY_A")
    comp("U4", "Isolator:TLP291", "TLP291", 215, 165, {"1": "READY_A", "2": "GND", "4": "READY", "3": "GND_AP"}, fp="Package_SO:SOP-4_4.4x2.6mm_P1.27mm", mpn="TLP291(GB-TP,SE)", lcsc="C55144", origin=JP)
    comp("J2", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "AUTOPILOT", 250, 165, {"1": "READY", "2": "GND_AP", "3": None, "MP": "GND"}, fp="Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", mpn="SM03B-SRSS-TB(LF)(SN)", lcsc="C160403", origin=JP)
    text("Parachute, Pro only: a contact, 60 V 0.1 A", 280, 145)
    r("R7", "330", 290, 165, "PARA_HI", "PARA_A")
    comp("U5", "Relay_SolidState:CPC1017N", "CPC1017N", 315, 165, {"1": "PARA_A", "2": "PARA_LO", "3": "PARA_1", "4": "PARA_2"}, fp="Package_SO:SOP-4_3.8x4.1mm_P2.54mm", mpn="CPC1017NTR", lcsc="C81521", origin=US)
    bare("J6", "", 345, 165, ["PARA_2", "PARA_1"], "Pads_1x02_P2.00mm", "PARACHUTE")
    text("Pads for programming and for the buttons of the handset, lights", 20, 195)
    bare("J4", "", 40, 215, ["+3V0", "SWDIO", "SWCLK", "NRST", "GND"], "Pads_1x05_P1.70mm", "SWD"); bare("J5", "", 75, 215, ["BTN_ARM", "BTN_HALT", "BTN_TEST", "ROLE", "GND"], "Pads_1x05_P2.00mm", "BUTTONS")
    for ref, rr, net, col, code, x in (("D3", "R8", "LED_G", "KT-0603G", "C12624", 110), ("D4", "R9", "LED_R", "KT-0603R", "C2286", 150)):
        r(rr, "1k", x, 215, net, net + "A"); comp(ref, "Device:LED", {"G": "GREEN", "R": "RED"}[net[-1]], x + 15, 215, {"2": net + "A", "1": "GND"}, rot=90, fp="LED_SMD:LED_0603_1608Metric", mpn=col, lcsc=code, origin=CN)
    flags(200, 215, "GND", "CELL", "GND_AP")


NUM = dict(zip("PB9 PC14 PC15 VDD VSS PF2 PA0 PA1 PA2 PA3 PA4 PA5 PA6 PA7 PB0 PB1 PB2 PA8 PA9 PC6 PA10 PA11 PA12 PA13 PA14 PA15 PB3 PB4 PB5 PB6 PB7 PB8".split(), map(str, range(1, 33))))      # DS12992, UFQFPN32
PLACE = {"U2": (9, 10.5, 90), "J3": (20.4, 2.98, 0), "U1": (21.8, 10.6, 0),
         "J1": (26.75, 5.4, 270, "B"), "J2": (26.75, 13.25, 270, "B"), "U4": (25.6, 19.0, 0, "B"), "J4": (12, 1.5, 0, "B"), "J5": (6.5, 19.6, 0, "B"), "J6": (17, 19.6, 0, "B"),
         "U5": (26.0, 18.2, 0), "P1": (20.0, 19.3, 0), "U6": (21.45, 15.55, 0, "B"), "U3": (27.6, 13.6, 90), "D2": (27.6, 9.95, 0), "D1": (27.45, 7.0, 0), "D3": (24.6, 1.2, 0), "D4": (28.2, 1.2, 0),
         "R8": (24.6, 2.8, 0), "R9": (28.2, 2.8, 0), "R3": (28.3, 4.2, 0), "R4": (28.3, 5.3, 0), "R5": (21.4, 5.3, 90, "B"), "C9": (20.3, 5.3, 90, "B"),
         "C1": (18.4, 7.0, 90), "C2": (18.4, 9.0, 90), "C3": (18.4, 11.5, 90), "C4": (23.0, 6.6, 0), "C5": (25.0, 4.6, 0), "C6": (23, 14.6, 0), "C7": (25, 14.6, 0), "C10": (22.5, 5.3, 90, "B"), "C11": (22.2, 8.0, 90, "B"), "R6": (20.4, 7.8, 90, "B"),
         "R1": (20.3, 12.5, 90, "B"), "R2": (21.4, 12.5, 90, "B"), "C8": (22.5, 12.5, 90, "B"), "R7": (21.0, 16.4, 0)}
EPAD = (("U1", .75),)
RF = [(16, 2.975), (18.87, 2.975)]
QUIET = [(1.0, 5.0, 17.0, 16.0)]
NOPLACE = [(0, 0, 17.4, 21), (0, 0, 19.7, 21, "B"), (19.7, 9.6, 24, 11.55, "B"), (19.7, 0, 23.4, 4.1, "B")]
WIDE, RAILS = ("CELL",), ("GND", "+3V0")
PLANE = "+3V0"
GAP = .06
TRACK, CLEAR, STITCH = .13, .13, 2.0
SWALLOW = []; WORDS = []


def ART(b): pass
