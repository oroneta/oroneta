"""Shell board of the Nest on a post: two motors, their switches and light barriers, the battery with its charger, and the 12 V of the Nest in a power cut."""
from oro.kit import *
from oro import kit, sch
sch.PAPER = '"A2"'
sch.MODELS.update({"AMASS_XT30PW-M_1x02_P2.50mm_Horizontal": "XT30PW_M", "JST_VH_B2P-VH_1x02_P3.96mm_Vertical": "JST_VH2", "Fuse_2512_6332Metric": "FUSE_2410", "Fuse_1812_4532Metric": "FUSE_1812", "SW_Push_1P1T_XKB_TS-1187A": "TACT_5x5"})
NAME, TITLE, REV, DATE = "nest-shell", "Oroneta Nest shell board", "A", "2026-12-30"
W, H, R, THICK = 100.0, 62.0, 2.0, 1.6
kit.RES.update({"15k": ("0402WGF1502TCE", "C25756")})
kit.CAP.update({"47n 100V": ("CC0603KRX7R0BB473", "C576852", kit.C6, TW, "")})
SMB, SMA, C12, SO8, S3 = "Diode_SMD:D_SMB", "Diode_SMD:D_SMA", "Capacitor_SMD:C_1206_3216Metric", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Package_TO_SOT_SMD:SOT-23"


def tvs(ref, x, y, net, part, code, origin=CN): comp(ref, "Device:D_Zener", part, x, y, {"1": net, "2": "GND"}, rot=270, fp=SMB, mpn=part, lcsc=code, origin=origin)
def sk(ref, x, y, a, k): comp(ref, "Device:D_Schottky", "SS34", x, y, {"1": k, "2": a}, rot=270, fp=SMA, mpn="SS34", lcsc="C8678", origin=CN)
def si(ref, x, y, a, k): comp(ref, "Device:D", "S1M", x, y, {"1": k, "2": a}, rot=270, fp=SMA, mpn="S1M", lcsc="C64915", origin=CN)
def xh(ref, n, x, y, nets, value): comp(ref, "Connector_Generic:Conn_01x%02d" % n, value, x, y, {str(i + 1): q for i, q in enumerate(nets)}, fp="Connector_JST:JST_XH_B%dB-XH-A_1x%02d_P2.50mm_Vertical" % (n, n), mpn="XH-%dA" % n, lcsc={2: "C20079", 4: "C37815"}[n], origin=CN)
def vh(ref, x, y, nets, value): comp(ref, "Connector_Generic:Conn_01x02", value, x, y, {str(i + 1): q for i, q in enumerate(nets)}, fp="Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical", mpn="VH-2A", lcsc="C16728", origin=CN)
def big22(ref, x, y, a, b="GND"): cap(ref, "22u 25V", x, y, a, b, fp=C12, mpn="CL31A226KAHNNNE", lcsc="C12891", origin=KR)
def nfet(ref, x, y, g, d): comp(ref, "Transistor_FET:AO3400A", "AO3400A", x, y, {"1": g, "2": "GND", "3": d}, fp=S3, mpn="AO3400A", lcsc="C20917", origin=US)
def pso8(ref, x, y, s, g, d): comp(ref, "oro:PMOS_SO8", "AO4407A", x, y, {"1": s, "2": s, "3": s, "4": g, "5": d, "6": d, "7": d, "8": d}, fp=SO8, mpn="AO4407A", lcsc="C16072", origin=US)
def ptc(ref, x, y, a, b): comp(ref, "Device:Polyfuse", "2A", x, y, {"1": a, "2": b}, fp="Fuse:Fuse_1812_4532Metric", mpn="BSMD1812-200-16V", lcsc="C883156", origin=CN)
def rs(ref, x, y, a, b): res(ref, "3 1206", x, y, a, b, fp=R12, mpn="1206W4F300KT5E", lcsc="C17939", origin=CN)


