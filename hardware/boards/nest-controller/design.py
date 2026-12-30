"""Controller of the Nest: computer, network, radio plug, isolated 12 V, and the double switch of the charger."""
from oro.kit import *
from oro import kit, sch
sch.PAPER = '"User" 640 470'
sch.MODELS.update({"DCDC_1x1in": "DCDC_1x1in", "GDT_3R_5S": "GDT_3R_5S", "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal": "XT60PW_M", "AMASS_XT60PW-F_1x02_P7.20mm_Horizontal": "XT60PW_F", "RJ45_Amphenol_RJHSE5380": "RJ45_1x1", "ESP32-S3-WROOM-1U": "ESP32_1U",
                   "USB_C_Receptacle_HRO_TYPE-C-31-M-12": "USB_C_16", "Transformer_Pulse_H1100NL": "LAN_SO16", "SW_Push_1P1T_XKB_TS-1187A": "TACT_5x5", "JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal": "JST_SH6", "Fuse_1812_4532Metric": "FUSE_1812"})
sch.FIX.update({"ESP32-S3-WROOM-1U": [("(drill 0.2)", "(drill 0.3)")], "USB_C_Receptacle_HRO_TYPE-C-31-M-12": [("(attr smd)", "(attr through_hole)")]})        # 0.3 mm holes cost nothing more
NAME, TITLE, REV, DATE = "nest-controller", "Oroneta Nest controller", "A", "2026-12-27"
W, H, R, THICK = 134.0, 90.0, 2.0, 1.6
kit.RES.update({"10": ("FRC0402F10R0TS", "C2906862"), "82": ("FRC0402F82R0TS", "C2909389"), "49.9": ("0402WGF499JTCE", "C25120"), "12.4k": ("0402WGF1242TCE", "C11692"), "68k": ("0402WGF6802TCE", "C36871"), "5.1k": ("0402WGF5101TCE", "C25905"), "1.5k": ("0402WGF1501TCE", "C25867"), "15k": ("0402WGF1502TCE", "C25756")})
kit.BIG.update({"470k": ("1206W4F4703T5E", "C17997"), "75": ("FRC1206F75R0TS", "C2907393"), "1M": ("1206W4F1004T5E", "C17927")})
kit.CAP["10n"] = ("CC0402KRX7R9BB103", "C60133", kit.C4, TW, "50V")
kit.CAP.update({"47n 100V": ("CC0603KRX7R0BB473", "C576852", kit.C6, TW, ""), "18p": ("0402CG180J500NT", "C1549", kit.C4, CN, "50V"), "6.8n": ("0402B682K500NT", "C1542", kit.C4, CN, "50V"), "1n 2kV": ("1206B102K202NT", "C9196", "Capacitor_SMD:C_1206_3216Metric", CN, "")})
S = "Package_TO_SOT_SMD:SOT-23"
SMB, SMA, C12, SO4 = "Diode_SMD:D_SMB", "Diode_SMD:D_SMA", "Capacitor_SMD:C_1206_3216Metric", "Package_SO:SOP-4_3.8x4.1mm_P2.54mm"


def tvs(ref, x, y, net, low, part, code): comp(ref, "Device:D_Zener", part, x, y, {"1": net, "2": low}, rot=270, fp=SMB, mpn=part, lcsc=code, origin=CN)
def sk(ref, x, y, a, k, part="SS310", code="C15874"): comp(ref, "Device:D_Schottky", part, x, y, {"1": k, "2": a}, rot=270, fp=SMA, mpn=part, lcsc=code, origin=CN)
def xh(ref, n, x, y, nets, value): comp(ref, "Connector_Generic:Conn_01x%02d" % n, value, x, y, {str(i + 1): q for i, q in enumerate(nets)}, fp="Connector_JST:JST_XH_B%dB-XH-A_1x%02d_P2.50mm_Vertical" % (n, n), mpn="XH-%dA" % n, lcsc={3: "C2908601", 4: "C37815", 6: "C2908604"}[n], origin=CN)
def opto(ref, x, y, a, k, e, co): comp(ref, "Isolator:LTV-357T", "EL357N(C)", x, y, {"1": a, "2": k, "3": e, "4": co}, fp=SO4, mpn="EL357N(C)(TA)-G", lcsc="C42379244", origin=TW, ds="https://www.everlighteurope.com/custom/files/datasheets/DPC-0000014.pdf")
def big22(ref, x, y, a, b="GND"): cap(ref, "22u 25V", x, y, a, b, fp=C12, mpn="CL31A226KAHNNNE", lcsc="C12891", origin=KR)
def led(ref, x, y, a, k, val="GREEN", mpn="KT-0603G", code="C12624"): comp(ref, "Device:LED", val, x, y, {"2": a, "1": k}, rot=90, fp="LED_SMD:LED_0603_1608Metric", mpn=mpn, lcsc=code, origin=CN)
def key(ref, x, y, net, value): comp(ref, "Switch:SW_Push", value, x, y, {"1": net, "2": "GND"}, fp="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", mpn="TS-1187A-B-A-B", lcsc="C318884", origin=CN)


