"""QN050 Micro: 5 inch patrol quadcopter. One carbon plate, two printed shells, forked tail that holds the antennas."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *

A = Assembly("QN050", "Micro", "qn050")
D = "2026-12-24"
A.buy("motor", "iFlight XING-E Pro 2207 1800KV", 4, 33.8, 15.6, "https://www.rotorama.com/product/iflight-xing-e-pro-2207-1800kv", "mass and price from shop, "+D, origin='China (unverified)')
A.buy("propeller", "HQProp 5x4.3x3 V2S, 2 CW + 2 CCW", 4, 4.3, 0.9, "https://www.hqprop.com", "estimate, not checked", origin='China (unverified)')
A.buy("aio", "MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board", 1, 10.0, 82, "https://micoair.com/flightcontroller_micoair743v2_aio_35a/", "specs from maker; price 87.99 USD at pyrodrone.com, "+D, origin='China (unverified)', alt='ARK FPV autopilot, USA, 3-12S, 7.5 g, 30.5 mm pattern (https://docs.px4.io/main/en/flight_controller/ark_fpv.html); needs a separate ESC')
A.buy("cell", "Molicel INR-21700-P50B 5000 mAh cell (pack 6S1P)", 6, 70.0, 5.0, "https://www.nkon.nl/en/rechargeable/molicel-inr21700-p50b-5000mah-50a.html", "datasheet and shop, "+D, origin='Taiwan (unverified)')
A.buy("pack", "Pack extras: nickel, 10k NTC, balance lead, XT60, wrap", 1, 26.0, 9, "generic", "estimate")
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm", 1, 5.0, 25, "hardware/pluma (own design)", "target, board not built", origin='made by us')
A.buy("ant868", "868 MHz quarter-wave whip, 82 mm, U.FL lead", 1, 3.0, 5, "generic", "estimate; measure match with a VNA")
A.buy("antwifi", "2.4 GHz video antenna, U.FL lead", 1, 2.0, 3, "generic", "estimate")
A.buy("ave", "Seeed XIAO ESP32S3 (runs Ave)", 1, 3.0, 8, "https://www.seeedstudio.com/XIAO-ESP32S3-p-5627.html", "size from shop; mass is an estimate", origin='China (unverified)', alt='own board with an ESP32-S3 module; the chip maker is also Chinese')
A.buy("sbc", "Radxa Zero 3W 2 GB (camera, detection, encoding; its own Wi-Fi is switched off)", 1, 12.0, 32, "https://radxa.com/products/zeros/zero3w", "size from maker; mass and price are estimates", origin='China (unverified)', alt='Raspberry Pi Zero 2 W, UK, 2.4 GHz only, no neural accelerator')
A.buy("camera", "Raspberry Pi Camera V2 (IMX219) board with 120 deg M12-class lens", 1, 5.0, 25, "https://www.cnx-software.com/2023/12/08/radxa-zero-3w-sbc-rockchip-rk3566-8gb-ram-wifi6-raspberry-pi-zero-2-w-form-factor/", "sensor supported by Radxa per CNX; lens to choose", origin='UK design (unverified)')
A.buy("thermal", "InfiRay Tiny1-C 256x192 thermal core with USB adapter", 1, 8.0, 250, "https://www.infiray.com/products/tiny1-c-micro-uncooled-ir-camera-sensor-module.html", "core 2.5 g from maker, adapter mass estimated; 266 USD at rcdrone.top", origin='China (unverified)', alt='Teledyne FLIR Lepton 3.5 160x120, USA (https://www.flir.com/products/lepton/)')
A.buy("gnss", "HGLRC M100-5883 GNSS and compass", 1, 7.7, 20, "https://www.racedayquads.com/products/hglrc-m100-5883-gps-module-10th-gen", "mass and size from shop, "+D, origin='China (unverified)', alt='u-blox MAX-M10S on our own carrier, Switzerland (https://www.u-blox.com)')
A.buy("flow", "MicoAir MTF-01P optical flow and 12 m lidar", 1, 8.0, 32, "https://www.rotorama.com/product/micoair-mtf-01p-optical-flow-a-range-sensor", "mass and price from shop, "+D, origin='China (unverified)', alt='ARK Flow, USA (https://arkelectron.com)')
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin='Czechia (unverified)', alt='already non-Chinese')
A.buy("video", "Video radio module, replaceable, in a USB 2.0 bay of 35x25x8 mm. First version: 2.4 GHz Wi-Fi USB module limited to 100 mW EIRP", 1, 5.0, 14, "https://www.mediatek.com/products/broadband-wifi/mt7601u", "estimate; exact module to choose")
A.buy("halt", "Halt: flight termination independent of the autopilot. Own controller, own receiver and own 1S 150 mAh cell", 1, 14.0, 38, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us", alt="ABZ Innovation FTS, 750 USD, too large for the Micro (https://measur.ca/products/abz-innovation-flight-termination-system)")
A.buy("halt_switch", "Solid-state battery switch 2x 40 V MOSFET, 60 A, driven only by Halt", 1, 8.0, 12, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; compatible with ArduPilot over CRSF", origin="unknown")
A.buy("led", "White 3 W LEDs (2), green strobe, red and green side lights, driver", 1, 9.0, 12, "generic", "estimate")
A.buy("bec", "5 V 3 A step-down for the computer", 1, 5.0, 7, "generic", "estimate")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 8, 16, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, connectors, 470 uF 35 V capacitor, straps, heatshrink", 1, 34.0, 12, "generic", "estimate")
A.buy("seal", "1 mm EPDM foam gasket and conformal coating", 1, 4.0, 4, "generic", "estimate")

R = 63.5; MX, MY = 70.0, 108.0; T = 4.0
MOT = [(MX, -MY, 1), (-MX, MY, 1), (MX, MY, -1), (-MX, -MY, -1)]  # ArduPilot order: 1 FR CCW, 2 RL CCW, 3 FL CW, 4 RR CW
FX, FY = 50.0, 62.0                       # nest S foot pattern
OUT = [(-130, 9, 15), (-88, 26, 39), (-10, 34.5, 53), (60, 32, 46.5), (110, 22, 26)]
BEL = [(-130, 9, 7), (-88, 26, 20), (-10, 34.5, 30), (60, 32, 31), (110, 22, 21)]
WALL = 1.6

# --- carbon main plate
xs = np.linspace(-122, 90, 25); ws = smooth([c[0] for c in OUT], [c[1] for c in OUT], xs)
body = make_face([Edge.make_spline([Vector(x, w) for x, w in zip(xs, ws)]), Edge.make_line((90, ws[-1]), (90, -ws[-1])),
                  Edge.make_spline([Vector(x, -w) for x, w in zip(xs[::-1], ws[::-1])]), Edge.make_line((-122, -ws[0]), (-122, ws[0]))])
flat = body
for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
    L, Rr, _ = curve_arm((sx*26, sy*18), (sx*MX, sy*MY), (sx*13, -sy*8), 34, 15, power=0.7)
    flat = flat + smooth_face(L, Rr) + Location((sx*MX, sy*MY)) * Circle(16.5)
flat = flat.faces()[0] if len(flat.faces()) == 1 else flat
BOSS = [(80, 19), (80, -19), (2, 28.6), (2, -28.6), (-86, 20), (-86, -20)]
AIO = (-12, 0); PLU = (-54, 0); SBC = (48, 0)
cut = [Location((x, y)) * Circle(1.4) for x, y in BOSS]
for x, y, _ in MOT:
    cut += [Location((x, y)) * Circle(3.5)] + [Location((x+px, y+py)) * Circle(1.6) for px, py in square(16/2**.5, 0, 0)]
cut += [Location(p) * Circle(1.6) for p in square(25.5, *AIO)] + [Location(p) * Circle(1.1) for p in square(25.5, *PLU)]
cut += [Location((SBC[0]+px, SBC[1]+py)) * Circle(1.35) for px, py in ((29, 11.5), (-29, 11.5), (-29, -11.5), (29, -11.5))]
LEG = [(sx*FX, sy*FY) for sx in (1, -1) for sy in (1, -1)]
for x, y in LEG: cut += [Location((x+math.copysign(5, x)*.35, y+math.copysign(5, y))) * Circle(1.6), Location((x-math.copysign(5, x)*.35, y-math.copysign(5, y))) * Circle(1.6)]
for x in (-34, 34): cut += [Location((x, s*25.4)) * Rectangle(16, 3) for s in (1, -1)]   # battery straps
cut += [Location((-112, 0)) * SlotOverall(15, 9)] + [Location((-111, s*11)) * Circle(1.6) for s in (1, -1)]
flat = flat - cut
flat = Sketch() + flat
plate = extrude(flat, T, dir=(0, 0, 1))
A.add("main_plate", plate, "carbon", "cut", note="3K carbon plate 4.0 mm, 0 deg swept arms")
A.dxf("main_plate_4mm", flat)

# --- shells
co = hull(OUT, T, 1); ci = hull(OUT, T, 1, d=WALL, ends=(WALL, 0))
lip = lambda c, z, up: (hull(c, z, up, d=WALL*0.5, ends=(1, 0)) - hull(c, z, up, d=4.6, ends=(4.6, 0))) & box(0, 0, z if up > 0 else z-2, 400, 200, 2)
canopy = co - ci + lip(OUT, T, 1)
canopy = canopy + [(cyl(x, y, T, T+9, 3.6) & co) for x, y in BOSS] - [cyl(x, y, T-1, T+7.5, 1.8) for x, y in BOSS]
gps_z = 21
canopy = canopy + ((box(-97, 0, gps_z-2, 24, 60, 1.6) & co) - box(-97, 0, gps_z-3, 12, 12, 5))
logo = logo_prism(92, 20, 80, cx=-6, cy=0) & (co - hull(OUT, T, 1, d=0.6, ends=(.6, 0)))
canopy = canopy - logo - box(108.5, 0, 0, 4, 45, 7) - [cyl(-111, s*11, T-1, T+2.2, 3.1) for s in (1, -1)]
strobe_z = T + float(smooth([c[0] for c in OUT], [c[2] for c in OUT], -84))
canopy = canopy - cyl(-84, 0, strobe_z-6, strobe_z+5, 3.6)
A.add("canopy", canopy, "back", "printed", rot=(0, 0, 0), note="ASA, 1.6 mm wall, prints on its open edge")
A.add("logo_inlay", logo, "logo", "printed", rot=(0, 0, 0), note="second colour, printed together with canopy")
A.add("strobe", cyl(-84, 0, strobe_z-6, strobe_z+0.4, 3.5) + (Location((-84, 0, strobe_z+0.4)) * Sphere(3.5) & box(-84, 0, strobe_z+0.4, 9, 9, 5)), "light_green", mass=0)

bo = hull(BEL, 0, -1); bi = hull(BEL, 0, -1, d=WALL, ends=(WALL, 0))
bell = bo - bi + lip(BEL, 0, -1)
bell = bell + [(cyl(x, y, -40, 0, 4.4) & bo) for x, y in BOSS] - [cyl(x, y, -13, 1, 1.4) for x, y in BOSS] - [cyl(x, y, -45, -10, 2.7) for x, y in BOSS]
flow_z = -float(smooth([c[0] for c in BEL], [c[2] for c in BEL], -60))
bell = bell - box(-54, 0, -40, 26, 15, 30, 3)                       # flow and lidar window
vents = [Location((x, s*33, -9), (0, 0, 0)) * Box(3, 14, 9) for x in (-26, -18, -10) for s in (1, -1)]
bell = bell - vents - box(108.5, 0, -5, 4, 45, 6)
bz = lambda x: -float(smooth([c[0] for c in BEL], [c[2] for c in BEL], x))
MZ = min(bz(x) for x in np.linspace(16-20, 16+20, 9))-.4; ML = Location((16, 0, MZ), (180, 0, 0))   # flat pad with the marking plate
bell = bell + (box(16, 0, MZ, 39, 25, 9, 3) - hull(BEL, 0, -1, d=WALL*.5, ends=(1, 0))) - plate_recess(ML, 36, 22)
marking(A, ML, 36, 22, "QN050")
SPLIT = 58
belly = bell & box(-150+SPLIT-0, 0, -60, 300, 200, 80)
throat = bell & box(150+SPLIT+0.15, 0, -60, 300, 200, 80)
A.add("belly", belly, "belly", "printed", rot=(180, 0, 0), note="ASA, 1.6 mm wall, prints on its open edge")
A.add("throat", throat, "throat", "printed", rot=(180, 0, 0), note="ASA violet, prints on its open edge")

# --- mask with the two cameras and the lights
mk = (hull(OUT, 0, 1, d=WALL+.25, ends=(0, 0)) & box(108.5, 0, 4.05, 3, 100, 60)) + (hull(BEL, 0, -1, d=WALL+.25, ends=(0, 0)) & box(108.5, 0, -60, 3, 100, 59.95)) + box(108.5, 0, -.2, 3, 41, 4.4)
CAMS = [("camera", 0, 13.5, 8.2), ("thermal", 0, -3.5, 6.2)]
CAMS = [("camera", 9.5, 8, 7.6), ("thermal", -10.5, 8, 5.6)]
LEDS = [(7, -11), (-7, -11)]
def axis_x(y, z, x0, x1, r): return Location((x0, y, z), (0, 90, 0)) * Cylinder(r, x1-x0, align=(Align.CENTER, Align.CENTER, Align.MIN))
mk = mk - [axis_x(y, z, 100, 120, r+.3) for _, y, z, r in CAMS] - [axis_x(y, z, 100, 120, 3.4) for y, z in LEDS]
A.add("mask", mk, "petg", "printed", rot=(0, 90, 0), note="PETG black, 3 mm, lenses glued with silicone")
for n, y, z, r in CAMS:
    A.unit(n, n+"_board", box(101, y, z-9.5, 1.6, 18.5, 19), "pcb", group=n)
    A.add(n+"_barrel", axis_x(y, z, 101.9, 111.5, r) - axis_x(y, z, 110.5, 112, r-1.6), "alu_black", mass=0, group=n)
    A.add(n+"_lens", axis_x(y, z, 109.6, 110.45, r-1.7), "lens", mass=0, group=n)
A.add("lights", [axis_x(y, z, 105, 110.4, 3.3) for y, z in LEDS], "light", mass=0)

# --- battery 6S1P in two triangles
cells = []
for sx in (1, -1):
    for y, z in ((10.9, 0), (-10.9, 0), (0, 18.9)):
        x0 = 1.5 if sx > 0 else -71.7
        cells.append(axis_x(y, T+0.5+10.9+z, x0, x0+70.2, 10.8))
for i, c in enumerate(cells): A.unit("cell", f"cell_{i+1}", c, "battery", group="pack")

# --- boards under the plate
s, ch = pcb(*AIO, -7.6, 36, 36, square(25.5), 1.6, chips=((0, 0, 14, 14, 1.2), (13, 0, 5, 14, 1), (-13, 0, 5, 14, 1), (0, 13, 14, 5, 1), (0, -13, 14, 5, 1)))
A.unit("aio", "autopilot_esc", s, "pcb", free=True); A.add("autopilot_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(*PLU, -6.6, 30, 30, square(25.5), 1.1, chips=((0, 4, 16, 14, 2.2), (0, -9, 7, 7, 1)))
A.unit("pluma", "pluma", s, "pcb", free=True); A.add("pluma_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(*SBC, -9.6, 65, 30, [(29, 11.5), (-29, 11.5), (-29, -11.5), (29, -11.5)], 1.35, chips=((-6, 0, 15, 15, 1.4), (12, 0, 12, 10, 1.2)))
s = s - box(88, 0, -20, 20, 60, 30)
A.unit("sbc", "computer", s, "pcb", free=True); A.add("computer_chips", ch, "chip", mass=0, free=True)
s, ch = pcb(-84, 0, -8, 21, 17.8, None, chips=((2, 0, 12, 12, 2.2),))
A.unit("ave", "ave_board", s, "pcb", free=True); A.add("ave_chips", ch, "chip", mass=0, free=True)
A.unit("flow", "flow_lidar", box(-54, 0, flow_z+0.5, 24, 13, 10, 2), "chip")
A.unit("gnss", "gnss", box(-97, 0, gps_z-.35, 21, 21, 8, 1), "belly")
A.unit("video", "video_module", box(42, 0, -20.5, 35, 25, 7, 1), "aluminium")
A.unit("halt", "halt_board", box(-97, 0, T+7.2, 21, 30, 6, 1), "throat")
A.unit("halt_switch", "halt_switch", box(-97, 0, T+3.2, 24, 24, 3.6, 1), "chip")
A.unit("rid", "remote_id", box(84, 0, T+.6, 13, 29, 6, 1), "throat")
A.unit("rc", "rc_receiver", box(83, 0, T+9, 11, 18, 3), "pcb")
for (cx, cy), sq, d, h, od in ((AIO, square(25.5), 3, 6, 5), (PLU, square(25.5), 2, 5, 4), (SBC, [(29, 11.5), (-29, 11.5), (-29, -11.5), (29, -11.5)], 2.5, 8, 4.5)):
    for i, (px, py) in enumerate(sq):
        A.add(f"spacer_{cx}_{i}", cyl(cx+px, cy+py, -h, 0, od/2) - cyl(cx+px, cy+py, -h, 0, d/2), "tpu", "fastener")

# --- motors, propellers, legs
SH = 26.5
for i, (x, y, cw) in enumerate(MOT):
    b, bl, sh = motor(x, y, T, 27.6, 18.5, 5, 13, mount=(16, 3))
    A.unit("motor", f"motor_{i+1}_base", b, "motor", n=1, group=f"rotor{i}"); A.add(f"motor_{i+1}_bell", bl, "motor_v" if i in (0, 2) else "motor", mass=0, group=f"rotor{i}")
    A.add(f"motor_{i+1}_shaft", sh, "steel", mass=0, group=f"rotor{i}")
    A.unit("propeller", f"propeller_{i+1}", prop(x, y, T+18.6, 127, 109, 3, 13, 6.5, cw=cw, chord=15, rot=20*i), "prop", pn="propeller_"+("ccw" if cw > 0 else "cw"), group=f"rotor{i}")
    A.disc(x, y, T+21.8, R, 9)
    for k, (px, py) in enumerate(square(16/2**.5, x, y)): A.add(f"motor_screw_{i}{k}", bolt(px, py, 0, 3, 7, down=False, head_h=1.7, head_d=5.5), "steel", "fastener", group=f"rotor{i}m")
LEGH = 46
def leg(x, y):
    sx, sy = math.copysign(1, x), math.copysign(1, y)
    ang = math.degrees(math.atan2(5*sy, 5*sx*.35))
    secs = []
    for t, l, w in ((0, 20, 9), (0.25, 13, 7), (0.6, 9.5, 6.8), (0.85, 9.2, 8.6), (1, 8.8, 8.8)):
        off = -4*math.sin(math.pi*t)
        secs.append(Location((x+off, y, -LEGH*t+(-0.0)), (0, 0, ang)) * Ellipse(l/2+(3 if t == 0 else 0), w/2))
    s = loft([f.face() if hasattr(f, "face") else f for f in secs])
    pad = Location((x, y, -4), (0, 0, ang)) * extrude(SlotOverall(20, 9.4), 4)
    s = s + pad
    for k in (1, -1): s = s - cyl(x+k*5*sx*.35, y+k*5*sy, -9, 1, 2.0)
    return s - cyl(x, y, -LEGH-1, -LEGH+7, 2.0)
for i, (x, y) in enumerate(LEG):
    A.add(f"leg_{i+1}", leg(x, y), "pa_cf", "printed", pn="leg_"+("left" if x*y > 0 else "right"), rot=(180, 0, 0), note="PA6-CF or PETG, 4 walls, 40 % infill")
    dome = (Location((x, y, -LEGH-1.2)) * Sphere(4.2) & box(x, y, -LEGH-6, 12, 12, 6)) + cyl(x, y, -LEGH, -LEGH+6.5, 1.95)
    A.add(f"foot_contact_{i+1}", dome, "gold", "fastener")
    for k in (1, -1):
        sx, sy = math.copysign(1, x), math.copysign(1, y); px, py = x+k*5*sx*.35, y+k*5*sy
        A.add(f"leg_screw_{i+1}_{k}", bolt(px, py, T, 3, 10, head_h=1.7, head_d=5.5), "steel", "fastener")
        A.add(f"leg_insert_{i+1}_{k}", insert(px, py, -5, 4.8, 4.0, 3), "brass", "fastener")

# --- forked tail: carries the 868 MHz antenna on the left and Wi-Fi on the right
def streamer(s):
    L, Rr, _ = curve_arm((-108, s*7), (-196, s*41), (4, -s*11), 17, 5, power=0.8)
    f = smooth_face(L, Rr)
    return extrude(f, 5, dir=(0, 0, 1)) + cyl(-196, s*41, 0, 9, 5)
tail = Location((0, 0, -5.2)) * (streamer(1) + streamer(-1))
tail = tail - [cyl(-111, s*11, -10, 1, 1.6) for s in (1, -1)] - [cyl(-196, s*41, -10, 10, 2.5) for s in (1, -1)] - cyl(-112, 0, -10, 1, 4.5)
A.add("tail_fork", tail, "throat", "printed", rot=(0, 0, 0), note="ASA or PETG, never carbon filled: it holds the antennas")
q = next(q for q in A.parts if q.name == "belly")   # slot for the tail, 0.3 mm clearance
for dy, dz in ((0.3, -5.5), (-0.3, -5.5), (0.3, -4.9), (-0.3, -4.9)): q.shape = q.shape - Location((0, dy, dz)) * (streamer(1) + streamer(-1))
q.shape = q.shape - box(-112, 0, -5.5, 14, 30, 5.7)
A.unit("ant868", "antenna_868", whip(-196, 41, -5, 90, 2.4, tilt=0, base=9, base_d=4.8), "rubber")
A.unit("antwifi", "antenna_wifi", whip(-196, -41, -5, 34, 4.4, tilt=0, base=9, base_d=4.8), "rubber")
for s in (1, -1):
    A.add(f"tail_screw_{s}", bolt(-111, s*11, T, 3, 9.2, head_h=1.7, head_d=5.5), "steel", "fastener")
for i, (x, y) in enumerate(BOSS):
    A.add(f"shell_screw_{i+1}", bolt(x, y, -10, 2.5, 20, down=False), "steel", "fastener")
    A.add(f"shell_insert_{i+1}", insert(x, y, T+.2, 5, 3.6, 2.5), "brass", "fastener")

A.unit("charge", "charge_board", box(-14, 0, -24, 32, 20, 5), "pcb")

if __name__ == "__main__": A.main()
