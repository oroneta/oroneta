"""QN060 Mini. An eagle ray between four 6 inch propellers: the edge of the body follows the circles of the propellers.
Six cells across in a diamond, two thin carbon plates over and under them, four standing carbon blades that are arm and leg in one.
python qn060/model.py check | all | draft      FINISH=dark for the night-blue finish, CELL=M65A for the larger cells"""
import os, sys
os.environ.setdefault("FINISH", "light"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "common"), HERE]
import oro, math, numpy as np
from oro import MATERIALS
from solids import *
from meshasm import MeshAssembly
D = "2026-12-25"; MATERIALS["cells"] = ((0.10, 0.09, 0.16), 0.0, 0.40, 2.5)
A = MeshAssembly("QN060", "Mini", "qn060")
A.buy("motor", "iFlight XING-E Pro 2207 1800KV", 4, 33.8, 15.6, "https://www.rotorama.com/product/iflight-xing-e-pro-2207-1800kv", "mass and price from shop, "+D, origin='China (unverified)')
A.buy("propeller", "HQProp 6x3x3, 2 CW + 2 CCW, 5 mm hole, tips painted violet", 4, 5.4, 1.0, "https://www.getfpv.com/hqprop-dp6x3x3-polycarbonate-3-blade-propeller-set-of-4.html", "mass from shops (5.4 to 6 g); price is an estimate", origin="China (unverified)")
A.buy("aio", "MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board", 1, 10.0, 82, "https://micoair.com/flightcontroller_micoair743v2_aio_35a/", "specs from maker; price 87.99 USD at pyrodrone.com, "+D, origin='China (unverified)', alt='ARK FPV autopilot, USA, 3-12S, 7.5 g, 30.5 mm pattern (https://docs.px4.io/main/en/flight_controller/ark_fpv.html); needs a separate ESC')
A.buy("cell", "Molicel INR-21700-P50B 5000 mAh cell (pack 6S1P)", 6, 70.0, 5.0, "https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html", "datasheet and shop, "+D, origin='Taiwan (unverified)')
if os.environ.get("CELL") == "M65A": A.buy("cell", "Molicel INR-21700-M65A 6500 mAh cell (pack 6S1P)", 6, 74.5, 8.1, "https://www.nkon.nl/en/molicel-inr21700-m65a-6500mah-26a.html", "tentative data sheet 2026-02-26; out of stock on 2026-12-25", origin="Taiwan (unverified)")
A.buy("pack", "Pack extras: nickel, 10k NTC, balance lead, XT60, wrap", 1, 26.0, 9, "generic", "estimate")
A.buy("pluma", "Pluma Duo: two ARIS-compatible radios (backbone and flock), 868 MHz, 36x36x6 mm", 1, 9.0, 45, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz wire, 66 mm, with a 20 nH coil at its foot and a 66 mm copper strip as its other half, one in each wing tip, U.FL lead", 2, 3.0, 5, "generic", "estimate; measure match with a VNA")
A.buy("antwifi", "2.4 GHz video antenna, 32 mm, inside the tail, U.FL lead", 1, 2.0, 3, "generic", "estimate")
A.buy("ave", "Seeed XIAO ESP32S3 (runs Ave)", 1, 3.0, 8, "https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html", "size from shop; mass is an estimate", origin='China (unverified)', alt='own board with an ESP32-S3 module; the chip maker is also Chinese')
A.buy("sbc", "Radxa Zero 3W 2 GB (camera, detection, encoding; its own Wi-Fi is switched off)", 1, 12.0, 32, "https://radxa.com/products/zeros/zero3w", "size from maker; mass and price are estimates", origin='China (unverified)', alt='Raspberry Pi Zero 2 W, UK, 2.4 GHz only, no neural accelerator')
A.buy("camera", "Raspberry Pi Camera V2 (IMX219) board with 120 deg M12-class lens", 1, 5.0, 25, "https://www.cnx-software.com/2023/12/08/radxa-zero-3w-sbc-rockchip-rk3566-8gb-ram-wifi6-raspberry-pi-zero-2-w-form-factor/", "sensor supported by Radxa per CNX; lens to choose", origin='UK design (unverified)')
A.buy("thermal", "InfiRay Tiny1-C 256x192 thermal core with USB adapter", 1, 8.0, 250, "https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html", "core 2.5 g from maker, adapter mass estimated; 266 USD at rcdrone.top", origin='China (unverified)', alt='Teledyne FLIR Lepton 3.5 160x120, USA (https://www.flir.com/products/lepton/)')
A.buy("irwindow", "Germanium window 13 x 0.5 mm, anti-reflection coating, for the thermal camera", 1, 0.4, 35, "generic", "estimate")
A.buy("spinner_glue", "Clear lacquer and silicone for visor and windows", 1, 1.0, 2, "generic", "estimate")
A.buy("gnss", "HGLRC M100-5883 GNSS and compass", 1, 7.7, 20, "https://www.racedayquads.com/products/hglrc-m100-5883-gps-module-10th-gen", "mass and size from shop, "+D, origin='China (unverified)', alt='u-blox MAX-M10S on our own carrier, Switzerland (https://www.u-blox.com)')
A.buy("landing", "Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave", 1, 1.0, 14, "https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3", "field of view from the seller; mass, size and price are targets, no full data sheet found", origin="China (unverified)", alt="OV9281 camera board with an 850 nm filter; it needs a stronger computer")
A.buy("flow", "MicoAir MTF-01P optical flow and 12 m lidar", 1, 8.0, 32, "https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor", "mass and price from shop, "+D, origin='China (unverified)', alt='ARK Flow, USA (https://arkelectron.com)')
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin='Czechia (unverified)', alt='already non-Chinese')
A.buy("video", "Video radio module, replaceable, in a USB 2.0 bay of 35x25x8 mm. First version: 2.4 GHz Wi-Fi USB module limited to 100 mW EIRP", 1, 5.0, 14, "https://www.mediatek.com/products/broadband-wifi/mt7601u", "estimate; exact module to choose")
A.buy("halt", "Halt: flight termination independent of the autopilot. Own controller, own receiver and own 1S 100 mAh cell", 1, 14.0, 38, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us", alt="ABZ Innovation FTS, 750 USD, too large for the Mini (https://measur.ca/products/abz-innovation-flight-termination-system)")
A.buy("halt_switch", "Solid-state battery switch 2x 40 V MOSFET, 60 A, driven only by Halt", 1, 8.0, 12, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; compatible with ArduPilot over CRSF", origin="unknown")
A.buy("led", "White 3 W light bar under the eyes, violet light line, red, green and white position lights, green strobe, driver", 1, 9.0, 12, "generic", "estimate")
A.buy("fan", "Fan 20x20x6 mm, 5 V, ball bearing, coated", 1, 3.0, 4, "generic", "estimate; flow to measure")
A.buy("bec", "5 V 3 A step-down for the computer", 1, 5.0, 7, "generic", "estimate")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 8, 16, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, connectors, 470 uF 35 V capacitor, straps, heatshrink", 1, 34.0, 12, "generic", "estimate")
A.buy("seal", "1 mm EPDM foam gasket and conformal coating", 1, 4.0, 4, "generic", "estimate")
# ---------------------------------------------------------------- sizes
MX, MY, RP, RB = 95., 106., 76.2, 78.5          # motors, propeller radius, free circle cut out of the body
MOT = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; ZM = 13.0; YT = 109.5      # motor base, joint of the wing tips
FX, FY, ZF = 50., 62., -38.6                       # feet: pattern of Nest S
W, TH, HU, HL = 9.0, 1.05, 13.6, 13.9             # width of the soft edge, wall, half heights
sm = lambda t: np.clip(t, 0, 1)**2*(3-2*np.clip(t, 0, 1))
U = Man.batch_boolean
def uni(L): return U(list(L), m3.OpType.Add)
def soft(pts, t0, t1, n):
    from scipy.interpolate import CubicSpline as Sp
    q = np.array(pts, float); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; f = Sp(k, q, bc_type=((1, np.array(t0)/np.linalg.norm(t0)), (1, np.array(t1)/np.linalg.norm(t1)))); return [tuple(v) for v in f(np.linspace(0, k[-1], n))]
def outline():
    a = lambda sx, t0, t1, n: [(sx*MX+RB*math.cos(math.radians(t)), MY+RB*math.sin(math.radians(t))) for t in np.linspace(t0, t1, n)]
    L = [(147.6, 0)]+soft([(147.6, .01), (145.9, 9), (139.6, 17.6), (123, 25.0), (MX, MY-RB)], (0, 1), (-1, 0), 44)[1:-1]+a(1, 270, 172, 40)
    L += [(L[-1][0]-.4, 128), (L[-1][0]-.8, 140), (-17.5, 140), (-17.4, 128)]                         # cut off later at the joint of the tips
    L += a(-1, 8, -90, 40)[:-1]+soft([(-MX, MY-RB), (-121, 24.6), (-144, 15.2), (-157, .01)], (-1, 0), (0, -1), 34)[:-1]+[(-157, 0)]
    return np.array(L+[(x, -y) for x, y in L[::-1] if y > .005])
O = outline(); zc = lambda x, y: 11*(np.abs(y)/150)**4.2
kk = lambda x, y: (1-.58*sm((np.abs(y)-76)/62))*(1-.45*sm((-x-124)/34))*(1-.24*sm((x-114)/30))
WX = lambda x: W-4.3*sm((x-112)/20)                                                                      # the nose is fuller, so that both eyes sink in it
prof = lambda d, x=0*0.: 1-(1-np.minimum(d/WX(x), 1))**2
up = lambda d, x, y: zc(x, y)+HU*prof(d, x)*kk(x, y)+.02+1.6*np.exp(-(y/26)**2)*sm(d/22)*(1-sm((-x-40)/70))
lo = lambda d, x, y: zc(x, y)-HL*prof(d, x)*kk(x, y)-.02
O1 = max(poly(O).offset(-2.4, m3.JoinType.Round).offset(1.2, m3.JoinType.Round).to_polygons(), key=len)
out = pillow(O, up, lo, 2.4); inn = pillow(O1, lambda d, x, y: np.maximum(up(d+1.2, x, y)-TH*1.08, zc(x, y)+.03), lambda d, x, y: np.minimum(lo(d+1.2, x, y)+TH*1.08, zc(x, y)-.03), 2.4)
wide = box(0, 0, -100, 600, 2*YT, 200); out, inn = out ^ wide, inn ^ wide
big = [(-260, -200), (260, -200), (260, 200), (-260, 200)]; cut = lambda dz: pillow(big, lambda d, x, y: zc(x, y)+dz, lambda d, x, y: 0*x-70, 5.0)
low, hi = cut(-1.0), cut(1.0); skin = out-inn; quad = lambda f: [f(sx, sy) for sx, sy in QUAD]

# ---------------------------------------------------------------- arm and leg: one blade of 4 mm carbon. s along the arm from its root, z up
r0 = np.array([26.8, 38.6]); m0 = np.array([MX, MY]); L = float(np.linalg.norm(m0-r0)); u = (m0-r0)/L; ang = math.degrees(math.atan2(u[1], u[0])); sf = float((np.array([FX, FY])-r0)@u)
put = lambda m: m.rotate((0, 0, ang)).translate((r0[0], r0[1], 0))
zb = lambda s: 2.2+6.2*sm((s-10)/(L-36)); zl = lambda s: zb(s)-13.5+3.5*sm((s-46)/40); SE = L-9.6
PLZ, PUZ = -12.4, 11.0; PLT, PUT = 1.0, .8        # carbon plates: lower edge, thickness
s_ = [14, 22, 30, 40, 50, 60, 70, 80, SE]; up_ = [(-2.4, PUZ+PUT), (6, PUZ+PUT), (6, 6.0), (9, 3.0)]+[(s, zb(s)) for s in s_]; dn = [(s, zl(s)) for s in s_]
prof2 = up_+[p for p in dn if p[0] > sf+7][::-1]+[(sf+4.6, -16), (sf+3.0, -30), (sf+2.4, -35), (sf-2.4, -35), (sf-3.4, -30), (sf-5.2, -16)]+[p for p in dn if p[0] < sf-8][::-1]+[(9, -9.6), (6, -9.6), (6, PLZ), (-2.4, PLZ)]
HB = [(1.8, 0.0), (L-31, zb(L-31)-5.6), (L-18.5, zb(L-18.5)-5.2)]                                       # pins: root M3, pod 2 x M2.5
bf = poly(prof2)-circ(*HB[0], 1.6)-circ(*HB[1], 1.35)-circ(*HB[2], 1.35)-circ(sf, -31.6, 1.05)
stand = lambda c, t: Man.extrude(c, t).translate((0, 0, -t/2)).rotate((90, 0, 0)); blade = stand(bf, 4.0)
pin = lambda s, z, r, a, b: Man.cylinder(b-a, r, r, 32).rotate((90, 0, 0)).translate((s, b, z))
fair = lambda w, h: np.array([(w/2*math.sin(a)*(1 if math.cos(a) > 0 else .72+.28*(1+math.cos(a))), h/2*math.cos(a)) for a in np.linspace(0, 2*math.pi, 28, endpoint=False)])
flare = lambda s: 9.8+30*(1-sm((s-10)/27))**1.4                                                        # the root spreads into the wing like a fin
S2 = np.r_[np.linspace(6, 40, 16), np.linspace(46, L-3, 9)]; axz = lambda s: zb(s)-6.2+1.6*sm((s-46)/40); hh = lambda s: 16.4-2.8*sm((s-40)/45)-3.0*(1-sm((s-8)/24))
C = lambda e: sweep([np.array([s, 0, axz(s)]) for s in S2], [fair(flare(s)-2*e, hh(s)-2*e) for s in S2]); cov, cin = C(0), C(.8)
SC = L-35.0                                         # the cover ends and the pod begins
pod = (cyl(L, 0, ZM-3.6, ZM, 14.4)+cyl(L, 0, ZM-9, ZM-3.6, 14.0, 14.4)-cyl(L, 0, ZM-12, ZM-3.6, 12.6))+(cov ^ box((SC+.15+L-10)/2, 0, -50, L-10-SC-.15, 60, 100))-cyl(L, 0, ZM, 60, 20)
wire = box((SC+L-13)/2, 0, 0, L-13-SC+2, 8, 100) ^ C(1.1)
chan = uni([box((SC+L-13)/2, y, zb(L-30)-9.5, L-13-SC+2, 1.9, 6.6) for y in (3.35,)])                  # three motor wires side by side, one above the other
blade_hole = stand(poly(prof2).offset(.08, m3.JoinType.Miter), 4.1)
sq16 = [(L+a, b) for a, b in oro.square(16/2**.5)]
pod = pod-blade_hole-chan-uni([cyl(x, y, 0, 40, 1.65) for x, y in sq16])-cyl(L, 0, ZM-4, ZM+1, 3.6)-uni([pin(s, z, 1.3, -20, 20) for s, z in HB[1:]])-uni([pin(s, z, 2.4, 3.9, 20)+pin(s, z, 2.4, -20, -3.9) for s, z in HB[1:]])
cap = (cyl(L, 0, ZM-12.0, ZM-9.0, 6.0, 13.6)+cyl(L, 0, ZM-9.0, ZM-7.0, 12.45))-(cyl(L, 0, ZM-11.0, ZM-8.9, 5.0, 11.4)+cyl(L, 0, ZM-9.1, ZM-6, 11.4))
cover = (cov-cin) ^ box(SC/2, 0, -50, SC, 60, 100); cover = cover-stand(poly(prof2).offset(.12, m3.JoinType.Miter), 4.3)-box((sf+SC)/2, 0, -60, SC-sf+20, 4.3, 60+axz(40)-1)
root = (box(3.6, 0, PLZ+PLT, 13.6, 15.0, PUZ-PLZ-PLT, 1.5))-blade_hole-pin(*HB[0], 1.65, -20, 20)-uni([cyl(6.0, s*5.0, PLZ, PUZ+2, 1.25) for s in (1, -1)])
shoe = box(sf, 0, ZF, 9.4, 10.0, 9.4, 1.5)-stand(poly(prof2).offset(.08, m3.JoinType.Miter), 4.1)-pin(sf, -31.6, 1.05, -20, 20)

# ---------------------------------------------------------------- body
slots = uni(quad(lambda sx, sy: mir(put(stand(poly(prof2).offset(.25, m3.JoinType.Miter), 4.5)), sx < 0, sy < 0)))
vis = poly([(200, 60), (124, 60), (108, 19.2), (60, 12.2), (-50, 0), (60, -12.2), (108, -19.2), (124, -60), (200, -60)]); visx = Man.extrude(vis, 100)
noseb = Man.extrude(poly([(200, 60), (124, 60), (112, 24), (109, 0), (112, -24), (124, -60), (200, -60)]), 100).translate((0, 0, -50))
line = (out ^ (hi-low))-Man.extrude(poly(O).offset(-1.9, m3.JoinType.Miter), 160).translate((0, 0, -80)); front = box(100, 0, -60, 190, 400, 120)-box(140, 0, -60, 27, 100, 120)
EY, EZ, XE = 9.7, .6, 144.4; XC = XE-18.2                         # eyes: side, height, front of the lens
POST = [(61, 25.2), (61, -25.2), (-61, 25.2), (-61, -25.2), (0, 106.2), (0, -106.2), (99.5, 21.8), (99.5, -21.8)]
ZP = [(.2, 1.45)]*2+[(1.2, 2.45)]*2+[(zc(0, YT)-2.0, zc(0, YT)+2.0)]*2+[(-.2, .2)]*2          # top of the lower post, foot of the upper one: a tray or the tongue of a tip is clamped between
post_u = uni([cyl(x, y, b, 30, 3.3) for (x, y), (a, b) in zip(POST, ZP)]) ^ inn; post_l = uni([cyl(x, y, -30, a, 3.0) for (x, y), (a, b) in zip(POST, ZP)]) ^ inn
ins = uni([cyl(x, y, b-1, b+5.2, 1.5) for (x, y), (a, b) in zip(POST, ZP)]); thr = uni([cyl(x, y, -40, a+1, 1.15) for (x, y), (a, b) in zip(POST, ZP)]); head = uni([cyl(x, y, -40, float(lo(np.array([14.]), np.array([x]), np.array([y]))[0])+2.6 if abs(y) < 100 and x > -120 else zc(0, y)-3.2, 2.6) for x, y in POST])
eyes_hole = axx(110, 160, EY, EZ, 7.6)+axx(110, 160, -EY, EZ, 7.6); bar_hole = box(150, 0, -10.6, 30, 15, 3.2)
top = ((skin-hi)+post_u)-ins; canopy = top-visx-slots; glass = ((skin-hi) ^ visx)-eyes_hole-bar_hole-slots; glass = glass-uni([cyl(x, y, -50, 50, 3.4) for x, y in POST[6:8]])
flowwin = box(107, 0, -40, 24.8, 13.8, 36); intake = uni([box(84, s*y, -40, 14, 2.4, 36) for s in (1, -1) for y in (15.5, 19.5, 23.5)]); vent = uni([box(-131, q, -40, 17, 2.4, 36) for q in (-7.2, -2.4, 2.4, 7.2)])      # air: in under the front, out under the tail
belly_all = ((skin ^ low)+(skin ^ (hi-low))-line+post_l)-thr-head-slots-flowwin-intake-vent
plugs = uni([box(-1, s*(YT-4), zc(0, YT)-2.0, 11, 8, 4.0) for s in (1, -1)])
A.add("canopy", canopy, "shell", "printed", rot=(180, 0, 0), note="ASA, 1.05 mm wall, light grey, printed on its open edge")
A.add("nose_glass", glass, "visor", "printed", rot=(180, 0, 0), note="PETG black, polished and lacquered, 1.05 mm; the long tongue is glued into the canopy")
A.add("belly", belly_all-eyes_hole-bar_hole, "graphite", "printed", note="ASA graphite, 1.05 mm wall, printed on its open edge")
ef = (line ^ front)-eyes_hole-box(0, 0, -50, 24, 400, 100)
for s in (1, -1): A.add("light_guide_"+("left" if s > 0 else "right"), ef ^ box(100, s*150, -60, 300, 300, 120), "violet_light", "printed", note="PETG clear with a violet LED strip behind, or violet PETG", unit="lights")
b_ = A.get("belly"); b_.m = b_.m+(line-ef-eyes_hole)
# eyes: a printed block with both tubes, glued from inside
nose = out.translate((1.0, 0, 0)); eye = (((axx(XC+4, 160, EY, EZ, 7.5)+axx(XC+4, 160, -EY, EZ, 7.5)) ^ nose+box(XC+5.5, 0, EZ-7, 3, 24, 14))-axx(110, 160, EY, EZ, 6.15)-axx(110, 160, -EY, EZ, 5.0)-axx(XE-.6, 160, -EY, EZ, 6.55))
A.add("eye_block", eye, "graphite", "printed", rot=(0, -90, 0), note="ASA graphite, 3 walls", group="eyes")
A.add("eye_rims", ((axx(XC+4, 160, EY, EZ, 7.45)-axx(100, 160, EY, EZ, 6.7))+(axx(XC+4, 160, -EY, EZ, 7.45)-axx(100, 160, -EY, EZ, 6.7))) ^ (out.translate((1.6, 0, 0))-nose), "aluminium", mass=.4, group="eyes")
# wing tips: curl up like the wings of a ray and hold one antenna each
def tip(s, e=0.0):
    n = 13; T = np.linspace(0, 1, n); a = np.radians(8+58*sm(T/.62)); st = 80/(n-1); y = YT+np.r_[0, np.cumsum(np.cos(a[:-1])*st)]; z = zc(0, YT)+np.r_[0, np.cumsum(np.sin(a[:-1])*st)]
    P = [np.array([-.6-24*t**1.7, s*yy, zz]) for t, yy, zz in zip(T, y, z)]; h0 = float(HU+HL)/2*float(kk(0, YT)); ch = lambda t: 34.2-24*t**.9; hq = lambda t: 2*h0*(1-t)**1.15*.93+2.3
    sec = []
    for t in T:
        c, h = ch(t)-2*e, hq(t)-2*e; k = np.linspace(-1, 1, 15); w = .5*h*(1-k**2)**.8; sec.append(np.vstack([np.column_stack([k*c/2, w]), np.column_stack([k[::-1][1:-1]*c/2, -w[1:-1][::-1]])]))
    return P, sec
def tipsolid(s, e=0.0):
    P, S = tip(s, e); V = []
    for i, p in enumerate(P):
        d = P[min(i+1, len(P)-1)]-P[max(i-1, 0)]
        if i == 0: d = np.array([0, s*1., 0])
        d = d/np.linalg.norm(d); x = np.array([1., 0, 0]); x = x-d*(x@d); x /= np.linalg.norm(x); nrm = np.cross(d, x)*s*-1; nrm = nrm if nrm[2] > 0 or abs(nrm[1]) > .5 else -nrm; V += [p+x*q[0]+nrm*q[1] for q in S[i]]
    return loft_v(np.array(V), len(S[0]))
WL = 66.0
for s in (1, -1):
    n = "left" if s > 0 else "right"; To, Ti = tipsolid(s), tipsolid(s, 1.0); P, _ = tip(s); w = uni([rod(P[i], P[i+1], .55) for i in range(1, 11)])
    far = box(0, s*(YT+.2+150), -60, 400, 300, 200); t = ((To-Ti)+(To ^ box(-1, s*(YT+1.6), -60, 60, 3, 200))+box(-1, s*(YT-2.6), zc(0, YT)-1.9, 10.8, 8.4, 3.8)) ^ (far+box(-1, s*(YT-4), zc(0, YT)-1.95, 10.9, 9, 3.9)); rib = uni([rod(P[i], P[i+1], 1.7) for i in range(1, 11)]) ^ To
    t = (t+rib)-cyl(0, s*106.2, -20, 40, 1.6)-uni([rod(P[i], P[i+1], .62) for i in range(0, 11)]); A.add("tip_"+n, t, "shell", "printed", rot=(-90*s, 0, 0), note="ASA or PETG, never carbon filled: it holds an antenna. 2 walls", group="tip"+n, unit="wing_tip_"+n)
    A.unit("ant868", "antenna_"+("flock" if s > 0 else "backbone"), w, "rubber", group="tip"+n, unit="antenna_"+("flock" if s > 0 else "backbone"))
b_.m = b_.m-uni([box(-1, s*(YT-4), zc(0, YT)-2.05, 11.1, 9.2, 4.1) for s in (1, -1)])+(uni([box(-1, s*(YT-3.3), zc(0, YT)-3.6, 13.5, 6.4, 5.5)-box(-1, s*(YT-3), zc(0, YT)-2.05, 11.1, 12, 4.1) for s in (1, -1)]) ^ inn)-uni([cyl(x, y, -40, 40, 1.4) for x, y in POST[4:6]])

# ---------------------------------------------------------------- frame
shape = poly(max(poly(O).offset(-13.4, m3.JoinType.Round).to_polygons(), key=len)); tab = CS.batch_boolean([bar2((r0-u*2.45)*(sx, sy), (r0+u*6.05)*(sx, sy), 4.1, 4.1) for sx, sy in QUAD], m3.OpType.Add)
ear = CS.batch_boolean([bar2((r0-u*6)*(sx, sy), (r0+u*10.2)*(sx, sy), 15, 15) for sx, sy in QUAD], m3.OpType.Add)
nv = np.array([-u[1], u[0]]); hol = CS.batch_boolean([circ(*((r0+u*6.0+nv*k)*(sx, sy)), 1.3) for sx, sy in QUAD for k in (5, -5)], m3.OpType.Add)
light = CS.batch_boolean([circ(x, y, r) for x, y, r in ((0, 0, 14), (0, 36, 11), (0, -36, 11), (33, 0, 13), (-33, 0, 13), (33, 20, 5), (33, -20, 5), (-33, 20, 5), (-33, -20, 5))], m3.OpType.Add)
base = (shape ^ box2(0, 0, 112, 136)); pl = base+(ear ^ poly(max(poly(O).offset(-8.0, m3.JoinType.Round).to_polygons(), key=len))); pl = pl-tab-hol-light
A.add("plate_low", Man.extrude(pl, PLT).translate((0, 0, PLZ)), "carbon", "cut", face=(pl, PLT), note="3K carbon plate 1.0 mm", unit="frame"); A.add("plate_top", Man.extrude(pl, PUT).translate((0, 0, PUZ)), "carbon", "cut", face=(pl, PUT), note="3K carbon plate 0.8 mm", unit="frame")
for k, (sx, sy) in enumerate(QUAD):
    T = lambda m: mir(put(m), sx < 0, sy < 0); g = f"arm{k}"; h = "a" if sx*sy > 0 else "b"; mo = MOT.index((sx*MX, sy*MY))+1
    A.add(f"blade_{k+1}", T(blade), "carbon", "cut", pn="blade", face=(bf, 4), note="3K carbon plate 4 mm: arm and leg in one", unit="arms", group=g)
    A.add(f"root_{k+1}", T(root)-uni([Man.cylinder(71, 11.0).rotate((-90, 0, 0)).translate((x, y, 0)) for x, y in ((0, .1), (0, -71.1), (21.65, -35.5), (-21.65, -35.5), (43.3, -35.5), (-43.3, -35.5))]), "pa_cf", "printed", pn="root_"+h, note="PA6-CF, solid", unit="frame", group=g)
    A.add(f"cover_{k+1}", T(cover)-out, "shell", "printed", pn="cover_"+h, rot=(0, 0, 0), note="ASA, 0.8 mm: slides over the blade from the motor side", unit="arms", group=g)
    A.add(f"pod_{k+1}", T(pod), "pa_cf", "printed", pn="pod_"+h, rot=(180, 0, 0), note="PA6-CF, 4 walls, 60 % infill", unit="arms", group=g, fill=.9); A.add(f"cap_{k+1}", T(cap), "graphite", "printed", pn="pod_cap", note="ASA, clipped", unit="arms", group=g)
    A.add(f"shoe_{k+1}", T(shoe), "petg", "printed", pn="shoe", note="PETG, solid: keeps the contact away from the carbon", unit="legs", group=g)
    fx, fy = sx*FX, sy*FY; A.add(f"foot_contact_{k+1}", (ball(fx, fy, ZF, 4.2) ^ box(fx, fy, ZF-9, 20, 20, 9)), "gold", "fastener", mass=1.6, unit="legs", group=g)
    sc_ = [T(cyl(x, y, ZM-6.0, ZM-3.6, 2.75)+cyl(x, y, ZM-3.6, ZM+3.0, 1.45)) for x, y in sq16]; A.add(f"motor_screws_{k+1}", sc_, "steel", "fastener", unit="arms", group=g, mass=4*.4)
    A.add(f"pins_{k+1}", [T(pin(*HB[0], 1.45, -7.4, 7.4)), T(pin(*HB[1], 1.2, -5.2, 5.2)), T(pin(*HB[2], 1.2, -5.2, 5.2))], "steel", "fastener", unit="arms", group=g, mass=1.9)
    A.add(f"root_screws_{k+1}", [T(cyl(6.0, q*5.0, a, b, 1.2)) for q in (1, -1) for a, b in ((PLZ, PLZ+7), (PUZ-6, PUZ+PUT))], "steel", "fastener", unit="frame", group=g, mass=1.6)
# ---------------------------------------------------------------- motors and propellers
b0, bl0, sh0 = [from_cad(q) for q in oro.motor(0, 0, 0, 27.6, 18.5, 5, 10.6, mount=(16, 3))]; PR = make_prop(2*RP, 76)
for i, (x, y) in enumerate(MOT):
    cw = i < 2; at = (x, y, ZM); g = f"rotor{i}"; un = f"motor_{i+1}"; pu = f"propeller_{i+1}"; r = 20*i; scr = A.get(f"motor_screws_{[k for k, (sx, sy) in enumerate(QUAD) if (sx*MX, sy*MY) == (x, y)][0]+1}").m
    A.disc(x, y, ZM+21.8, RP, 9)
    A.unit("motor", un+"_base", b0.translate(at)-scr, "motor", group=g, unit=un); A.add(un+"_bell", bl0.translate(at), "motor", mass=0, group=g, unit=un); A.add(un+"_shaft", sh0.translate(at), "steel", mass=0, group=g, unit=un)
    A.add(un+"_ring", (cyl(0, 0, 3.4, 4.6, 14.35)-cyl(0, 0, 3, 5, 13.2)).translate(at), "violet_light", mass=.1, group=g, unit=un)
    p, t = PR[cw]; A.unit("propeller", pu, p.rotate((0, 0, r)).translate(at), "blade", group=g, unit=pu); A.add(f"proptip_{i+1}", t.rotate((0, 0, r)).translate(at), "violet_light", mass=0, group=g, unit=pu); A.add(f"propnut_{i+1}", (cyl(0, 0, 25.2, 28.6, 6.5, 5.7)+cyl(0, 0, 28.6, 30.7, 5.7, 3.2)-cyl(0, 0, 25, 29.95, 4.6)).translate(at), "graphite", "fastener", mass=1.2, group=g, unit=pu)
# ---------------------------------------------------------------- battery, boards
CH = [(0, .15), (0, -70.35), (21.65, -35.1), (-21.65, -35.1), (43.3, -35.1), (-43.3, -35.1)]
for i, (x, y) in enumerate(CH): A.unit("cell", f"cell_{i+1}", Man.cylinder(70.2, 10.8).rotate((-90, 0, 0)).translate((x, y, 0))-uni([p.m for p in A.parts if p.name.startswith("pins")]), "cells", group="pack", unit="battery")
def brd(key, name, x, y, z, lx, ly, lz, unit, mat="pcb", t=1.6):
    """board with the highest parts drawn as a block: the whole box is the room it needs"""
    if t: A.unit(key, name, box(x, y, z, lx, ly, t, 1), mat, group=name, unit=unit); A.add(name+"_parts", box(x, y, z+t+.01, lx-3, ly-3, lz-t-.01, .5), "chip", mass=0, group=name, unit=unit)
    else: A.unit(key, name, box(x, y, z, lx, ly, lz, 1), mat, group=name, unit=unit)
brd("aio", "autopilot", 76.0, 0, 2.4, 36, 36, 6, "autopilot"); brd("video", "video", 76.0, 0, -11.6, 35, 25, 8, "video", "aluminium", 0); brd("halt_switch", "halt_switch", 106.4, 0, 6.6, 24, 24, 3.6, "halt", "chip", 0); brd("flow", "flow", 107, 0, -13.2, 24, 13, 10, "flow", "chip", 0); brd("ave", "ave", 107.2, 0, .4, 21, 17.8, 4, "ave", t=1)
brd("sbc", "computer", -88.9, 0, -10.9, 65, 30, 5, "computer", t=1); brd("pluma", "pluma", -76, 0, 3.0, 36, 36, 6, "radio", t=1); brd("rid", "remote_id", -75, 0, -5.6, 13, 29, 6, "remote_id", "throat", 0); brd("gnss", "gnss", -107.5, 0, .6, 21, 21, 8, "gnss", "belly", 0); brd("rc", "rc", -98, 0, -5.4, 11, 18, 3, "pilot_link", t=1)
brd("halt", "halt_board", 0, 87.0, zc(0, 87)-3.4, 21, 30, 6, "halt", "throat", 0); brd("charge", "charge", 0, -86.5, zc(0, 87)-2.7, 20, 32, 5, "charge", t=1)
fan = float(lo(np.array([20.]), np.array([-131.]), np.array([0.]))[0])+TH+5.6
A.unit("fan", "fan", box(-131.6, 0, fan, 20, 20, 6)-cyl(-131.6, 0, -30, 30, 9.2)+cyl(-131.6, 0, fan+.5, fan+5.5, 4.5)+uni([box(-131.6, 0, fan+1, 18.6, 3, 1).rotate((0, 0, 0)) , box(-131.6, 0, fan+1, 3, 18.6, 1)]), "chip", unit="body")
A.unit("antwifi", "antenna_video", rod((-121.5, -15, 0), (-121.5, 15, 0), .6), "rubber", unit="video")
# trays: thin shelves on the posts, hold the boards
tf = box(76, 0, .2, 38, 36.4, 1.2); lug = lambda x, y, z: cyl(x, y, z, z+1.2, 5.2)+box(x, y*.72, z, 8, abs(y)*.5, 1.2)
tf = (tf+uni([lug(x, y, .2) for x, y in POST[:2]]))-uni([cyl(x, y, -10, 10, 1.5) for x, y in POST[:2]])-uni([box(76+a, b, -5, 9, 9, 10, 2) for a in (-11, 0, 11) for b in (-11, 0, 11)])
tr = (box(-76, 0, 1.2, 40, 36.4, 1.2)+uni([lug(x, y, 1.2) for x, y in POST[2:4]]))-uni([cyl(x, y, -10, 10, 1.5) for x, y in POST[2:4]])-uni([box(-76+a, b, -5, 9, 9, 10, 2) for a in (-11, 0, 11) for b in (-11, 0, 11)])
A.add("tray_front", tf ^ inn, "petg", "printed", note="PETG, 1.2 mm, clamped between the posts", unit="frame"); A.add("tray_rear", tr ^ inn, "petg", "printed", note="PETG, 1.2 mm, clamped between the posts", unit="frame")
# cameras
A.unit("camera", "camera_board", box(XC-.8, EY, EZ-9.2, 1.6, 18.5, 18.4), "pcb", group="eyes", unit="camera"); A.add("camera_barrel", axx(XC, XE-.4, EY, EZ, 6.0)-axx(XE-1.6, 160, EY, EZ, 4.9), "alu_black", mass=0, group="eyes", unit="camera"); A.add("camera_lens", ball(XE-7, EY, EZ, 7.2) ^ axx(XE-1.5, 160, EY, EZ, 4.85), "lens", mass=0, group="eyes", unit="camera")
A.unit("thermal", "thermal_board", box(XC-.8, -EY, EZ-9.2, 1.6, 18.5, 18.4), "pcb", group="eyes", unit="thermal"); A.add("thermal_barrel", axx(XC, XE-2.6, -EY, EZ, 4.8)-axx(XE-4, 160, -EY, EZ, 3.7), "alu_black", mass=0, group="eyes", unit="thermal"); A.unit("irwindow", "thermal_window", axx(XE-.5, XE, -EY, EZ, 6.5), "lens", group="eyes", unit="thermal")
A.unit("led", "light_bar", box(143, 0, -10.5, 10, 14.6, 3.0) ^ out, "light", group="eyes", unit="lights")
for s in (1, -1): A.add(f"side_light_{s}", tipsolid(s) ^ box(14, s*(YT+3.2), -40, 6, 4, 100), "light_red" if s > 0 else "light_green", mass=0, group="tip"+("left" if s > 0 else "right"), unit="lights")
for s in (1, -1): A.get("tip_"+("left" if s > 0 else "right")).m -= A.get(f"side_light_{s}").m
A.trim(["canopy", "nose_glass", "belly", "light_guide"], ["eye_block", "blade_", "light_bar"]); A.trim(["nose_glass", "belly"], ["camera", "thermal"])
A.unit("landing", "landing_sensor", box(0, 78, -8.6, 12, 12, 1.0, 1), "pcb", group="landing", unit="landing"); A.add("landing_lens", box(0, 78, -11.3, 5, 5, 2.6, .8), "lens", mass=0, group="landing", unit="landing"); p = A.get("belly"); p.m = p.m-box(0, 78, -30, 11, 11, 21, 1); assert (box(0, 78, -11.4, 12, 12, 3.9)-inn).volume() < 5, 'landing sensor outside the shell'     # looks down at the beacon of the Nest
A.add("shell_screws", [cyl(x, y, zc(0, y)-3.0 if abs(y) > 100 or x < -120 else float(lo(np.array([14.]), np.array([x]), np.array([y]))[0])+2.7, b+4.6, .97) for (x, y), (a, b) in zip(POST, ZP)], "steel", "fastener", mass=8*.5, unit="body", group="fix"); A.add("shell_inserts", [cyl(x, y, b+.05, b+5.0, 1.49)-cyl(x, y, -40, 40, .99) for (x, y), (a, b) in zip(POST, ZP)], "brass", "fastener", mass=8*.15, unit="body", group="fix")
A.trim(["tray_"], ["shell_screws"])
# marking plate in the belly: place for the ARIS seal stays empty until the model is verified
from build123d import Location
ML = Location((-4, 0, float(lo(np.array([20.]), np.array([0.]), np.array([0.]))[0])+.05), (180, 0, 90))
class _P:                                          # the plate comes from oro.marking: catch its CAD parts and turn them into meshes
    buy = lambda s, *a, **k: A.buy(*a, **k)
    def unit(s, key, name, shape, mat, **k): A.unit(key, name, from_cad(shape), mat, group="mark", unit="body")
    def add(s, name, shape, mat, **k): A.add(name, from_cad(shape), mat, mass=0, group="mark", unit="body")
oro.marking(_P(), ML, 36, 22, "QN060"); b_.m = b_.m-from_cad(oro.plate_recess(ML, 36, 22, .55)); b_.m = b_.m+((box(-4, 0, -20, 27, 41, 8) ^ out)-box(-4, 0, -12.95, 200, 200, 40))-from_cad(oro.plate_recess(ML, 36, 22, .55))
# code, bird
both_ = canopy+glass
for s_, w_ in ((1, "left"), (-1, "right")): A.decal("code_"+w_, both_, text("QN060", 9.5).rotate((0, 0, 180 if s_ > 0 else 0)).translate((3, s_*77, 35)), (0, 0, 1)); A.decal("number_"+w_, both_, text("07", 9.5).rotate((0, 0, 180 if s_ > 0 else 0)).translate((3, s_*91, 35)), (0, 0, 1))     # upright for a person who stands at that side
A.decal("bird", glass, bird(8).translate((44, 0, 40)), (0, 0, 1), "shell")
XT = -100.0                                        # joint of the tail: no printed part is longer than the bed of 256 mm
tong = lambda half, d: ((inn-inn.translate((0, 0, d))) ^ half ^ box(XT, 0, -50, 14, 30, 100))
rear = box(XT-150, 0, -60, 300, 300, 120)
for n, new, half, d in (("canopy", "tail_top", inn-hi, -1.1), ("belly", "tail_low", low, 1.1)):
    p = A.get(n); A.add(new, p.m ^ rear.translate((-.05, 0, 0)), p.mat, "printed", rot=p.rot, note=p.note.split(",")[0]+", 1.05 mm wall; glued on the tongue"); p.m = (p.m-rear)+(tong(half, d)-thr-ins)
A.trim(["tail_"], ["antenna_video"]); A.clean()
A.DRAG = dict(wing=("canopy", "tail_", "nose_glass", "belly", "light_guide", "eye_block", "tip_"), arms=("cover_", "pod_", "cap_"), motors=("motor_",), legs=("shoe_",))
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "draft": A.render([("q1", 28, 12, 1.0), ("q2", 0, 6, 1), ("q3", 90, 4, 1), ("q4", 10, 25, 3.0)], (900, 570), 2, "draft_")
    else:
        A.check(); print("\n".join(A.log[-60:])) if mode == "quick" else None
        if mode != "quick":
            A.write_bom(); print("nodes", A.glb()); A.cut_files(); A.save()
            wt = A.info["mass_total"]; bx = lambda *k: np.array([p.m.bounding_box() for p in A.parts if not (p.group or "").startswith("rotor")]); lo_, hi_ = bx().min(0), bx().max(0); PX, PY = 2*(MX+RP), 2*(MY+RP)
            A.drawing(dict(top=[("h", -PY/2, PY/2, -MX-RP-16, f"{PY:.0f} over propellers"), ("v", -MX, MX, -MY-RP-14, f"{2*MX:.0f}"), ("h", -MY, MY, -MX-RP-40, f"{2*MY:.0f} between motors"), ("v", lo_[0], hi_[3], PY/2+12, f"{hi_[3]-lo_[0]:.0f}")],
                           front=[("h", lo_[1], hi_[4], lo_[2]-14, f"{hi_[4]-lo_[1]:.0f} without propellers"), ("v", lo_[2], hi_[5], PY/2+8, f"{hi_[5]-lo_[2]:.0f}")], side=[("h", -FX, FX, lo_[2]-14, f"{2*FX:.0f} between feet (across {2*FY:.0f})")]),
                      "QN060 Mini", (f"Sizes in mm. Mass {wt:.0f} g, calculated from the design files.", "Four 6 inch propellers. Battery 6S1P, 5.0 Ah, 108 Wh. Feet for Nest S."))
            if mode in ("all", "web"): A.panel()
            if mode == "all": A.render()