def schematic():
    text("SUPPLY SIDE, 36 V. Its minus (RGND) is that of the charger. It joins GND only on the strip switch board", 20, 16)
    comp("J1", "Connector_Generic:Conn_01x02", "SUPPLY 36V", 30, 32, {"1": "RGND", "2": "VSUP"}, fp="Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal", mpn="XT60PW-M", lcsc="C98732", origin=CN)
    tvs("D1", 52, 32, "VSUP", "RGND", "SMBJ40A", "C114003")
    res("R1", "3m 3W", 72, 30, "VSUP", "SNS", fp="Resistor_SMD:R_2512_6332Metric", mpn="LR2512-23R003F4", lcsc="C154686", origin=TW)
    kit.fet("Q1", 95, 34, "SNS", "GA", "MID", v40=False); kit.fet("Q2", 122, 34, "MID", "GB", "VCHG", v40=False)
    sk("D2", 145, 32, "RGND", "VCHG"); rbig("R2", "4.7k", 160, 30, "VCHG", "BLD"); rbig("R3", "4.7k", 175, 30, "BLD", "RGND")
    comp("J2", "Connector_Generic:Conn_01x02", "CHARGER 36V", 200, 32, {"1": "RGND", "2": "VCHG"}, fp="Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal", mpn="XT60PW-F", lcsc="C428722", origin=CN)
    text("Switch A: opens under 27.5 V, over its limit of current, and when the output of the charger passes 27.5 V", 20, 62)
    comp("U1", "oro:LM5069", "LM5069-1", 45, 82, {"2": "VSUP", "1": "SNS", "3": "UV", "4": "OV", "7": "PLIM", "6": "TIM", "5": "RGND", "10": "GA", "9": "MID", "8": None}, fp="Package_SO:VSSOP-10_3x3mm_P0.5mm", mpn="LM5069MM-1/NOPB", lcsc="C486026", origin=US)
    row(r, 80, 76, [("R4", "15k", "PLIM", "RGND"), ("R5", "100k", "UVS", "UV"), ("R6", "10k", "UV", "RGND"), ("R7", "100k", "CHG_OUT", "OV"), ("R8", "10k", "OV", "RGND"), ("R9", "1k", "GA", "GAC")])
    row(c, 80, 96, [("C1", "100n", "TIM", "RGND"), ("C2", "47n 100V", "GAC", "RGND"), ("C3", "100n 100V", "VSUP", "RGND"), ("C4", "10n", "OV", "RGND")])
    opto("U2", 185, 82, "LA", "GND", "UVS", "VSUP"); r("R10", "330", 165, 76, "RUN_A", "LA")
    text("Switch B: its gate gets its voltage through light. No light, no gate", 210, 62)
    comp("U3", "oro:VOM1271", "VOM1271", 245, 82, {"1": "LB", "2": "GND", "4": "GB", "3": "VCHG"}, fp="Package_SO:SO-4_4.4x4.3mm_P2.54mm", mpn="VOM1271T", lcsc="C146286", origin=US); r("R11", "82", 222, 76, "RUN_B", "LB")
    text("What is live, seen from the other side: LOW is over about 19 V", 20, 122)
    for ref, rr, dd, x, a, o in (("U4", "R12", "D3", 45, "MID", "MID_N"), ("U5", "R13", "D4", 125, "VCHG", "OUT_N")):
        rbig(rr, "10k", x - 15, 140, a, dd + "K"); comp(dd, "Device:D_Zener", "18V", x - 2, 140, {"1": dd + "K", "2": dd + "A"}, rot=270, fp="Diode_SMD:D_SOD-123", mpn="BZT52C18", lcsc="C43490", origin=CN); opto(ref, x + 25, 140, dd + "A", "RGND", "GND", o)
    text("Serial port of the charger. The 10 ohm in its GND burns if the thick minus wire breaks", 200, 122)
    xh("J3", 6, 215, 143, ["SG", "MTX", "MRX", "MVCC", None, "CHG_OUT"], "CHARGER SERIAL"); r("R14", "10", 232, 136, "SG", "RGND"); r("R15", "100", 244, 136, "MTX", "MTXI"); r("R16", "100", 256, 136, "MRXI", "MRX")
    comp("U6", "Regulator_Linear:HT75xx-1-SOT89", "HT7533-1", 280, 140, {"1": "RGND", "2": "MVCC", "3": "R3V3"}, fp="Package_TO_SOT_SMD:SOT-89-3", mpn="HT7533-1", lcsc="C14289", origin=TW); c("C5", "10u", 262, 152, "MVCC", "RGND"); c("C6", "10u", 300, 152, "R3V3", "RGND"); c("C7", "100n", 313, 152, "R3V3", "RGND")
    comp("U7", "oro:ISO7721", "ISO7721", 340, 140, {"1": "+3V3", "2": "CHG_RX", "3": "CHG_TX", "4": "GND", "8": "R3V3", "7": "MTXI", "6": "MRXI", "5": "RGND"}, fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", mpn="ISO7721DR", lcsc="C366164", origin=US)
    text("Isolated 12 V, 3.3 A", 290, 16)
    comp("F1", "Device:Fuse", "3A 63V", 300, 32, {"1": "VSUP", "2": "FV"}, fp="Fuse:Fuse_1206_3216Metric", mpn="1206T3A63V", lcsc="C354897", origin=CN); sk("D5", 315, 32, "FV", "VF")
    for ref, x, net in (("C8", 330, "VF"), ("C9", 362, "VI")): cap(ref, "4.7u 100V", x, 32, net, "RGND", fp="Capacitor_SMD:C_1210_3225Metric", mpn="FS32X475K101EGG", lcsc="C381466", origin=TW)
    comp("L1", "Device:L", "6.8u", 346, 30, {"1": "VF", "2": "VI"}, fp="Inductor_SMD:L_Sunlord_SWPA5040S", mpn="FNR5040S6R8MT", lcsc="C167965", origin=CN)
    comp("C10", "Device:C_Polarized", "100u 63V", 375, 32, {"1": "VI", "2": "RGND"}, stub=1.27, fp="Capacitor_SMD:CP_Elec_8x10", mpn="VKMD1001J101MV", lcsc="C487384", origin=CN)
    comp("U8", "oro:URB4812YMD", "URB4812YMD-40WR3", 405, 32, {"2": "VI", "6": None, "1": "RGND", "3": "+12V", "4": None, "5": "GND"}, fp="oro:DCDC_1x1in", mpn="URB4812YMD-40WR3", lcsc="C22750049", origin=CN)
    comp("C11", "Device:C_Polarized", "470u 25V", 435, 32, {"1": "+12V", "2": "GND"}, stub=1.27, fp="Capacitor_SMD:CP_Elec_10x10", mpn="VEJ471M1ETR-1010", lcsc="C176672", origin=TW); big22("C12", 448, 32, "+12V"); tvs("D6", 462, 32, "+12V", "GND", "SMBJ15A", "C113988"); c("C13", "1n 2kV", 478, 32, "RGND", "GND")
    xh("J4", 3, 500, 32, ["+12V", "GND", "GND"], "12V TO STRIPS")
    text("5 V for the radio, 3.3 V for the rest. USB alone feeds only the 3.3 V", 290, 62)
    big22("C14", 300, 84, "+12V"); comp("U9", "Regulator_Switching:AP63205WU", "AP63205", 330, 84, {"3": "+12V", "2": "+12V", "4": "GND", "5": "SW5", "6": "BST", "1": "+5V"}, fp="Package_TO_SOT_SMD:TSOT-23-6", mpn="AP63205WU-7", lcsc="C2071056", origin=US)
    c("C15", "100n", 352, 80, "BST", "SW5"); comp("L2", "Device:L", "6.8u", 366, 82, {"1": "SW5", "2": "+5V"}, fp="Inductor_SMD:L_Sunlord_SWPA5040S", mpn="FNR5040S6R8MT", lcsc="C167965", origin=CN); big22("C16", 380, 84, "+5V"); big22("C17", 393, 84, "+5V")
    sk("D7", 408, 84, "+5V", "VL", "SS34", "C8678"); sk("D8", 422, 84, "VBUS", "VL", "SS34", "C8678"); c("C18", "10u", 436, 84, "VL")
    comp("U10", "Regulator_Linear:TLV1117-33", "TLV1117LV33", 460, 82, {"1": "GND", "3": "VL", "2": "+3V3"}, fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2", mpn="TLV1117LV33DCYR", lcsc="C15578", origin=US); c("C19", "10u", 484, 84, "+3V3"); c("C20", "10u", 497, 84, "+3V3"); r("R17", "1.5k", 510, 82, "+3V3", "PWL"); led("D9", 523, 84, "PWL", "GND")
    text("The computer. Its antenna plug stays empty: the only radio is the module on J7", 20, 176)
    comp("U11", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1U-N8", 75, 225, {"1": "GND", "40": "GND", "41": "GND", "2": "+3V3", "3": "EN", "4": "CHG_TX", "5": "CHG_RX", "6": "GOOD", "7": "CHAIN", "8": "SW_A", "9": "RADIO_RST", "10": "RADIO_TX", "11": "RADIO_RX", "12": "BEAT",
         "13": "USB_DM", "14": "USB_DP", "15": None, "16": None, "17": "CS2", "18": "CS1", "19": "MOSI_", "20": "SCK_", "21": "MISO", "22": "CS3", "23": "LATCH", "24": "SW_B", "25": "MID_N", "26": None, "27": "BOOT", "28": "NSCK", "29": "NMOSI", "30": "NMISO", "31": "NCS", "32": "NINT", "33": "NRST", "34": "LGREEN", "35": "LAMBER", "36": "OUT_N", "37": "SHELL_", "38": "VSUP_M", "39": "TEMP"},
         fp="RF_Module:ESP32-S3-WROOM-1U", mpn="ESP32-S3-WROOM-1U-N8", lcsc="C2980297", origin=CN)
    row(r, 130, 190, [("R18", "10k", "+3V3", "EN"), ("R19", "10k", "+3V3", "BOOT"), ("R20", "10k", "SW_A", "GND"), ("R21", "10k", "SW_B", "GND"), ("R22", "10k", "LGREEN", "GND"), ("R23", "10k", "LAMBER", "GND"), ("R24", "10k", "+3V3", "MID_N"), ("R25", "10k", "+3V3", "OUT_N"), ("R26", "10k", "NRST", "GND"), ("R27", "10k", "+3V3", "NINT"), ("R28", "10k", "+3V3", "NCS"), ("R29", "10k", "BEAT", "GND")])
    row(c, 130, 208, [("C21", "1u", "EN"), ("C22", "10u", "+3V3"), ("C23", "100n", "+3V3"), ("C24", "100n", "TEMP"), ("C25", "100n", "VSUP_M")])
    key("SW1", 200, 212, "EN", "RESET"); key("SW2", 225, 212, "BOOT", "BOOT")
    r("R30", "10k", 245, 210, "+3V3", "TEMP"); comp("TH1", "Device:Thermistor_NTC", "10k 3380", 258, 210, {"1": "TEMP", "2": "GND"}, stub=1.27, fp="Resistor_SMD:R_0603_1608Metric", mpn="NCP18XH103F03RB", lcsc="C13564", origin=JP)
    rbig("R31", "470k", 130, 232, "VSUP", "VD1"); rbig("R32", "470k", 145, 232, "VD1", "VSUP_M"); r("R33", "68k", 160, 232, "VSUP_M", "GND")
    text("The watchdogs of the charger switch, one for each transistor: a beat every 20 ms or less, or open after 61 to 82 ms", 290, 176)
    for u, x, k, rr, cc in (("U12", 320, "A", "R34", "C26"), ("U13", 420, "B", "R35", "C27")):
        comp(u, "oro:74LVC1G123", "74LVC1G123", x, 200, {"1": "GND", "2": "BEAT", "3": "SW_" + k, "4": "GND", "5": "RUN_" + k, "6": "WC_" + k, "7": "WR_" + k, "8": "+3V3"}, fp="Package_SO:VSSOP-8_2.3x2mm_P0.5mm", mpn="SN74LVC1G123DCUR", lcsc="C352969", origin=US)
        r(rr, "680k", x + 25, 196, "+3V3", "WR_" + k); c(cc, "100n", x + 38, 196, "WR_" + k, "WC_" + k)
    c("C28", "100n", 370, 214, "+3V3"); c("C29", "100n", 470, 214, "+3V3")
    r("R36", "1.5k", 490, 196, "RUN_A", "LDA"); led("D10", 503, 198, "LDA", "GND", "RED", "KT-0603R", "C2286"); r("R37", "1.5k", 520, 196, "RUN_B", "LDB"); led("D11", 533, 198, "LDB", "GND", "RED", "KT-0603R", "C2286")
    text("To the strip switch board", 20, 282)
    comp("J5", "Connector_Generic:Conn_02x07_Odd_Even", "STRIPS", 50, 305, {str(i + 1): q for i, q in enumerate(("+3V3", "GND", "SCK", "GND", "MOSI", "MISO", "CS1", "CS2", "CS3", "LATCH", "BEAT", "CHAIN", "GOOD", "GND"))}, fp="Connector_IDC:IDC-Header_2x07_P2.54mm_Vertical", mpn="BH254V-14P", lcsc="C48687627", origin=CN)
    r("R38", "47", 85, 300, "SCK_", "SCK"); r("R39", "47", 98, 300, "MOSI_", "MOSI")
    text("Status lights, 12 V", 130, 282)
    comp("F2", "Device:Polyfuse", "2A", 140, 300, {"1": "+12V", "2": "LV"}, fp="Fuse:Fuse_1812_4532Metric", mpn="BSMD1812-200-16V", lcsc="C883156", origin=CN)
    for q, x, n_, a, b_ in (("Q3", 165, "GREEN", "R40", 0), ("Q4", 200, "AMBER", "R41", 0)): r(a, "100", x - 14, 312, "L" + n_, "G_" + n_); comp(q, "Transistor_FET:AO3400A", "AO3400A", x, 305, {"1": "G_" + n_, "2": "GND", "3": n_ + "_K"}, fp=S, mpn="AO3400A", lcsc="C20917", origin=US)
    comp("J6", "Connector_Generic:Conn_01x04", "LIGHTS", 230, 305, {"1": "LV", "2": "GREEN_K", "3": "LV", "4": "AMBER_K"}, fp="Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical", mpn="B4B-PH-K-S(LF)(SN)", lcsc="C131334", origin=JP)
    text("To the shell board, on a Nest on a post: 12 V both ways, and one wire that both ends pull down", 130, 326)
    xh("J10", 4, 230, 340, ["+12V", "GND", "GND", "LINE"], "SHELL"); r("R59", "1k", 165, 338, "SHELL_", "LINE"); r("R60", "10k", 180, 338, "+3V3", "SHELL_")
    comp("D14", "Device:D_Zener", "PESD3V3", 200, 340, {"1": "LINE", "2": "GND"}, rot=270, fp="Diode_SMD:D_SOD-323", mpn="PESD3V3L1BA,115", lcsc="C51450", origin="NL brand")
    text("Radio module: Pluma, or another with the same plug", 270, 282)
    comp("J7", "Connector_Generic_MountingPin:Conn_01x06_MountingPin", "RADIO", 290, 305, {"1": "+5V", "2": "GND", "3": "RADIO_RX", "4": "RTX", "5": "RADIO_RST", "6": None, "MP": "GND"}, fp="Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal", mpn="SM06B-SRSS-TB(LF)(SN)", lcsc="C160405", origin=JP)
    r("R42", "1k", 312, 300, "RADIO_TX", "RTX"); c("C30", "10u", 325, 302, "+5V")
    text("USB: first load and log. Never with the charger joined", 370, 282)
    comp("J8", "Connector:USB_C_Receptacle_USB2.0_16P", "USB", 390, 315, {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A5": "CC1", "B5": "CC2", "A6": "DP", "B6": "DP", "A7": "DM", "B7": "DM", "A8": None, "B8": None, "S1": "GND"}, fp="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", mpn="TYPE-C-31-M-12", lcsc="C165948", origin=CN)
    r("R43", "5.1k", 425, 300, "CC1", "GND"); r("R44", "5.1k", 438, 300, "CC2", "GND"); comp("U14", "Power_Protection:USBLC6-2SC6", "USBLC6-2", 470, 310, {"1": "DP", "6": "USB_DP", "3": "DM", "4": "USB_DM", "2": "GND", "5": "VBUS"}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="USBLC6-2SC6", lcsc="C2827654", origin=CN); c("C31", "1u", 495, 302, "VBUS")
    text("Network", 20, 345)
    A3 = "3V3A"
    comp("U15", "Interface_Ethernet:W5500", "W5500", 75, 390, {**{k: A3 for k in ("4", "8", "11", "15", "17", "21")}, **{k: "GND" for k in ("3", "9", "14", "16", "19", "48", "29", "23", "38", "39", "40", "41", "42")}, "28": "+3V3", "1": "TXN", "2": "TXP", "5": "RXN", "6": "RXP", "10": "EXR", "20": "TOC", "22": "V12O", "24": None, "26": None, "25": "NLINK", "27": "NACT", "30": "XI", "31": "XO", "32": "NCS", "33": "NSCK", "34": "NMISO", "35": "NMOSI", "36": "NINT", "37": "NRST", "43": None, "44": None, "45": None, "18": None, "7": None, "12": None, "13": None, "46": None, "47": None},
         fp="Package_QFP:LQFP-48_7x7mm_P0.5mm", mpn="W5500", lcsc="C32843", origin="KR brand")
    comp("L3", "Device:L", "600R", 135, 360, {"1": "+3V3", "2": A3}, fp="Inductor_SMD:L_0805_2012Metric", mpn="HCB2012KF-601T20", lcsc="C304329", origin=TW)
    row(c, 150, 362, [("C32", "10u", A3), ("C33", "100n", A3), ("C34", "100n", A3), ("C35", "100n", A3), ("C36", "100n", A3), ("C37", "100n", "+3V3"), ("C38", "4.7u", "TOC"), ("C39", "10n", "V12O"), ("C40", "18p", "XI"), ("C41", "18p", "XO")])
    row(r, 150, 385, [("R45", "12.4k", "EXR", "GND"), ("R46", "1M", "XI", "XO"), ("R47", "49.9", A3, "TXP"), ("R48", "49.9", A3, "TXN"), ("R49", "49.9", "RDP", "RCT"), ("R50", "49.9", "RDN", "RCT"), ("R51", "10", A3, "TCT"), ("R52", "1.5k", "+3V3", "LKA"), ("R53", "1.5k", "+3V3", "ACA")])
    row(c, 150, 408, [("C42", "6.8n", "RXP", "RDP"), ("C43", "6.8n", "RXN", "RDN"), ("C44", "10n", "RCT"), ("C45", "10n", "TCT")]); led("D12", 215, 408, "LKA", "NLINK"); led("D13", 235, 408, "ACA", "NACT")
    comp("Y1", "Device:Crystal_GND24", "25MHz", 262, 408, {"1": "XI", "3": "XO", "2": "GND", "4": "GND"}, fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", mpn="X322525MOB4SI", lcsc="C9006", origin=CN)
    comp("U16", "Power_Protection:SRV05-4", "SRV05-4", 300, 408, {"1": "TXP", "3": "TXN", "4": "RDP", "6": "RDN", "5": "+3V3", "2": "GND"}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="SRV05-4", lcsc="C558418", origin=CN)
    text("The side of the cable: only EARTH, on the frame of the Nest", 330, 345)
    comp("U17", "oro:HX1188", "HX1188NL", 350, 380, {"1": "TXP", "2": "TCT", "3": "TXN", "6": "RDP", "7": "RCT", "8": "RDN", "16": "LTP", "15": "CMT1", "14": "LTN", "11": "LRP", "10": "CMT2", "9": "LRN", **{k: None for k in ("4", "5", "12", "13")}}, fp="Transformer_SMD:Transformer_Pulse_H1100NL", mpn="HX1188NLT", lcsc="C9363", origin=US)
    comp("GD1", "oro:GDT3", "3R090A", 400, 370, {"1": "LTP", "3": "LTN", "2": "EARTH"}, fp="oro:GDT_3R_5S", mpn="3R090A-5S", lcsc="C18342", origin=CN); comp("GD2", "oro:GDT3", "3R090A", 400, 395, {"1": "LRP", "3": "LRN", "2": "EARTH"}, fp="oro:GDT_3R_5S", mpn="3R090A-5S", lcsc="C18342", origin=CN)
    row(rbig, 435, 368, [("R54", "75", "CMT1", "BS"), ("R55", "75", "CMT2", "BS"), ("R56", "75", "L45", "BS"), ("R57", "75", "L78", "BS"), ("R58", "1M", "EARTH", "GND")]); c("C46", "1n 2kV", 435, 390, "BS", "EARTH"); c("C47", "1n 2kV", 452, 390, "EARTH", "GND")
    comp("J9", "Connector:RJ45_Shielded", "NETWORK", 540, 385, {"1": "LTP", "2": "LTN", "3": "LRP", "6": "LRN", "4": "L45", "5": "L45", "7": "L78", "8": "L78", "SH": "EARTH"}, fp="Connector_RJ:RJ45_Amphenol_RJHSE5380", mpn="X12ADGWA3DY1027", lcsc="C2916453", origin=CN, rot=180)
    comp("P1", "Connector_Generic:Conn_01x01", "EARTH", 480, 400, {"1": "EARTH"}, fp="MountingHole:MountingHole_3.2mm_M3_Pad_Via", bom=False)
    for i in range(4): symbol("H%d" % (i + 1), "Mechanical:MountingHole", "M3", 500 + 12.7 * i, 440, fp="MountingHole:MountingHole_3.2mm_M3", bom=False)
    flags(25, 440, "GND", "+12V", "+5V", "VSUP", "RGND", "VI", "VL", "MVCC", "3V3A")


G0, G1, E0, E1, EY = 44.75, 47.25, 102.8, 105.2, 38.0                 # the gaps without copper: supply | logic, logic | cable
PLACE = {"J1": (16.6, 19.6, 90), "J2": (16.6, 70.4, 90), "D1": (23.0, 5.6, 90), "R1": (23.2, 27.5, 270), "Q1": (23.2, 36.0, 90), "Q2": (23.2, 44.5, 90), "D2": (17.6, 57.0, 180), "R2": (31.0, 61.0, 90), "R3": (31.0, 66.0, 90),
         "U1": (33.6, 28.0, 0), "C3": (30.0, 26.0, 90), "R4": (37.0, 27.5, 90), "C1": (38.0, 28.5, 90), "R5": (30.0, 29.0, 90), "R6": (31.0, 31.0, 0), "R7": (33.0, 32.0, 0), "R8": (35.0, 31.0, 0), "C4": (35.0, 32.0, 0), "R9": (30.0, 33.5, 90), "C2": (32.0, 33.6, 0),
         "R31": (40.4, 3.4, 0), "R32": (46.0, 3.4, 0), "R33": (50.4, 3.4, 90), "C25": (51.6, 3.4, 90), "C13": (46.0, 6.8, 0), "U2": (46.0, 11.6, 180), "U3": (46.0, 17.6, 180), "U4": (46.0, 23.6, 0), "U5": (46.0, 29.6, 0), "U7": (46.0, 36.4, 180),
         "R12": (37.6, 20.4, 0), "D3": (38.8, 23.4, 0), "R13": (40.8, 34.6, 90), "D4": (39.6, 30.8, 0), "R10": (51.6, 11.0, 0), "R11": (51.6, 17.0, 0),
         "U6": (33.6, 11.6, 0), "C5": (30.4, 10.0, 90), "C6": (37.4, 10.0, 90), "C7": (39.0, 10.0, 90), "R14": (30.4, 16.0, 0), "R15": (33.4, 16.0, 0), "R16": (36.4, 16.0, 0), "J3": (23.6, 85.3, 0),
         "F1": (29.3, 40.4, 270), "D5": (29.3, 47.4, 90), "C8": (32.9, 46.4, 90), "L1": (36.0, 38.4, 0), "C9": (34.0, 39.9, 90), "C10": (40.0, 47.2, 270), "U8": (46.0, 65.0, 270),
         "C11": (67.0, 73.0, 0), "C12": (62.0, 63.6, 90), "D6": (66.4, 64.0, 90), "J4": (59.6, 85.2, 0), "F2": (74.6, 78.6, 0), "J6": (84.8, 85.2, 0), "J10": (70.7, 85.2, 0), "D14": (78.4, 73.6, 0), "R59": (84.0, 73.0, 0), "R60": (84.0, 71.8, 0), "Q3": (81.0, 79.6, 90), "Q4": (86.0, 79.6, 90), "R40": (81.0, 76.6, 0), "R41": (86.0, 76.6, 0), "R22": (81.0, 75.4, 0), "R23": (86.0, 75.4, 0),
         "C14": (75.0, 66.0, 90), "U9": (79.0, 66.0, 0), "C15": (82.0, 64.0, 90), "L2": (85.6, 66.0, 0), "C16": (90.6, 66.0, 90), "C17": (93.4, 66.0, 90), "D7": (98.6, 64.0, 0), "D8": (98.6, 68.0, 0), "C18": (103.0, 66.0, 90), "U10": (108.6, 66.0, 0), "C19": (114.2, 64.0, 90), "C20": (114.2, 68.0, 90),
         "R17": (118.6, 80.0, 0), "D9": (122.0, 80.0, 0), "J8": (100.0, 86.4, 0), "U14": (100.0, 77.6, 0), "R43": (95.4, 79.6, 90), "R44": (104.6, 79.6, 90), "C31": (103.8, 76.6, 90), "J7": (114.0, 86.4, 0), "R42": (112.0, 80.6, 0), "C30": (108.6, 81.0, 90), "J5": (125.4, 49.0, 0), "R38": (120.0, 52.0, 0), "R39": (120.0, 54.6, 0),
         "U11": (82.0, 47.0, 0), "R18": (70.0, 39.6, 0), "C21": (70.0, 41.0, 0), "C22": (70.0, 37.4, 0), "C23": (70.0, 38.6, 0), "SW1": (64.0, 36.0, 0), "SW2": (64.0, 44.0, 0), "R19": (94.4, 56.0, 0), "R20": (68.6, 47.4, 0), "R21": (88.6, 59.4, 90), "R24": (90.0, 59.4, 90), "R25": (94.6, 43.0, 0), "R26": (94.6, 48.0, 0), "R27": (94.6, 49.2, 0), "R28": (94.6, 50.4, 0), "R29": (68.6, 52.4, 0),
         "TH1": (61.4, 51.0, 90), "R30": (63.4, 51.0, 90), "C24": (94.6, 38.6, 0),
         "U12": (58.0, 12.0, 0), "R34": (54.4, 11.0, 0), "C26": (54.4, 12.4, 0), "C28": (58.0, 9.6, 0), "U13": (58.0, 20.0, 0), "R35": (61.4, 19.0, 0), "C27": (61.4, 20.4, 0), "C29": (58.0, 17.6, 0), "R36": (55.4, 27.0, 0), "D10": (58.4, 27.0, 0), "R37": (55.4, 30.0, 0), "D11": (58.4, 30.0, 0),
         "U15": (88.0, 17.0, 180), "L3": (92.6, 8.0, 0), "C32": (95.6, 8.0, 90), "C33": (90.0, 10.6, 0), "C34": (94.4, 14.0, 90), "C35": (94.4, 18.0, 90), "C36": (87.0, 10.6, 0), "C37": (82.0, 13.4, 90), "C38": (85.4, 9.8, 90), "C39": (84.0, 10.6, 90), "R45": (94.4, 12.0, 0), "Y1": (78.4, 16.4, 90), "C40": (78.4, 19.6, 0), "C41": (78.4, 13.2, 0), "R46": (80.8, 16.4, 90),
         "R47": (96.4, 21.0, 90), "R48": (97.4, 21.0, 90), "C42": (96.4, 15.4, 0), "C43": (96.4, 16.6, 0), "R49": (98.6, 24.4, 90), "R50": (99.6, 24.4, 90), "C44": (97.4, 25.4, 90), "R51": (98.0, 12.0, 90), "C45": (99.0, 12.0, 90), "U16": (93.0, 25.6, 0), "R52": (80.6, 7.0, 90), "D12": (80.6, 3.6, 0), "R53": (85.0, 7.0, 90), "D13": (85.0, 3.6, 0),
         "U17": (104.0, 17.0, 0), "GD1": (113.4, 9.4, 270), "GD2": (113.4, 19.2, 270), "R54": (109.0, 23.0, 0), "R55": (109.0, 26.0, 0), "R56": (115.0, 23.0, 0), "R57": (115.0, 26.0, 0), "C46": (112.0, 29.4, 0), "R58": (104.0, 28.0, 180), "C47": (104.0, 31.4, 180), "J9": (126.0, 14.0, 270), "P1": (123.6, 33.4, 0)}
SOLID = tuple((q, p) for q in ("Q1", "Q2") for p in "12345") + (("D1", "2"), ("D2", "2"), ("J1", "1"), ("J2", "1"), ("P1", "1"), ("U11", "41"), ("GD1", "2"), ("GD2", "2"))
HOLES = ((4.0, 4.0), (130.0, 4.0), (4.0, 86.0), (130.0, 86.0))
PLACE.update({"H%d" % (i + 1): (*q, 0) for i, q in enumerate(HOLES)})
NOPLACE = [(x - 3.4, y - 3.4, x + 3.4, y + 3.4) for x, y in HOLES] + [(63.0, 1.0, 75.8, 9.4), (61.4, 11.8, 77.0, 14.2)]
RAILS, PLANE = ("GND", "/RGND", "/EARTH", "+3V3"), "+3V3"
WIDE = ("+12V", "+5V", "/VL", "/LV", "/GREEN_K", "/AMBER_K", "/VBUS", "/FV", "/VF", "/VI", "/SW5", "/EARTH", "/LTP", "/LTN", "/LRP", "/LRN")
FIXED = ("R31", "R32", "C13", "R58", "C47")
POWER, GRID, TURNS, INNER = .5, .1, 300, 0
TRACK, CLEAR, RULE, STITCH, GAP = .18, .16, .15, 3.0, .3
ROUND, BAR = 1, 1.6
import sys
if "pcbnew" in sys.modules:
    import pcbnew
    F, I1, I2, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu; box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    ALL = (F, I2, B)
    POURS = [("/VSUP", ALL, [(13.4, 7.0), (27.4, 7.0), (27.4, 25.8), (19.6, 25.8), (19.6, 16.0), (13.4, 16.0)]), ("/VSUP", (B,), [(24.0, 20.6), (30.3, 20.6), (30.3, 39.4), (28.2, 39.4), (28.2, 25.0), (24.0, 25.0)]), ("/VSUP", (F,), box(28.2, 35.8, 30.3, 39.4)), ("/SNS", (F,), box(19.6, 29.0, 27.4, 37.2)), ("/MID", (F, B), [(19.6, 38.0), (24.3, 38.0), (24.3, 40.4), (27.4, 40.4), (27.4, 45.7), (19.6, 45.7)]),
             ("/VCHG", ALL, [(19.6, 46.5), (24.3, 46.5), (24.3, 48.9), (27.4, 48.9), (27.4, 81.4), (13.4, 81.4), (13.4, 74.2), (19.6, 74.2)]), ("+12V", (F, B), [(54.6, 71.4), (65.4, 71.4), (65.4, 82.0), (60.8, 82.0), (60.8, 86.6), (57.8, 86.6), (57.8, 82.0), (54.6, 82.0)])]
    STUBS = [("/MVCC", [(31.7, 11.6), (31.0, 11.0)], F, .3), ("/MVCC", [(31.7, 11.6), (31.0, 12.3)], F, .3)]                  # the tab of U6 has a shape that the router does not know
FORCED = [("/EARTH", x, y) for x in (110.1, 116.7) for y in (9.0, 9.8, 18.8, 19.6)] + [("/VSUP", x, 36.5) for x in (28.7, 29.7)] + [("/VSUP", x, y) for x in (20.6, 21.9, 23.2, 24.5, 25.8) for y in (21.2, 22.4)] + [("/VCHG", x, y) for x in (20.4, 21.6, 22.8, 24.0, 25.2, 26.4) for y in (50.2, 51.4, 52.6)] + [("+12V", x, 79.4) for x in (56.0, 57.4, 58.8, 60.2)]
NOSTITCH = [(0, 0, G1, H), (G1, 52.0, 55.0, 78.0), (54.0, 71.0, 66.0, 87.0), (E0, 0, W, EY + 3)]
SWALLOW = [("F", 69.4, 5.2, 5.0)]
WORDS = [("ORONETA", "F", 69.4, 13.0, 1.6), ("NEST CONTROLLER rev A", "B", 82.0, 63.0, 1.8)]


def ART(b):
    def area(net, pts, prio, gap, layers):
        z = pcbnew.ZONE(b.b); ls = pcbnew.LSET(); [ls.AddLayer(l) for l in layers]; z.SetLayerSet(ls); z.SetNet(b.b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(net.strip("/")); o = z.Outline(); o.NewOutline()
        [o.Append(pcbnew.FromMM(100.0 + x), pcbnew.FromMM(60.0 + y)) for x, y in pts]; z.SetLocalClearance(pcbnew.FromMM(gap)); z.SetMinThickness(pcbnew.FromMM(.25)); z.SetThermalReliefGap(pcbnew.FromMM(.3)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(.5)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.b.Add(z)
    area("/RGND", box(.4, .4, G0, H - .4), 2, .25, (F, I1, I2, B)); area("/EARTH", box(E1, .4, W - .4, EY), 2, .5, (F, I1, I2, B))
    for pts in (box(G0, -1, G1, H + 1), box(E0, -1, E1, EY + 3), box(E0, EY, W + 1, EY + 3)):
        z = b.rule_area([F, I1, I2, B], pour=True); z.SetZoneName("gap"); o = z.Outline(); o.NewOutline(); [o.Append(pcbnew.FromMM(100.0 + x), pcbnew.FromMM(60.0 + y)) for x, y in pts]; b.b.Add(z)
    z = b.rule_area([F], pour=True); z.SetDoNotAllowVias(False); z.SetZoneName("metal case"); o = z.Outline(); o.NewOutline(); [o.Append(pcbnew.FromMM(100.0 + x), pcbnew.FromMM(60.0 + y)) for x, y in box(38.0, 52.6, 54.0, 77.4)]; b.b.Add(z)      # the case of U8 lies on the board
    t = lambda s, x, y, size=1.0, **k: b.text(s, x, y, size, **k)
    t("SUPPLY 36 V", 9.0, 26.4); t("+", 21.8, 12.4, 1.8)
    t("CHARGER 36 V", 9.0, 63.6); t("CHARGER SERIAL", 30.0, 80.9); t("12 V TO STRIPS", 62.2, 80.9); t("LIGHTS", 88.8, 82.2); t("SHELL", 74.4, 81.4); t("USB", 93.4, 85.0); t("RADIO", 114.0, 82.0); t("STRIPS", 126.6, 42.6); t("NETWORK", 126.0, 29.0, .8); t("EARTH", 130.0, 33.4, .8, a=90)
    t("RESET", 64.0, 32.0, .8); t("BOOT", 64.0, 40.2, .8); t("A", 60.8, 27.0); t("B", 60.8, 30.0)
