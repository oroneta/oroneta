"""QN210 Pro. Long-watch quadcopter with 21 inch propellers: two eyes under a brow, a parachute lying in the tail, carbon arms that come off,
short blade legs for Nest L, zoom gimbal, lidar and two 360 degree lenses.
python model.py quick | check | web | all | draft      FINISH=light for the light finish, LIDAR=os0 for the lidar without Chinese parts"""
import os, sys
os.environ.setdefault("FINISH", "dark"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "common"), HERE]
import oro, math, re, numpy as np
from oro import MATERIALS
from solids import *
from meshasm import MeshAssembly
if os.environ["FINISH"] == "dark": MATERIALS["graphite"] = ((.026, .026, .034), 0.0, .50, MATERIALS["graphite"][3])
D = "2026-12-25"; CN = "China (unverified)"; LIDAR = os.environ.get("LIDAR", "mid360"); DIR = os.path.basename(HERE)
A = MeshAssembly("QN210", "Pro", DIR)
# ---------------------------------------------------------------- bought parts
A.buy("motor", "T-Motor (LIGPOWER) Antigravity MN6007 II KV160, 12S", 4, 159.0, 120, "https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html", "mass, size and thrust table from maker; 101.95 GBP at unmannedtechshop.co.uk; mounting circle NOT confirmed", origin=CN)
A.buy("propeller", "T-Motor P21x6.3 carbon, 2 CW + 2 CCW, tips painted violet", 4, 30.0, 70, "https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html", "propeller of the maker's test table; mass and price are estimates", origin=CN)
A.buy("esc", "T-Motor FLAME 60A 12S", 4, 73.5, 95, "https://store.tmotor.com/product/flame-60a-12s-V2-esc.html", "99.99 USD from maker; 73.5 g is the listed mass of the Flame Pro version", origin=CN)
A.buy("autopilot", "CubePilot Cube Orange+ standard set with ADS-B carrier board (ArduPilot)", 1, 73.0, 510, "https://www.lumenier.com/products/cubepilot-the-cube-orange-standard-set", "73 g and 545.99 USD from shop, 2026-12-24", origin="Taiwan or Australia (unverified)", alt="ARKV6X, USA built, 400 USD (https://arkelectron.com/?p=2115)")
A.buy("power", "12S power monitor and step-downs: 5.2 V 6 A, 12 V 5 A, 19 V 3 A for the Jetson on its own rail", 1, 85.0, 90, "generic", "estimate")
A.buy("battery", "Tattu G-Tech semi-solid 6S 22 Ah, 488 Wh, 193x76x59 mm, two in series", 2, 1807.0, 433, "https://gensace.de/products/tattu-semi-solid-state-300wh-kg-22000mah-10c-22-2v-6s1p-g-tech-lipo-battery-pack-with-xt90s-f.oembed", "mass, size and price from shop, 2026-12-24", origin=CN)
A.buy("radio", "Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board", 1, 9.0, 45, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz sleeve dipole, bare, U.FL lead, one in each fin", 2, 9.0, 12, "generic", "estimate; measure match with a VNA")
A.buy("ave", "Seeed XIAO ESP32S3 (runs Ave), with two 1 kOhm resistors", 1, 3.0, 8, "https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html", "size from shop; mass is an estimate", origin=CN, alt="own board with an ESP32-S3 module; the chip maker is also Chinese")
A.buy("jetson", "NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD", 1, 125.0, 650, "https://www.forecr.io", "module 28 g, 399 USD; carrier 91x61 mm, 43 g; heat sink 49 g; SSD 5 g; prices of the small parts are estimates", origin="module USA design, carrier Turkey (unverified)", alt="already non-Chinese")
A.buy("front_camera", "Arducam IMX477 board with 90 deg M12 lens, right eye", 1, 8.0, 60, "https://www.arducam.com", "estimate", origin=CN)
A.buy("video", "Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP", 1, 15.0, 30, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("antvideo", "2.4 GHz antenna, U.FL lead", 2, 3.0, 4, "generic", "estimate")
A.buy("fisheye", "Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697)", 2, 16.0, 95, "https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html", "220 deg from maker; mass and price are estimates")
A.buy("gimbal", "SIYI ZR10 gimbal, 10x optical zoom", 1, 381.0, 680, "https://www.manualslib.com/manual/2833934/Siyi-Zr10.html", "381 g, 121x101x78 mm, 3 W, 11 to 25.2 V, outline and screw holes from the maker's manual V1.0, pages 12 to 17; price from shop; ArduPilot supports it", note="a ZT6 (197 g) or a ZT30 (854 g) needs its own plate", origin=CN, alt="to choose: none checked")
A.buy("thermal", "InfiRay Tiny1-C 256x192 thermal core with USB adapter, left eye", 1, 8.0, 250, "https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html", "core 2.5 g from maker, adapter mass estimated; 266 USD at rcdrone.top", origin=CN, alt="Teledyne FLIR Lepton 3.5 160x120, USA (https://www.flir.com/products/lepton/)")
A.buy("irwindow", "Germanium window 16 x 0.7 mm, anti-reflection coating, for the thermal camera", 1, 0.8, 45, "generic", "estimate")
if LIDAR == "os0": A.buy("lidar", "Ouster OS0, 360 x 90 deg, 35 m", 1, 447.0, 6000, "https://ouster.com/products/hardware/os0-lidar-sensor", "447 g, 14 to 20 W from maker; no public price, this one is a guess", origin="USA (unverified)", alt="already non-Chinese")
else: A.buy("lidar", "Livox Mid-360, 360 x 59 deg, 40 m on dark surfaces", 1, 265.0, 900, "https://www.livoxtech.com/mid-360", "265 g, 65x65x60 mm, 6.5 W from maker; about 980 USD. Read by the Jetson: support in ArduPilot is not confirmed", origin=CN, alt="Ouster OS0, USA, 447 g (LIDAR=os0)")
A.buy("gnss", "ARK RTK GPS (u-blox F9P) with a two-band patch antenna", 1, 45.0, 640, "https://arkelectron.com/product/ark-rtk-gps/", "16 g and 615 to 670 USD from maker; 25 g of antenna is an estimate; own housing 4 g", origin="USA, receiver from Switzerland", alt="already non-Chinese")
A.buy("parachute", "Drone Rescue Systems DRS-10 parachute, 5 to 10 kg, no pyrotechnics", 1, 400.0, 1500, "https://www.unmannedsystemstechnology.com/wp-content/uploads/2022/05/DRS-Product-Portfolio.pdf", "about 400 g, 165x75 mm, descent 2 to 4 m/s, open within 20 to 30 m, from the maker's brochure; no public price, this one is a guess", origin="Austria", alt="already non-Chinese")
A.buy("speaker", "50 mm 8 ohm 10 W waterproof speaker with class D amplifier", 1, 62.0, 22, "generic", "estimate")
A.buy("light", "Two 20 W white LEDs on one aluminium core, with driver", 1, 48.0, 30, "generic", "estimate")
A.buy("signals", "Green strobe on the back, red and green side lights on the front motors, violet line, driver", 1, 9.0, 12, "generic", "estimate")
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin="Czechia (unverified)", alt="already non-Chinese")
A.buy("halt", "Halt: flight termination independent of the autopilot. Own controller, own receiver, own 1S 300 mAh cell. Cuts the motors and fires the parachute", 1, 20.0, 45, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us", alt="ABZ Innovation FTS, 750 USD (https://measur.ca/products/abz-innovation-flight-termination-system)")
A.buy("halt_switch", "Solid-state switch between battery and ESC, 80 V, 60 A steady, 150 A peak, driven only by Halt", 1, 35.0, 40, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 25, 40, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("fan", "Fan 40x40x10 mm, 12 V, IP67 or coated", 2, 16.0, 9, "generic", "estimate; flow to measure")
A.buy("connectors", "XT90S, series lead, MT30 at each arm root, signal plugs, 1000 uF 63 V capacitor at each ESC", 1, 118.0, 45, "generic", "estimate")
A.buy("coating", "Conformal coating, adhesive, two pressure vents", 1, 14.0, 18, "generic", "estimate")
# ---------------------------------------------------------------- frame of axes. The hull is drawn around its own zero and moved forward by BX at the end, so that the mass sits on the centre of the motors
BX = 25.5
RP, ZM, ZF, FX, FY, MX, MY = 266.7, 66.0, -192.0, 165., 190., 285., 360.; MOT = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; WALL = 1.3
U = Man.batch_boolean; uni = lambda L: U(list(L), m3.OpType.Add)
def hexa(x, zt, w1, z1, w2, zm, w3, zl, zb, wb): return x, sym([(0, zt), (w1, z1), (w2, zm), (w3, zl), (wb, zb), (0, zb)])
R = [hexa(-306, 50, 30, 45, 47, 14, 45, -12, -36, 26), hexa(-222, 60, 36, 53, 64, 19, 62, -24, -50, 42), hexa(-140, 66, 42, 58, 86, 26, 89, -28, -67.5, 78), hexa(-60, 68, 45, 59, 90, 27, 91, -32, -67.5, 80),
     hexa(20, 66, 46, 57, 90, 27, 91, -32, -67.5, 80), hexa(85, 60, 44, 51, 87, 23, 89, -32, -67.5, 80), hexa(130, 54, 40, 46, 73, 17, 72, -28, -58, 54), hexa(180, 45, 34, 39, 58, 11, 55, -22, -42, 40), hexa(232, 33, 27, 29, 44, 6, 40, -16, -26, 30)]
out, inn = shell(R, WALL, 9, (WALL, WALL)); split = box(0, 0, 1.0, 900, 500, 300)
vis = Man.extrude(poly([(250, 70), (150, 70), (128, 30), (30, 0), (128, -30), (150, -70), (250, -70)]), 300)
ca = math.radians(7); cb0, cd_ = np.array([-134., 0, -3.]), np.array([-math.cos(ca), 0, math.sin(ca)]); capx = lambda a, b, r: rod(cb0+cd_*a, cb0+cd_*b, r)
hole = capx(150, 260, 39.2); tailcut = capx(168.5, 400, 130); out = out-tailcut; inn = inn-capx(166.9, 400, 130); skin = out-inn; lid = (out ^ capx(166.4, 168.5, 38.6))
top = (skin ^ split)-vis-hole; glass = (skin ^ split ^ vis); bot = (skin-split)-hole
lean = lambda d: Man.extrude(poly([(300, 60), (231-d, 60), (216-d, -80), (300, -80)]), 300).rotate((90, 0, 0)).translate((0, 150, 0)); fc = lean(0)
slot = Man.extrude(poly([(-35, 1), (-28, 20), (28, 20), (35, 1), (24, -9), (-24, -9)]), 60).rotate((90, 0, 90)).translate((213, 0, 3)); outn = out-fc; inn2 = inn-lean(3.0)
pocket = Man.extrude(poly([(-37.5, 1), (-30, 22.5), (30, 22.5), (37.5, 1), (26, -11.5), (-26, -11.5)]), 24).rotate((90, 0, 90)).translate((206, 0, 3)) ^ outn
eyes = uni([axx(190, 240, s*14.5, 9, 9.2) for s in (1, -1)]); top = top-fc; bot = bot-fc; plug = (outn-inn2) ^ box(300, 0, -80, 174, 300, 200)
face = ((plug ^ split)+pocket)-slot-eyes; glass = (glass-fc)-face-slot-eyes; face = face-glass; bot = bot-slot-pocket; bot = bot+((plug-split)-pocket-slot-eyes); top = top-glass-face
# ---------------------------------------------------------------- structure: one carbon plate, arm nodes on it
J_, M_ = np.array([112., 104., 23.]), np.array([MX, MY, ZM-13.]); u_ = (M_-J_)/np.linalg.norm(M_-J_); nc_ = J_-u_*27; an_ = math.atan2(u_[1], u_[0])
hol = CS.batch_boolean([circ(x, 0, 15) for x in (-70, -24, 22)]+[circ(x, s*38, 14) for x in (-52, 10) for s in (1, -1)]+[circ(-18, s*62, 9) for s in (1, -1)]+[circ(-108, 0, 12)], m3.OpType.Add)
PH = CS.batch_boolean([circ(sx*(nc_[0]+a*math.cos(an_)-b*math.sin(an_))-BX, sy*(nc_[1]+a*math.sin(an_)+b*math.cos(an_)), 2.2) for sx, sy in QUAD for a in (-15, 15) for b in (-19.5, 19.5)], m3.OpType.Add)
pl = poly([(150, 38), (116, 58), (96, 76), (-128, 76), (-131, 60), (-131, -60), (-128, -76), (96, -76), (116, -58), (150, -38)])-hol; ZP = 2.0
LUG = [(x, s*80.5) for x in (88, -18, -118) for s in (1, -1)]                                    # canopy screws from under the plate
ears = CS.batch_boolean([box2(x, y*.97, 13, 11) for x, y in LUG], m3.OpType.Add); pl = (pl+ears)-CS.batch_boolean([circ(x, y, 1.7) for x, y in LUG], m3.OpType.Add)-PH
# ---------------------------------------------------------------- arm, in the first quadrant, axes of the motors
J = np.array([112., 104., 23.]); M0 = np.array([MX, MY, ZM-13.]); u = (M0-J)/np.linalg.norm(M0-J); La = float(np.linalg.norm(M0-J)); T0 = -47.0; RT, RI = 15.0, 13.5            # arm tube 30x27: keeps the first bending mode between the turning speeds of normal flight and the passing of the blades
oct_ = lambda a, b, c=.42: np.array([(a, b*c), (a*c, b), (-a*c, b), (-a, b*c), (-a, -b*c), (-a*c, -b), (a*c, -b), (a, -b*c)])[::-1]
JR = J+u*22; SH = [(np.array([48., 40., 0.]), oct_(62, 25)), (np.array([70., 66., 8.]), oct_(50, 24.5)), (np.array([91., 86., 16.]), oct_(36, 22.5)), (J, oct_(27, 20.5)), (JR, oct_(23, 19))]
shoulder = sweep([p for p, _ in SH], [q for _, q in SH])-sweep([p for p, _ in SH], [inset(q, 1.2) for _, q in SH])
SL = [(JR+u*8, oct_(22.6, 18.9)), (J+u*70, oct_(21, 18)), (J+u*130, oct_(19.5, 17)), (J+u*186, oct_(18.8, 16.6))]; sleeve = sweep([p for p, _ in SL], [q for _, q in SL])-sweep([p-u*.5 if i == 0 else p+u*.5 for i, (p, _) in enumerate(SL)], [inset(q, .9) for _, q in SL])
tube = rod(J+u*T0, M0-u*18, RT)-rod(J+u*(T0-5), M0, RI); tsol = rod(J+u*(T0-1), M0-u*17.8, RT+.1)
slot_ = Man.hull(rod(J+u*T0, J+u*20, RT+.6)+rod(J+u*T0, J+u*20, RT+.6).translate((0, 0, -30))) ^ box(100, 100, 0, 400, 400, 60); ring = sweep([JR+u*.4, JR+u*7.6], [oct_(23.8, 19.8), oct_(23.6, 19.6)])-rod(J-u*4, J+u*60, RT+.1)
ang = math.degrees(math.atan2(u[1], u[0])); pitch = math.degrees(math.asin(u[2])); along = lambda m, s, dz=0: m.rotate((0, -pitch, ang)).translate(tuple(J+u*s+np.array([0, 0, dz])))
nc = J+u*(-27); NB = [(a, b) for a in (-15, 15) for b in (-19.5, 19.5)]                             # node: clamp with four M4 on the plate
foot2 = lambda z0, z1, lx, ly: box(0, 0, z0, lx, ly, z1-z0, 4).rotate((0, 0, ang)).translate((nc[0], nc[1], 0))
node = Man.hull(foot2(0, 5, 42, 50)+foot2(0, 13, 40, 32))+Man.hull(along(axx(-19, 19, 0, 0, RT+4), -27)+foot2(0, 9, 38, 30)); node = node-rod(J-u*70, J+u*30, RT+.05)
nbolt = lambda r, z0, z1: uni([cyl(a, b, z0, z1, r) for a, b in NB]).rotate((0, 0, ang)).translate((nc[0], nc[1], 0)); node = node-nbolt(2.1, -9, 60)-nbolt(4.4, 6.0, 60)
pinch = along(uni([Man.cylinder(60, 1.55).rotate((90, 0, 0)).translate((a, 30, 0)) for a in (-12, 12)]), -27); node = node-pinch
# nacelle: tube end, ESC, leg spar and motor seat in one part
S_ = np.linspace(0, 1, 11); n0, n1 = M0-u*128, M0+u*42; nw = lambda t: 21*math.sin(math.pi*min(1, max(0, t*.93+.035)))**.62
nac = sweep([n0+(n1-n0)*t+np.array([0, 0, -7-6*math.sin(math.pi*t)]) for t in S_], [oct_(max(3, nw(t)*1.16), max(3, nw(t)*1.1), .55) for t in S_]); seat = cyl(MX, MY, ZM-24, ZM-.05, 31, 34.2)
esc = along(box(0, 0, -7, 73, 30, 14, 2), La-49, -22.8); escr = along(box(0, 0, -7, 74, 30.6, 14.4, 2)+box(0, 0, -30, 73, 24, 30, 2), La-49, -22.7); wirech = along(box(0, 0, -13, 96, 12, 8), La-56, -4)
mscr = [(MX+12.5*math.cos(a), MY+12.5*math.sin(a)) for a in np.radians((45, 135, 225, 315))]
# leg: a blade with one bend
top_leg = J+u*214-np.array([0, 0, 11.]); knee = np.array([FX+7, FY+9, ZF+76.]); ft = np.array([FX, FY, ZF+15.])
sec = lambda c, h, e=0: np.array([(.5, .06), (.30, .40), (.05, .5), (-.30, .32), (-.5, .05), (-.5, -.05), (-.30, -.32), (.05, -.5), (.30, -.40), (.5, -.06)])*[c-2*e, h-2*e]
LP = [(top_leg, 60, 27), (knee, 46, 21), (ft, 28, 17)]
def legs_(e): return loft_v(np.array([c+np.array([a, b, 0]) for c, L, h in LP for a, b in sec(L, h, e)]), 10)
spar = lambda e: sweep([LP[0][0]+np.array([0, 0, 6.]), knee, ft], [ell(4.5+e, 13+e)[::-1]]*2+[ell(4.5+e, 11+e)[::-1]], up=(1, 0, 0)); leg, legi = legs_(0), legs_(1.2)
shoe = (Man.hull(cyl(FX, FY, ZF+1.5, ZF+5, 12.5, 13.5)+box(FX, FY, ZF+20, 25, 15, .5, 5))-spar(.1))-ball(FX, FY, ZF+2, 9.15); leg = leg-shoe-box(FX, FY, ZF-20, 80, 80, 36)
def wire(*p, r=1.2): return uni([rod(a, b, r) for a, b in zip(p, p[1:])]+[ball(*q, r) for q in p[1:-1]])
WIRES = []                                      # (name, solid, length in m, g per m)
def run_wire(name, p, r, gm, n=1, **k):
    L = sum(math.dist(a, b) for a, b in zip(p, p[1:]))/1000*n; WIRES.append((name, L, gm)); return wire(*p, r=r)
prt = lambda name, m, mat, pn, g, un, rot=(0, 0, 0), fill=1.0, note="": A.add(name, m, mat, "printed", pn=pn, rot=rot, fill=fill, note=note, group=g, unit=un)
fast = lambda name, m, mass, g, un, mat="steel": A.add(name, m, mat, "fastener", mass=mass, group=g, unit=un)
for k, (sx, sy) in enumerate(QUAD):
    T = lambda m: mir(m, sx < 0, sy < 0).translate((-BX, 0, 0)); g = f"arm{k}"; h = "a" if sx*sy > 0 else "b"; i = MOT.index((sx*MX, sy*MY))+1; e_ = "front" if sx > 0 else "rear"; S = e_[0]+("l" if sy > 0 else "r")
    A.add(f"tube_{i}", T(tube-pinch-along(cyl(0, 0, -40, 0, 5), La-92)-nbolt(4.4, 6, 60)), "carbon", "bought", pn="arm_tube", note="roll-wrapped carbon tube 30x27 mm, cut to 339 mm", group=g, unit="arms", mass=None)
    prt(f"node_{i}", T((node-tsol) ^ box(0, 0, .02, 900, 900, 200)), "pa_cf", "node_"+h, g, "frame", (0, 0, 0), .75, "PA6-CF, 6 walls, 40 % infill: clamps the arm tube on the plate"); fast(f"node_bolts_{i}", T((nbolt(2.0, -4.0, 6.0)+nbolt(3.8, 6.05, 9.8))), 4*2.6, g, "frame"); fast(f"node_pinch_{i}", T(along(uni([Man.cylinder(33, 1.45).rotate((90, 0, 0)).translate((a, 16.5, 0)) for a in (-12, 12)]), -27)), 2*2.1, g, "frame")
    prt(f"shoulder_{i}", T(shoulder)-out-T(ring), "shell", f"shoulder_{e_}_{h}", g, "arms", (0, 0, 0), 1, "ASA, 1.2 mm wall: part of the arm, sits on the hull with a foam strip")
    A.add(f"arm_ring_{i}", T(ring), "graphite", "printed", pn="arm_ring", fill=.6, note="ASA graphite, solid: carries shoulder and sleeve", group=g, unit="arms", rot=(0, 0, 0))
    prt(f"sleeve_{i}", T(sleeve-nac-escr), "shell", "sleeve_"+h, g, "arms", (0, 0, 0), 1, "ASA, 0.9 mm wall: slides over the tube, carries no load")
    nn = ((nac+seat)-tsol-escr-wirech-spar(.1)-uni([cyl(x, y, ZM-30, ZM+1, 1.6)+cyl(x, y, ZM-60, ZM-7, 3.0) for x, y in mscr])-cyl(MX, MY, ZM-6, ZM+1, 6))
    navl = nn ^ along(box(47, 0, -40, 20, 90, 80), La) ^ box(MX, MY, 0, 400, 400, ZM-24) if sx > 0 else None
    if navl is not None and not navl.is_empty(): nn = nn-navl; A.add(f"side_light_{'left' if sy > 0 else 'right'}", T(navl), "light_red" if sy > 0 else "light_green", mass=0, group=g, unit="lights")
    prt(f"nacelle_{i}", T(nn), "pa_cf", f"nacelle_{e_}_{h}", g, "arms", (180, 0, 0), .42, "PA6-CF, 4 walls, 25 % infill")
    A.unit("esc", f"esc_{i}", T(esc), "alu_black", group=g, unit="esc"); fast(f"motor_screws_{i}", T(uni([cyl(x, y, ZM-10, ZM-7, 2.8)+cyl(x, y, ZM-7, ZM+4, 1.5) for x, y in mscr])), 4*.9, f"rotor{i-1}", "arms")
    fast(f"tube_screws_{i}", T(along(uni([Man.cylinder(38, 1.45).rotate((90, 0, 0)).translate((a, 19, 0)) for a in (-3, 6)]) ^ box(0, 0, -20, 40, 36, 40), La-101)), 2*2.0, g, "arms")
    prt(f"leg_{i}", T(leg-legi-nac-seat-sleeve-tsol-spar(.1)), "shell", f"leg_{h}", g, "legs", (90, 0, 0), 1, "ASA, 1.2 mm wall, two halves glued over the spar"); A.add(f"leg_spar_{i}", T(spar(0)-tsol), "carbon", "bought", fill=.24, pn="leg_spar", note="carbon tube, oval 26x9 mm, 1 mm wall, bent once or made of two pieces", group=g, unit="legs", mass=None)
    prt(f"shoe_{i}", T(shoe), "petg", "shoe", g, "legs", (180, 0, 0), .7, "PETG, 5 walls: keeps the contact away from the carbon"); fast(f"foot_contact_{i}", T(ball(FX, FY, ZF+2, 9.0) ^ box(FX, FY, ZF-14, 40, 40, 15)), 9.0, g, "legs", "gold")
    A.add(f"arm_wires_{i}", T(run_wire("arm power, 2 x 14 AWG", [J+u*(T0+1)+[0, 0, 3], M0-u*92+[0, 0, 3]], 4.2, 29*2)+run_wire("arm signal and foot wire", [J+u*(T0+1)-[0, 0, 5.5], M0-u*96-[0, 0, 5.5]], 2.0, 16)), "rubber", mass=0, group=g, unit="wiring")
# motors, propellers
b0, bl0, sh0 = [from_cad(q) for q in oro.motor(0, 0, 0, 67.2, 26, 6, 9, base_d=44)]; PR = {}
q = from_cad(oro.prop(0, 0, 26.2, 533.4, 160, 2, 26, 8, cw=-1, chord=42, rot=0, bore=6), .08).simplify(.1); t = cyl(0, 0, 0, 80, 400)-cyl(0, 0, -1, 81, RP-24); PR = {False: (q-t, q ^ t), True: ((q-t).mirror((0, 1, 0)), (q ^ t).mirror((0, 1, 0)))}
for i, (x, y) in enumerate(MOT):
    at = (x-BX, y, ZM); g = f"rotor{i}"; un, pu = f"motor_{i+1}", f"propeller_{i+1}"; r = (0, 0, [62, 118, 152, 28][i]); A.disc(x-BX, y, ZM+30, RP, 9); q, t = PR[i < 2]
    A.unit("motor", un+"_base", b0.translate(at)-A.get(f"motor_screws_{i+1}").m, "motor", group=g, unit=un); A.add(un+"_bell", bl0.translate(at), "motor", mass=0, group=g, unit=un); A.add(un+"_shaft", sh0.translate(at), "steel", mass=0, group=g, unit=un); A.add(un+"_ring", (cyl(0, 0, 3.0, 4.6, 34.0)-cyl(0, 0, 2, 6, 32.6)).translate(at), "violet_light", mass=.4, group=g, unit=un)
    A.unit("propeller", pu, q.rotate(r).translate(at), "blade", group=g, unit=pu); A.add(f"proptip_{i+1}", t.rotate(r).translate(at), "throat", mass=0, group=g, unit=pu)
# ---------------------------------------------------------------- hull parts
A.buy("arm_tube", f"Carbon tube 30x27 mm, roll wrapped, E 60 GPa or more, {La-18-T0:.0f} mm long", 4, round(tube.volume()/1000*1.55, 1), 14, "generic", "mass calculated, price is an estimate", origin="unknown"); A.buy("leg_spar", "Carbon tube, oval 26x9 mm, 1 mm wall, 170 mm, one bend (or two pieces glued in a sleeve)", 4, round(spar(0).volume()/1000*1.55*.24, 1), 16, "generic", "mass calculated, price is an estimate", origin="unknown")
for p in A.parts:
    if p.pn in ("arm_tube", "leg_spar"): p.mass, p.own = A.bom[p.pn]["mass"], False
XF_, XR_, XC1 = 90.0, -125.0, -96.0                       # joints: belly front and rear, canopy
BF, BR = box(XF_+200, 0, -100, 400, 400, 200), box(XR_-200, 0, -100, 400, 400, 200)
POST = [(84.2, 60), (84.2, -60), (-120.2, 60), (-120.2, -60)]
intake = uni([box(x, s*y, -80, 3.0, 26, 50) for x in (118, 125, 132) for s in (1, -1) for y in (25,)]); vent = uni([box(x, s*56, -80, 3.0, 24, 60) for x in (-134, -141, -148, -155) for s in (1, -1)]); drain = uni([cyl(x, s*30, -80, -40, 1.6) for x in (110, -110, -128) for s in (1, -1)])
gz = -46.4; GX = 166.0; gcase = box(GX, 0, gz-2, 45, 45, 30, 6); ghol = [(GX+a, b) for a in (-11.4, 11.4) for b in (-30, 30)]
rail = (box(GX, 0, gz, 40, 70, 20) ^ inn)-gcase                                                   # solid floor over the gimbal plate
LX, lz = -168., -68.5
belly = bot-intake-vent-drain-gcase
lugs = uni([(cyl(x, y, -3.2, 0, 4.6)+box(x, y*1.05, -3.2, 9, 9, 3.2)) for x, y in LUG]) ^ inn
flr = lambda x: float(np.interp(x, [r[0] for r in R], [r[1][4][1] for r in R]))
tens = lambda xj, w: ((inn-inn.translate((0, 0, 1.2))) ^ box(xj, 0, -90, 16, 130, 40))+uni([(inn-inn.translate((0, -s*1.2, 0))) ^ box(xj, s*100, -60, 16, 60, 55) for s in (1, -1)])   # tongue that covers the joint
# canopy, front glass, face
post_c = uni([Man.hull(cyl(x, y, .2, 9, 4.0)+box(x, y*1.06, .2, 8, 6, 14)) for x, y in LUG]) ^ inn
canopy = (top+post_c)-uni([cyl(x, y, 0, 7.5, 2.0) for x, y in LUG]); strobe = ball(-104, 0, 61.5, 9.5) ^ cyl(-104, 0, 62, 80, 6)
cr = box(XC1-300, 0, -10, 600, 400, 200)
prt("canopy_front", canopy-cr, "shell", "canopy_front", "canopy", "body", (0, 0, 0), 1, "ASA night blue, 1.3 mm wall"); prt("canopy_rear", (canopy ^ cr)+(((inn-inn.translate((0, 0, -1.2))) ^ box(XC1, 0, 30, 16, 100, 60))-hole), "shell", "canopy_rear", "canopy", "body", (0, 0, 0), 1, "ASA night blue, 1.3 mm wall; screwed on the tongue")
prt("nose_glass", glass, "visor", "nose_glass", "canopy", "body", (0, 0, 0), 1, "PETG black, polished and lacquered"); prt("face", face, "visor", "face", "canopy", "body", (0, 90, 0), 1, "PETG black, holds both eyes")
bf = ((belly ^ BF)+(rail-uni([cyl(x, y, gz-5, gz+20, 1.35) for x, y in ghol]) ^ box(GX, 0, gz-5, 60, 90, 10.5)))-gcase; br = (belly ^ BR)
prt("belly_front", bf, "graphite", "belly_front", "belly", "body", (0, 0, 0), 1, "ASA graphite, 1.3 mm wall"); prt("belly_rear", br, "graphite", "belly_rear", "belly", "body", (0, 0, 0), 1, "ASA graphite, 1.3 mm wall")
tray = (belly-BF-BR)+uni([(cyl(x, y, flr(x)-1, flr(x)+5, 5)) for x, y in POST]); tray = (tray ^ out)-uni([cyl(x, y, -80, -20, 2.2)+cyl(x, y, -80, flr(x)+2.6, 3.95) for x, y in POST]); prt("battery_tray", tray, "graphite", "battery_tray", "belly", "battery", (0, 0, 0), 1, "ASA graphite, 1.3 mm wall: comes off with four screws")
prt("chute_lid", lid, "graphite", "chute_lid", "chute", "parachute", (0, 90, 0), 1, "ASA, 1.6 mm, held by four 1 mm nylon pins that the parachute breaks"); A.add("chute_ring", (out ^ capx(166.6, 168.5, 40.6))-capx(150, 170, 39.4), "violet_light", mass=1.0, group="chute", unit="lights")
A.unit("parachute", "parachute_canister", capx(0, 165, 37.5), "alu_black", group="chute", unit="parachute")
sad = lambda s: (((capx(s-6, s+6, 41.5)-capx(s-10, s+10, 37.8)) ^ box(-200, 0, -100, 400, 84, 105)) ^ inn)
prt("chute_saddle_front", (sad(16)+((box(-146, 0, -6.4, 34, 96, 4.2)-box(-146, 0, -10, 40, 70, 20)) ^ inn)-capx(-5, 170, 37.8))-uni([cyl(-126.5, s*50, -30, 10, 1.7) for s in (1, -1)]), "pa_cf", "chute_saddle_front", "saddle", "frame", (0, 0, 0), .8, "PA6-CF: takes the opening force of the parachute into the plate"); prt("chute_saddle_rear", sad(140), "pa_cf", "chute_saddle_rear", "saddle", "frame", (0, 90, 0), .8, "PA6-CF, glued into the rear belly")
# ---------------------------------------------------------------- plate and its screws
A.add("plate", Man.extrude(pl, ZP).translate((0, 0, -ZP)), "carbon", "cut", face=(pl, ZP), note="3K carbon plate 2.0 mm", unit="frame")
for x, y in POST: A.add(f"tray_post_{x:.0f}_{y}", (cyl(x, y, flr(x)+5.05, -ZP, 3.4)-cyl(x, y, -90, -40, 1.6)), "aluminium", "fastener", mass=4.6, group="posts", unit="frame"); fast(f"tray_screw_{x:.0f}_{y}", cyl(x, y, flr(x)+.2, flr(x)+2.6, 3.8)+cyl(x, y, flr(x)+2.6, flr(x)+18, 1.55), 2.0, "posts", "frame")
fast("canopy_screws", [cyl(x, y, -4.2, -ZP, 2.8)+cyl(x, y, -ZP, 6, 1.45) for x, y in LUG], 6*.8, "cans", "frame"); fast("canopy_inserts", [cyl(x, y, .3, 5.8, 1.98)-cyl(x, y, -1, 8, 1.48) for x, y in LUG], 6*.5, "cans", "frame", "brass")
# ---------------------------------------------------------------- inside
def brd(key, name, x, y, z, lx, ly, lz, unit, mat="pcb", t=1.6):
    if t: A.unit(key, name, box(x, y, z, lx, ly, t, 1), mat, group=name, unit=unit); A.add(name+"_parts", box(x, y, z+t+.01, lx-3, ly-3, lz-t-.01, .5), "chip", mass=0, group=name, unit=unit)
    else: A.unit(key, name, box(x, y, z, lx, ly, lz, 1), mat, group=name, unit=unit)
for s in (1, -1): A.unit("battery", f"battery_{'left' if s > 0 else 'right'}", box(-18, s*38.6, -64.4, 193, 76, 59, 3), "battery", group="pack", unit="battery")
Z = 3.0
brd("autopilot", "autopilot", 13, 38, Z, 70, 60, 34, "autopilot", "belly", 0); brd("jetson", "computer", 2, -40, Z, 91, 61, 21, "computer", t=1.6); A.add("computer_fins", uni([box(4, -40+i*4.2, 27.2, 58, 1.2, 11) for i in range(-4, 5)]+[box(4, -40, 24.1, 58, 38, 3)]), "aluminium", mass=0, group="computer", unit="computer")
for k, (x, y) in enumerate(((-49.5, -40), (-31, 41))):
    f = box(x, y, Z+.2, 10, 40, 40, 0)-axx(x-9, x+9, y, Z+20.2, 18.6)+axx(x-4, x+4, y, Z+20.2, 9)+uni([box(x, y, Z+18.7, 2.5, 38, 3), box(x, y, Z+1, 2.5, 3, 38)]); A.unit("fan", f"fan_{k+1}", f, "chip", group=f"fan{k}", unit="body")
brd("gnss", "gnss", -62, 0, 46, 50, 50, 14, "gnss", "belly", 0); prt("gnss_mast", (cyl(-62, 0, 0, 3, 14)+cyl(-62, 0, 0, 45.9, 6)+cyl(-62, 0, 43, 45.9, 6, 16))-cyl(-62, 0, -1, 50, 4.6), "petg", "gnss_mast", "gnss", "frame", (0, 0, 0), 1, "PETG")
brd("power", "power", -62, 45, Z, 40, 40, 18, "power", "chip", 0); brd("charge", "charge", -71, -46, Z, 22, 45, 10, "charge", t=1.6); brd("radio", "radio", -106, 0, Z, 36, 36, 8, "radio", t=1); brd("ave", "ave", -104, -31, Z, 21, 18, 4, "ave", t=1)
A.add("switch_plate", box(106, 0, -4.05, 46, 74, 2.0)-uni([cyl(106+a, b, -10, 0, 1.7) for a in (-18, 18) for b in (-31, 31)]), "aluminium", "cut", pn="switch_plate", face=(box2(0, 0, 46, 74)-CS.batch_boolean([circ(a, b, 1.7) for a in (-18, 18) for b in (-31, 31)], m3.OpType.Add), 2.0), note="aluminium 2 mm, thermal pad to the switch: carries its heat into the air from the front slots", group="sw", unit="halt"); A.unit("halt_switch", "halt_switch", box(106, 0, -16.2, 44, 40, 12, 1), "chip", group="sw", unit="halt")
brd("halt", "halt_board", 100, 0, Z, 34, 30, 9, "halt", "throat", 0); brd("video", "video", 122, 0, 14, 60, 45, 12, "video", "aluminium", 0); brd("rid", "remote_id", 172, 0, 4, 30, 14, 6, "remote_id", "throat", 0); brd("rc", "rc", 160, 24, 4, 18, 11, 3, "pilot_link", t=1)
A.unit("speaker", "speaker", axx(86, 106, 0, -40, 14, 20.5), "chip", group="spk", unit="speaker")
A.unit("thermal", "thermal_board", box(194, 14.5, -1, 10, 20, 20), "chip", group="eyes", unit="thermal"); A.add("thermal_barrel", axx(199, 215, 14.5, 9, 8.2)-axx(212.5, 217, 14.5, 9, 6.6), "alu_black", mass=0, group="eyes", unit="thermal"); A.unit("irwindow", "thermal_window", axx(212.6, 213.3, 14.5, 9, 6.55), "lens", group="eyes", unit="thermal")
A.unit("front_camera", "camera_board", box(194, -14.5, -1, 10, 20, 20), "pcb", group="eyes", unit="camera"); A.add("camera_barrel", axx(199, 215, -14.5, 9, 8.2)-axx(212.5, 217, -14.5, 9, 6.6), "alu_black", mass=0, group="eyes", unit="camera"); A.add("camera_lens", ball(205, -14.5, 9, 9) ^ axx(206, 217, -14.5, 9, 6.5), "lens", mass=0, group="eyes", unit="camera")
A.add("eye_rims", uni([axx(215.05, 216.4, s*14.5, 9, 9.1)-axx(210, 220, s*14.5, 9, 7.9) for s in (1, -1)]), "aluminium", mass=1.2, group="eyes", unit="camera"); A.unit("light", "light_bar", box(219, 0, -18, 10, 44, 8, 1) ^ outn, "light", group="lt", unit="lights"); A.add("light_core", box(204, 0, -20, 18, 34, 14, 1) ^ inn2, "aluminium", mass=0, group="lt", unit="lights")
A.trim(["belly_front", "face"], ["light_"])
A.unit("signals", "strobe", strobe-inn.translate((0, 0, -3)), "light_green", group="strobe", unit="lights"); A.trim(["canopy_rear"], ["strobe"])
# two 360 lenses
def fish(name, x, z, up, un):
    T = lambda m: (m if up else m.rotate((180, 0, 0))).translate((x, 0, z)); hs = T(cyl(0, 0, -16, 3, 17, 14)-cyl(0, 0, -20, 4, 10.6))
    A.unit("fisheye", name+"_board", T(box(0, 0, -20, 24, 25, 1.6)), "pcb", group=name, unit=un); A.add(name+"_barrel", T(cyl(0, 0, -18.4, 4, 10.4)), "alu_black", mass=0, group=name, unit=un); A.add(name+"_lens", T(ball(0, 0, 1, 9.0) ^ cyl(0, 0, 4, 14, 9)), "lens", mass=0, group=name, unit=un); return hs
hs = fish("eye_top", 118, 63, True, "eye_top"); prt("eye_top_ring", (hs-top-glass) ^ (out.translate((0, 0, 8))), "graphite", "eye_top_ring", "eye_top", "eye_top", (0, 0, 0), 1, "ASA graphite"); hb = fish("eye_low", 118, -78, False, "eye_low")
XL = -10.0
for p in A.parts:
    if p.name.startswith("eye_low"): p.m = p.m.translate((XL-118, 0, -10.5))
prt("eye_low_ring", hb.translate((XL-118, 0, -10.5))-out, "graphite", "eye_low_ring", "eye_low", "eye_low", (0, 0, 0), 1, "ASA graphite")
# ---------------------------------------------------------------- gimbal: outline of the maker's drawing (manual V1.0, pages 12, 13 and 17), scaled to 121 x 101 x 78 mm
G_ = lambda m: m.translate((GX, 0, gz-1.45)); octo = lambda lx, ly, c: poly([(lx/2, ly/2-c), (lx/2-c*.8, ly/2), (-lx/2+c*.8, ly/2), (-lx/2, ly/2-c), (-lx/2, -ly/2+c), (-lx/2+c*.8, -ly/2), (lx/2-c*.8, -ly/2), (lx/2, -ly/2+c)])
gp = lambda z: Man.extrude(octo(65, 78, 20), 1.6).translate((0, 0, z)); ZH = -66.2; HX = 7.3
A.unit("gimbal", "gimbal_plates", G_(gp(-1.6)+gp(-11.0)+uni([ball(x, y, -5.5, 6.0) ^ box(0, 0, -9.4, 200, 200, 7.8) for x in (-25, 25) for y in (-24.8, 24.8)])), "alu_black", group="gimbal", unit="gimbal"); A.add("gimbal_case", G_(box(0, 0, 0, 42, 41.5, 16.5, 5)), "alu_black", mass=0, group="gimbal", unit="gimbal")
arm_g = Man.extrude(poly([(-14, -13.2), (-30, -13.6), (-56, -29), (-58.7, -34), (-58.7, -50), (-47.2, -50), (-47.2, -37), (-46, -35), (-28, -23.4), (-14, -23.4)]), 18).rotate((90, 0, 0)).translate((0, 9, 0))
A.add("gimbal_yaw", G_(cyl(0, 0, -23.7, -12.6, 19)+arm_g+axx(-58.7, -47.2, 0, ZH, 19)), "alu_black", mass=0, group="gimbal", unit="gimbal"); yoke = uni([Man.hull(axx(-43, -36, 0, ZH, 7) ^ box(0, 0, -200, 400, 400, 400))]+[box(-39.5, 0, ZH-7, 7, 73, 14, 2)]+[Man.hull(box(-34, s*36.8, ZH-7, 12, 4, 14)+Man.cylinder(4, 14, 14, 48).rotate((90, 0, 0)).translate((HX, s*36.8+2, ZH))) for s in (1, -1)])
A.add("gimbal_roll", G_(axx(-46.6, -35.2, 0, ZH, 19)+yoke), "graphite", mass=0, group="gimbal", unit="gimbal"); head = (Man.sphere(38.3, 96) ^ box(0, 0, -50, 200, 65, 100)).translate((HX, 0, ZH))-axx(HX+31, HX+60, 0, ZH, 19.2)
A.add("gimbal_head", G_(head-yoke), "graphite", mass=0, group="gimbal", unit="gimbal"); A.add("gimbal_lens_ring", G_(axx(HX+31.05, HX+35.1, 0, ZH, 19)-axx(HX+33, HX+40, 0, ZH, 15, 17)), "alu_black", mass=0, group="gimbal", unit="gimbal"); A.add("gimbal_glass", G_(ball(HX+13, 0, ZH, 24) ^ axx(HX+33.05, HX+60, 0, ZH, 14.9)), "lens", mass=0, group="gimbal", unit="gimbal"); A.add("gimbal_rim", G_(axx(HX+35.12, HX+35.9, 0, ZH, 18.6)-axx(HX+34, HX+40, 0, ZH, 17.2)), "aluminium", mass=0, group="gimbal", unit="gimbal")
fast("gimbal_screws", [cyl(x, y, gz-5.4, gz-3.05, 2.2)+cyl(x, y, gz-3.05, gz+4, 1.25) for x, y in ghol], 4*.5, "gimbal", "gimbal")
# ---------------------------------------------------------------- lidar on two rails under the tail
if LIDAR == "os0": low = cyl(LX, 0, lz-24, lz, 42.5); dome = cyl(LX, 0, lz-73, lz-24.2, 42.5)
else: low = box(LX, 0, lz-32, 65, 65, 32, 9); dome = cyl(LX, 0, lz-46, lz-32.2, 26, 29.5)+(ball(LX, 0, lz-32, 29.5) ^ cyl(LX, 0, lz-61, lz-45.9, 40))
fair = Man.hull(box(LX, 0, lz+1, 74, 72, 3, 8)+box(LX, 0, lz+24, 104, 88, .5, 8))-out-low-box(LX, 0, lz-60, 200, 200, 60); prt("lidar_plate", fair, "graphite", "lidar_plate", "lidar", "lidar", (180, 0, 0), .35, "ASA graphite, 3 walls, 20 % infill: a wedge that holds the lidar level")
A.unit("lidar", "lidar_base", low, "graphite", group="lidar", unit="lidar"); A.add("lidar_dome", dome, "visor", mass=0, group="lidar", unit="lidar"); A.lidar = (LX+BX, 0, lz-44); A.trim(["lidar_base"], ["belly_", "lidar_plate"])
# ---------------------------------------------------------------- fins with the 868 MHz antennas
for s in (1, -1):
    n = "left" if s > 0 else "right"; F = [(np.array([-228., s*52, 30.]), 92, 11), (np.array([-262., s*66, 78.]), 58, 8), (np.array([-292., s*79, 122.]), 30, 5)]; loft = lambda F, e=0: loft_v(np.array([c+np.array([a, b, 0]) for c, L_, h in F for a, b in sec(L_, h, e)]), 10)
    dn = [(np.array([-236., s*55, 14.]), 70, 9), (np.array([-262., s*66, -28.]), 46, 7), (np.array([-280., s*73, -58.]), 26, 5)]; aw = lambda r: rod((-238, s*56, 40), (-290, s*78.5, 118), r)+rod((-240, s*57, 8), (-278, s*72.5, -54), r)
    prt(f"fin_top_{n}", loft(F)-out-aw(1.9), "shell", f"fin_top_{n}", "fin"+n, "fins", (90, 0, 0), .5, "ASA, never carbon filled: it holds an antenna"); prt(f"fin_low_{n}", loft(dn)-out-aw(1.9)-loft(F), "shell", f"fin_low_{n}", "fin"+n, "fins", (90, 0, 0), .5, "ASA, never carbon filled")
    A.unit("ant868", "antenna_"+("flock" if s > 0 else "backbone"), aw(1.6)-out, "rubber", group="fin"+n, unit="antenna_"+("flock" if s > 0 else "backbone")); A.unit("antvideo", f"antenna_video_{n}", rod((150, s*42, -14), (150, s*42, 8), 1.6), "rubber", unit="video")
# ---------------------------------------------------------------- line of light, gasket
XS = [r[0] for r in R]; WY = [r[1][2][0] for r in R]; WZ = [r[1][2][1] for r in R]; lx = np.linspace(138, 226, 12)
lin = uni([sweep([(x, s*(np.interp(x, XS, WY)-.2), np.interp(x, XS, WZ)) for x in lx], [ell(2.6, 1.0, 10)]*12) for s in (1, -1)]); sh_all = uni([p.m for p in A.parts if p.name.startswith("shoulder")])
half = shell(R, .65, 9, (.65, .65))[1]; A.add("light_line", (lin ^ out)-half-fc-sh_all, "violet_light", mass=2.0, group="line", unit="lights"); A.trim(["canopy_", "belly_", "nose_glass", "face"], ["light_line"])
gk = (skin-fc-lean(1)) ^ box(0, 0, .2, 900, 400, 1.6); A.add("gasket", gk-hole-face-uni([p.m for p in A.parts if p.name.startswith("light")]), "tpu", "bought", mass=None, note="EPDM foam 1.6x1.3 mm between canopy and belly", group="seal", unit="body"); A.trim(["canopy_", "belly_", "nose_glass", "battery_tray"], ["gasket"])
A.trim(["canopy_", "belly_", "nose_glass", "face", "gasket", "battery_tray"], ["parachute_can", "chute_ring", "eye_top_", "tube_", "gimbal_", "fin_", "node_", "tray_screw"]); A.trim(["canopy_rear", "belly_rear"], ["chute_lid"])
for n in ("canopy_front", "canopy_rear", "nose_glass", "belly_front", "belly_rear", "battery_tray"): p = A.get(n); p.m = p.m-uni([mir(slot_ if n.startswith(("canopy", "nose")) else tsol, a < 0, b < 0).translate((-BX, 0, 0)) for a, b in QUAD])   # no plug stays inside the arm tubes
# wiring that is not in the arms
W2 = [("battery to switch, 2 x 10 AWG", [(81.2, 12, -26), (81.2, 12, -8)], 2.3, 62*2), ("bus to the arms, 2 x 10 AWG", [(-84, 20.5, 1.0), (-44, 20.5, 1.0)], .9, 62*2), ("gimbal", [(140, 34, -14), (126, 34, -6)], 1.2, 12), ("lidar and rear lens", [(-134, 62, -20), (-134, 58, -4)], 1.4, 14)]
for i, (n, p, r, gm) in enumerate(W2): A.add(f"harness_{i+1}", run_wire(n, p, r, gm), "rubber", mass=0, group="harness", unit="wiring")
EXTRA = [("battery leads and series lead, 10 AWG", .42, 62), ("four foot wires in the legs, 16 AWG", 4*.42, 18), ("signal, camera and USB leads", 3.2, 9)]
Wm = sum(L*g for _, L, g in WIRES)+sum(L*g for _, L, g in EXTRA); A.buy("wiring", "Silicone wire: 14 AWG in the arms, 10 AWG at the battery, 16 AWG to the feet, signal leads", 1, round(Wm, 1), 45, "generic", f"length measured in the model, {sum(L for _, L, _ in WIRES)+sum(L for _, L, _ in EXTRA):.1f} m in all, times the usual mass of the wire; the leads that are not drawn are an estimate")
A.buy("arm_hardware", "Straps for the batteries, cable ties, foam pads", 1, 28.0, 8, "generic", "estimate")
A.unit("wiring", "wire_block", box(-92, 34, 3, 12, 22, 8, 2), "rubber", group="harness", unit="wiring")
# code, bird, marking plate
cab = A.get("canopy_front").m+A.get("canopy_rear").m
for s in (1, -1):
    n = "left" if s > 0 else "right"; A.decal("code_"+n, cab, on_side(text("QN210", 24).translate((0, 0, 84)), -150, 8, s, -36), (0, s*.6, .8)); A.decal("number_"+n, cab, on_side(text("07", 24).translate((0, 0, 84)), -62, 8, s, -36), (0, s*.6, .8))
A.decal("bird", A.get("nose_glass").m, bird(13).translate((168, 0, 40)), (0, 0, 1), "code")
from build123d import Location
ML = Location((-60, 0, -67.45), (180, 0, 90))
class _P:
    buy = lambda s, *a, **k: A.buy(*a, **k)
    def unit(s, key, name, shape, mat, **k): A.unit(key, name, from_cad(shape), mat, group="mark", unit="body")
    def add(s, name, shape, mat, **k): A.add(name, from_cad(shape), mat, mass=0, group="mark", unit="body")
oro.marking(_P(), ML, 56, 34, "QN210"); t_ = A.get("battery_tray"); t_.m = (t_.m+box(-60, 0, -66.4, 36, 64, 1.2, 2))-from_cad(oro.plate_recess(ML, 56, 34, .6))
for p in A.parts: p.m = p.m.translate((BX, 0, 0))
for n in ('nose_glass', 'eye_top_ring'):
    p = A.get(n); p.m = max(p.m.decompose(), key=lambda q: q.volume())
A.discs = [(x+BX, y, z, r, h) for x, y, z, r, h in A.discs]; A.clean()
A.DRAG = dict(body=("canopy", "belly", "battery_tray", "nose_glass", "face", "chute_lid", "eye_top", "eye_low"), arms=("shoulder", "sleeve", "arm_ring", "nacelle"), motors=("motor_1", "motor_2", "motor_3", "motor_4"), legs=("leg_", "shoe"), gimbal=("gimbal",), lidar=("lidar",), tail=("fin_",))
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "draft": A.render([("q1", 24, 8, 1.0), ("q2", 150, 28, 1), ("q3", 90, 3, 1), ("q4", 38, -32, 1.0)], (900, 570), 2, "draft_")
    else:
        A.check(); print("\n".join(A.log[-90:])) if mode == "quick" else None
        A.write_bom(); A.save() if mode == "quick" else None
        if mode != "quick":
            print("nodes", A.glb()); A.cut_files(); A.save()
            wt = A.info["mass_total"]; bb = np.array([p.m.bounding_box() for p in A.parts if not (p.group or "").startswith("rotor")]); lo_, hi_ = bb.min(0), bb.max(0); PX, PY = 2*(MX+RP), 2*(MY+RP)
            A.drawing(dict(top=[("h", -PY/2, PY/2, -MX-RP-50, f"{PY:.0f} over propellers"), ("v", -MX, MX, -MY-RP-45, f"{2*MX:.0f}"), ("h", -MY, MY, -MX-RP-130, f"{2*MY:.0f} between motors"), ("v", lo_[0], hi_[3], PY/2+40, f"{hi_[3]-lo_[0]:.0f}")],
                           front=[("h", lo_[1], hi_[4], lo_[2]-45, f"{hi_[4]-lo_[1]:.0f} without propellers"), ("v", lo_[2], hi_[5], PY/2+25, f"{hi_[5]-lo_[2]:.0f}")], side=[("h", -FX, FX, lo_[2]-45, f"{2*FX:.0f} between feet (across {2*FY:.0f})")]),
                      "QN210 Pro", (f"Sizes in mm. Mass {wt:.0f} g, calculated from the design files.", "Four 21 inch propellers. Battery 12S, 22 Ah, 977 Wh. Feet for Nest L."))
            if mode in ("all", "web"): A.panel()
            if mode == "all": A.render()
        print("total", A.total_mass(), A.info["cost_eur"])
