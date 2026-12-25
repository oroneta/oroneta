"""QN035 Micro: 3.5 inch, under 250 g. Printed frame, two thin shells, forked tail with the antennas."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *

A = Assembly("QN035", "Micro", "qn035")
D = "2026-12-24"; CN = "China (unverified)"
A.buy("motor", "T-Motor F1404 KV2900", 4, 9.34, 16, "https://www.ligpower.com/product/f1404-kv3800-fpv-motor.html", "mass, size and thrust table from maker; price 16.90 USD for the KV3800", origin=CN)
A.buy("propeller", "HQProp T3.5x2x3, 2 CW + 2 CCW", 4, 1.7, 0.8, "https://www.hqprop.com", "estimate, not checked", origin=CN)
A.buy("aio", "MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board", 1, 10.0, 82, "https://micoair.com/flightcontroller_micoair743v2_aio_35a/", "specs from maker; price 87.99 USD at pyrodrone.com, "+D, origin=CN, alt="ARK FPV, USA (https://docs.px4.io/main/en/flight_controller/ark_fpv.html); 30.5 mm pattern, needs an ESC, does not fit this body")
A.buy("battery", "GNB 850 mAh 4S LiHV 15.2 V 60C, XT30, 73x32x18 mm", 1, 73.0, 22, "https://pyrodrone.com/products/gaoneng-gnb-850mah-4s-15-2v-60c-120c-xt30", "73 g +/- 2 g from shop, "+D, origin=CN)
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm", 1, 5.0, 25, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz quarter-wave whip, 82 mm, U.FL lead", 1, 2.0, 4, "generic", "estimate; measure match with a VNA")
A.buy("ave", "Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video)", 1, 6.0, 15, "https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html", "size from shop; mass is an estimate", note="plugs into two 7-pin sockets: this is the replaceable video module of the Micro", origin=CN, alt="own board; the chip maker is also Chinese")
A.buy("antwifi", "2.4 GHz video antenna, U.FL lead", 1, 1.0, 3, "generic", "estimate")
A.buy("gnss", "HGLRC M100-5883 GNSS and compass", 1, 7.7, 20, "https://www.racedayquads.com/products/hglrc-m100-5883-gps-module-10th-gen", "mass and size from shop, "+D, origin=CN, alt="u-blox MAX-M10S on our own carrier, Switzerland (https://www.u-blox.com)")
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin="Czechia (unverified)", alt="already non-Chinese")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("led", "Green strobe, red and green side lights", 1, 1.5, 4, "generic", "estimate")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 3, 10, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, XT30, 220 uF 35 V capacitor, strap", 1, 11.0, 6, "generic", "estimate")

R = 44.45; MX, MY = 50.0, 70.0; T = 3.0
MOT = [(MX, -MY, 1), (-MX, MY, 1), (MX, MY, -1), (-MX, -MY, -1)]
FX, FY = 50.0, 62.0                       # nest S foot pattern, same as the Mini
OUT = [(-84, 6.5, 11), (-56, 20.6, 24.8), (-5, 22.6, 26.6), (40, 21.8, 26.3), (68, 13, 14)]
BEL = [(-84, 6.5, 5), (-56, 18.6, 11.5), (-5, 22.4, 15), (40, 21.2, 14.8), (68, 13, 11)]
W = 1.0

# --- frame: plate with ribs, printed in one piece
xs = np.linspace(-78, 56, 17); ws = smooth([c[0] for c in OUT], [c[1] for c in OUT], xs)
flat = make_face([Edge.make_spline([Vector(x, w) for x, w in zip(xs, ws)]), Edge.make_line((56, ws[-1]), (56, -ws[-1])),
                  Edge.make_spline([Vector(x, -w) for x, w in zip(xs[::-1], ws[::-1])]), Edge.make_line((-78, -ws[0]), (-78, ws[0]))])
ribs, slots = [], []
for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
    L, Rr, _ = curve_arm((sx*18, sy*12), (sx*MX, sy*MY), (sx*9, -sy*6), 22, 12, power=0.7)
    flat = flat + smooth_face(L, Rr) + Location((sx*MX, sy*MY)) * Circle(12.2)
    L, Rr, _ = curve_arm((sx*23.6, sy*20.6), (sx*MX, sy*(MY-13.5)), (sx*7, -sy*4), 5.5, 4.0)
    L2, R2, _ = curve_arm((sx*20, sy*18), (sx*MX, sy*(MY-13.5)), (sx*7, -sy*4), 6.6, 4.8)
    slots.append(extrude(smooth_face(L2, R2).moved(Location((0, 0, -4.8))), 6, dir=(0, 0, 1)))
    ribs.append(extrude(smooth_face(L, Rr).moved(Location((0, 0, -4.5))), 4.6, dir=(0, 0, 1)))
BOSS = [(46, 13.8), (46, -13.8), (-54.6, 12.6), (-54.6, -12.6)]
AIO, PLU = (0, 0), (-34.6, 0)
LEG = [(sx*FX, sy*FY) for sx in (1, -1) for sy in (1, -1)]
cut = [Location(p) * Circle(1.15) for p in BOSS]
for x, y, _ in MOT: cut += [Location((x, y)) * Circle(2.4)] + [Location((x+px, y+py)) * Circle(1.1) for px, py in square(9/2**.5)]
for x, y in LEG: cut += [Location((x+k*5.8, y)) * Circle(1.1) for k in (1, -1)]
cut += [Location(p) * Circle(1.15) for p in square(25.5, *AIO)] + [Location(p) * Circle(1.0) for p in square(25.5, *PLU) if p[0] < -40]
cut += [Location((x, 0)) * SlotOverall(20, 15) for x in (0,)] + [Location((-62, 0)) * SlotOverall(12, 8)] + [Location((-73.5, s*4.4)) * Circle(1.1) for s in (1, -1)]
cut += [Location((x, s*17.6)) * Rectangle(11, 2) for x in (-10, 24) for s in (1, -1)]
flat = Sketch() + (flat - cut)
frame = extrude(flat, T, dir=(0, 0, 1)) + ribs
A.add("frame", frame, "pa_cf", "printed", rot=(180, 0, 0), note="PA6-CF, 100 % infill, 4 walls, dry filament; ribs up, no supports")

co, ci = hull(OUT, T, 1), hull(OUT, T, 1, d=W, ends=(W, 0))
canopy = co - ci + [(cyl(x, y, T, T+5.8, 2.7) & co) for x, y in BOSS] - [cyl(x, y, T-1, T+4.8, 1.5) for x, y in BOSS]
canopy = canopy + ((box(-48, 0, T+4.8, 12, 50, 1) & co) - box(-48, 0, T+4.5, 7, 10, 3))
logo = logo_prism(56, 12, 60, cx=-4) & (co - hull(OUT, T, 1, d=0.55, ends=(.55, 0)))
sz = T + float(smooth([c[0] for c in OUT], [c[2] for c in OUT], -58))
canopy = canopy - logo - cyl(-58, 0, sz-4, sz+4, 2.1) - box(66.5, 0, 0, 3, 28, 4)
A.add("canopy", canopy, "back", "printed", note="ASA, 1.0 mm wall (2 lines of 0.5 mm)")
A.add("logo_inlay", logo, "logo", "printed", note="second colour, printed together with canopy")
A.add("strobe", cyl(-58, 0, sz-4, sz+0.6, 2.0), "light_green", mass=0)
bo, bi = hull(BEL, 0, -1), hull(BEL, 0, -1, d=W, ends=(W, 0))
bell = bo - bi + [(cyl(x, y, -40, 0, 3.4) & bo) for x, y in BOSS] - [cyl(x, y, -40, 1, 1.15) for x, y in BOSS] - [cyl(x, y, -40, -4, 2.1) for x, y in BOSS]
bell = bell - [Location((x, s*21, -5)) * Box(2.2, 10, 5) for x in (-6, 0, 6) for s in (1, -1)] - box(66.5, 0, -4, 3, 26, 5)
for q in (slots[0], slots[2]): bell = bell - q                  # cut the left half and mirror it: on the right the kernel forgets a cut
bell = sym(bell)
bz = lambda x: -float(smooth([c[0] for c in BEL], [c[2] for c in BEL], x))
MZ = min(bz(x) for x in np.linspace(0-16, 0+16, 9))-.4; ML = Location((0, 0, MZ), (180, 0, 0))   # flat pad with the marking plate
bell = bell + (box(0, 0, MZ, 31, 21, 9, 3) - hull(BEL, 0, -1, d=W*.5, ends=(1, 0))) - plate_recess(ML, 28, 18)
marking(A, ML, 28, 18, "QN035")
SPL = 30
A.add("belly", bell & box(SPL-100, 0, -60, 200, 90, 70), "belly", "printed", rot=(180, 0, 0), note="ASA, 1.0 mm wall")
A.add("throat", bell & box(SPL+100.1, 0, -60, 200, 90, 70), "throat", "printed", rot=(180, 0, 0), note="ASA violet, 1.0 mm wall")

def axis_x(y, z, x0, x1, r): return Location((x0, y, z), (0, 90, 0)) * Cylinder(r, x1-x0, align=(Align.CENTER, Align.CENTER, Align.MIN))
CZ = 6.5
mk = (hull(OUT, 0, 1, d=W+.2, ends=(0, 0)) & box(66.9, 0, 3.05, 2.2, 60, 40)) + (hull(BEL, 0, -1, d=W+.2, ends=(0, 0)) & box(66.9, 0, -40, 2.2, 60, 39.95)) + box(66.9, 0, -.2, 2.2, 23, 3.4)
A.add("mask", mk - axis_x(0, CZ, 60, 80, 4.3), "petg", "printed", rot=(0, 90, 0), note="PETG black, 2.2 mm")
A.add("camera_barrel", axis_x(0, CZ, 60.2, 69.4, 4.0) - axis_x(0, CZ, 68.6, 70, 3.1), "alu_black", mass=0, group="ave")
A.add("camera_lens", axis_x(0, CZ, 67.8, 68.55, 3.0), "lens", mass=0, group="ave")
A.unit("ave", "ave_board", box(58.6, 0, 3.4, 1.4, 17.5, 12), "pcb", group="ave")

A.unit("battery", "battery", box(0, 0, T+.4, 73, 32, 18, 5), "battery")
s, ch = pcb(*AIO, -6.2, 36, 36, square(25.5), 1.6, chips=((0, 0, 14, 14, 1.2), (13, 0, 5, 14, 1), (-13, 0, 5, 14, 1)), r=3)
A.unit("aio", "autopilot_esc", s, "pcb", free=True); A.add("autopilot_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(*PLU, -5.4, 30, 30, square(25.5), 1.1, chips=((0, 4, 16, 14, 2.2), (0, -9, 7, 7, 1)), r=4)
A.unit("pluma", "pluma", s, "pcb", free=True); A.add("pluma_chips", ch, "chip", mass=0, free=True)
A.unit("rid", "remote_id", box(27, 0, -7, 13, 28, 6, 1), "throat")
A.unit("rc", "rc_receiver", box(-60, 0, T+.6, 14, 11, 3), "pcb")
A.unit("gnss", "gnss", box(-47.4, 0, T+5.85, 21, 21, 8, 5), "belly")
for i, (x, y) in enumerate(square(25.5, *AIO)): A.add(f"aio_spacer_{i}", cyl(x, y, -4.6, 0, 2.4)-cyl(x, y, -4.6, 0, 1.0), "tpu", "fastener")

for i, (x, y, cw) in enumerate(MOT):
    b, bl, sh = motor(x, y, T, 17.9, 12.0, 1.5, 6, mount=(9, 2))
    A.unit("motor", f"motor_{i+1}_base", b, "motor", group=f"rotor{i}"); A.add(f"motor_{i+1}_bell", bl, "motor_v" if i in (0, 2) else "motor", mass=0, group=f"rotor{i}")
    A.add(f"motor_{i+1}_shaft", sh, "steel", mass=0, group=f"rotor{i}")
    A.unit("propeller", f"propeller_{i+1}", prop(x, y, T+12.1, 88.9, 50.8, 3, 9, 5, cw=cw, chord=10.5, rot=20*i, bore=1.5), "prop", pn="propeller_"+("ccw" if cw > 0 else "cw"), group=f"rotor{i}")
    A.disc(x, y, T+14.6, R, 7)
    for k, (px, py) in enumerate(square(9/2**.5, x, y)): A.add(f"motor_screw_{i}{k}", bolt(px, py, 0, 2, 5, down=False, head_h=1.2, head_d=3.6), "steel", "fastener")
LEGH = 24
def leg(x, y):
    s = loft([Location((x, y, -LEGH*t)) * Ellipse(a/2, b/2) for t, a, b in ((0, 11, 5), (.35, 7, 4.4), (1, 5.4, 5.4))]) + Location((x, y, -2.5)) * extrude(SlotOverall(16.6, 5), 2.5)
    return s - [cyl(x+k*5.8, y, -9, 1, 0.8) for k in (1, -1)] - cyl(x, y, -LEGH-1, -LEGH+5, 1.0)
for i, (x, y) in enumerate(LEG):
    A.add(f"leg_{i+1}", leg(x, y), "petg", "printed", pn="leg", rot=(180, 0, 0), note="PETG, solid")
    A.add(f"foot_contact_{i+1}", (Location((x, y, -LEGH-.6)) * Sphere(2.7) & box(x, y, -LEGH-5, 9, 9, 5)) + cyl(x, y, -LEGH, -LEGH+4.8, .95), "gold", "fastener")
    for k in (1, -1): A.add(f"leg_screw_{i+1}_{k}", bolt(x+k*5.8, y, T, 1.6, 5.2, head_h=1.1, head_d=3), "steel", "fastener")

def streamer(s, g=0):
    L, Rr, _ = curve_arm((-70, s*4.4), (-128, s*30), (3, -s*7.5), 9.5+g, 3.6+g, power=0.8)
    return extrude(smooth_face(L, Rr), 3, dir=(0, 0, 1)) + cyl(-128, s*30, 0, 6, 3.4)
tail = Location((0, 0, -3.1)) * (streamer(1) + streamer(-1)) - [cyl(-73.5, s*4.4, -9, 1, .85) for s in (1, -1)] - [cyl(-128, s*30, -9, 9, 1.6) for s in (1, -1)]
A.add("tail_fork", tail, "throat", "printed", note="ASA, never carbon filled: it holds the antennas")
q = next(p for p in A.parts if p.name == "belly")
for dz in (-3.4, -2.6): q.shape = q.shape - Location((0, 0, dz)) * (streamer(1, .6) + streamer(-1, .6))
q.shape = q.shape - box(-73.5, 0, -3.4, 12, 17, 5)
A.unit("ant868", "antenna_868", whip(-128, 30, -3, 88, 1.8, base=6.5, base_d=3.1), "rubber")
A.unit("antwifi", "antenna_wifi", whip(-128, -30, -3, 32, 2.6, base=6.5, base_d=3.1), "rubber")
for s in (1, -1): A.add(f"tail_screw_{s}", bolt(-73.5, s*4.4, T, 1.6, 6, head_h=1.1, head_d=3), "steel", "fastener")
for i, (x, y) in enumerate(BOSS):
    A.add(f"shell_screw_{i+1}", bolt(x, y, -4, 2, 12, down=False, head_h=1.4, head_d=3.6), "steel", "fastener")
    A.add(f"shell_insert_{i+1}", insert(x, y, T+.3, 4, 3.0, 2), "brass", "fastener")

A.unit("charge", "charge_board", box(0, 0, T+19, 18, 12, 3), "pcb")

if __name__ == "__main__": A.main()
