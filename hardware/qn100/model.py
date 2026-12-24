"""QN100 Plus: 10 inch patrol quadcopter. Carbon tubes between two plates, 360 view from one lens above and one below."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *

A = Assembly("QN100", "Plus", "qn100")
D = "2026-12-24"; CN = "China (unverified)"
A.buy("motor", "BrotherHobby Avenger 3110 730KV, 6S", 4, 76.0, 38, "https://rcdrone.top/products/src-162-brotherhobby-avenger-3110-730kv-900kv-motor-cw", "mass and 3.3 kg+ maximum pull from shop; 19 mm bolt circle assumed; price is an estimate", origin=CN)
A.buy("propeller", "HQProp 10x5x3 glass-fibre nylon, 2 CW + 2 CCW", 4, 17.0, 3.5, "https://www.hqprop.com", "estimate, not checked", origin=CN)
A.buy("esc", "Holybro Tekko32 F4 4-in-1 50A AM32, 4-6S, 30.5x30.5 mm", 1, 13.8, 80, "https://www.getfpv.com/holybro-tekko32-50a-4-6s-am32-4-in-1-esc-30-5x30-5-f4-mcu.html", "mass, size and 85.99 USD from shop, "+D, origin=CN)
A.buy("autopilot", "Holybro Pixhawk 6C Mini (ArduPilot)", 1, 39.2, 165, "https://holybro.com/products/pixhawk-6c-mini", "176.99 USD from maker; 53.3x39x16.2 mm and 39.2 g from docs.px4.io", origin=CN, alt="ARK FPV or ARKV6X, USA built (https://arkelectron.com, https://docs.px4.io/main/en/flight_controller/ark_fpv.html)")
A.buy("power", "Power monitor and 5.2 V 5 A step-down for the computer, 12 V 2 A for lights and speaker", 1, 32.0, 45, "generic", "estimate")
A.buy("cell", "Molicel INR-21700-P50B 5000 mAh cell (pack 6S2P)", 12, 70.0, 5.0, "https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html", "datasheet and shop, "+D, origin="Taiwan (unverified)")
A.buy("pack", "Pack extras: nickel, 6S battery monitor, NTC, XT60, wrap", 1, 55.0, 30, "generic", "estimate")
A.buy("radio", "Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board", 1, 9.0, 45, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz sleeve dipole, flexible, U.FL or SMA lead", 2, 8.0, 9, "generic", "estimate; measure match with a VNA")
A.buy("computer", "Raspberry Pi 5 8 GB", 1, 46.0, 95, "https://www.raspberrypi.com/products/raspberry-pi-5/", "mass from common knowledge, price is an estimate", origin="UK (unverified)", alt="already non-Chinese")
A.buy("ai", "Raspberry Pi AI HAT+ 13 TOPS (Hailo-8L)", 1, 34.0, 70, "https://www.raspberrypi.com/products/ai-hat/", "70 USD from maker; 34 g from waveshare.com", origin="UK, accelerator from Israel (unverified)", alt="already non-Chinese")
A.buy("video", "Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP", 1, 15.0, 30, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("antvideo", "2.4 GHz antenna, U.FL lead", 2, 3.0, 4, "generic", "estimate")
A.buy("fisheye", "Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697)", 2, 16.0, 95, "https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html", "220 deg from maker; mass and price are estimates")
A.buy("thermal", "InfiRay Tiny1-C 256x192 thermal core with USB adapter", 1, 8.0, 250, "https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html", "core 2.5 g from maker, adapter mass estimated; 266 USD at rcdrone.top", origin=CN, alt="Teledyne FLIR Lepton 3.5 160x120, USA (https://www.flir.com/products/lepton/)")
A.buy("gnss", "Holybro DroneCAN H-RTK F9P Helical with compass", 1, 61.2, 205, "https://holybro.com/products/dronecan-h-rtk-f9p-helical", "61.2 g, size and 219 USD from maker, "+D, origin=CN+", receiver from Switzerland", alt="ARK RTK GPS, USA (https://arkelectron.com)")
A.buy("flow", "MicoAir MTF-01P optical flow and 12 m lidar", 1, 8.0, 32, "https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor", "mass and price from shop, "+D, origin=CN, alt="ARK Flow, USA (https://arkelectron.com)")
A.buy("speaker", "50 mm 8 ohm 5 W waterproof speaker with class D amplifier", 1, 62.0, 18, "generic", "estimate")
A.buy("light", "Two 10 W white LEDs on one aluminium core, with driver", 1, 24.0, 18, "generic", "estimate")
A.buy("signals", "Green strobe, red and green side lights", 1, 4.0, 6, "generic", "estimate")
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin="Czechia (unverified)", alt="already non-Chinese")
A.buy("halt", "Halt: flight termination independent of the autopilot. Own controller, own receiver and own 1S 150 mAh cell", 1, 14.0, 38, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us", alt="ABZ Innovation FTS, 750 USD (https://measur.ca/products/abz-innovation-flight-termination-system)")
A.buy("halt_switch", "Solid-state switch between battery and ESC, 40 V, 120 A, driven only by Halt", 1, 15.0, 22, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 12, 22, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, XT60, 1000 uF 35 V capacitor, connectors, straps, sleeves", 1, 105.0, 30, "generic", "estimate")
A.buy("seal", "EPDM gaskets, coating, pressure vent", 1, 12.0, 12, "generic", "estimate")

R = 127.0; MX, MY = 134.0, 180.0
Z1, ZT, Z2 = 2.0, 10.0, 18.0               # lower plate top, tube axis, upper plate bottom
TOP = 20.0
MOT = [(MX, -MY, 1), (-MX, MY, 1), (MX, MY, -1), (-MX, -MY, -1)]
u = np.array([0.5, 0.866])
FY = 130.0; FX = MX-(MY-FY)*u[0]/u[1]       # nest M foot pattern: 105.1 x 130
OUT = [(-190, 13, 16), (-105, 37, 40), (0, 47.5, 53), (95, 43, 47), (165, 27, 30)]
BEL = [(-190, 13, 12), (-105, 37, 46), (0, 47.5, 57), (95, 43, 52), (165, 27, 33)]
NB = 2.9                                   # squarer belly: it holds the battery
W = 1.6; SPL = 55.0
col = lambda c, i: [q[i] for q in c]
wid = lambda x: float(smooth(col(OUT, 0), col(OUT, 1), x))
def axis_x(y, z, x0, x1, r): return Location((x0, y, z), (0, 90, 0)) * Cylinder(r, x1-x0, align=(Align.CENTER, Align.CENTER, Align.MIN))

def outline(x0, x1, inset=0.0, n=19):
    xs = np.linspace(x0, x1, n); ws = [wid(x)-inset for x in xs]
    return make_face([Edge.make_spline([Vector(x, w) for x, w in zip(xs, ws)]), Edge.make_line((x1, ws[-1]), (x1, -ws[-1])),
                      Edge.make_spline([Vector(x, -w) for x, w in zip(xs[::-1], ws[::-1])]), Edge.make_line((x0, -ws[0]), (x0, ws[0]))])

# --- plates
quad = [(sx, sy) for sx in (1, -1) for sy in (1, -1)]
CL = []                                    # clamp screws
for sx, sy in quad:
    c = np.array([44.0, 24.1])
    for a in (-11, 11):
        for b in (-11.5, 11.5):
            q = c + u*b + np.array([-u[1], u[0]])*a; CL.append((sx*q[0], sy*q[1]))
BOSS = [(118, 32), (118, -32), (0, 40.4), (0, -40.4), (-104, 29), (-104, -29)]
cl_holes = [Location(p) * Circle(1.6) for p in CL]
low = outline(-182, 140, 2.2) - cl_holes - [Location(p) * Circle(1.7) for p in BOSS]
low = low - [Location(p) * Circle(1.6) for p in square(30.5)] - [Location((-146, 0)) * SlotOverall(38, 20)] - [Location((-172, s*7.5)) * Circle(1.6) for s in (1, -1)]
low = low - [Location((x, 0)) * SlotOverall(26, 16) for x in (72, 104)] - [Location((x, s*36)) * Rectangle(20, 3) for x in (-52, 78) for s in (1, -1)] - [Location((-85+a, b)) * Circle(1.6) for a, b in square(30.5)]
upp = outline(-112, 124, 2.2) - cl_holes - [Location(p) * Circle(1.7) for p in BOSS] - [Location((0, 0)) * Rectangle(26, 30)] - [Location((-82, 0)) * SlotOverall(34, 24)] - [Location((86, 0)) * SlotOverall(40, 30)]
low, upp = Sketch() + low, Sketch() + upp
A.add("lower_plate", extrude(low, 2, dir=(0, 0, 1)), "carbon", "cut", note="3K carbon plate 2.0 mm"); A.dxf("lower_plate_2mm", low)
A.add("upper_plate", extrude(upp.moved(Location((0, 0, Z2))), 2, dir=(0, 0, 1)), "carbon", "cut", note="3K carbon plate 2.0 mm"); A.dxf("upper_plate_2mm", upp)

# --- arms, clamps, motor mounts, legs
LEGH = 104.0
for i, (x, y, cw) in enumerate(MOT):
    sx, sy = math.copysign(1, x), math.copysign(1, y); uu = np.array([sx*u[0], sy*u[1]]); ang = math.degrees(math.atan2(uu[1], uu[0]))
    m = np.array([x, y]); inner = np.array([sx*44, sy*24.1]) - uu*16; c = np.array([sx*44, sy*24.1])
    A.add(f"arm_tube_{i+1}", tube((*inner, ZT), (*(m+uu*14), ZT), 16, 14), "carbon", "cut", pn="arm_tube", note="woven carbon tube 16x14 mm, cut to length")
    blk = Location((c[0], c[1], Z1), (0, 0, ang)) * box(0, 0, 0, 34, 31, 16, 3)
    bore = tube((*(inner-uu*20), ZT), (*(m+uu*40), ZT), 16.1, 0)
    blk = blk - bore - [cyl(px, py, 0, 30, 1.6) for px, py in CL if px*sx > 0 and py*sy > 0]
    A.add(f"arm_clamp_{i+1}", blk, "pa_cf", "printed", pn="arm_clamp", fill=0.8, note="PA6-CF, 5 walls, 50 % infill")
    # motor mount: sleeve with a round pad on top
    sl = tube((*(m-uu*28), ZT), (*(m+uu*17), ZT), 22, 0) + cyl(x, y, ZT, Z2+4, 20.5) + Location((x+uu[0]*17, y+uu[1]*17, ZT)) * Sphere(11)
    sl = sl - tube((*(m-uu*40), ZT), (*(m+uu*14.2), ZT), 16.1, 0) - cyl(x, y, Z2+2.0, Z2+9, 4) - [cyl(px, py, ZT+8.5, Z2+9, 1.6) for px, py in square(19/2**.5, x, y)]
    sl = sl - cyl(*(m-uu*24), ZT-20, ZT+20, 1.6)
    A.add(f"motor_mount_{i+1}", sl, "pa_cf", "printed", pn="motor_mount", fill=0.8, rot=(180, 0, 0), note="PA6-CF, 5 walls, 50 % infill, epoxy to the tube")
    A.add(f"mount_screw_{i+1}", bolt(*(m-uu*24), ZT+11.3, 3, 24, head_h=2.0, head_d=5.5), "steel", "fastener")
    t = [p for p in A.parts if p.name == f"arm_tube_{i+1}"][0]; t.shape = t.shape - cyl(*(m-uu*24), ZT-20, ZT+20, 1.6)
    b, bl, sh = motor(x, y, Z2+4, 37.6, 24, 5, 14, mount=(19, 3), base_d=28)
    A.unit("motor", f"motor_{i+1}_base", b, "motor", group=f"rotor{i}"); A.add(f"motor_{i+1}_bell", bl, "motor_v" if i in (0, 2) else "motor", mass=0, group=f"rotor{i}"); A.add(f"motor_{i+1}_shaft", sh, "steel", mass=0, group=f"rotor{i}")
    A.unit("propeller", f"propeller_{i+1}", prop(x, y, Z2+28.1, 254, 127, 3, 20, 9, cw=cw, chord=25, rot=25*i), "prop", pn="propeller_"+("ccw" if cw > 0 else "cw"), group=f"rotor{i}")
    A.disc(x, y, Z2+32.6, R, 12)
    # leg on the tube
    fx, fy = sx*FX, sy*FY
    leg = loft([Location((fx-sx*a, fy, z), (0, 0, ang)) * Ellipse(p/2, q/2) for z, p, q, a in ((ZT-1, 30, 25, 0), (-18, 17, 12, 3), (-60, 13, 10.5, 4), (-88, 12.5, 12.5, 1), (-LEGH, 13, 13, 0))])
    leg = leg + tube((*(np.array([fx, fy])-uu*14), ZT), (*(np.array([fx, fy])+uu*14), ZT), 21.5, 0) - bore - cyl(fx, fy, -LEGH-1, -LEGH+9, 2.05) - cyl(fx, fy, ZT, ZT+15, 1.6)
    A.add(f"leg_{i+1}", leg, "pa_cf", "printed", pn="leg_"+("left" if x*y > 0 else "right"), fill=0.6, rot=(0, 90, 0), note="PA6-CF, 4 walls, 25 % infill, lies on its side")
    A.add(f"foot_contact_{i+1}", (Location((fx, fy, -LEGH-1.6)) * Sphere(6.2) & box(fx, fy, -LEGH-9, 20, 20, 9)) + cyl(fx, fy, -LEGH, -LEGH+8.5, 2.0), "gold", "fastener")
    for k, (px, py) in enumerate(square(19/2**.5, x, y)): A.add(f"motor_screw_{i}{k}", cyl(px, py, Z2+.8, Z2+8, 1.5), "steel", "fastener", group=f"rotor{i}")
for i, (px, py) in enumerate(CL): A.add(f"clamp_screw_{i+1}", bolt(px, py, TOP, 3, 22, head_h=1.7, head_d=5.5) , "steel", "fastener")

# --- wing roots: they turn the tube into a swept wing where it leaves the body
fence = extrude(outline(-188, 160, 0.0).moved(Location((0, 0, -10))), 50, dir=(0, 0, 1))
for i, (x, y, cw) in enumerate(MOT):
    sx, sy = math.copysign(1, x), math.copysign(1, y); uu = np.array([sx*u[0], sy*u[1]]); c = np.array([sx*44, sy*24.1])
    sec = []
    for d, cw_, ht in ((6, 60, 17.0), (30, 50, 17.4), (55, 33, 18.6), (84, 20.4, 20.4)):
        q = c + uu*d
        pl = Plane(origin=(q[0], q[1], ZT), x_dir=(-uu[1], uu[0], 0), z_dir=(uu[0], uu[1], 0))
        sec.append(pl * Ellipse(cw_/2, ht/2))
    wing = loft(sec) - fence - tube((*(c-uu*30), ZT), (*(c+uu*120), ZT), 16.2, 0)
    A.add(f"wing_root_{i+1}", wing.solids().sort_by(Solid.volume)[-1], "back", "printed", pn="wing_root_"+("a" if x*y > 0 else "b"), fill=0.35, rot=(0, 0, 0), note="ASA, 2 walls, 8 % infill, glue to the tube")

# --- shells
co, ci = hull(OUT, TOP, 1), hull(OUT, TOP, 1, d=W, ends=(W, 0))
def lip(c, z, up): return (hull(c, z, up, d=W*0.5, ends=(1, 0), n=2.4 if up > 0 else NB) - hull(c, z, up, d=5, ends=(5, 0), n=2.4 if up > 0 else NB)) & box(-8, 0, z if up > 0 else z-2.4, 330, 200, 2.4)
clr = [cyl(px, py, TOP-1, TOP+2.3, 3.2) for px, py in CL]
can = co - ci + lip(OUT, TOP, 1) + [cyl(x, y, TOP, TOP+10, 4.4) & co for x, y in BOSS] - [cyl(x, y, TOP-1, TOP+8, 2.1) for x, y in BOSS] - clr
top_z = lambda x: TOP+float(smooth(col(OUT, 0), col(OUT, 2), x))
CAMX = 104.0; ct = top_z(CAMX)
can = can + (cone(CAMX, 0, ct-12, ct+7, 24, 15.5) - hull(OUT, TOP, 1, d=W*.5, ends=(1, 0))) - cyl(CAMX, 0, ct-20, ct+20, 10.5)
GX = -112.0; gz = top_z(GX)
can = can + (cone(GX, 0, gz-14, gz+5, 23, 16.5) - hull(OUT, TOP, 1, d=W*.5, ends=(1, 0))) - cyl(GX, 0, gz-30, gz+20, 14.2)
logo = logo_prism(128, 40, 110, cx=-6) & (co - hull(OUT, TOP, 1, d=0.6, ends=(.6, 0)))
can = can - logo - box(163.5, 0, TOP-1, 5, 48, 5)
A.add("canopy_rear", can & box(SPL-250, 0, 0, 500, 200, 200), "back", "printed", note="ASA, 1.6 mm wall; bond or bolt to the front half with the joint ring")
A.add("canopy_front", can & box(SPL+250.1, 0, 0, 500, 200, 200), "back", "printed", note="ASA, 1.6 mm wall")
A.add("logo_inlay", logo, "logo", "printed", note="second colour, printed together with canopy")
bo, bi = hull(BEL, 0, -1, n=NB), hull(BEL, 0, -1, n=NB, d=W, ends=(W, 0))
bot_z = lambda x: -float(smooth(col(BEL, 0), col(BEL, 2), x))
bell = bo - bi + lip(BEL, 0, -1) + [cyl(x, y, -80, 0, 5.4) & bo for x, y in BOSS] - [cyl(x, y, -80, 1, 1.7) for x, y in BOSS] - [cyl(x, y, -80, -12, 3.2) for x, y in BOSS]
bell = bell - [cyl(px, py, -3.4, 1, 3.4) for px, py in CL] - box(163.5, 0, -4, 5, 48, 5)
cb = bot_z(CAMX); SPX = -104.0; sb = bot_z(SPX)
bell = bell + ((Location((CAMX, 0, cb-7)) * Cone(15.5, 24, 19, align=(Align.CENTER, Align.CENTER, Align.MIN))) - hull(BEL, 0, -1, n=NB, d=W*.5, ends=(1, 0))) - cyl(CAMX, 0, cb-20, cb+20, 10.5)
bell = bell - [Location((SPX+a*9, b*9, 0)) * cyl(0, 0, -70, -8, 2.4) for a in (-1, 0, 1) for b in (-1, 0, 1)] - box(136, 0, -70, 14, 24, 45, 3)
bell = bell - [Location((x, s*46, -14), (0, 0, 0)) * Box(5, 14, 14) for x in (-18, -8, 2+10, 22) for s in (1, -1)]
bz = bot_z
MZ = min(bz(x) for x in np.linspace(-34-24, -34+24, 9))-.4; ML = Location((-34, 0, MZ), (180, 0, 0))   # flat pad with the marking plate
bell = bell + (box(-34, 0, MZ, 47, 31, 9, 3) - hull(BEL, 0, -1, n=NB, d=W*.5, ends=(1, 0))) - plate_recess(ML, 44, 28)
marking(A, ML, 44, 28, "QN100")
A.add("belly", bell & box(SPL-250, 0, -120, 500, 200, 121), "belly", "printed", rot=(180, 0, 0), note="ASA, 1.6 mm wall")
A.add("throat", bell & box(SPL+250.1, 0, -120, 500, 200, 121), "throat", "printed", rot=(180, 0, 0), note="ASA violet, 1.6 mm wall")
wa = extrude(outline(-188, 160, 0.4).moved(Location((0, 0, Z1+.1))), 15.8, dir=(0, 0, 1)) - extrude(outline(-186, 162, 2.0).moved(Location((0, 0, 0))), 30, dir=(0, 0, 1))
wa = wa - [tube((sx*20, sy*(24.1-24*u[1]/u[0]), ZT), (sx*MX, sy*MY, ZT), 16.6, 0) for sx, sy in quad] - [cyl(x, y, 0, 30, 3.2) for x, y in BOSS]
wa = wa - [Location((c_[0], c_[1], 0), (0, 0, math.degrees(math.atan2(c_[1]/abs(c_[1])*u[1], c_[0]/abs(c_[0])*u[0])))) * box(0, 0, 0, 34.6, 31.6, 30, 3) for c_ in [(sx*44, sy*24.1) for sx, sy in quad]]
A.add("waist_rear", wa & box(SPL-250, 0, 0, 500, 200, 60), "petg", "printed", note="PETG, closes the gap between the plates")
A.add("waist_front", wa & box(SPL+250.1, 0, 0, 500, 200, 60), "petg", "printed", note="PETG, closes the gap between the plates")
for i, (x, y) in enumerate(BOSS):
    A.add(f"shell_screw_{i+1}", bolt(x, y, -12, 3, 40, down=False), "steel", "fastener")
    A.add(f"shell_insert_{i+1}", insert(x, y, TOP+.2, 5.7, 4.2, 3), "brass", "fastener")
    A.add(f"shell_spacer_{i+1}", insert(x, y, Z1, 16, 6, 3.3), "aluminium", "fastener")

# --- the two fisheye lenses
def eye(name, z, up):
    s = 1 if up else -1; at = lambda q: Location((CAMX, 0, z), (0, 0 if up else 180, 0)) * q
    A.unit("fisheye", name+"_board", at(box(0, 0, -20, 24, 25, 1.6)), "pcb", group=name)
    A.add(name+"_barrel", at(cyl(0, 0, -18.4, 4, 10.2)), "alu_black", mass=0, group=name)
    A.add(name+"_lens", at(Location((0, 0, 1.0)) * Sphere(9.0) & cyl(0, 0, 4, 14, 9)), "lens", mass=0, group=name)
eye("eye_top", ct+7, True); eye("eye_bottom", cb-7, False)

# --- nose mask: thermal in the centre, lights at the sides
mk = (hull(OUT, TOP, 1, d=W+.25, ends=(0, 0)) & box(163.4, 0, TOP+.05, 3, 100, 60)) + (hull(BEL, 0, -1, n=NB, d=W+.25, ends=(0, 0)) & box(163.4, 0, -60, 3, 100, 59.95)) + box(163.4, 0, -.2, 3, 50, 20.6)
A_ = [(-14, 24, 10.5), (14, 24, 10.5)]
mk = mk - axis_x(0, 4, 150, 180, 7.3) - [axis_x(y, -14, 150, 180, 8.3) for y in (-12, 12)]
A.add("mask", mk, "petg", "printed", rot=(0, 90, 0), note="PETG black, 3 mm")
A.unit("thermal", "thermal_body", box(154, 0, -5, 8, 18, 18), "chip", group="th"); A.add("thermal_barrel", axis_x(0, 4, 158.1, 168.5, 7.0) - axis_x(0, 4, 167, 169, 5.6), "alu_black", mass=0, group="th"); A.add("thermal_lens", axis_x(0, 4, 165.5, 166.9, 5.5), "lens", mass=0, group="th")
A.unit("light", "light_core", [axis_x(y, -14, 157, 165.2, 8.0) for y in (-12, 12)], "light")
for s in (1, -1): A.add(f"side_light_{s}", Location((158, s*wid(158), 10)) * Box(12, 2.2, 5), "light_red" if s > 0 else "light_green", mass=0)
A.unit("signals", "strobe", cyl(-80, 0, top_z(-80)-3, top_z(-80)+2.5, 4), "light_green")
for p in A.parts:
    if p.name in ("canopy_rear", "logo_inlay"): p.shape = p.shape - cyl(-80, 0, 40, 100, 4.1)
    if p.name in ("waist_front",): p.shape = p.shape - [Location((158, s*wid(158), 10)) * Box(12.3, 4, 5.3) for s in (1, -1)]

# --- battery: 12 cells, two blocks of three by two
k = 0
for xx in (-66, 9.6):
    for yy in (-21.8, 0, 21.8):
        for zz in (-13.0, -34.6):
            k += 1; A.unit("cell", f"cell_{k}", axis_x(yy, zz, xx, xx+70.2, 10.78), "battery", group="pack")

# --- electronics
s, ch = pcb(0, 0, 5, 37, 48, square(30.5), 1.6, chips=((0, -14, 26, 10, 2), (0, 14, 26, 10, 2), (0, 0, 10, 10, 1.2)), t=1.6)
A.unit("esc", "esc_4in1", s, "pcb", free=True); A.add("esc_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(-85, 0, 5, 36, 36, square(30.5, 0, 0) and [(-85+a, b) for a, b in square(30.5)], 1.6, chips=((-8, 6, 12, 14, 2.2), (9, 6, 12, 14, 2.2), (0, -10, 8, 8, 1)))
A.unit("radio", "pluma_duo", s, "pcb", free=True); A.add("radio_chips", ch, "chip", mass=0, free=True)
A.unit("halt", "halt_board", box(82, 0, Z1+.5, 28, 30, 7, 1), "throat"); A.unit("halt_switch", "halt_switch", box(112, 0, Z1+.5, 26, 24, 6, 1), "chip")
A.unit("autopilot", "autopilot", box(-38, 0, TOP+2.5, 53.3, 39, 16.2, 2), "belly")
A.unit("rid", "remote_id", box(-38, 0, TOP+20, 30, 14, 6, 1), "throat"); A.unit("rc", "rc_receiver", box(-38, 14, TOP+20, 18, 11, 3), "pcb")
s, ch = pcb(40, 0, TOP+5, 85, 56, [(40+39, 24.5), (40-19, 24.5), (40+39, -24.5), (40-19, -24.5)], 1.4, chips=((-10, 0, 17, 17, 2.4), (32, 0, 20, 50, 14)))
A.unit("computer", "computer", s, "pcb", free=True); A.add("computer_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(29, 0, TOP+21, 62, 56, None, chips=((-8, 0, 20, 20, 2),)); A.unit("ai", "ai_board", s, "pcb", free=True); A.add("ai_chips", ch, "chip", mass=0, free=True)
A.unit("video", "video_module", box(28, 0, TOP+27, 45, 40, 11, 1), "aluminium")
A.unit("gnss", "gnss_module", box(-111, 0, TOP+1.5, 48, 34, 20, 2), "belly", n=1, group="gnss"); A.add("gnss_helix", cyl(GX, 0, TOP+21.5, TOP+80.5, 13.75), "petg", mass=0, group="gnss")
A.unit("flow", "flow_lidar", box(136, 0, bot_z(136)+7, 20.8, 32, 11, 2), "chip")
A.unit("speaker", "speaker", cone(SPX, 0, -36, -14, 21, 13), "chip")

# --- forked tail with one 868 MHz antenna on each tip
def streamer(s, g=0):
    L, Rr, _ = curve_arm((-164, s*8.5), (-318, s*82), (10, -s*21), 24+g, 8+g, power=0.8)
    return extrude(smooth_face(L, Rr), 7, dir=(0, 0, 1)) + cyl(-318, s*82, 0, 16, 8)
TZ = -7.2
for s in (1, -1):
    t = Location((0, 0, TZ)) * streamer(s) - cyl(-172, s*7.5, -20, 2, 1.6) - cyl(-318, s*82, -20, 30, 4.6) - box(-150, 0, -20, 80, .2, 40)
    t = t & box(-200, s*100.15, -40, 400, 200, 80)
    A.add("tail_"+("left" if s > 0 else "right"), t, "throat", "printed", note="ASA, never carbon filled: it holds the antennas")
    A.add(f"tail_screw_{s}", bolt(-172, s*7.5, Z1, 3, 12, head_h=1.7, head_d=5.5), "steel", "fastener")
    A.unit("ant868", f"antenna_868_{'backbone' if s > 0 else 'flock'}", whip(-318, s*82, TZ, 176, 7, base=16, base_d=9), "rubber")
    A.unit("antvideo", f"antenna_video_{s}", Location((-146, s*13, -14), (180, 0, 0)) * whip(0, 0, 0, 62, 5, base=8, base_d=7), "rubber")
q = next(p for p in A.parts if p.name == "belly")
for dz in (TZ-.3, TZ+.6): q.shape = q.shape - [Location((0, 0, dz)) * streamer(s, .8) for s in (1, -1)]
q.shape = q.shape - box(-172, 0, TZ-.3, 24, 32, 9) - [cyl(-146, s*13, -60, 0, 3.8) for s in (1, -1)]

A.unit("charge", "charge_board", box(-76, 0, TOP+2.2, 20, 35, 6), "pcb")

if __name__ == "__main__": A.main()
