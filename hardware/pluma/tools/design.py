"""Pluma: what the board has, and where. ARIS-compatible radio of 30 x 30 mm for the small Oroneta drones.

Derived from the ARIS Nano (https://github.com/aris-radio/hardware, CERN-OHL-S-2.0): same microcontroller, crystal, radio module
and pin map, so the published firmware for the STM32F411 runs unchanged. Different: supply from a noisy 5 V, no USB, one JST-SH."""
from pluma.sch import C4, C6, cap, comp, res, symbol, tap, text

NAME, TITLE, REV, DATE = "pluma", "Oroneta Pluma", "A", "2026-12-24"
W, H, R = 30.0, 30.0, 3.0
US, JP, CN, TW, KR, CH = "US brand", "JP brand", "CN brand", "TW brand", "KR brand", "CH brand"

PINS = {"1": "+3V3", "24": "+3V3", "36": "+3V3", "48": "+3V3", "9": "+3V3", "23": "GND", "35": "GND", "47": "GND", "49": "GND", "8": "GND",
        "14": "RADIO1_NSS", "15": "SCK", "16": "MISO", "17": "MOSI", "13": "RADIO1_RST", "18": "RADIO1_DIO0",      # PA4 PA5 PA6 PA7 PA3 PB0. PB5 stays open: the firmware reads it as "there is no SX126x"
        "2": "LED_STATUS", "45": "LED_TX", "46": "LED_RX",                                          # PC13 PB8 PB9
        "30": "UART_TX", "31": "UART_RX", "34": "SWDIO", "37": "SWCLK",                             # PA9 PA10 PA13 PA14
        "5": "HSE_IN", "6": "HSE_OUT", "7": "NRST", "44": "BOOT0", "20": "BOOT1", "22": "VCAP", "*": None}

HOST = ["VEXT", "GND", "HOST_RX", "HOST_TX", "NRST", "BOOT0"]        # J1, pin 1 to 6. HOST_RX is what the host receives
SWD = ["+3V3", "SWDIO", "SWCLK", "NRST", "GND"]                       # J2, left to right seen from below


def c10(ref, x, y, net): cap(ref, "10u", x, y, net, fp=C6, mpn="CL10A106KP8NNNC", lcsc="C19702", origin=KR)
def c4u7(ref, x, y, net): cap(ref, "4.7u", x, y, net, fp=C6, mpn="CL10A475KO8NNNC", lcsc="C19666", origin=KR)
def c100n(ref, x, y, net): cap(ref, "100n", x, y, net, mpn="CL05B104KO5NNNC", lcsc="C1525", origin=KR)


RES = {"10k": ("0402WGF1002TCE", "C25744"), "1k": ("0402WGF1001TCE", "C11702"), "100k": ("0402WGF1003TCE", "C25741"), "100": ("0402WGF1000TCE", "C25076"), "330": ("0402WGF3300TCE", "C25104")}
def r(ref, val, x, y, a, b): res(ref, val, x, y, a, b, mpn=RES[val][0], lcsc=RES[val][1], origin=CN)


def flags(*nets):
    for i, net in enumerate(nets):
        q = symbol("#FLG%02d" % (i + 1), "power:PWR_FLAG", "PWR_FLAG", 190.5 + 12.7 * i, 45.72); tap(q["1"][:2], 270, net)