def schematic():
    text("Battery: LiFePO4, 12.8 V, with its own protection. The transistor stops it if + and - are changed over", 20, 16)
    comp("J1", "Connector_Generic:Conn_01x02", "BATTERY", 30, 32, {"1": "GND", "2": "BT"}, fp="Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal", mpn="XT30PW-M30.G.Y", lcsc="C431092", origin=CN)
    comp("F1", "Device:Fuse", "10A 125V", 52, 30, {"1": "BT", "2": "BF"}, fp="Fuse:Fuse_2512_6332Metric", mpn="0451010.MRL", lcsc="C44479", origin=US)
    comp("Q1", "Device:Q_PMOS_GDS", "AOD403", 75, 32, {"1": "RPG", "2": "BF", "3": "VB"}, fp="Package_TO_SOT_SMD:TO-252-2", mpn="AOD403", lcsc="C28969", origin=US, ds="https://www.aosmd.com/pdfs/datasheet/AOD403.pdf"); r("R1", "10k", 95, 30, "RPG", "GND")
    tvs("D1", 110, 32, "VB", "SMBJ16A", "C151254", US); comp("C1", "Device:C_Polarized", "470u 25V", 125, 32, {"1": "VB", "2": "GND"}, stub=1.27, fp="Capacitor_SMD:CP_Elec_10x10", mpn="VEJ471M1ETR-1010", lcsc="C176672", origin=TW)
    r("R2", "100", 145, 30, "VB", "VR"); c("C2", "1u", 158, 32, "VR"); comp("U5", "Regulator_Linear:HT75xx-1-SOT89", "HT7533-1", 180, 32, {"1": "GND", "2": "VR", "3": "+3V3"}, fp="Package_TO_SOT_SMD:SOT-89-3", mpn="HT7533-1", lcsc="C14289", origin=TW); c("C3", "10u", 200, 32, "+3V3"); c("C4", "100n", 213, 32, "+3V3")
    text("Motor of the left half, motor of the right half. Each driver limits at 5.5 to 7.5 A by itself; the program stops at 2.5 A", 20, 62)
    for u, x, m, j, cc in (("U2", 60, "M1", "J2", 5), ("U3", 210, "M2", "J3", 10)):
        comp(u, "oro:DRV8873H", "DRV8873H", x, 90, {"1": m + "V5", "2": "FAULT", "3": m + "V5", "4": None, "5": None, "6": m + "V5", "7": m + "_1", "8": m + "_2", "9": "GND", "10": m + "_I", "11": "WAKE", "12": m + "_I", "13": "VB", "20": "VB", "14": m + "B", "15": m + "B", "16": "GND", "17": "GND", "18": m + "A", "19": m + "A", "21": m + "CP", "22": m + "CH", "23": m + "CL", "24": "GND", "25": "GND"},
             fp="Package_SO:HTSSOP-24-1EP_4.4x7.8mm_P0.65mm_EP3.4x7.8mm_Mask2.4x4.68mm", mpn="DRV8873HPWPR", lcsc="C2150604", origin=US)
        c("C%d" % cc, "1u", x + 35, 84, m + "V5"); c("C%d" % (cc + 1), "47n 100V", x + 48, 84, m + "CH", m + "CL"); c("C%d" % (cc + 2), "1u", x + 61, 84, m + "CP", "VB"); c("C%d" % (cc + 3), "100n", x + 74, 84, "VB"); big22("C%d" % (cc + 4), x + 87, 84, "VB")
        r({"U2": "R3", "U3": "R5"}[u], "470", x + 35, 102, m + "_I", "GND"); r({"U2": "R4", "U3": "R6"}[u], "1k", x + 48, 102, m + "_I", m + "_M"); c({"U2": "C15", "U3": "C16"}[u], "100n", x + 61, 104, m + "_M")
        vh(j, x + 90, 104, [m + "B", m + "A"], {"U2": "MOTOR LEFT", "U3": "MOTOR RIGHT"}[u])
    r("R7", "10k", 330, 82, "+3V3", "FAULT"); r("R8", "10k", 343, 82, "WAKE", "GND")
    text("12 V of the Nest. With mains it fills the battery. Without, the battery feeds it: at once through four diodes, and a moment later through Q3", 20, 128)
    xh("J4", 4, 30, 148, ["V12P", "GND", "GND", "LINE"], "CONTROLLER"); ptc("F2", 50, 144, "V12P", "+12V"); tvs("D2", 65, 146, "+12V", "SMBJ15A", "C113988")
    for i in range(4): si("D%d" % (3 + i), 85 + 15 * i, 146, "VB" if not i else "DX%d" % i, "DX%d" % (i + 1) if i < 3 else "+12V")
    pso8("Q3", 160, 148, "VB", "BYG", "BYD"); sk("D7", 185, 146, "BYD", "+12V"); r("R9", "100k", 200, 144, "VB", "BYG"); r("R10", "10k", 213, 144, "BYG", "BYN"); nfet("Q4", 235, 148, "BYPASS", "BYN"); r("R11", "100k", 255, 146, "BYPASS", "GND")
    text("Charger: 13.8 V and 0.4 A, in hardware. Without CHARGE it is off", 275, 128)
    big22("C17", 285, 148, "+12V"); comp("U4", "Regulator_Switching:MT3608", "MT3608", 315, 148, {"1": "BSW", "2": "GND", "3": "BFB", "4": "CHARGE", "5": "+12V", "6": None}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="MT3608", lcsc="C84817", origin=CN)
    comp("L1", "Device:L", "22u", 340, 144, {"1": "+12V", "2": "BSW"}, fp="Inductor_SMD:L_Sunlord_SWPA5040S", mpn="SWPA5040S220MT", lcsc="C68434", origin=CN); sk("D8", 355, 146, "BSW", "VC"); r("R12", "220k", 370, 144, "VC", "BFB"); r("R13", "10k", 383, 144, "BFB", "GND"); big22("C18", 396, 148, "VC"); r("R14", "100k", 409, 144, "CHARGE", "GND")
    rs("R15", 425, 144, "VC", "CS"); rs("R16", 440, 144, "VC", "CS"); r("R17", "1k", 455, 144, "CS", "CB"); comp("Q5", "Transistor_BJT:MMBT3906", "MMBT3906", 475, 148, {"1": "CB", "2": "VC", "3": "CG"}, fp=S3, mpn="MMBT3906,215", lcsc="C75549", origin="NL brand")
    pso8("Q6", 505, 148, "CS", "CG", "VB"); r("R18", "100k", 425, 168, "CS", "CG"); r("R19", "10k", 440, 168, "CG", "CN"); c("C19", "10n", 455, 170, "CG", "CS"); nfet("Q7", 475, 172, "CHARGE", "CN")
    text("Switches. The current of the landing lights goes through both open switches, one after the other: no program can light them with the shell not open", 20, 192)
    xh("J5", 4, 30, 215, ["SH1", "GND", "LIN", "LMID"], "SWITCHES LEFT"); xh("J6", 4, 60, 215, ["SH2", "GND", "LMID", "LOUT"], "SWITCHES RIGHT"); xh("J9", 4, 90, 215, ["LIN", "LOUT", "LEDK", "LEDK"], "LANDING LIGHTS")
    row(r, 115, 210, [("R20", "1k", "+3V3", "SH1"), ("R21", "1k", "SH1", "SHUT1"), ("R22", "1k", "+3V3", "SH2"), ("R23", "1k", "SH2", "SHUT2"), ("R24", "100k", "VB", "LMID"), ("R25", "100k", "LMID", "LM_M"), ("R26", "15k", "LM_M", "GND"), ("R27", "100k", "LOUT", "LO_M"), ("R28", "15k", "LO_M", "GND")])
    row(c, 115, 228, [("C20", "100n", "SHUT1"), ("C21", "100n", "SHUT2"), ("C22", "100n", "LM_M"), ("C23", "100n", "LO_M")])
    text("Light barriers: 12 V, receivers that pull to minus while they see light. The program can put out the emitters, to test them", 260, 192)
    ptc("F3", 270, 212, "VB", "VS"); xh("J7", 4, 295, 215, ["VS", "GND", "BM1", "EMIT"], "BARRIER LEFT"); xh("J8", 4, 325, 215, ["VS", "GND", "BM2", "EMIT"], "BARRIER RIGHT")
    row(r, 350, 210, [("R29", "10k", "+3V3", "BM1"), ("R30", "1k", "BM1", "CLEAR1"), ("R31", "10k", "+3V3", "BM2"), ("R32", "1k", "BM2", "CLEAR2"), ("R33", "10k", "VS", "EMG"), ("R34", "10k", "EMG", "EMN"), ("R35", "100k", "LOOK", "GND")]); row(c, 350, 228, [("C24", "10n", "CLEAR1"), ("C25", "10n", "CLEAR2"), ("C26", "10u", "+3V3")])
    comp("Q8", "Transistor_FET:AO3401A", "AO3401A", 450, 212, {"1": "EMG", "2": "VS", "3": "EMIT"}, fp=S3, mpn="AO3401A", lcsc="C15127", origin=US); nfet("Q9", 480, 214, "LOOK", "EMN")
    comp("U6", "Power_Protection:SRV05-4", "SRV05-4", 515, 212, {"1": "SH1", "3": "SH2", "4": "BM1", "6": "BM2", "5": "+3V3", "2": "GND"}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="SRV05-4", lcsc="C558418", origin=CN)
    text("Controller of the shell", 20, 252)
    mcu("U1", 75, 300, {"VDD": "+3V3", "6": "NRST", "7": "M1_M", "8": "M2_M", "9": "VB_M", "10": "V12_M", "11": "LM_M", "12": "LO_M", "13": "TEMP", "15": "SHUT1", "16": "SHUT2", "17": "CLEAR1", "18": "CLEAR2", "19": "LINE_D", "20": "LOOK", "21": "WAKE", "22": "LED_G", "23": "LED_R", "24": "SWDIO", "25": "SWCLK", "26": "CHARGE", "27": "BUTTON", "28": "FAULT", "29": "M1_1", "30": "M1_2", "31": "M2_1", "32": "M2_2", "1": "BYPASS"})
    row(r, 140, 275, [("R36", "100k", "VB", "VB_M"), ("R37", "15k", "VB_M", "GND"), ("R38", "100k", "+12V", "V12_M"), ("R39", "15k", "V12_M", "GND"), ("R40", "10k", "+3V3", "TEMP"), ("R41", "1k", "LINE_D", "LINE"), ("R42", "47k", "+3V3", "LINE_D"), ("R43", "10k", "+3V3", "BUTTON"), ("R44", "1k", "BUTTON", "BTN")])
    row(c, 140, 295, [("C27", "100n", "VB_M"), ("C28", "1u", "NRST"), ("C29", "100n", "TEMP"), ("C30", "100n", "+3V3"), ("C31", "100n", "BUTTON"), ("C32", "10n", "V12_M")])
    xh("J10", 2, 290, 280, ["BTN", "GND"], "BUTTON"); xh("J11", 2, 315, 280, ["TEMP", "GND"], "BATTERY NTC 10k"); comp("D9", "Device:D_Zener", "PESD3V3", 340, 280, {"1": "BTN", "2": "GND"}, rot=270, fp="Diode_SMD:D_SOD-323", mpn="PESD3V3L1BA,115", lcsc="C51450", origin="NL brand")
    comp("SW1", "Switch:SW_Push", "LOOKED", 365, 280, {"1": "BTN", "2": "GND"}, fp="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", mpn="TS-1187A-B-A-B", lcsc="C318884", origin=CN)
    bare("J12", "", 400, 285, ["+3V3", "SWDIO", "SWCLK", "NRST", "GND"], "Pads_1x05_P1.70mm", "SWD")
    for ref, rr, net, col, code, x in (("D10", "R45", "LED_G", "KT-0603G", "C12624", 430), ("D11", "R46", "LED_R", "KT-0603R", "C2286", 465)):
        r(rr, "1k", x, 278, net, net + "A"); comp(ref, "Device:LED", {"G": "GREEN", "R": "RED"}[net[-1]], x + 15, 278, {"2": net + "A", "1": "GND"}, rot=90, fp="LED_SMD:LED_0603_1608Metric", mpn=col, lcsc=code, origin=CN)
    for i in range(4): symbol("H%d" % (i + 1), "Mechanical:MountingHole", "M3", 400 + 12.7 * i, 330, fp="MountingHole:MountingHole_3.2mm_M3", bom=False)
    flags(140, 330, "GND", "+12V", "VB", "VR")


