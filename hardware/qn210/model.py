"""QN210 Pro: 21 inch long-watch quadcopter. Carbon tubes with folding joints, zoom gimbal, scanning lidar, parachute.
FOLD=1 builds the transport pose (front arms forward, rear arms back) for the folded render."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *

FOLD = os.environ.get("FOLD") == "1"
A = Assembly("QN210", "Pro", "qn210")
D = "2026-12-24"; CN = "China (unverified)"
A.buy("motor", "T-Motor (LIGPOWER) Antigravity MN6007 II KV160, 12S", 4, 159.0, 120, "https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html", "mass, size and thrust table from maker; 101.95 GBP at unmannedtechshop.co.uk; mounting circle NOT confirmed", origin=CN)
A.buy("propeller", "T-Motor P21x6.3 carbon, 2 CW + 2 CCW", 4, 30.0, 70, "https://www.ligpower.com/product/mn6007-v2-motor-antigravity-type.html", "propeller of the maker's test table; mass and price are estimates", origin=CN)
A.buy("esc", "T-Motor FLAME 60A 12S", 4, 73.5, 95, "https://store.tmotor.com/product/flame-60a-12s-V2-esc.html", "99.99 USD from maker; 73.5 g is the listed mass of the Flame Pro version", origin=CN)
A.buy("autopilot", "CubePilot Cube Orange+ standard set with ADS-B carrier board (ArduPilot)", 1, 73.0, 510, "https://www.lumenier.com/products/cubepilot-the-cube-orange-standard-set", "73 g and 545.99 USD from shop, "+D, origin="Taiwan or Australia (unverified)", alt="ARKV6X, USA built, 400 USD (https://arkelectron.com/?p=2115)")
A.buy("power", "12S power monitor and step-downs: 5.2 V 6 A, 12 V 5 A", 1, 85.0, 90, "generic", "estimate")
A.buy("battery", "Tattu G-Tech semi-solid 6S 22 Ah, 488 Wh, 193x76x59 mm, two in series", 2, 1807.0, 433, "https://gensace.de/products/tattu-semi-solid-state-300wh-kg-22000mah-10c-22-2v-6s1p-g-tech-lipo-battery-pack-with-xt90s-f.oembed", "mass, size and price from shop, "+D, origin=CN)
A.buy("radio", "Pluma Duo: two ARIS-compatible radios (backbone and flock) on one 36x36 mm board", 1, 9.0, 45, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz sleeve dipole, SMA lead", 2, 14.0, 12, "generic", "estimate; measure match with a VNA")
A.buy("computer", "Raspberry Pi 5 8 GB", 1, 46.0, 95, "https://www.raspberrypi.com/products/raspberry-pi-5/", "mass from common knowledge, price is an estimate", origin="UK (unverified)", alt="already non-Chinese")
A.buy("ai", "Raspberry Pi AI HAT+ 26 TOPS (Hailo-8)", 1, 34.0, 110, "https://www.raspberrypi.com/products/ai-hat/", "110 USD from maker; 34 g from waveshare.com", origin="UK, accelerator from Israel (unverified)", alt="already non-Chinese")
A.buy("video", "Video radio module, replaceable, in a USB 3 bay of 60x45x12 mm. First version: 2.4 GHz Wi-Fi limited to 100 mW EIRP", 1, 15.0, 30, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("antvideo", "2.4 GHz antenna, U.FL lead", 2, 4.0, 4, "generic", "estimate")
A.buy("fisheye", "Arducam 12.3 MP IMX477 with 220 deg fisheye lens (B0697)", 2, 16.0, 95, "https://www.arducam.com/arducam-12-3mp-hq-220-degree-fisheye-mipi-camera-for-raspberry-pi.html", "220 deg from maker; mass and price are estimates")
A.buy("gimbal", "SIYI ZR10 gimbal, 10x optical zoom", 1, 381.0, 680, "https://balticdrones.eu/products/fpv-hd-camera-siyi-zr10-4mp-10x-optical-zoom-gimbal", "381 g, 121x101x78 mm and price from shop, "+D+"; ArduPilot supports it", note="the rail also takes a ZT6 (197 g) or a ZT30 (854 g)", origin=CN)
A.buy("thermal", "InfiRay Tiny1-C 256x192 thermal core with USB adapter", 1, 8.0, 250, "https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html", "core 2.5 g from maker, adapter mass estimated; 266 USD at rcdrone.top", origin=CN, alt="Teledyne FLIR Lepton 3.5 160x120, USA (https://www.flir.com/products/lepton/)")
A.buy("lidar", "LightWare SF45/B scanning lidar, 50 m", 1, 59.0, 660, "https://www.mybotshop.de/Lightware-SF45-B-50m-320-LiDAR_3", "59 g, 51x48x44 mm from Mouser; 664.95 EUR with VAT from shop; ArduPilot supports it", origin="South Africa or USA (unverified)", alt="already non-Chinese")
A.buy("gnss", "Holybro DroneCAN H-RTK F9P Helical with compass", 1, 61.2, 205, "https://holybro.com/products/dronecan-h-rtk-f9p-helical", "61.2 g, size and 219 USD from maker, "+D, origin=CN+", receiver from Switzerland", alt="ARK RTK GPS, USA (https://arkelectron.com)")
A.buy("parachute", "Drone Rescue Systems DRS-10 class parachute, 5-10 kg", 1, 390.0, 1500, "https://www.unmannedsystemstechnology.com/company/drone-rescue-systems/drs-15-drone-parachute-system/", "390 g from maker listing; 165x75 mm and 390 g from maker listing; no public price, this one is a guess", origin="Austria (unverified)", alt="already non-Chinese")
A.buy("speaker", "77 mm 8 ohm 15 W waterproof horn speaker with class D amplifier", 1, 150.0, 35, "generic", "estimate")
A.buy("light", "Two 20 W white LEDs on one aluminium core, with driver", 1, 48.0, 30, "generic", "estimate")
A.buy("signals", "Green strobe, red and green side lights", 1, 6.0, 8, "generic", "estimate")
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin="Czechia (unverified)", alt="already non-Chinese")
A.buy("halt", "Halt: flight termination independent of the autopilot. Own controller, own receiver, own 1S 300 mAh cell. Cuts the motors and fires the parachute", 1, 20.0, 45, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us", alt="ABZ Innovation FTS, 750 USD (https://measur.ca/products/abz-innovation-flight-termination-system)")
A.buy("halt_switch", "Solid-state switch between battery and ESC, 80 V, 150 A, driven only by Halt", 1, 35.0, 40, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("joint", "Folding joint for 25 mm tube, machined aluminium, with thumb lock", 4, 62.0, 16, "generic", "estimate; choose one with a positive lock")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 25, 40, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires 10-14 AWG, XT90S, series lead, capacitors, connectors, sleeves", 1, 330.0, 70, "generic", "estimate")
A.buy("seal", "EPDM gaskets, coating, pressure vents", 1, 30.0, 25, "generic", "estimate")

R = 266.7; MX, MY = 285.0, 360.0
Z1, ZT, Z2 = 2.5, 15.0, 27.5; TOP = 30.0
MOT = [(MX, -MY, 1), (-MX, MY, 1), (MX, MY, -1), (-MX, -MY, -1)]
u = np.array([0.5, 0.866]); C0 = np.array([MX-(MY-40)*u[0]/u[1], 40.0]); HY = 96.0
H0 = np.array([MX-(MY-HY)*u[0]/u[1], HY])      # folding joint
OUT = [(-330, 17, 22), (-190, 54, 66), (0, 68, 86), (190, 58, 72), (300, 33, 42)]
BEL = [(-330, 17, 18), (-190, 58, 73), (0, 68, 82), (190, 61, 76), (300, 33, 46)]
NB = 3.1; W = 1.8; CUT = (-105.0, 118.0)
col = lambda c, i: [q[i] for q in c]
wid = lambda x: float(smooth(col(OUT, 0), col(OUT, 1), x))
top_z = lambda x: TOP+float(smooth(col(OUT, 0), col(OUT, 2), x))
bot_z = lambda x: -float(smooth(col(BEL, 0), col(BEL, 2), x))
up_h = lambda **k: hull(OUT, TOP, 1, **k)
dn_h = lambda **k: hull(BEL, 0, -1, n=NB, **k)
def axis_x(y, z, x0, x1, r): return Location((x0, y, z), (0, 90, 0)) * Cylinder(r, x1-x0, align=(Align.CENTER, Align.CENTER, Align.MIN))
def outline(x0, x1, inset=0.0, n=19):
    xs = np.linspace(x0, x1, n); ws = [wid(x)-inset for x in xs]
    return make_face([Edge.make_spline([Vector(x, w) for x, w in zip(xs, ws)]), Edge.make_line((x1, ws[-1]), (x1, -ws[-1])),
                      Edge.make_spline([Vector(x, -w) for x, w in zip(xs[::-1], ws[::-1])]), Edge.make_line((x0, -ws[0]), (x0, ws[0]))])
def thirds(name, sh, mats, box_z, **kw):
    z0, hz = box_z
    for tag, a, b, mat in (("rear", -600, CUT[0], mats[0]), ("middle", CUT[0]+.1, CUT[1], mats[1]), ("front", CUT[1]+.1, 600, mats[2])):
        A.add(f"{name}_{tag}", sh & box((a+b)/2, 0, z0, b-a, 400, hz), mat, "printed", **kw)

quad = [(sx, sy) for sx in (1, -1) for sy in (1, -1)]
CL = []
for sx, sy in quad:
    for a in (-17, 17):
        for b in (-16, 16):
            q = C0 + u*b + np.array([-u[1], u[0]])*a; CL.append((sx*q[0], sy*q[1]))
BOSS = [(200, 47), (200, -47), (20, 62), (20, -62), (-200, 43), (-200, -43), (150, 55.5), (150, -55.5)][:6]
LEGP = [(sx*62, sy*48) for sx, sy in quad]      # leg sockets under the lower plate edge
clh = [Location(p) * Circle(2.1) for p in CL] + [Location(p) * Circle(1.7) for p in BOSS]
PAR = (0.0, 0.0); LX = -262.0
low = outline(-318, 262, 2.6) - clh - [Location((x, 0)) * SlotOverall(60, 34) for x in (-150, 150, 226)] - [Location((x, 0)) * RectangleRounded(56, 60, 14) for x in (-60, 60)]
low = low - [Location((-238, 0)) * SlotOverall(54, 30)] - [Location((-302, s*9)) * Circle(2.1) for s in (1, -1)] - [Location((x, s*46)) * Rectangle(26, 3) for x in (-30, 30, -150, 150) for s in (1, -1)]
upp = outline(-232, 232, 2.6) - clh - [Location((x, 0)) * SlotOverall(62, 40) for x in (-172, 66, 150)] - [Location((-10, s*34)) * SlotOverall(46, 16) for s in (1, -1)] - [Location(p) * Circle(1.6) for p in square(60)]
low, upp = Sketch() + low, Sketch() + upp
A.add("lower_plate", extrude(low, 2.5, dir=(0, 0, 1)), "carbon", "cut", note="3K carbon plate 2.5 mm"); A.dxf("lower_plate_2p5mm", low)
A.add("upper_plate", extrude(upp.moved(Location((0, 0, Z2))), 2.5, dir=(0, 0, 1)), "carbon", "cut", note="3K carbon plate 2.5 mm"); A.dxf("upper_plate_2p5mm", upp)

for i, (x, y, cw) in enumerate(MOT):
    sx, sy = math.copysign(1, x), math.copysign(1, y); uu = np.array([sx*u[0], sy*u[1]]); c = np.array([sx, sy])*C0; h = np.array([sx, sy])*H0
    ang = math.degrees(math.atan2(uu[1], uu[0])); inner = c - uu*22
    A.add(f"arm_stub_{i+1}", tube((*inner, ZT), (*(h-uu*6), ZT), 25, 22), "carbon", "cut", pn="arm_stub", note="woven carbon tube 25x22 mm, cut to length")
    blk = Location((c[0], c[1], Z1), (0, 0, ang)) * box(0, 0, 0, 44, 44, 25, 4) - tube((*(c-uu*60), ZT), (*(c+uu*60), ZT), 25.12, 0) - [cyl(px, py, 0, 40, 2.1) for px, py in CL if px*sx > 0 and py*sy > 0]
    A.add(f"arm_clamp_{i+1}", blk.solids().sort_by(Axis.Z)[0] if len(blk.solids()) == 1 else blk, "pa_cf", "printed", pn="arm_clamp", fill=0.8, note="PA6-CF, 6 walls, 50 % infill")
    # moving half of the arm, built straight and then turned for the folded pose
    turn = 0
    if FOLD: turn = -ang if sx > 0 else 180-ang
    def mv(s, h=h, turn=turn): return Location((h[0], h[1], 0)) * (Location((0, 0, 0), (0, 0, turn)) * (Location((-h[0], -h[1], 0)) * s)) if turn else s
    jo = tube((*(h-uu*26), ZT), (*(h-uu*.6), ZT), 32, 0) - tube((*(h-uu*40), ZT), (*(h-uu*5.9), ZT), 25.05, 0)
    jm = tube((*(h+uu*.6), ZT), (*(h+uu*30), ZT), 32, 0) - tube((*(h+uu*6), ZT), (*(h+uu*50), ZT), 25.05, 0)
    pin = cyl(h[0]+uu[0]*0-uu[1]*20*sx*sy*0, h[1], ZT+16.2, ZT+20, 8)
    A.unit("joint", f"joint_fixed_{i+1}", [jo, pin], "alu_black", group=f"j{i}"); A.add(f"joint_moving_{i+1}", mv(jm), "aluminium", mass=0, group=f"j{i}")
    m = np.array([x, y])
    A.add(f"arm_tube_{i+1}", mv(tube((*(h+uu*6.1), ZT), (*(m+uu*20), ZT), 25, 22) - cyl(*(m-uu*40), ZT-30, ZT+30, 2.1)), "carbon", "cut", pn="arm_tube", note="woven carbon tube 25x22 mm, cut to length")
    sl = tube((*(m-uu*48), ZT), (*(m+uu*24), ZT), 32, 0) + cyl(x, y, ZT, Z2+6, 30) + Location((x+uu[0]*24, y+uu[1]*24, ZT)) * Sphere(16)
    sl = sl - tube((*(m-uu*70), ZT), (*(m+uu*20.2), ZT), 25.12, 0) - cyl(x, y, Z2+2.5, Z2+9, 7) - cyl(*(m-uu*40), ZT-30, ZT+30, 2.1)
    rad = lambda k, r: (x+r*math.cos(math.radians(ang+45+90*k)), y+r*math.sin(math.radians(ang+45+90*k)))
    for k in range(4):                         # M4 slots from a 24 to a 32 mm circle: motor pattern not confirmed
        a, b = rad(k, 12), rad(k, 16); L = math.dist(a, b)
        sl = sl - Location(((a[0]+b[0])/2, (a[1]+b[1])/2, Z2+.6), (0, 0, ang+45+90*k)) * extrude(SlotOverall(L+4.3, 4.3), 12)
    A.add(f"motor_mount_{i+1}", mv(sl), "pa_cf", "printed", pn="motor_mount", fill=0.75, rot=(180, 0, 0), note="PA6-CF, 6 walls, 40 % infill, epoxy to the tube. Slots fit a motor circle of 24 to 32 mm")
    A.add(f"mount_screw_{i+1}", mv(bolt(*(m-uu*40), ZT+16.3, 4, 34, head_h=2.4, head_d=7)), "steel", "fastener")
    A.unit("esc", f"esc_{i+1}", mv(Location((*(m-uu*104), ZT-26.7), (0, 0, ang)) * box(0, 0, 0, 73, 30, 14, 4)), "alu_black", group=f"esc{i}")
    b, bl, sh = motor(x, y, Z2+6, 67.2, 26, 6, 9, base_d=44)
    b = b - [cyl(*rad(k, 14), Z2, Z2+11.7, 2.05) for k in range(4)]
    A.unit("motor", f"motor_{i+1}_base", mv(b), "motor", group=f"rotor{i}"); A.add(f"motor_{i+1}_bell", mv(bl), "motor_v" if i in (0, 2) else "motor", mass=0, group=f"rotor{i}"); A.add(f"motor_{i+1}_shaft", mv(sh), "steel", mass=0, group=f"rotor{i}")
    prot = ang if FOLD else 25+30*i
    A.unit("propeller", f"propeller_{i+1}", mv(prop(x, y, Z2+32.2, 533.4, 160, 2, 26, 8, cw=cw, chord=42, rot=prot, bore=6)), "prop", pn="propeller_"+("ccw" if cw > 0 else "cw"), group=f"rotor{i}")
    if not FOLD: A.disc(x, y, Z2+36.2, R, 14)
    for k in range(4): px, py = rad(k, 14); A.add(f"motor_screw_{i}{k}", mv(cyl(px, py, Z2+1, Z2+11.6, 2)), "steel", "fastener", group=f"rotor{i}")
for i, (px, py) in enumerate(CL): A.add(f"clamp_screw_{i+1}", bolt(px, py, TOP, 4, 33, head_h=2.2, head_d=7), "steel", "fastener")

# --- legs: canted carbon tubes, feet on the nest L pattern
FX, FY, LEGH = 165.0, 190.0, 262.0
for i, (sx, sy) in enumerate(quad):
    ptop = np.array([sx*70.0, sy*54.5, -1.0]); foot = np.array([sx*FX, sy*FY, -LEGH]); d = (foot-ptop)/np.linalg.norm(foot-ptop)
    a = ptop+d*3; b = foot-d*8
    body = tube(tuple(ptop+d*4), tuple(ptop+d*62), 24, 0) + Location((sx*70, sy*49, -9)) * Box(36, 16, 18)
    body = body - tube(tuple(ptop+d*12), tuple(ptop+d*90), 16.1, 0) - box(sx*70, sy*49, 0, 90, 90, 40) - [cyl(sx*(70+q), sy*46, -30, 5, 1.6) for q in (-11.5, 11.5)] - [cyl(sx*(70+q), sy*46, -30, -9, 3.1) for q in (-11.5, 11.5)]
    A.add(f"leg_socket_{i+1}", body, "pa_cf", "printed", pn="leg_socket_"+("a" if sx*sy > 0 else "b"), fill=0.7, rot=(180, 0, 0), note="PA6-CF, 6 walls, 40 % infill")
    A.add(f"leg_tube_{i+1}", tube(tuple(ptop+d*12.2), tuple(b), 16, 14), "carbon", "cut", pn="leg_tube", note="woven carbon tube 16x14 mm, cut to length")
    sh = tube(tuple(foot-d*44), tuple(foot-d*2), 21, 0) + cyl(foot[0], foot[1], -LEGH, -LEGH+16, 11)
    sh = sh & box(foot[0], foot[1], -LEGH, 200, 200, 200)
    A.add(f"leg_foot_{i+1}", sh - tube(tuple(foot-d*60), tuple(b), 16.1, 0) - cyl(foot[0], foot[1], -LEGH-2, -LEGH+6.5, 2.55), "petg", "printed", pn="leg_foot_"+("a" if sx*sy > 0 else "b"), rot=(0, 0, 0), note="PETG, 5 walls")
    A.add(f"foot_contact_{i+1}", (Location((foot[0], foot[1], -LEGH-2.5)) * Sphere(9) & box(foot[0], foot[1], -LEGH-13, 30, 30, 13)) + cyl(foot[0], foot[1], -LEGH, -LEGH+6, 2.5), "gold", "fastener")

# --- wing roots
fence = extrude(outline(-329, 298, -0.8).moved(Location((0, 0, -40))), 120, dir=(0, 0, 1))
lowf = extrude(outline(-329, 298, -3.2).moved(Location((0, 0, -40))), 40.1, dir=(0, 0, 1))      # more room beside the edge of the belly
for i, (x, y, cw) in enumerate(MOT):
    sx, sy = math.copysign(1, x), math.copysign(1, y); uu = np.array([sx*u[0], sy*u[1]]); c = np.array([sx, sy])*C0; dh = float(np.linalg.norm(H0-C0))
    sec = [Plane(origin=(*(c+uu*d), ZT), x_dir=(-uu[1], uu[0], 0), z_dir=(uu[0], uu[1], 0)) * Ellipse(a/2, b/2) for d, a, b in ((4, 104, 26), (15, 80, 27), (27, 52, 29.5), (dh-27, 34, 33))]
    w_ = loft(sec) - fence - lowf - tube((*(c-uu*40), ZT), (*(c+uu*140), ZT), 25.2, 0) - Location((c[0], c[1], 0), (0, 0, math.degrees(math.atan2(uu[1], uu[0])))) * box(0, 0, -20, 44.6, 44.6, 80)
    A.add(f"wing_root_{i+1}", w_.solids().sort_by(Solid.volume)[-1], "back", "printed", pn="wing_root_"+("a" if x*y > 0 else "b"), fill=0.3, note="ASA, 2 walls, 8 % infill, glue to the stub")

# --- shells
lip = lambda f, z: (f(d=W*.5, ends=(1, 0)) - f(d=6, ends=(6, 0))) & box(-10, 0, z, 590, 300, 2.5)
co = up_h(); can = co - up_h(d=W, ends=(W, 0)) + lip(up_h, TOP) + [cyl(x, y, TOP, TOP+12, 5) & co for x, y in BOSS] - [cyl(x, y, TOP-1, TOP+9, 2.1) for x, y in BOSS] - [cyl(px, py, TOP-1, TOP+2.8, 4) for px, py in CL]
CAMX = 236.0; ct = top_z(CAMX); GX = -212.0; gz = top_z(GX); pz = top_z(0)
can = can + (cone(CAMX, 0, ct-14, ct+9, 27, 16) - up_h(d=W*.5, ends=(1, 0))) - cyl(CAMX, 0, ct-20, ct+20, 10.5)
can = can + (cone(GX, 0, gz-16, gz+5, 25, 17) - up_h(d=W*.5, ends=(1, 0))) - cyl(GX, 0, gz-40, gz+20, 14.2)
PT = TOP+4+165.0                         # top of the parachute canister (165 mm long, 75 mm across, maker's size)
can = can + (cone(0, 0, pz-26, PT-2, 54, 41.5) - up_h(d=W*.5, ends=(1, 0))) - cyl(0, 0, TOP+3, PT+20, 39)
logo = logo_prism(118, 60, 140, cx=128) & (co - up_h(d=0.6, ends=(.6, 0)))
can = can - logo - box(298, 0, TOP-1, 5, 60, 5)
SGX = -118.0; can = can - cyl(SGX, 0, 60, 140, 5.1)
thirds("canopy", can, ("back",)*3, (0, 200), note="ASA, 1.8 mm wall; the three pieces are joined with 1 mm rings and MEK or epoxy")
A.add("logo_inlay", logo, "logo", "printed", note="second colour, printed together with the canopy, cut at the joint")
bo = dn_h(); be = bo - dn_h(d=W, ends=(W, 0)) + lip(dn_h, -2.5) + [cyl(x, y, -100, 0, 6) & bo for x, y in BOSS] - [cyl(x, y, -100, 1, 1.7) for x, y in BOSS] - [cyl(x, y, -100, -14, 3.4) for x, y in BOSS]
cb = bot_z(CAMX); SPX = -236.0; sb = bot_z(SPX)
be = be - [cyl(px, py, -4.4, 1, 4) for px, py in CL] - box(298, 0, -5, 5, 60, 6)
be = be + (cone(CAMX, 0, cb-9, cb+14, 16, 27) - dn_h(d=W*.5, ends=(1, 0))) - cyl(CAMX, 0, cb-20, cb+20, 10.5)
be = be - [Location((sx*70, sy*49, -9)) * Box(38, 40, 20) for sx, sy in quad] - [tube(tuple(np.array([sx*70.0, sy*54.5, -1])), tuple(np.array([sx*70.0, sy*54.5, -1])+90*(lambda d: d/np.linalg.norm(d))(np.array([sx*(FX-70), sy*(FY-54.5), -LEGH+1]))), 25, 0) for sx, sy in quad]
be = be - [Location((x, s*66, -20)) * Box(7, 26, 22) for x in (-8, 6, 20-0) for s in (1, -1)]
be = be - [cyl(SPX+a*11, b*11, -100, -8, 2.8) for a in (-1, 0, 1) for b in (-1, 0, 1)]
GMX = 168.0; LDX = -170.0
gmz = min(bot_z(x) for x in np.linspace(GMX-32, GMX+32, 9))+1.2; ldz = min(bot_z(x) for x in np.linspace(LDX-25, LDX+25, 9))+.9   # flat pads under the curved belly
be = be + [box(x, 0, z-(1.2 if x > 0 else .9), a, a, 20, 7) - dn_h(d=W*.5, ends=(1, 0)) for x, z, a in ((GMX, gmz, 62), (LDX, ldz, 48))]
be = be - [cyl(GMX+a, b, -120, -40, 1.7) for a, b in square(40)] - cyl(GMX, 0, -120, -60, 8) - [cyl(LDX+a, b, -120, -40, 1.4) for a, b in square(30)] - cyl(LDX, 0, -120, -60, 5)
bz = bot_z
MZ = min(bz(x) for x in np.linspace(0-30, 0+30, 9))-.4; ML = Location((0, 0, MZ), (180, 0, 0))   # flat pad with the marking plate
be = be + (box(0, 0, MZ, 59, 37, 9, 3) - dn_h(d=W*.5, ends=(1, 0))) - plate_recess(ML, 56, 34)
marking(A, ML, 56, 34, "QN210")
thirds("belly", be, ("belly", "belly", "throat"), (-140, 140.5), rot=(180, 0, 0), note="ASA, 1.8 mm wall")
wa = extrude(outline(-326, 294, 0.5).moved(Location((0, 0, Z1+.1))), 24.8, dir=(0, 0, 1)) - extrude(outline(-322, 298, 2.4), 60, dir=(0, 0, 1))
for sx, sy in quad:
    c = np.array([sx, sy])*C0; uu = np.array([sx, sy])*u
    wa = wa - tube((*(c-uu*30), ZT), (*(c+uu*160), ZT), 25.6, 0) - Location((c[0], c[1], 0), (0, 0, math.degrees(math.atan2(uu[1], uu[0])))) * box(0, 0, 0, 44.6, 44.6, 60, 4)
wa = wa - [cyl(x, y, 0, 60, 4) for x, y in BOSS] - [Location((288, s*wid(288), 15)) * Box(16.3, 5, 7.3) for s in (1, -1)]
thirds("waist", wa, ("petg",)*3, (0, 60), note="PETG, closes the gap between the plates")
for i, (x, y) in enumerate(BOSS):
    A.add(f"shell_screw_{i+1}", bolt(x, y, -14, 3, 52, down=False), "steel", "fastener")
    A.add(f"shell_insert_{i+1}", insert(x, y, TOP+.2, 5.7, 4.2, 3), "brass", "fastener")
    A.add(f"shell_spacer_{i+1}", insert(x, y, Z1, 25, 7, 3.3), "aluminium", "fastener")

def eye(name, z, up):
    at = lambda q: Location((CAMX, 0, z), (0, 0 if up else 180, 0)) * q
    A.unit("fisheye", name+"_board", at(box(0, 0, -20, 24, 25, 1.6)), "pcb", group=name)
    A.add(name+"_barrel", at(cyl(0, 0, -18.4, 4, 10.2)), "alu_black", mass=0, group=name)
    A.add(name+"_lens", at(Location((0, 0, 1.0)) * Sphere(9.0) & cyl(0, 0, 4, 14, 9)), "lens", mass=0, group=name)
eye("eye_top", ct+9, True); eye("eye_bottom", cb-9, False)

# --- parachute canister and lid
A.unit("parachute", "parachute_canister", cyl(0, 0, TOP+4, PT-3, 37.5), "alu_black", group="para")
lid = Location((0, 0, PT-1.9)) * Cylinder(41.5, 5, align=(Align.CENTER, Align.CENTER, Align.MIN)); lid = fillet(lid.edges().group_by(Axis.Z)[-1], 3)
A.add("parachute_lid", lid, "throat", mass=0, group="para")

# --- gimbal, lidar
A.add("gimbal_plate", box(GMX, 0, gmz-6, 62, 62, 4.5, 8) - [cyl(GMX+a, b, -200, 0, 1.6) for a, b in square(40)], "carbon", "cut", note="3K carbon plate 4.5 mm or aluminium", pn="gimbal_plate")
g = []
A.unit("gimbal", "gimbal_yaw", cyl(GMX, 0, gmz-26, gmz-6.2, 24) + box(GMX-2, 0, gmz-34, 30, 78, 9, 8), "alu_black", group="gimbal")
A.add("gimbal_arm", box(GMX-2, 40, gmz-88, 26, 10, 58, 4), "alu_black", mass=0, group="gimbal")
cam = Location((GMX, 0, gmz-70)) * Box(68, 62, 50); cam = fillet(cam.edges(), 9)
A.add("gimbal_camera", cam, "alu_black", mass=0, group="gimbal"); A.add("gimbal_lens", axis_x(6, gmz-70, GMX+34.1, GMX+40, 16) - axis_x(6, gmz-70, GMX+38, GMX+41, 13), "aluminium", mass=0, group="gimbal"); A.add("gimbal_glass", axis_x(6, gmz-70, GMX+34.2, GMX+37.9, 12.8), "lens", mass=0, group="gimbal")
A.unit("lidar", "lidar_base", box(LDX, 0, ldz-16.2, 48, 48, 15, 6), "alu_black", group="lidar"); A.add("lidar_head", cyl(LDX, 0, ldz-44, ldz-16.4, 21), "glass", mass=0, group="lidar")

# --- nose mask
mk = (up_h(d=W+.25, ends=(0, 0)) & box(298, 0, TOP+.05, 3.5, 120, 60)) + (dn_h(d=W+.25, ends=(0, 0)) & box(298, 0, -70, 3.5, 120, 69.95)) + box(298, 0, -.2, 3.5, 61, 30.6)
mk = mk - axis_x(0, 34, 280, 320, 8.3) - [axis_x(y, 2, 280, 320, 11.3) for y in (-14.5, 14.5)] - axis_x(0, -25, 280, 320, 6.3)
A.add("mask", mk, "petg", "printed", rot=(0, 90, 0), note="PETG black, 3.5 mm")
A.unit("thermal", "thermal_body", box(287, 0, 25, 10, 20, 20) , "chip", group="th"); A.add("thermal_barrel", axis_x(0, 34, 292.1, 303.5, 8) - axis_x(0, 34, 302, 304, 6.4), "alu_black", mass=0, group="th"); A.add("thermal_lens", axis_x(0, 34, 300.5, 301.9, 6.3), "lens", mass=0, group="th")
A.unit("light", "light_core", [axis_x(y, 2, 290, 300.4, 11) for y in (-14.5, 14.5)] + [axis_x(0, -25, 292, 299.7, 6)], "light")
for s in (1, -1): A.add(f"side_light_{s}", Location((288, s*wid(288), 15)) * Box(16, 3, 7), "light_red" if s > 0 else "light_green", mass=0)
A.unit("signals", "strobe", cyl(SGX, 0, top_z(SGX)-4, top_z(SGX)+3, 5), "light_green")

# --- inside
for k, xx in enumerate((-97.5, 97.5)): A.unit("battery", f"battery_{k+1}", box(xx, 0, -62.5, 193, 76, 59, 6), "battery")
A.unit("autopilot", "autopilot", box(-98, 0, TOP+2.5, 70, 60, 34, 3), "belly")
s, ch = pcb(118, 0, TOP+6, 85, 56, [(118+39, 24.5), (118-19, 24.5), (118+39, -24.5), (118-19, -24.5)], 1.4, chips=((-10, 0, 17, 17, 2.4), (32, 0, 20, 50, 14)))
A.unit("computer", "computer", s, "pcb", free=True); A.add("computer_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(107, 0, TOP+22, 62, 56, None, chips=((-8, 0, 20, 20, 2),)); A.unit("ai", "ai_board", s, "pcb", free=True); A.add("ai_chips", ch, "chip", mass=0, free=True)
A.unit("video", "video_module", box(107, 0, TOP+30, 60, 45, 12, 1), "aluminium")
A.unit("rid", "remote_id", box(186, 0, TOP+3, 30, 14, 6, 1), "throat"); A.unit("rc", "rc_receiver", box(186, 16, TOP+3, 18, 11, 3), "pcb")
A.unit("gnss", "gnss_module", box(GX+1, 0, TOP+2, 48, 34, 20, 2), "belly", group="gnss"); A.add("gnss_helix", cyl(GX, 0, max(TOP+22.1, gz-34), max(TOP+22.1, gz-34)+59, 13.75), "petg", mass=0, group="gnss")
s, ch = pcb(0, 0, 8, 36, 36, square(30.5), 1.6, chips=((-8, 6, 12, 14, 2.2), (9, 6, 12, 14, 2.2), (0, -10, 8, 8, 1)))
A.unit("radio", "pluma_duo", s, "pcb", free=True); A.add("radio_chips", ch, "chip", mass=0, free=True)
A.unit("halt", "halt_board", box(180, 0, Z1+.5, 34, 30, 9, 1), "throat"); A.unit("halt_switch", "halt_switch", box(-190, 0, Z1+.5, 50, 40, 12, 1), "chip"); A.unit("power", "power_board", box(-140, 0, Z1+.5, 40, 40, 18, 1), "chip")
A.unit("speaker", "speaker", cone(SPX, 0, -44, -10, 28, 18), "chip")

def streamer(s, g=0):
    L, Rr, _ = curve_arm((-292, s*10), (-500, s*140), (14, -s*32), 32+g, 11+g, power=0.8)
    return extrude(smooth_face(L, Rr), 9, dir=(0, 0, 1)) + cyl(-500, s*140, 0, 20, 10)
TZ = -9.2
for s in (1, -1):
    t = Location((0, 0, TZ)) * streamer(s) - cyl(-302, s*9, -20, 3, 2.1) - cyl(-500, s*140, -20, 40, 5.6)
    t = t & box(-300, s*200.15, -40, 800, 400, 90)
    A.add("tail_"+("left" if s > 0 else "right"), t, "throat", "printed", note="ASA, never carbon filled: it holds the antennas")
    A.add(f"tail_screw_{s}", bolt(-302, s*9, Z1, 4, 15, head_h=2.2, head_d=7), "steel", "fastener")
    A.unit("ant868", f"antenna_868_{'backbone' if s > 0 else 'flock'}", whip(-500, s*140, TZ, 190, 9, base=20, base_d=11), "rubber")
    A.unit("antvideo", f"antenna_video_{s}", Location((-268, s*13, -22), (180, 0, 0)) * whip(0, 0, 0, 90, 6, base=8, base_d=8), "rubber")
q = next(p for p in A.parts if p.name == "belly_rear")
for dz in (TZ-.3, TZ+.6): q.shape = q.shape - [Location((0, 0, dz)) * streamer(s, .8) for s in (1, -1)]
q.shape = q.shape - box(-302, 0, TZ-.3, 40, 42, 12) - [cyl(-268, s*13, -80, 0, 4.3) for s in (1, -1)]

A.unit("charge", "charge_board", box(-50.5, 0, TOP+2.5, 22, 45, 10), "pcb")

if __name__ == "__main__":
    if FOLD: A.render(views=[("folded", 35, 24, 1), ("folded_top", 0.01, 89, 1)])
    else: A.main()