def schematic():
    text("Host connector and 5 V input", 20, 22)
    comp("J1", "Connector_Generic_MountingPin:Conn_01x06_MountingPin", "HOST", 33.02, 45.72, {**{str(i + 1): n for i, n in enumerate(HOST)}, "MP": "GND"}, fp="Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
         mpn="SM06B-SRSS-TB(LF)(SN)", lcsc="C160405", origin=JP)
    comp("D2", "Device:D_Zener", "SMF5.0A", 96.52, 58.42, {"1": "VPROT", "2": "GND"}, rot=270, fp="Diode_SMD:D_SMF", mpn="SMF5.0A", lcsc="C151296", origin=US)
    comp("D1", "Device:D_Schottky", "B5819W", 81.28, 40.64, {"2": "VEXT", "1": "VPROT"}, rot=180, fp="Diode_SMD:D_SOD-123", mpn="B5819W SL", lcsc="C8598", origin=CN)
    comp("FB1", "Device:FerriteBead", "600R@100MHz", 109.22, 40.64, {"1": "VPROT", "2": "VIN"}, rot=90, fp="Inductor_SMD:L_0603_1608Metric", mpn="BLM18KG601SN1D", lcsc="C85833", origin=JP)
    c10("C1", 127, 45.72, "VIN")
    comp("U3", "Regulator_Linear:TLV76733DRVx", "TLV76733DRV", 149.86, 43.18, {"6": "VIN", "4": "VIN", "3": "GND", "5": "GND", "7": "GND", "1": "+3V3", "2": "+3V3"}, fp="Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
         mpn="TLV76733DRVR", lcsc="C2848334", origin=US)
    c10("C2", 170.18, 45.72, "+3V3"); c100n("C3", 180.34, 45.72, "+3V3"); flags("GND", "VIN")
    r("R1", "100", 45.72, 73.66, "UART_TX", "HOST_RX"); r("R2", "100", 58.42, 73.66, "HOST_TX", "UART_RX")

    text("Microcontroller: same pin map as every ARIS board", 130, 88)
    comp("U1", "MCU_ST_STM32F4:STM32F411CEUx", "STM32F411CEU6", 157.48, 142.24, PINS, fp="Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm", mpn="STM32F411CEU6", lcsc="C60420", origin=CH)
    for i, ref in enumerate(("C5", "C6", "C7", "C9")): c100n(ref, 121.92 + 11.43 * i, 208.28, "+3V3")
    cap("C10", "1u", 167.64, 208.28, "+3V3", mpn="CL05A105KA5NQNC", lcsc="C52923", origin=KR); c4u7("C8", 179.07, 208.28, "+3V3")
    c4u7("C11", 190.5, 208.28, "VCAP"); c100n("C12", 201.93, 208.28, "NRST"); c100n("C15", 213.36, 208.28, "BOOT0")
    comp("X1", "Device:Crystal_GND24", "8MHz", 129.54, 233.68, {"1": "HSE_IN", "3": "HSE_OUT", "2": "GND", "4": "GND"}, fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", mpn="ABM8AIG-8.000MHZ-8-V1R-T", lcsc="C5366745", origin=US)
    for ref, x, net in (("C13", 146.05, "HSE_IN"), ("C14", 157.48, "HSE_OUT")): cap(ref, "8.2p", x, 233.68, net, mpn="GRM1555C1H8R2CA01D", lcsc="C76984", origin=JP)
    r("R6", "10k", 168.91, 233.68, "BOOT0", "GND"); r("R7", "10k", 180.34, 233.68, "BOOT1", "GND")

    text("LoRa / FSK radio module, 868 or 915 MHz", 215, 22)
    comp("U2", "RF_Module:RFM95W-868S2", "RFM95W", 256.54, 55.88, {"1": "GND", "8": "GND", "10": "GND", "2": "MISO", "3": "MOSI", "4": "SCK", "5": "RADIO1_NSS", "6": "RADIO1_RST", "13": "+3V3", "14": "RADIO1_DIO0", "9": "ANT", "*": None},
         fp="RF_Module:HOPERF_RFM9XW_SMD", mpn="RFM95W-868S2 (EU868) or RFM95W-915S2 (US915)", lcsc="C22365863 (868) or C7598791 (915)", origin=CN)
    c10("C17", 299.72, 45.72, "+3V3"); c100n("C18", 311.15, 45.72, "+3V3"); r("R13", "100k", 322.58, 45.72, "+3V3", "RADIO1_NSS")
    comp("J5", "Connector:Conn_Coaxial", "U.FL", 347.98, 45.72, {"1": "ANT", "2": "GND"}, fp="Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", mpn="U.FL-R-SMT-1(10)", lcsc="C88373", origin=JP)

    text("Lights: state, sending, receiving", 20, 107)
    led = "LED_SMD:LED_0603_1608Metric"
    comp("D3", "Device:LED", "yellow", 33.02, 121.92, {"1": "LED_STATUS", "2": "ST_A"}, fp=led, mpn="NCD0603Y1", lcsc="C84268", origin=CN); r("R8", "1k", 58.42, 121.92, "+3V3", "ST_A")
    comp("D4", "Device:LED", "red", 33.02, 139.7, {"1": "TX_K", "2": "LED_TX"}, fp=led, mpn="KT-0603R", lcsc="C2286", origin=CN); r("R9", "1k", 58.42, 142.24, "TX_K", "GND")
    comp("D5", "Device:LED", "blue", 33.02, 157.48, {"1": "RX_K", "2": "LED_RX"}, fp=led, mpn="19-217/BHC-ZL1M2RY/6T", lcsc="C2986058", origin=TW); r("R10", "330", 58.42, 162.56, "RX_K", "GND")

    text("Pads on the underside: no parts", 225, 107)
    comp("J2", "Connector_Generic:Conn_01x05", "SWD", 243.84, 121.92, {str(i + 1): n for i, n in enumerate(SWD)}, fp="pluma:Pads_1x05_P2.54mm", bom=False)
    comp("JP1", "Jumper:SolderJumper_2_Open", "BOOT", 281.94, 116.84, {"1": "BOOT0", "2": "+3V3"}, fp="Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", bom=False)
    comp("JP2", "Jumper:SolderJumper_2_Open", "RESET", 281.94, 132.08, {"1": "NRST", "2": "GND"}, fp="Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", bom=False)
    for i in range(4): symbol("H%d" % (i + 1), "Mechanical:MountingHole", "M2", 243.84 + 12.7 * i, 157.48, fp="pluma:MountingHole_2.2mm_M2_Head4mm", bom=False)


HX = 2.25                                                # holes on a square of 25.5 mm
MX, MY = 15.3, 8.6                                       # radio module, turned so that its antenna pad looks to the top left corner
CX, CY = 19.35, 22.8                                     # microcontroller
JX = 9.3                                                 # host connector
PLACE = {
    "H1": (HX, HX, 0), "H2": (W - HX, HX, 0), "H3": (HX, H - HX, 0), "H4": (W - HX, H - HX, 0),
    "U2": (MX, MY, 180), "J5": (3.2, 8.0, 270), "C18": (4.9, 11.6, 90), "C17": (3.3, 11.9, 90), "R13": (24.6, 18.45, 180),
    "J1": (JX, 26.85, 0), "D2": (3.4, 22.35, 0), "D1": (3.4, 20.0, 0), "FB1": (2.2, 18.0, 0), "C1": (4.6, 17.3, 90), "U3": (7.6, 18.2, 180), "C2": (10.1, 18.4, 90), "C3": (11.3, 18.0, 90),
    "R1": (8.6, 20.9, 90), "R2": (9.6, 20.9, 90),
    "U1": (CX, CY, 180), "C5": (14.1, 19.4, 90), "C8": (12.7, 18.4, 90), "C7": (14.72, 24.9, 90), "C6": (22.7, 28.4, 0), "C12": (24.4, 27.1, 90), "C9": (24.5, 20.6, 0), "C10": (24.5, 19.6, 0),
    "C11": (17.0, 17.75, 0), "R7": (14.5, 17.4, 0), "R6": (20.05, 28.4, 180), "C15": (17.5, 28.4, 0),
    "X1": (25.9, 23.1, 0), "C13": (25.0, 25.4, 0), "C14": (28.6, 22.3, 90),
    "D3": (27.9, 5.9, 0), "R8": (28.5, 7.4, 0), "D4": (27.9, 9.4, 0), "R9": (28.5, 10.9, 180), "D5": (27.9, 12.9, 0), "R10": (28.5, 14.4, 180),
    "J2": (15.0, 27.2, 0, "B"), "JP1": (8.6, 22.6, 0, "B"), "JP2": (13.4, 22.6, 0, "B")}
RF = [(6.9, MY - 7), (5.9, MY - 7), (4.9, 2.6), (4.9, 4.65), (3.2, 6.35), (3.2, 6.95)]
SEAL = ("B", 15.0, 7.7, 13.0)                            # ARIS marking: place of the seal, then model and version of the protocol. At 13 mm its letters are 1.07 mm high, with lines of 0.20 mm
SWALLOW = [("B", 25.0, 18.7, 4.7)]
WORDS = [("PLUMA rev A", "B", 15.0, 15.9, 1.3), ("ARIS v3", "B", 15.0, 18.2, 1.3), ("ORONETA", "B", 24.0, 22.9, 1.05)]
QUIET = [(10.2, .8, 20.9, 15.9)]                         # under the radio module the top copper is only ground: no tracks
STUBS = [("+3V3", [(23.0, 21.55), (23.6, 21.55), (24.02, 21.1), (24.02, 20.6)]), ("/NRST", [(23.0, 22.55), (23.6, 22.55)])]
VIAS = [("/NRST", 23.6, 22.55)]                       # drawn by hand: VDDA to C9, and the reset pin out from between the crystal lines
TRACK, POWER, STITCH, RIPS = .15, .3, 2.0, 80


def ART(b):
    import pcbnew; BK = pcbnew.B_SilkS
    b.text("SN / DATE", 4.7, 14.6, .8, BK); b.poly([[(1.2, 15.5), (8.2, 15.5), (8.2, 18.6), (1.2, 18.6)]], "B.SilkS")      # white field to write on
    for x, s in ((8.6, "BOOT"), (13.4, "RESET")): b.text(s, x, 20.9, .9, BK)
    for i, s in enumerate(("3V3", "DIO", "CLK", "RST", "GND")): b.text(s, 15 + 5.08 - 2.54 * i, 25.4, .8, BK)
    for i, s in enumerate(("5V", "GND", "TX", "RX", "RST", "BT")): b.text(s, JX - 2.5 + i, 23.8, .8, a=90, just=-1)
    for y, s in ((7.4, "ST"), (10.9, "TX"), (14.4, "RX")): b.text(s, 26.35, y, .8)
    b.text("ANT", 1.75, 5.3, .8)
    for y, s in ((10.6, "868 MHz"), (12.3, "915 MHz")): b.rrect(7.0, y - .5, 1, 1, .1, BK, .15); b.text(s, 6.5, y, .85, BK, just=-1)      # tick the band of the module that was mounted


def PROTOTYPE(b):
    """What fills the place of the seal until the ARIS Alliance has verified the model."""
    import pcbnew; _, x, y, h = SEAL
    b.text("PROTOTYPE", x, y - .9, 1.2, pcbnew.B_SilkS); b.text("NOT VERIFIED", x, y + .9, .9, pcbnew.B_SilkS)