PLACE = {"J1": (17.9, 13.5, 0), "F1": (12.2, 20.4, 270), "Q1": (13.4, 29.0, 180), "R1": (19.0, 33.4, 0), "D1": (20.6, 38.6, 90),
         "J2": (31.5, 5.8, 180), "J3": (45.0, 5.8, 180), "J11": (57.6, 4.5, 180), "J10": (68.6, 4.5, 180), "J4": (88.6, 4.5, 180),
         "J5": (11.2, 57.5, 0), "J6": (26.0, 57.5, 0), "J7": (41.0, 57.5, 0), "J8": (56.0, 57.5, 0), "J9": (71.0, 57.5, 0),
         "C1": (56.0, 17.0, 180),
         "D2": (81.4, 12.6, 180), "F2": (90.0, 12.6, 0), "D3": (73.4, 12.8, 0), "D4": (66.4, 12.8, 0), "D5": (66.4, 16.8, 180), "D6": (73.4, 16.8, 180),
         "Q3": (83.0, 18.4, 0), "D7": (91.6, 17.6, 180), "R9": (78.8, 19.6, 0), "R10": (78.8, 21.0, 0), "Q4": (89.2, 22.2, 0), "R11": (92.4, 22.2, 0),
         "C17": (80.4, 29.0, 90), "L1": (91.2, 28.2, 180), "U4": (85.0, 28.4, 180), "D8": (85.0, 33.2, 0), "R12": (84.6, 25.2, 180), "R13": (84.6, 24.0, 0), "R14": (82.0, 25.2, 180), "C18": (75.4, 27.4, 90),
         "R15": (70.4, 25.0, 180), "R16": (70.4, 27.4, 180), "R17": (74.2, 31.4, 0), "Q5": (77.0, 34.0, 0), "Q6": (68.6, 32.6, 180), "R18": (73.6, 35.0, 0), "R19": (75.4, 36.6, 0), "C19": (73.6, 33.8, 180), "Q7": (77.2, 39.4, 0),
         "U5": (59.6, 27.6, 0), "R2": (55.8, 26.2, 90), "C2": (55.8, 28.4, 90), "C3": (63.6, 26.6, 90), "C4": (63.6, 29.6, 90),
         "U1": (52.05, 39.65, 0), "C30": (47.6, 36.8, 90), "C26": (46.0, 36.6, 90), "C28": (47.4, 40.4, 90),
         "R36": (59.4, 34.0, 0), "R37": (59.4, 35.2, 0), "C27": (59.4, 36.4, 0), "R38": (62.6, 38.0, 0), "R39": (62.6, 39.2, 0), "C32": (62.6, 40.4, 0), "R40": (60.0, 41.6, 0), "C29": (60.0, 42.8, 0), "R41": (66.0, 41.4, 0), "R42": (66.0, 42.6, 0), "R43": (67.0, 44.6, 0), "C31": (67.0, 45.8, 0), "R44": (67.0, 47.0, 0), "D9": (72.4, 44.6, 0),
         "R20": (12.0, 50.0, 0), "R21": (12.0, 51.4, 0), "C20": (15.4, 51.4, 0), "R22": (25.0, 50.0, 0), "R23": (25.0, 51.4, 0), "C21": (28.4, 51.4, 0), "R24": (18.0, 48.0, 0), "R25": (32.4, 46.4, 0), "R26": (32.4, 47.6, 0), "C22": (32.4, 48.8, 0), "R27": (36.0, 46.4, 0), "R28": (36.0, 47.6, 0), "C23": (36.0, 48.8, 0),
         "F3": (39.6, 51.0, 0), "R29": (45.4, 48.4, 0), "R30": (45.4, 49.6, 0), "C24": (45.4, 50.8, 0), "R31": (59.0, 48.4, 0), "R32": (59.0, 49.6, 0), "C25": (59.0, 50.8, 0), "Q8": (51.6, 50.4, 0), "R33": (55.0, 49.6, 0), "R34": (55.0, 50.8, 0), "Q9": (51.6, 46.8, 0), "R35": (55.0, 47.0, 0), "U6": (39.8, 45.6, 0),
         "SW1": (92.0, 47.0, 0), "J12": (92.0, 40.0, 0), "D10": (84.0, 38.6, 0), "R45": (81.0, 38.6, 0), "D11": (84.0, 41.2, 0), "R46": (81.0, 41.2, 0)}
