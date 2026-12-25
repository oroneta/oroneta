"""Parts that the boards share, with the part numbers checked in the LCSC catalogue on 2026-12-24."""
from .sch import C4, C6, R4, cap, comp, res, symbol, tap, text
R12 = "Resistor_SMD:R_1206_3216Metric"
US, JP, CN, TW, KR, CH, DE, TH = ("%s brand" % c for c in ("US", "JP", "CN", "TW", "KR", "CH", "DE", "UK"))
RES = {"10": ("0402WGF100JTCE", "C25077"), "47": ("0402WGF470JTCE", "C25118"), "100": ("0402WGF1000TCE", "C25076"), "300": ("0402WGF3000TCE", "C25102"), "330": ("0402WGF3300TCE", "C25104"), "470": ("0402WGF4700TCE", "C25117"),
       "1k": ("0402WGF1001TCE", "C11702"), "10k": ("0402WGF1002TCE", "C25744"), "12k": ("0402WGF1202TCE", "C25752"), "47k": ("0402WGF4702TCE", "C25792"), "100k": ("0402WGF1003TCE", "C25741"), "150k": ("0402WGF1503TCE", "C25755"),
       "220k": ("0402WGF2203TCE", "C25767"), "330k": ("0402WGF3303TCE", "C25778"), "680k": ("0402WGF6803TCE", "C4131"), "1M": ("0402WGF1004TCE", "C26083")}
BIG = {"100": ("1206W4F1000T5E", "C17901"), "1.5k": ("1206W4F1501T5E", "C26030"), "4.7k": ("1206W4F4701T5E", "C17936"), "10k": ("1206W4F1002T5E", "C17902"), "1k": ("1206W4F1001T5E", "C4410"), "2.2k": ("1206W4F2201T5E", "C17948")}
CAP = {"10n 100V": ("CL10B103KC8NNNC", "C84709", C6, KR, ""), "100n 100V": ("CL10B104KC8NNNC", "C15725", C6, KR, ""), "10n": ("CL05B103KB5NNNC", "C15195", C4, KR, "50V"), "100n": ("CL05B104KB54PNC", "C307331", C4, KR, "50V"), "470n": ("CL05A474KP5NNNC", "C47339", C4, KR, "10V"), "1u": ("CL05A105KA5NQNC", "C52923", C4, KR, "25V"),
       "4.7u": ("CL10A475KO8NNNC", "C19666", C6, KR, "16V"), "10u": ("CL10A106KP8NNNC", "C19702", C6, KR, "10V")}


def r(ref, val, x, y, a, b): res(ref, val, x, y, a, b, mpn=RES[val][0], lcsc=RES[val][1], origin=CN)
def rbig(ref, val, x, y, a, b): res(ref, val + " 1206", x, y, a, b, fp=R12, mpn=BIG[val][0], lcsc=BIG[val][1], origin=CN)
def c(ref, val, x, y, a, b="GND"): q = CAP[val]; cap(ref, ("%s %s" % (val, q[4])).strip(), x, y, a, b, fp=q[2], mpn=q[0], lcsc=q[1], origin=q[3])


def row(kind, x, y, parts, dx=12.7):
    """Passives in a row: (reference, value, net, net)."""
    for i, p in enumerate(parts): kind(p[0], p[1], x + dx * i, y, *p[2:])


def flags(x, y, *nets, first=1):
    for i, net in enumerate(nets):
        q = symbol("#FLG%02d" % (i + first), "power:PWR_FLAG", "PWR_FLAG", round((x + 12.7 * i) / 1.27) * 1.27, round(y / 1.27) * 1.27); tap(q["1"][:2], 270, net)


def bat54s(ref, x, y, a, k, com): comp(ref, "Diode:BAT54S", "BAT54S", x, y, {"1": a, "2": k, "3": com}, fp="Package_TO_SOT_SMD:SOT-23", mpn="BAT54S,215", lcsc="C47546", origin="NL brand")
def tvs28(ref, x, y, net): comp(ref, "Device:D_Zener", "SMF28A", x, y, {"1": net, "2": "GND"}, rot=270, fp="Diode_SMD:D_SOD-123F", mpn="SMF28A", lcsc="C353291", origin=CN)
def lm74502(ref, x, y, vs, vcap, en, ov, gate, src): comp(ref, "oro:LM74502", "LM74502", x, y, {"5": vs, "4": vcap, "1": en, "7": ov, "2": "GND", "6": gate, "8": src, "3": None}, fp="Package_TO_SOT_SMD:SOT-23-8", mpn="LM74502DDFR", lcsc="C3236215", origin=US)
def fet(ref, x, y, d, g, s, v40=True):
    comp(ref, "Transistor_FET:BSC026N08NS5", "BSC007N04LS6" if v40 else "BSC014N06NS", x, y, {"1": s, "2": s, "3": s, "4": g, "5": d}, fp="Package_TO_SOT_SMD:TDSON-8-1", mpn="BSC007N04LS6" if v40 else "BSC014N06NS", lcsc="C534274" if v40 else "C113391", origin=DE, ds="~")
def bare(ref, name, x, y, nets, fp, value):
    comp(ref, "Connector_Generic:Conn_01x%02d" % len(nets), value, x, y, {str(i + 1): n for i, n in enumerate(nets)}, fp="oro:" + fp, bom=False)
def sh(ref, n, x, y, nets, value):
    comp(ref, "Connector_Generic_MountingPin:Conn_01x%02d_MountingPin" % n, value, x, y, {**{str(i + 1): q for i, q in enumerate(nets)}, "MP": "GND"}, fp="Connector_JST:JST_SH_SM%02dB-SRSS-TB_1x%02d-1MP_P1.00mm_Horizontal" % (n, n), mpn="SM%02dB-SRSS-TB(LF)(SN)" % n, lcsc={3: "C160403", 5: "C136657"}[n], origin=JP)
def mcu(ref, x, y, nets): comp(ref, "MCU_ST_STM32G0:STM32G031K_4-6-8_Ux", "STM32G031K8U6", x, y, {**nets, "4": nets["VDD"], "5": "GND", "33": "GND", "*": None}, fp="Package_DFN_QFN:UFQFPN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm", mpn="STM32G031K8U6", lcsc="C432207", origin=CH)
