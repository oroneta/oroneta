"""QN100 Plus. The patrol drone: 18 cells in one flat layer under a shell that follows the circles of the propellers, standing carbon blades as arms,
slanted carbon legs that end in one piece with their feet, two 360 degree lenses, a camera and a thermal camera under the brow, two fins with the antennas.
python model.py quick | check | web | all | draft     FINISH=light or dark     PARA=1 adds the parachute pod, an option"""
import os, sys
os.environ.setdefault("FINISH", "light"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "common"), HERE]
import oro, math, re, numpy as np
from oro import MATERIALS
from solids import *
from meshasm import MeshAssembly
if os.environ["FINISH"] == "dark": MATERIALS["graphite"] = ((.026, .026, .034), 0.0, .50, MATERIALS["graphite"][3])
MATERIALS["cells"] = ((0.10, 0.09, 0.16), 0.0, 0.40, 2.5); PARA = os.environ.get("PARA") == "1"
D = "2026-12-25"; CN = "China (unverified)"; DIR = os.path.basename(HERE)
A = MeshAssembly("QN100", "Plus", DIR)
# ---------------------------------------------------------------- bought parts
A.buy("motor", "BrotherHobby Avenger 3110 730KV, 6S", 4, 76.0, 38, "https://rcdrone.top/products/src-162-brotherhobby-avenger-3110-730kv-900kv-motor-cw", "mass and 3.3 kg+ maximum pull from shop; 19 mm bolt circle assumed; price is an estimate", origin=CN)
A.buy("propeller", "HQProp 10x5x3 glass-fibre nylon, 2 CW + 2 CCW", 4, 17.0, 3.5, "https://www.hqprop.com", "estimate, not checked", origin=CN)
A.buy("esc", "Holybro Tekko32 F4 4-in-1 50A AM32, 4-6S, 30.5x30.5 mm", 1, 13.8, 80, "https://www.getfpv.com/holybro-tekko32-50a-4-6s-am32-4-in-1-esc-30-5x30-5-f4-mcu.html", "mass, size and 85.99 USD from shop, "+D, origin=CN)
A.buy("autopilot", "Holybro Pixhawk 6C Mini (ArduPilot)", 1, 39.2, 165, "https://holybro.com/products/pixhawk-6c-mini", "176.99 USD from maker; 53.3x39x16.2 mm and 39.2 g from docs.px4.io", origin=CN, alt="ARK FPV or ARKV6X, USA built (https://arkelectron.com, https://docs.px4.io/main/en/flight_controller/ark_fpv.html)")
A.buy("power", "Power monitor and 5.2 V 5 A step-down for the computer, 12 V 2 A for lights and speaker", 1, 32.0, 45, "generic", "estimate")
A.buy("cell", "Molicel INR-21700-P50B 5000 mAh cell (pack 6S3P, 324 Wh)", 18, 70.0, 5.0, "https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html", "datasheet and shop, "+D, origin="Taiwan (unverified)")
A.buy("pack", "Pack extras for 18 cells: nickel, 6S battery monitor, NTC, XT90, insulating rings, wrap", 1, 75.0, 38, "generic", "estimate")
A.buy("radio", "Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board", 1, 9.0, 45, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz sleeve dipole, flexible, U.FL or SMA lead", 2, 8.0, 9, "generic", "estimate; measure match with a VNA")
A.buy("video", "Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP", 1, 15.0, 30, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("antvideo", "2.4 GHz antenna, U.FL lead", 2, 3.0, 4, "generic", "estimate")
A.buy("fisheye", "Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697)", 2, 16.0, 95, "https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html", "220 deg from maker; mass and price are estimates")
A.buy("thermal", "InfiRay Tiny1-C 256x192 thermal core with USB adapter", 1, 8.0, 250, "https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html", "core 2.5 g from maker, adapter mass estimated; 266 USD at rcdrone.top", origin=CN, alt="Teledyne FLIR Lepton 3.5 160x120, USA (https://www.flir.com/products/lepton/)")
A.buy("flow", "MicoAir MTF-01P optical flow and 12 m lidar", 1, 8.0, 32, "https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor", "mass and price from shop, "+D, origin=CN, alt="ARK Flow, USA (https://arkelectron.com)")
A.buy("landing", "Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave", 1, 1.0, 14, "https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3", "field of view from the seller; mass, size and price are targets, no full data sheet found", origin="China (unverified)", alt="OV9281 camera board with an 850 nm filter; it needs a stronger computer")
A.buy("speaker", "50 mm 8 ohm 5 W waterproof speaker with class D amplifier", 1, 62.0, 18, "generic", "estimate")
A.buy("light", "Two 10 W white LEDs on one aluminium core, with driver", 1, 24.0, 18, "generic", "estimate")
A.buy("signals", "Green strobe, red and green side lights", 1, 4.0, 6, "generic", "estimate")
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin="Czechia (unverified)", alt="already non-Chinese")
A.buy("halt", "Halt: flight termination independent of the autopilot. Own controller, own receiver and own 1S 150 mAh cell", 1, 14.0, 38, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us", alt="ABZ Innovation FTS, 750 USD (https://measur.ca/products/abz-innovation-flight-termination-system)")
A.buy("halt_switch", "Solid-state switch between battery and ESC, 40 V, 120 A, driven only by Halt", 1, 15.0, 22, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 12, 22, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, XT90, 1000 uF 35 V capacitor, connectors, straps, sleeves", 1, 105.0, 30, "generic", "estimate")
A.buy("seal", "EPDM gaskets, coating, pressure vent", 1, 12.0, 12, "generic", "estimate")
A.buy("jetson", "NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD", 1, 125.0, 650, "https://www.forecr.io", "module 28 g, 399 USD; carrier 91x61 mm, 43 g; heat sink 49 g; SSD 5 g; prices of the small parts are estimates", origin="module USA design, carrier Turkey (unverified)", alt="already non-Chinese")
A.buy("ave", "Seeed XIAO ESP32S3 (runs Ave), with two 1 kOhm resistors", 1, 3.0, 8, "https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html", "size from shop; mass is an estimate", origin=CN, alt="own board with an ESP32-S3 module; the chip maker is also Chinese")
A.buy("gnss", "ARK RTK GPS (u-blox F9P) with a two-band patch antenna", 1, 45.0, 640, "https://arkelectron.com/product/ark-rtk-gps/", "16 g and 615 to 670 USD from maker; 25 g of antenna is an estimate; own housing 4 g", origin="USA, receiver from Switzerland", alt="already non-Chinese")
A.buy("front_camera", "Arducam IMX477 board with 90 deg M12 lens", 1, 8.0, 60, "https://www.arducam.com", "estimate", origin=CN)
A.buy("fan", "Fan 30x30x8 mm, 12 V, coated, side by side on the plate", 2, 6.0, 8, "generic", "estimate; flow to measure")
A.buy("small", "Small screws, inserts, nuts and glue that are not drawn", 1, 16.0, 6, "generic", "estimate")
# ---------------------------------------------------------------- shape
U = lambda L: Man.batch_boolean(list(L), m3.OpType.Add); uni = U
MX, MY = 134., 180.; MOT = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; RP = 127.; ZM = 17.; FX, FY = 105.1, 130.; ZF = -68.; WALL = 1.2
#      x     roof  spine edge   spine foot  wing edge above  shoulder    below         keel
ROW = [(192, 25.5, 17, 24.5,   25, 20.5,   28, 18.5,        31, 13,     28, 6,        18, 3),
       (160, 33.0, 23, 31.5,   33, 21.5,   36, 17.5,        40, 8.5,    34, -5,       24, -8.5),
       (112, 42.5, 29, 40.5,   41, 21.0,   45, 15.6,        52, 5.0,    45, -12.2,    38, -14.4),
       (62,  49.0, 32, 47.0,   47, 20.0,   73, 15.0,        80, 3.0,    73, -12.8,    65, -14.4),
       (18,  51.0, 33, 49.0,   49, 19.6,   107.5, 14.7,     116, 2.0,   107.5, -12.8, 99, -14.4),
       (-8,  51.0, 33, 49.0,   49, 19.4,   112, 14.4,       124, 1.6,   112, -12.6,   101, -14.4),
       (-32, 49.5, 32, 47.5,   48, 19.2,   107.5, 14.6,     116, 1.6,   107.5, -12.8, 99, -14.4),
       (-74, 44.0, 30, 42.0,   44, 18.8,   73, 14.9,        80, 2.0,    73, -12.8,    65, -14.4),
       (-116, 36.5, 26, 34.5,  37, 18.0,   40, 14.9,        47, 3.0,    41, -12.2,    34, -14.0),
       (-158, 27.0, 19, 25.5,  27, 16.0,   30, 13.0,        35, 4.0,    29, -8.0,     22, -9.5),
       (-192, 18.5, 11, 17.5,  15, 13.0,   18, 11.0,        21, 6.0,    17, 0.5,      9, 0.0)]
from scipy.interpolate import PchipInterpolator
R = [(r[0], sym([(0, r[1]), (r[2], r[3]), (r[4], r[5]), (r[6], r[7]), (r[8], r[9]), (r[10], r[11]), (r[12], r[13]), (0, r[13])])) for r in ROW][::-1]
out, inn = shell(R, 1.2, 7, (1.2, 1.2)); X_ = [r[0] for r in ROW][::-1]; f = lambda k: PchipInterpolator(X_, [r[k] for r in ROW][::-1]); W, ZE, RO = f(8), f(9), f(1)
# ---- brow: roof runs forward, the face below falls back, so that the camera shows from three quarters
fc = lambda d: Man.extrude(poly([(300, 19.6-d*.4), (189, 19.6-d*.4), (166-d, 9), (158-d, -30), (300, -30)]), 400).rotate((90, 0, 0)).translate((0, 200, 0))
out = out-fc(0); inn = inn-fc(1.3); skin = out-inn
xs = np.linspace(-200, 200, 81); lowr = lambda dz: loft_v(np.array([(x, y, z) for x in xs for y, z in ((-200, -80), (200, -80), (200, float(ZE(np.clip(x, -192, 192)))+dz), (-200, float(ZE(np.clip(x, -192, 192)))+dz))]), 4)
low, lowl = lowr(-.9), lowr(.9)
vis = Man.extrude(poly([(260, 70), (150, 70), (137, 36), (112, 25), (60, 17), (-96, 0), (60, -17), (112, -25), (137, -36), (150, -70), (260, -70)]), 200)
slits = Man.batch_boolean([box(x, 0, -4.2, 4.0, 300, 8.4).rotate((0, 18, 0)).translate((0, 0, 0)) for x in ()] or [Man.batch_boolean([Man.extrude(poly([(x-6, 24), (x-2.8, 24), (x+2.2, 33), (x-1, 33)]), 300).rotate((90, 0, 0)).translate((0, 150, 0)) for x in xx], m3.OpType.Add) for xx in ((96, 103, 110), (-104, -111, -118, -125))], m3.OpType.Add)
up_ = (skin-lowl); line = (skin ^ lowl)-low; bel = skin ^ low
glass = (up_ ^ vis)-slits; canopy = up_-vis-slits; frontl = box(62, 0, -60, 212, 400, 120)
# ---------------------------------------------------------------- battery: 18 cells across, one layer
XC = -6.
CH = [(XC+s*(10.9+21.8*c), -70.3*n/2+70.3*k) for c, n in enumerate((3, 2, 2, 1, 1)) for s in (1, -1) for k in range(n)]; assert len(CH) == 18
for i, (x, y) in enumerate(CH): A.unit("cell", f"cell_{i+1}", Man.cylinder(70.0, 10.8).rotate((-90, 0, 0)).translate((x, y+.15, 0)), "cells", group="pack", unit="battery")
# ---------------------------------------------------------------- two thin plates over and under the cells
xo = np.linspace(-116, 103, 60); side = [(x, float(W(x))-15.5) for x in xo]; pl = poly([(x, y) for x, y in side]+[(x, -y) for x, y in side[::-1]]); hol = CS.batch_boolean([circ(XC+x, y, r) for x, y, r in ((0, 0, 15), (0, 38, 13), (0, -38, 13), (38, 0, 15), (-38, 0, 15), (74, 0, 13), (-74, 0, 13), (36, 34, 10), (36, -34, 10), (-36, 34, 10), (-36, -34, 10), (0, 72, 13), (0, -72, 13), (22, 54, 7), (22, -54, 7), (-22, 54, 7), (-22, -54, 7), (56, 18, 7), (56, -18, 7), (-56, 18, 7), (-56, -18, 7))], m3.OpType.Add)
ZU, ZL = 11.1, -12.2
# ---------------------------------------------------------------- arms
M = np.array([MX, MY]); rh = lambda w, h, e=0: np.array([(0, h/2-e), (w*.30-e*.6, h/2-e), (w/2-e*1.2, 0), (w*.30-e*.6, -h/2+e), (-w*.30+e*.6, -h/2+e), (-w/2+e*1.2, 0), (-w*.30+e*.6, h/2-e)])[::-1]
def strut(root, z0, z1, w0, h0, w1, h1, inside, flare=1.0):
    """root: point on the body edge (first quadrant), z0 height there, z1 at the motor"""
    r = np.array(root, float); L = np.linalg.norm(M-r); u = (M-r)/L; at = lambda s, z: np.array([*(r+u*s), z]); S = [-15, -5, 7, 24, L*.5, L-24, L-6]; k = [0, .10, .24, .45, .72, .95, 1.]
    w = [w0*flare, w0*(.2+.8*flare), w0*.78, w0*.56, (w1+w0*.45)/2, w1, w1]; h = [h0, h0*.99, h0*.95, h0*.9, (h0*.86+h1)/2, h1, h1]; z = [z0+(z1-z0)*sm_(q) for q in k]
    Q = [at(s, zz) for s, zz in zip(S, z)]; o = sweep(Q, [rh(a, b) for a, b in zip(w, h)]); i = sweep(Q, [rh(a, b, .8) for a, b in zip(w, h)])
    ts = np.linspace(-inside, L+6, 40); zz = np.interp(ts, S, z); hh = np.interp(ts, S, h)*.5-1.2; hh = np.where(ts < -8, 10.9, np.minimum(hh, 12.0)); zz = np.where(ts < -8, -.05, zz); c = poly([(a, b+d) for a, b, d in zip(ts, zz, hh)]+[(a, b-d) for a, b, d in list(zip(ts, zz, hh))[::-1]])
    a = math.degrees(math.atan2(u[1], u[0])); T = lambda m: m.rotate((90, 0, 0)).rotate((0, 0, a)).translate((r[0], r[1], 0)); bl = lambda e, t: T(Man.extrude(c.offset(e, m3.JoinType.Miter) if e else c, t).translate((0, 0, -t/2)))
    rb = lambda t=4.0: T(Man.extrude(poly([(-inside+.5, ZU), (-3, ZU), (-3, ZL+1), (-inside+.5, ZL+1)]), 13).translate((0, 0, -6.5)))-bl(.08, t+.1); return o, i, bl, rb, c, np.column_stack([[u[0], u[1], 0], [0, 0, 1.], [u[1], -u[0], 0], [r[0], r[1], 0]]), L
sm_ = lambda t: t*t*(3-2*t); ZP = ZM-9.5
front = [strut((91.5, 60), 4.6, ZP, 46, 25, 14, 18, 21, 1.25)]; rear = [strut((103., 51.), 5.0, ZP, 34, 21, 13, 16.5, 13.5, 1.0), strut((42., 100.), -.5, ZP, 34, 21, 13, 15.5, 14, 1.0)]
pod = cyl(MX, MY, ZM-7, ZM, 19.8)+cyl(MX, MY, ZM-19, ZM-7, 15.0, 19.8)-cyl(MX, MY, ZM-5, ZM+1, 5)
# ---- leg: a flat blade that holds the x axis and leans inwards to the foot
q0, q1 = np.array([MX, MY-3, ZM-15.]), np.array([FX, FY, ZF]); d = np.array([0, q1[1]-q0[1], q1[2]-q0[2]]); Lq = np.linalg.norm(d); e2 = d/Lq; e3 = np.cross([1., 0, 0], e2); TL = np.column_stack([[1., 0, 0], e2, e3, [0, q0[1], q0[2]]])
lp = poly([(MX-15, -9), (MX+14, -9), (MX+15, 5), (MX+3, 24), (FX+10, Lq-22), (FX+5.5, Lq-4.5), (FX-5.5, Lq-4.5), (FX-7, Lq-20), (MX-20, 20), (MX-17, 5)]); lp = lp.offset(-3, m3.JoinType.Round).offset(3, m3.JoinType.Round)
leg = lambda e, t: Man.extrude(lp.offset(e, m3.JoinType.Miter) if e else lp, t).translate((0, 0, -t/2)).transform(TL)
# ---------------------------------------------------------------- the real cut: blades that do not cross, slots for each other
def inv(Q): R3 = Q[:, :3].T; return np.column_stack([R3, -R3@Q[:, 3]])
def shadow(solid, Q, t):
    """Outline of what a solid takes from a flat plate of thickness t that lies in the frame Q"""
    return (solid.transform(inv(Q)) ^ box(0, 0, -t/2, 900, 900, t)).project()
flat = lambda c, t, Q: Man.extrude(c, t).translate((0, 0, -t/2)).transform(Q); LT = 5.0; pins = lambda P_, r, L_, Q: uni([cyl(x, y, -L_/2, L_/2, r) for x, y in P_]).transform(Q)
def prepare(ST, front_):
    G = []; prev = []; t = 5.0 if front_ else 4.0
    for o, i, bl, rb, c, Q, L in ST:
        ends = cyl(MX, MY, ZM-3, ZM+20, 60)
        for p_ in prev: ends = ends+flat(p_[0].offset(.3, m3.JoinType.Miter), t+.5, p_[1])
        c2 = c-shadow(ends, Q, t); c2 = max(c2.decompose(), key=lambda q: q.area()); b = c2.bounds(); hp = [(b[0]+5.5, 0.0)]; tipx = b[2]
        sp = [s_ for s_ in np.linspace(L-34, L-8, 14) if (c2 ^ circ(s_, float(np.interp(s_, [0, L], [0, 0])), .1)).area() >= 0]; k = [L-16.0] if prev else [L-15.0, L-27.0]
        ctr = lambda s_: (lambda q: (q[1]+q[3])/2)((c2 ^ box2(s_, 0, 1, 200)).bounds()); k = [(min(s_, tipx-4), ctr(min(s_, tipx-4))) for s_ in k]
        c3 = c2-circ(*hp[0], 1.6)-CS.batch_boolean([circ(x, y, 1.3) for x, y in k], m3.OpType.Add); prev.append((c2, Q)); G.append(dict(t=t, o=o, i=i, rb=rb, c=c3, solid=c2, Q=Q, L=L, root=hp, pod=k))
    slotb = uni([flat(g["solid"].offset(.1, m3.JoinType.Miter), t+.2, g["Q"]) for g in G]); lc = lp-shadow(slotb, TL, LT); lc = max(lc.decompose(), key=lambda q: q.area()); lq = [(MX+7, 3.0), (MX-9, 3.0)]
    return G, slotb, lc-CS.batch_boolean([circ(x, y, 1.3) for x, y in lq]+[circ(FX, Lq-13, 1.3)], m3.OpType.Add), lq
sc8 = lambda a, b_, c=.45: np.array([(a, b_*c), (a*c, b_), (-a*c, b_), (-a, b_*c), (-a, -b_*c), (-a*c, -b_), (a*c, -b_), (a, -b_*c)])[::-1]
def legc(v):
    """Middle of the blade at the length v, and half its width there"""
    b = (lp ^ box2(FX, v, 200, .1)).bounds(); return np.array([(b[0]+b[2])/2, q0[1]+e2[1]*v, q0[2]+e2[2]*v]), (b[2]-b[0])/2
FP = [(*legc(Lq-v), hx, hz, c) for v, hx, hz, c in ((40, .15, 2.55, .97), (24, .7, 4.0, .75), (11, 1.4, 5.8, .55))]; FP = [(p, w+a, hz, c) for p, w, a, hz, c in FP]+[(np.array([FX, FY, ZF+2.2]), 7.4, 7.4, .5)]
shoe = sweep([p for p, *_ in FP], [sc8(b_, a, c) for _, a, b_, c in FP], up=(1, 0, 0))                    # the foot grows out of the blade: same middle, same width, same lean
shoe = shoe+((shoe ^ ball(FX, FY, ZF+3, 13))+cyl(FX, FY, ZF, ZF+3.5, 7.0)).hull(); shoe = shoe ^ box(FX, FY, ZF, 90, 90, 90)            # and closes down on the contact, flat
prt = lambda name, m, mat, pn, g, un, rot=(0, 0, 0), fill=1.0, note="": A.add(name, m, mat, "printed", pn=pn, rot=rot, fill=fill, note=note, group=g, unit=un)
fast = lambda name, m, mass, g, un, mat="steel": A.add(name, m, mat, "fastener", mass=mass, group=g, unit=un)
KIT = {True: prepare(front, True), False: prepare(rear, False)}
bearing = uni([cyl(MX+9.5*math.cos(t), MY+9.5*math.sin(t), ZM-30, ZM+1, 1.6)+cyl(MX+9.5*math.cos(t), MY+9.5*math.sin(t), ZM-40, ZM-5, 3.0) for t in np.radians((45, 135, 225, 315))])
for k, (sx, sy) in enumerate(QUAD):
    T = lambda m: mir(m, sx < 0, sy < 0); g = f"arm{k}"; h = "a" if sx*sy > 0 else "b"; i = MOT.index((sx*MX, sy*MY))+1; e_ = "front" if sx > 0 else "rear"; G, slotb, lc, lq = KIT[sx > 0]; near = cyl(MX, MY, -60, 60, 24)
    legm = flat(lc, LT, TL); legh = flat(lp.offset(.1, m3.JoinType.Miter), LT+.2, TL); ap = uni([pins(q["pod"], 1.25, 26, q["Q"]) for q in G]); lpn = pins(lq, 1.25, 30, TL)
    for n, q in enumerate(G):
        nm = f"arm_blade_{e_}"+("_"+"ab"[n] if len(G) > 1 else ""); A.add(f"{nm}_{i}", T(flat(q["c"], q["t"], q["Q"])), "carbon", "cut", pn=nm, face=(q["c"], q["t"]), note=f"quasi-isotropic carbon plate {q['t']:.0f} mm", group=g, unit="arms")
    A.add(f"leg_blade_{i}", T(legm), "carbon", "cut", pn=f"leg_blade_{e_}", face=(lc, LT), note="quasi-isotropic carbon plate 5 mm", group=g, unit="legs")
    O_, I_ = uni([q["o"] for q in G]), uni([q["i"] for q in G]); pd = (pod+(O_ ^ near))-slotb-legh-cyl(MX, MY, ZM, ZM+30, 60)-bearing-uni([pins(q["pod"], 1.3, 60, q["Q"]) for q in G])-pins(lq, 1.3, 60, TL)
    lamp = pd ^ box(MX+100+5, MY, 0, 200, 200, 13) ^ box(0, 0, 5, 900, 900, 5)
    if sx > 0 and not lamp.is_empty(): pd = pd-lamp; A.add("side_light_"+("left" if sy > 0 else "right"), T(lamp), "light_red" if sy > 0 else "light_green", mass=0, group=g, unit="lights")
    prt(f"pod_{i}", T(pd), "pa_cf", f"pod_{e_}_{h}", g, "arms", (180, 0, 0), .62, "PA6-CF, 4 walls, 35 % infill"); prt(f"arm_cover_{i}", T(O_-I_-near-slotb)-out, "shell", f"arm_cover_{e_}_{h}", g, "arms", (0, 0, 0), 1, "ASA, 0.8 mm wall: carries no load"+("" if sx > 0 else ". Two loose pieces in the file"))
    for n, q in enumerate(G):
        rb = q["rb"](q["t"])-pins(q["root"], 1.6, 60, q["Q"]); pn = f"root_{e_}_{h}"+("_"+"ab"[n] if len(G) > 1 else ""); sc_ = [np.array(q["Q"])@np.array([x, 0, s*4.3, 1]) for x in (-.5*(9+(21 if sx > 0 else 13.5))+1.5,) for s in (1, -1)]
        q["sc"] = sc_; rb = rb-uni([cyl(v[0], v[1], -40, 40, 1.05) for v in sc_]); prt(pn+"_"+str(i), T(rb) ^ inn, "pa_cf", pn, g, "frame", (90, 0, 0), .85, "PA6-CF, 6 walls, 60 % infill"); fast(f"root_pin_{i}_{n}", T(pins(q["root"], 1.5, 14, q["Q"])), 1.1, g, "arms")
        fast(f"root_screws_{i}_{n}", T(uni([cyl(v[0], v[1], ZU-6, ZU+.8, 1.0)+cyl(v[0], v[1], ZU+.8, ZU+1.9, 1.9)+cyl(v[0], v[1], ZL, ZL+6, 1.0) for v in sc_])), 4*.4, g, "frame")
    fast(f"pod_pins_{i}", T((ap+lpn) ^ pod), 2.0, g, "arms"); fast(f"motor_screws_{i}", T(uni([cyl(MX+9.5*math.cos(t), MY+9.5*math.sin(t), ZM-6.8, ZM-5, 2.7)+cyl(MX+9.5*math.cos(t), MY+9.5*math.sin(t), ZM-5, ZM+3, 1.5) for t in np.radians((45, 135, 225, 315))])-slotb), 4*.7, f"rotor{i-1}", "arms")
    prt(f"shoe_{i}", T(shoe-legh-(ball(FX, FY, ZF+1.4, 6.3) ^ box(FX, FY, ZF-12, 30, 30, 12.05))-uni([cyl(FX, Lq-13, -15, 15, 1.3).transform(TL)])), "petg", "shoe", g, "legs", (0, 0, 0), .95, "PETG, solid: keeps the contact away from the carbon"); fast(f"foot_contact_{i}", T(ball(FX, FY, ZF+1.4, 6.2) ^ box(FX, FY, ZF-12, 30, 30, 12)), 3.0, g, "legs", "gold")
LUG = [(112, 36), (66, 66), (24, 103), (-62, 81), (-138, 25)]; LUG = [(x, s*y) for x, y in LUG for s in (1, -1)]; zs = lambda x: float(ZE(x))
TAB = CS.batch_boolean([poly([(sx*x, sy*y) for x, y in [(np.array(q["Q"])@np.array([a_, 0, b_, 1]))[:2] for a_, b_ in ((-16, -8), (-16, 8), (-4, 8), (-4, -8))]]) for sx, sy in QUAD for q in KIT[sx > 0][0]], m3.OpType.Add); BLS = uni([mir(flat(q["c"].offset(.3, m3.JoinType.Miter), q["t"]+.6, q["Q"]), sx < 0, sy < 0) for sx, sy in QUAD for q in KIT[sx > 0][0]]); PL = (pl+TAB)-hol-(BLS ^ box(0, 0, ZU, 900, 900, .8)).project()-(BLS ^ box(0, 0, ZL, 900, 900, 1.0)).project(); PL = max(PL.decompose(), key=lambda q: q.area())
PH = CS.batch_boolean([circ(sx*v[0], sy*v[1], 1.1) for sx, sy in QUAD for q in KIT[sx > 0][0] for v in q["sc"]], m3.OpType.Add); LG = CS.batch_boolean([circ(x, y, 5.2) for x, y in LUG], m3.OpType.Add); PL = PL-PH-LG
A.add("plate_top", Man.extrude(PL, .8).translate((0, 0, ZU)), "carbon", "cut", face=(PL, .8), note="3K carbon plate 0.8 mm", group="frame", unit="frame"); A.add("plate_low", Man.extrude(PL, 1.0).translate((0, 0, ZL)), "carbon", "cut", face=(PL, 1.0), note="3K carbon plate 1.0 mm", group="frame", unit="frame")
# ---------------------------------------------------------------- shells, in halves for a bed of 256 mm
XJ = -22.0; rear_ = box(XJ-300, 0, -200, 600, 600, 400); tongue = lambda up: ((inn-(inn.translate((0, 0, -1.1 if up else 1.1)))) ^ box(XJ, 0, 0 if up else -60, 14, 190, 60))
boss_u = uni([cyl(x, y, zs(x)+.95, 60, 3.4) for x, y in LUG]) ^ inn; boss_l = uni([cyl(x, y, -60, zs(x)+.9, 3.6) for x, y in LUG]) ^ inn
hole_u = uni([cyl(x, y, zs(x), zs(x)+6.2, 1.6) for x, y in LUG]); hole_l = uni([cyl(x, y, -60, 60, 1.35)+cyl(x, y, -60, zs(x)-6.5, 2.5) for x, y in LUG])
can = (canopy+(boss_u ^ canopy.hull()))-hole_u; bel = (bel+(line-frontl)+boss_l)-hole_l-uni([cyl(x, s*y, -40, 0, 1.6) for x, y in ((40, 60), (-52, 60), (0, 0)) for s in (1, -1)])
prt("canopy_front", (can-rear_)+(tongue(True)-vis), "shell", "canopy_front", "shell", "body", (0, 0, 0), 1, "ASA light grey, 1.2 mm wall. Two loose pieces, left and right, glued on the glass"); prt("canopy_rear", can ^ rear_, "shell", "canopy_rear", "shell", "body", (0, 0, 0), 1, "ASA light grey, 1.2 mm wall; glued on the tongue")
prt("nose_glass", glass, "visor", "nose_glass", "shell", "body", (0, 0, 45), 1, "PETG black, polished and lacquered"); prt("belly_front", (bel-rear_)+tongue(False), "graphite", "belly_front", "shell", "body", (0, 0, 0), 1, "ASA graphite, 1.2 mm wall"); prt("belly_rear", bel ^ rear_, "graphite", "belly_rear", "shell", "body", (0, 0, 0), 1, "ASA graphite, 1.2 mm wall; glued on the tongue")
prt("light_guide", line ^ frontl, "violet_light", "light_guide", "shell", "lights", (0, 0, 0), 1, "PETG clear or violet, over a violet LED strip")
fast("shell_screws", [cyl(x, y, zs(x)-9, zs(x)-6.6, 2.3)+cyl(x, y, zs(x)-6.6, zs(x)+4, 1.2) for x, y in LUG if zs(x)-9 > float(f(13)(x))-.5]+[cyl(x, y, float(f(13)(x))+2.0, zs(x)+4, 1.2) for x, y in LUG if zs(x)-9 <= float(f(13)(x))-.5], len(LUG)*.55, "shell", "body"); fast("shell_inserts", [cyl(x, y, zs(x)+1, zs(x)+6, 1.58)-cyl(x, y, zs(x), zs(x)+8, 1.22) for x, y in LUG], len(LUG)*.25, "shell", "body", "brass")
SH = ["canopy_", "nose_glass", "belly_", "light_guide"]; A.trim(SH, ["arm_blade", "root_", "arm_cover", "plate_", "cell_"])
# ---------------------------------------------------------------- motors, propellers
b0, bl0, sh0 = [from_cad(q) for q in oro.motor(0, 0, 0, 37.3, 25, 5, 9, mount=(19, 3))]; q = from_cad(oro.prop(0, 0, 25.2, 254, 127, 3, 20, 7.5, cw=-1, chord=27, rot=0), .06).simplify(.05); t = cyl(0, 0, 0, 80, 200)-cyl(0, 0, -1, 81, RP-13); PR = {False: (q-t, q ^ t), True: ((q-t).mirror((0, 1, 0)), (q ^ t).mirror((0, 1, 0)))}
for i, (x, y) in enumerate(MOT):
    at = (x, y, ZM); g = f"rotor{i}"; un, pu = f"motor_{i+1}", f"propeller_{i+1}"; r = (0, 0, [25, 70, 150, 40][i]); q, t = PR[i < 2]; A.disc(x, y, ZM+29.5, RP, 9)
    A.unit("motor", un+"_base", b0.translate(at)-A.get(f"motor_screws_{i+1}").m, "motor", group=g, unit=un); A.add(un+"_bell", bl0.translate(at), "motor", mass=0, group=g, unit=un); A.add(un+"_shaft", sh0.translate(at), "steel", mass=0, group=g, unit=un); A.add(un+"_ring", (cyl(0, 0, 4.6, 6.0, 19.2)-cyl(0, 0, 4, 7, 17.6)).translate(at), "violet_light", mass=.2, group=g, unit=un)
    A.unit("propeller", pu, q.rotate(r).translate(at), "blade", group=g, unit=pu); A.add(f"proptip_{i+1}", t.rotate(r).translate(at), "throat", mass=0, group=g, unit=pu)
# ---------------------------------------------------------------- inside
Z = ZU+1.6; Z0 = ZU+.8
def dev(key, name, m, mat, un, grp=None): A.unit(key, name, m, mat, group=grp or name, unit=un)
dev("jetson", "computer", box(2, 0, Z, 91, 61, 1.6, 1), "pcb", "computer"); A.add("computer_parts", box(2, 0, Z+1.61, 88, 58, 17.3, 1), "chip", mass=0, group="computer", unit="computer"); A.add("computer_fins", uni([box(4, i*3.4, Z+22, 58, 1.2, 12) for i in range(-5, 6)]+[box(4, 0, Z+19.2, 58, 38, 2.9)]), "aluminium", mass=0, group="computer", unit="computer")
for k, s in enumerate((1, -1)): y = s*15.4; dev("fan", f"fan_{k+1}", box(-50, y, Z, 8, 30, 30)-axx(-55, -45, y, Z+15, 14)+axx(-53, -47, y, Z+15, 7)+uni([box(-48.5, y, Z+13.8, 2, 28.6, 2.4), box(-48.5, y, Z+.6, 2, 2.4, 28.6)]), "chip", "body")
dev("autopilot", "autopilot", box(76, 0, Z, 53.3, 39, 16.2, 2), "belly", "autopilot"); dev("gnss", "gnss", box(63, 0, Z+17.5, 24, 34, 8, 1), "belly", "gnss"); dev("halt", "halt_board", box(89, 0, Z+17.5, 21, 30, 7, 1), "throat", "halt")
dev("esc", "esc", box(-79, 0, Z, 45, 45, 1.6, 1), "pcb", "esc"); A.add("esc_parts", box(-79, 0, Z+1.61, 42, 42, 6, 1), "chip", mass=0, group="esc", unit="esc"); dev("power", "power", box(-79, 0, Z+9, 40, 36, 12, 1), "chip", "power"); dev("radio", "radio", box(-122, 0, Z, 36, 36, 1, 1), "pcb", "radio"); A.add("radio_parts", box(-122, 0, Z+1.01, 33, 33, 5, 1), "chip", mass=0, group="radio", unit="radio")
dev("halt_switch", "halt_switch", box(-122, 0, Z+7, 26, 33, 8, 1), "chip", "halt"); dev("video", "video", box(131, 0, 8.7, 45, 60, 12, 1), "aluminium", "video"); dev("speaker", "speaker", cyl(121, 0, -10.0, 8.5, 16.6), "chip", "speaker"); dev("charge", "charge", box(-156, 0, 7, 20, 32, 7, 1), "pcb", "charge"); dev("ave", "ave", box(-154, 0, 15, 21, 17.8, 4), "pcb", "ave"); dev("rid", "remote_id", box(-174, 0, 8, 13, 24, 4), "throat", "remote_id"); dev("rc", "rc", box(-154, 0, 20, 18, 11, 2.4), "pcb", "pilot_link")
dev("flow", "flow", box(-157, 0, -6.9, 13, 24, 10), "chip", "flow")
prt("tail_tray", (box(-150, 0, 5.3, 56, 30, 1.5, 3) ^ inn)-box(-157, 0, -8, 16, 27, 40), "petg", "tail_tray", "tail_tray", "frame", (0, 0, 0), 1, "PETG 1.5 mm: holds charge board and Ave")
YC, ZC, XF = -7.6, 6.0, 181.
fr = Man.extrude(poly([(-25, 15), (-21, 18.7), (21, 18.7), (25, 15), (23, -4), (17, -8.2), (-17, -8.2), (-23, -4)]), 40).rotate((90, 0, 90)).translate((138, 0, 0)) ^ Man.extrude(poly([(100, 30), (178, 30), (178, 17), (171, -20), (100, -20)]), 200).rotate((90, 0, 0)).translate((0, 100, 0)); fr = fr-(inn ^ box(0, 0, -50, 2*154.6, 300, 100))
prt("eye_block", fr-axx(100, 220, YC, ZC, 12.7)-axx(100, 220, 14.2, 9.5, 6.5)-box(172, 13.6, -4.6, 20, 13, 4.4)-axx(100, 158, YC, ZC, 14), "visor", "eye_block", "face", "body", (0, 90, 0), .4, "PETG black, 3 walls, 15 % infill"); A.trim(SH, ["eye_block"])
dev("front_camera", "camera_board", box(158, YC, ZC-12, 4, 24, 24), "pcb", "camera", "face"); A.add("camera_barrel", axx(160.2, XF, YC, ZC, 12.5)-axx(XF-5, XF+1, YC, ZC, 9.2, 11), "alu_black", mass=0, group="face", unit="camera"); A.add("camera_ring", axx(XF+.02, XF+.9, YC, ZC, 12.5)-axx(XF-1, XF+2, YC, ZC, 11.2), "aluminium", mass=0, group="face", unit="camera"); A.add("camera_glass", ball(XF-18, YC, ZC, 17.5) ^ axx(XF-6, XF+10, YC, ZC, 9.1), "lens", mass=0, group="face", unit="camera")
dev("thermal", "thermal_board", box(158, 14.2, .5, 4, 17, 17), "chip", "thermal", "face"); A.add("thermal_barrel", axx(160.2, 178.6, 14.2, 9.5, 6.3)-axx(177, 180, 14.2, 9.5, 4.8), "alu_black", mass=0, group="face", unit="thermal"); A.add("thermal_glass", axx(176.6, 177, 14.2, 9.5, 4.7), "lens", mass=0, group="face", unit="thermal"); dev("light", "light_bar", box(171.6, 13.6, -4.4, 5, 12.6, 4, .8), "light", "lights", "face"); A.trim(SH, ["camera_", "thermal_"])
def fish(name, x, z, up, un):
    T = lambda m: (m if up else m.rotate((180, 0, 0))).translate((x, 0, z)); hs = T(cyl(0, 0, -14, 3, 16.5, 12.6)-cyl(0, 0, -20, 4, 10.6)); A.unit("fisheye", name+"_board", T(box(0, 0, -20, 24, 25, 1.6)), "pcb", group=name, unit=un); A.add(name+"_barrel", T(cyl(0, 0, -18.4, 4, 10.4)), "alu_black", mass=0, group=name, unit=un); A.add(name+"_lens", T(ball(0, 0, 1, 9.0) ^ cyl(0, 0, 4, 14, 9)), "lens", mass=0, group=name, unit=un); return hs
hs = fish("eye_top", 122, 43.2, True, "eye_top"); prt("eye_top_ring", hs-inn, "graphite", "eye_top_ring", "eye_top", "eye_top", (0, 0, 0), 1, "ASA graphite"); hb = fish("eye_low", -128, -14.8, False, "eye_low"); prt("eye_low_ring", hb-inn, "graphite", "eye_low_ring", "eye_low", "eye_low", (180, 0, 0), 1, "ASA graphite"); A.trim(SH, ["eye_"])
# ---------------------------------------------------------------- fins with the 868 MHz antennas
sec = lambda c, h: np.array([(.5, .06), (.30, .40), (.05, .5), (-.30, .32), (-.5, .05), (-.5, -.05), (-.30, -.32), (.05, -.5), (.30, -.40), (.5, -.06)])*[c, h]
for s in (1, -1):
    n = "left" if s > 0 else "right"; F = [(np.array([-140., s*31, 8.]), 64, 8), (np.array([-170., s*43, 44.]), 40, 6), (np.array([-196., s*54, 78.]), 18, 4)]; c0, c1, c2 = [q for q, _, _ in F]; fin = loft_v(np.array([c+np.array([a, b, 0]) for c, L_, h in F for a, b in sec(L_, h)]), 10); w = lambda r: rod(c0+(c1-c0)*.42, c1, r)+rod(c1, c1+(c2-c1)*.9, r)
    prt(f"fin_{n}", fin-out-w(1.4), "shell", f"fin_{n}", "fin"+n, "fins", (90, 0, 0), .5, "ASA, never carbon filled: it holds an antenna"); A.unit("ant868", "antenna_"+("flock" if s > 0 else "backbone"), w(1.2)-out, "rubber", group="fin"+n, unit="antenna_"+("flock" if s > 0 else "backbone")); A.unit("antvideo", f"antenna_video_{n}", rod((32, s*85, -2), (52, s*75, -2), 1.2), "rubber", unit="video")
strobe = ball(-60, 0, float(RO(-60))-6.0, 9.5) ^ cyl(-60, 0, float(RO(-60))-4, 80, 6.0); A.unit("signals", "strobe", strobe-inn.translate((0, 0, -2)), "light_green", group="strobe", unit="lights"); A.trim(SH, ["strobe"])
if PARA:                                         # option: parachute pod on the back, over the fans, on four posts that stand on the upper plate
    A.buy("parachute", "Parachute with spring launcher for 3 to 4 kg, no pyrotechnics, with pod, posts and lines", 1, 210.0, 420, "generic", "target: no product chosen yet", origin="to choose"); PX = -8.; zr = float(RO(PX))-1.0
    pod_ = loft_x([(PX-62, sym([(0, zr+4), (22, zr+3), (30, zr+1), (24, zr-4), (0, zr-4)])), (PX-40, sym([(0, zr+30), (24, zr+28), (36, zr+14), (33, zr-4), (0, zr-4)])), (PX+30, sym([(0, zr+30), (24, zr+28), (36, zr+14), (33, zr-4), (0, zr-4)])), (PX+66, sym([(0, zr+4), (22, zr+3), (30, zr+1), (24, zr-4), (0, zr-4)]))], 5)
    lid = box(0, 0, zr+22, 900, 900, 60); posts = uni([cyl(x, s*34, Z0+.05, zr+6, 3.0) for x in (24, -38) for s in (1, -1)])
    A.unit("parachute", "parachute_pod", (pod_-out-lid)-posts, "graphite", group="para", unit="parachute"); A.add("parachute_lid", (pod_ ^ lid), "shell", mass=0, group="para", unit="parachute"); A.add("parachute_posts", posts, "aluminium", mass=0, group="para", unit="parachute"); A.trim(["parachute_pod"], ["strobe"]); A.trim(SH, ["parachute_posts"])
# ---------------------------------------------------------------- wiring, code, bird, marking plate
def wire(p, r): return uni([rod(a, b, r) for a, b in zip(p, p[1:])]+[ball(*q, r) for q in p[1:-1]])
A.unit("wiring", "main_leads", uni([wire([(-103, s*22, Z+4), (-103.5, s*30, Z+2), (-86, s*36, Z+2)], 1.8) for s in (1, -1)]), "rubber", group="esc", unit="wiring")
cab = U([A.get("canopy_front").m, A.get("canopy_rear").m]); flat_ = lambda s, r, x, y: s.rotate((0, 0, r)).translate((x, y, 60)) ^ box(0, 0, 0, 500, 500, 60)
for s in (1, -1): n = "left" if s > 0 else "right"; A.decal("code_"+n, cab, flat_(text("QN100", 17), 180 if s > 0 else 0, 14 if s > 0 else -26, s*76), (0, 0, 1)); A.decal("number_"+n, cab, flat_(text("07", 17), 180 if s > 0 else 0, -42 if s > 0 else 30, s*76), (0, 0, 1))   # code first, then number, for a person on that side
A.decal("bird", A.get("nose_glass").m, bird(10).translate((74, 0, 60)), (0, 0, 1), "shell")
from build123d import Location
ML = Location((20, 0, -14.45), (180, 0, 90))
class _P:
    buy = lambda s, *a, **k: A.buy(*a, **k)
    def unit(s, key, name, shape, mat, **k): A.unit(key, name, from_cad(shape), mat, group="mark", unit="body")
    def add(s, name, shape, mat, **k): A.add(name, from_cad(shape), mat, mass=0, group="mark", unit="body")
A.unit("landing", "landing_sensor", box(-126, 24, -8.9, 12, 12, 1.0, 1), "pcb", group="landing", unit="landing"); A.add("landing_lens", box(-126, 24, -11.6, 5, 5, 2.6, .8), "lens", mass=0, group="landing", unit="landing")     # looks down at the beacon of the Nest, beside Ave
p = A.get("belly_rear"); p.m = p.m-box(-126, 24, -60, 11, 11, 51, 1); assert (box(-126, 24, -11.7, 12, 12, 3.9)-inn).volume() < 10, "landing sensor outside the shell"
oro.marking(_P(), ML, 44, 28, "QN100"); t_ = A.get("belly_front"); t_.m = (t_.m+box(20, 0, -13.6, 34, 50, 1.0, 2))-from_cad(oro.plate_recess(ML, 44, 28, .6)); A.trim(["belly_"], ["plate_"]); A.clean()
A.DRAG = dict(body=("canopy", "belly", "nose_glass", "eye_"), arms=("arm_cover", "pod_"), motors=("motor_1", "motor_2", "motor_3", "motor_4"), legs=("leg_", "shoe"), tail=("fin_",), para=("parachute",))
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "draft": A.render([("q1", 24, 12, 1.0), ("q2", 150, 30, 1), ("q3", 90, 3, 1), ("q4", 38, -32, 1.0)], (900, 570), 2, "draft_")
    else:
        A.check(); print("\n".join(A.log[-90:])) if mode == "quick" else None
        A.write_bom(); A.save() if mode == "quick" else None
        if mode != "quick":
            print("nodes", A.glb()); A.cut_files(); A.save()
            wt = A.info["mass_total"]; bb = np.array([p.m.bounding_box() for p in A.parts if not (p.group or "").startswith("rotor")]); lo_, hi_ = bb.min(0), bb.max(0); PX_, PY = 2*(MX+RP), 2*(MY+RP)
            A.drawing(dict(top=[("h", -PY/2, PY/2, -MX-RP-25, f"{PY:.0f} over propellers"), ("v", -MX, MX, -MY-RP-22, f"{2*MX:.0f}"), ("h", -MY, MY, -MX-RP-65, f"{2*MY:.0f} between motors"), ("v", lo_[0], hi_[3], PY/2+20, f"{hi_[3]-lo_[0]:.0f}")],
                           front=[("h", lo_[1], hi_[4], lo_[2]-22, f"{hi_[4]-lo_[1]:.0f} without propellers"), ("v", lo_[2], hi_[5], PY/2+12, f"{hi_[5]-lo_[2]:.0f}")], side=[("h", -FX, FX, lo_[2]-22, f"{2*FX:.0f} between feet (across {2*FY:.0f})")]),
                      "QN100 Plus", (f"Sizes in mm. Mass {wt:.0f} g, calculated from the design files.", "Four 10 inch propellers. Battery 6S3P, 15 Ah, 324 Wh. Feet for Nest M."))
            if mode in ("all", "web"): A.panel()
            if mode == "all": A.render()
        print("total", A.total_mass(), A.info["cost_eur"])