for u, x, cc, ra, rb, cm in (("U2", 29.5, 5, "R3", "R4", "C15"), ("U3", 43.0, 10, "R5", "R6", "C16")):
    PLACE.update({u: (x, 22.4, 90), "C%d" % cc: (x - 4.4, 27.6, 0), "C%d" % (cc + 1): (x - 3.2, 16.8, 90), "C%d" % (cc + 2): (x - 1.6, 16.8, 90), "C%d" % (cc + 3): (x + 5.0, 17.4, 90), "C%d" % (cc + 4): (x + 3.8, 28.6, 0), ra: (x + 1.6, 30.6, 0), rb: (x + 1.6, 31.8, 0), cm: (x + 1.6, 33.0, 0)})
PLACE.update({"R7": (36.6, 33.4, 0), "R8": (36.6, 34.6, 0)})
HOLES = ((4.0, 4.0), (96.0, 4.0), (4.0, 58.0), (96.0, 58.0))
PLACE.update({"H%d" % (i + 1): (*q, 0) for i, q in enumerate(HOLES)})
NOPLACE = [(x - 3.4, y - 3.4, x + 3.4, y + 3.4) for x, y in HOLES] + [(2.0, 40.0, 16.0, 47.6)]
RAILS, PLANE = ("GND", "/VB"), "/VB"
WIDE = ("+12V", "/V12P", "/VS", "/EMIT", "/LIN", "/LMID", "/LOUT", "/LEDK", "/DX1", "/DX2", "/DX3", "/BYD", "/BSW", "/VC", "/CS")
SOLID = (("J1", "1"), ("Q1", "2"), ("Q1", "3"), ("U2", "25"), ("U3", "25"), ("C1", "2"), ("D1", "1"))
EPAD = (("U1", .75), ("U2", .8), ("U3", .8))
FIXED = ("C6", "C7", "C11", "C12")
NOFAN = ()
POWER, GRID, TURNS, INNER = .5, .1, 300, 0
TRACK, CLEAR, RULE, STITCH, GAP = .18, .16, .15, 3.0, .3
ROUND, BAR = 1, 1.6
NOSTITCH = []
import sys
if "pcbnew" in sys.modules:
    import pcbnew
    F, B = pcbnew.F_Cu, pcbnew.B_Cu; box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    POURS = [("/BT", (F, B), [(10.6, 11.4), (15.2, 11.4), (15.2, 18.6), (9.6, 18.6), (9.6, 15.6), (10.6, 15.6)]), ("/BF", (F, B), box(9.0, 21.8, 16.0, 32.4)), ("/VB", (F,), box(16.9, 24.6, 23.6, 27.8))]
    for x, m in ((29.5, "/M1"), (43.0, "/M2")):
        POURS += [(m + "A", (F,), [(x - 3.8, 4.0), (x - .2, 4.0), (x - .2, 9.6), (x + .55, 12.0), (x + .55, 20.6), (x - .55, 20.6), (x - .55, 13.0), (x - 3.8, 9.6)]), (m + "B", (F,), [(x + .3, 4.0), (x + 3.8, 4.0), (x + 3.8, 9.6), (x + 3.2, 12.0), (x + 3.2, 20.6), (x + 2.05, 20.6), (x + 2.05, 12.0), (x + .3, 9.0)]),
                  ("/VB", (F,), [(x - 2.4, 14.0), (x - .85, 14.0), (x - .85, 20.2), (x - 1.17, 20.2), (x - 1.17, 16.7), (x - 2.4, 16.7)]), ("/VB", (F,), box(x + 3.42, 17.5, x + 6.6, 20.3))]
    STUBS = []
