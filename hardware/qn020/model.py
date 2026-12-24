"""QN020 Nano: 2 inch ducted drone for indoors. One printed frame with four ducts, a slim body between them."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *

A = Assembly("QN020", "Nano", "qn020")
D = "2026-12-24"; CN = "China (unverified)"
A.buy("motor", "BETAFPV LAVA 1104 7200KV", 4, 5.3, 13, "https://betafpv.com/collections/1102-1104-motors/products/lava-series-1104-brushless-motors", "mass, 9 mm bolt circle and 230 g maximum thrust with a 2.2 in propeller at 12 V, from maker", origin=CN)
A.buy("propeller", "Gemfan D51 ducted 5-blade, 51 mm, 1.5 mm shaft, 2 CW + 2 CCW", 4, 0.9, 0.7, "https://www.gfprops.com", "estimate, not checked", origin=CN)
A.buy("aio", "MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board", 1, 10.0, 82, "https://micoair.com/flightcontroller_micoair743v2_aio_35a/", "specs from maker; price 87.99 USD at pyrodrone.com, "+D, origin=CN)
A.buy("battery", "3S 550 mAh LiHV 11.4 V, XT30, about 58x31x18 mm", 1, 46.0, 14, "https://www.gaoneng-battery.com", "size and mass are estimates; not checked", origin=CN)
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm", 1, 5.0, 25, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz quarter-wave whip, 82 mm, U.FL lead", 1, 2.0, 4, "generic", "estimate; measure match with a VNA")
A.buy("ave", "Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video)", 1, 6.0, 15, "https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html", "size from shop; mass is an estimate", note="replaceable: plugs into two 7-pin sockets", origin=CN)
A.buy("antwifi", "2.4 GHz video antenna, U.FL lead", 1, 0.8, 3, "generic", "estimate")
A.buy("flow", "MicoAir MTF-02P optical flow and 6 m lidar", 1, 1.6, 20.5, "https://www.rotorama.com/product/micoair-mtf-02p", "21.6x16x6.5 mm, 1.5 g and price from shop, "+D, origin=CN, alt="ARK Flow, USA (https://arkelectron.com)")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("led", "Two white 1 W LEDs", 1, 1.2, 3, "generic", "estimate")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 2, 8, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, XT30, 220 uF 25 V capacitor, strap", 1, 8.0, 5, "generic", "estimate")

R = 25.5; RI = 26.7; MX, MY = 31.0, 48.6; H = 15.0; W = 1.0
MOT = [(MX, -MY, 1), (-MX, MY, 1), (MX, MY, -1), (-MX, -MY, -1)]
FZ = 9.0                                   # top of the body deck
OUT = [(-66, 6, 9), (-44, 15, 21), (-6, 19.6, 28), (26, 18.2, 24), (52, 11, 13)]

# --- frame: ducts + deck, printed the right way up
def duct(x, y):
    o = cyl(x, y, 0, H, RI+1.0)
    lip = Location((x, y, H-1.6)) * Torus(RI+1.3, 1.6)
    s = o + lip
    s = s - cyl(x, y, -5, H+5, RI)
    return s
solid = [duct(x, y) for x, y, _ in MOT]
xs = np.linspace(-60, 49.6, 15); ws = smooth([c[0] for c in OUT], [c[1] for c in OUT], xs)
deck = make_face([Edge.make_spline([Vector(x, w) for x, w in zip(xs, ws)]), Edge.make_line((49.6, ws[-1]), (49.6, -ws[-1])),
                  Edge.make_spline([Vector(x, -w) for x, w in zip(xs[::-1], ws[::-1])]), Edge.make_line((-60, -ws[0]), (-60, ws[0]))])
deck = extrude(deck.moved(Location((0, 0, FZ-2.2))), 2.2, dir=(0, 0, 1))
clear = [cyl(x, y, -10, 40, RI) for x, y, _ in MOT]
links = []
for sx in (1, -1):                         # wing beams between the two ducts of a side, and to the deck
    for sy in (1, -1):
        links.append(box(sx*18, sy*22.5, 2.7, 9, 15, FZ-2.7) )
        links.append(box(sx*MX*0+sx*31, sy*19.5, FZ-6, 5, 9, 6))
body = solid[0] + solid[1:] + deck + links + [box(0, s*MY, 0, 9, 3, H-3) for s in (1, -1)]
body = body - clear
spokes = []
for i, (x, y, _) in enumerate(MOT):
    hub = cyl(x, y, 0, 2.2, 7.2)
    for a in (90, 210, 330):
        aa = a if y > 0 else -a
        spokes.append(Location((x, y, 0), (0, 0, aa)) * box(17.2, 0, 0, 20.6, 2.4, 2.8))
    spokes.append(hub)
AIO = (5, 0)
BOSS = [(36, 11.4), (36, -11.4), (-50, 8.8), (-50, -8.8)]
cut = [cyl(x, y, -5, 20, 1.1) for x, y in BOSS]
for x, y, _ in MOT:
    cut += [cyl(x, y, -5, 5, 1.6)] + [cyl(px, py, -5, 5, 1.05) for px, py in square(9/2**.5, x, y)] + [cyl(x+k*5.7, y, -5, 5, .8) for k in ()]
cut += [cyl(px, py, 0, 20, 1.05) for px, py in square(25.5/1, *AIO)]
cut += [cyl(-2, q*13.8, 0, 20, 1.05) for q in (1, -1)] + [box(4, 0, 0, 22, 22, 20, 4), box(-40, 0, 0, 13, 17, 20, 2)] + [box(-18, s*0, 0, 8, 26, 20, 1) for s in (1,)]
body = body + [cyl(sx*MX, sy*(MY+31.2), 0, 9, 4.0) + box(sx*MX, sy*(MY+28.6), 0, 6, 3.4, 9) for sx in (1, -1) for sy in (1, -1)] - clear + spokes
cut += [cyl(sx*MX, sy*(MY+31.2), -1, 10, 1.55) for sx in (1, -1) for sy in (1, -1)]
body = body - cut
A.add("frame", body, "pa_cf", "printed", rot=(0, 0, 0), note="PA12-CF or PETG, 100 % infill; supports only under the deck")

# --- canopy, throat, mask
co, ci = hull(OUT, FZ, 1), hull(OUT, FZ, 1, d=W, ends=(W, 0))
can = co - ci + [(cyl(x, y, FZ, FZ+7, 2.7) & co) for x, y in BOSS] - [cyl(x, y, FZ-1, FZ+6, 1.5) for x, y in BOSS]
logo = logo_prism(46, 15, 70, cx=-6) & (co - hull(OUT, FZ, 1, d=0.4, ends=(.4, 0)))
can = can - logo - [Location((x, s*17, FZ+6)) * Box(6, 14, 1.8) for x in (-2, 6, 14) for s in (1, -1)]
SPL = 28
A.add("canopy", can & box(SPL-100, 0, 0, 200, 90, 90), "back", "printed", note="ASA, 1.0 mm wall")
A.add("throat", can & box(SPL+100.1, 0, 0, 200, 90, 90), "throat", "printed", note="ASA violet, 1.0 mm wall")
A.add("logo_inlay", logo, "logo", "printed", note="second colour, printed together with canopy")
def axis_x(y, z, x0, x1, r): return Location((x0, y, z), (0, 90, 0)) * Cylinder(r, x1-x0, align=(Align.CENTER, Align.CENTER, Align.MIN))
CZ = FZ+6.6
mk = hull(OUT, FZ, 1, d=W+.2, ends=(0, 0)) & box(50.9, 0, FZ+.05, 2.2, 60, 40)
A.add("mask", mk - axis_x(0, CZ, 40, 60, 4.2) - [axis_x(s*7, FZ+4.4, 40, 60, 1.7) for s in (1, -1)], "petg", "printed", rot=(0, 90, 0), note="PETG black, 2.2 mm")
A.add("camera_barrel", axis_x(0, CZ, 44.2, 53.4, 4.0) - axis_x(0, CZ, 52.6, 54, 3.1), "alu_black", mass=0, group="ave")
A.add("camera_lens", axis_x(0, CZ, 51.8, 52.55, 3.0), "lens", mass=0, group="ave")
A.unit("ave", "ave_board", box(42.6, 0, FZ+.6, 1.4, 17, 12), "pcb", group="ave")
A.add("lights", [axis_x(s*7, FZ+4.4, 49, 52.2, 1.6) for s in (1, -1)], "light", mass=0)

# --- boards and battery inside the body
z = FZ+3.2
s, ch = pcb(*AIO, z, 36, 36, square(25.5), 1.6, chips=((0, 0, 14, 14, 1.2), (13, 0, 5, 14, 1), (-13, 0, 5, 14, 1)), r=5)
A.unit("aio", "autopilot_esc", s, "pcb", free=True); A.add("autopilot_chips", ch, "chip", mass=0, free=True)
for i, (x, y) in enumerate(square(25.5, *AIO)): A.add(f"aio_spacer_{i}", cyl(x, y, FZ, z, 2.2)-cyl(x, y, FZ, z, 1.0), "tpu", "fastener")
s, ch = pcb(-29.2, 0, FZ+1.4, 30, 30, square(25.5), 1.1, chips=((0, 4, 14, 12, 2.0), (0, -8, 7, 7, 1)), r=6)
A.unit("pluma", "pluma", s, "pcb", free=True); A.add("pluma_chips", ch, "chip", mass=0, free=True)
A.unit("battery", "battery", box(0, 0, FZ-24.6, 58, 31, 18, 4), "battery")
ML = Location((0, 0, FZ-26.6), (180, 0, 0))              # marking plate under the battery
tray = chamfer(box(0, 0, FZ-26.6, 64, 34, 19.8, 5).edges().group_by(Axis.Z)[0], 2.2) - box(0, 0, FZ-24.8, 70, 31.4, 30) - [box(x, 0, FZ-28, 13, 22, 5, 3) for x in (-22, 22)] - plate_recess(ML, 27, 18)
tray = tray + [box(-2, s*16.35, FZ-8, 14, 1.3, 5.75) for s in (1, -1)] + [box(-2, s*14.6, FZ-4.3, 14, 4.6, 2.05) for s in (1, -1)] - [cyl(-2, s*13.8, 0, 20, 1.05) for s in (1, -1)]
for s_ in (1, -1): A.add(f"cradle_screw_{s_}", bolt(-2, s_*13.8, FZ-4.3, 2, 6, down=False, head_h=1.2, head_d=3.6), "steel", "fastener"); A.add(f"cradle_nut_{s_}", insert(-2, s_*13.8, FZ, 1.6, 4, 2), "steel", "fastener")
marking(A, ML, 27, 18, "QN020")
A.add("battery_cradle", tray, "belly", "printed", rot=(0, 0, 0), note="PETG or ASA, clips under the deck")
A.unit("flow", "flow_lidar", box(-41, 0, FZ-12.6, 16, 21.6, 6.5, 1), "chip")
A.unit("rc", "rc_receiver", box(-49, 0, FZ+3.5, 10, 11, 3), "pcb")

for i, (x, y, cw) in enumerate(MOT):
    b, bl, sh = motor(x, y, 2.2, 14.2, 9.0, 1.5, 4.5, mount=(9, 2), base_d=12.4)
    A.unit("motor", f"motor_{i+1}_base", b, "motor", group=f"rotor{i}"); A.add(f"motor_{i+1}_bell", bl, "motor_v" if i in (0, 2) else "motor", mass=0, group=f"rotor{i}")
    A.add(f"motor_{i+1}_shaft", sh, "steel", mass=0, group=f"rotor{i}")
    A.unit("propeller", f"propeller_{i+1}", prop(x, y, 11.3, 51, 35, 5, 8, 3.4, cw=cw, chord=8.0, rot=15*i, bore=1.5), "prop", pn="propeller_"+("ccw" if cw > 0 else "cw"), group=f"rotor{i}")
    A.disc(x, y, 12.6, 25.5, 3)
    for k, (px, py) in enumerate(square(9/2**.5, x, y)): A.add(f"motor_screw_{i}{k}", bolt(px, py, 0, 2, 3.8, down=False, head_h=1.2, head_d=3.6), "steel", "fastener")

# --- legs held by their own contact screw, and the forked tail
LEGH = 19.0
for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
    x, y = sx*MX, sy*(MY+31.2)
    lg = loft([Location((x, y, -LEGH*t)) * Ellipse(a/2, b/2) for t, a, b in ((0, 12, 7), (.4, 7.5, 6), (1, 6.4, 6.4))]) - cyl(x, y, -LEGH-1, 1, 1.55)
    A.add(f"leg_{i+1}", lg, "petg", "printed", pn="leg", rot=(180, 0, 0), note="PETG, solid")
    A.add(f"foot_contact_{i+1}", (Location((x, y, -LEGH-.8)) * Sphere(3.1) & box(x, y, -LEGH-5, 9, 9, 5)) + cyl(x, y, -LEGH, 9, 1.5), "gold", "fastener")
def streamer(s, g=0):
    L, Rr, _ = curve_arm((-52, s*4.2), (-96, s*23), (2, -s*5.5), 8.5+g, 3.4+g, power=0.8)
    return extrude(smooth_face(L, Rr), 3, dir=(0, 0, 1)) + cyl(-96, s*23, 0, 6, 3.3)
TZ = FZ-2.2-3.05
tail = Location((0, 0, TZ)) * (streamer(1) + streamer(-1)) - [cyl(x, y, -9, 20, 1.1) for x, y in BOSS] - [cyl(-96, s*23, -9, 20, 1.5) for s in (1, -1)]
A.add("tail_fork", tail, "throat", "printed", note="ASA, never carbon filled: it holds the antennas")
A.unit("ant868", "antenna_868", whip(-96, 23, TZ, 88, 1.8, base=6.5, base_d=2.9), "rubber")
A.unit("antwifi", "antenna_wifi", whip(-96, -23, TZ, 32, 2.4, base=6.5, base_d=2.9), "rubber")
for i, (x, y) in enumerate(BOSS):
    zz = TZ if x < 0 else FZ-2.2
    A.add(f"shell_screw_{i+1}", bolt(x, y, zz, 2, FZ+5-zz, down=False, head_h=1.4, head_d=3.6), "steel", "fastener")
    A.add(f"shell_insert_{i+1}", insert(x, y, FZ+.3, 4, 3.0, 2), "brass", "fastener")

A.unit("charge", "charge_board", box(-29, 0, FZ+8, 14, 10, 3), "pcb")

if __name__ == "__main__": A.main()