FORCED = [("/VB", x, y) for x in (20.6, 21.8, 23.0) for y in (25.0, 26.2, 27.4)] + [("/VB", x + a, y) for x in (29.5, 43.0) for a, y in ((-2.0, 14.5), (-1.3, 14.5), (5.6, 19.0), (6.2, 19.0), (5.6, 19.7), (6.2, 19.7))]
SWALLOW = [("F", 6.6, 43.6, 5.0)]
WORDS = [("ORONETA", "F", 87.2, 57.6, 1.2), ("NEST SHELL rev A", "B", 60.0, 44.0, 1.8)]


def ART(b):
    t = lambda s, x, y, size=.9, **k: b.text(s, x, y, size, **k)
    t("BATTERY", 20.0, 17.6); t("+", 8.6, 15.0, 1.6)
    t("MOTOR L", 29.5, 11.6, .8); t("MOTOR R", 43.0, 11.6, .8); t("NTC", 56.4, 9.2); t("BUTTON", 67.4, 9.2); t("CONTROLLER", 84.8, 9.2)
    t("SWITCH L", 15.0, 53.4, .8); t("SWITCH R", 29.8, 53.4, .8); t("BARRIER L", 44.8, 53.4, .8); t("BARRIER R", 59.8, 53.4, .8); t("LIGHTS", 74.8, 53.4, .8); t("LOOKED", 92.0, 51.2, .8)
