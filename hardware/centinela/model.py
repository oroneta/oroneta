"""Centinela: lamp-post tower. Head with 360 camera, lamp, two ARIS antennas and the video module; equipment box; mast adapters.
Mast axis at x = y = 0, ground at z = 0. The mast is a standard 76.1 mm steel tube, 5 m above the base plate."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *

A = Assembly("CENTINELA", "tower head, equipment box and mast adapters", "centinela")
D = "2026-12-24"
A.buy("mast", "Steel tube EN 10219 S235, 76.1x5.0 mm, 5 m, hot-dip galvanised", 1, 43850, 140, "generic steel stock", "mass calculated, price is an estimate", alt="any steel supplier")
A.buy("camera", "AXIS M4317-PLVE panoramic 360 camera, 6 MP, PoE, IP66, IK10", 1, 860, 750, "https://www.axis.com/en-nz/products/axis-m4317-plve", "860 g and 149x70 mm from maker; price is an estimate; power 5.7 W typical, 12.95 W max taken from the sister model M4317-PLR", origin="Swedish brand, factory unverified", alt="already non-Chinese brand")
A.buy("ant868", "868 MHz fibreglass omni antenna, 3 dBi, N female, about 300 mm, outdoor", 2, 180, 35, "generic", "estimate; measure match with a VNA; 902-928 MHz version for the Americas")
A.buy("antvideo", "2.4 GHz omni antenna, 5 dBi, N female, outdoor", 2, 90, 18, "generic", "estimate; lower the module power so that EIRP stays at 100 mW")
A.buy("video", "Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm. First version: 2.4 GHz Wi-Fi access point limited to 100 mW EIRP", 1, 300, 90, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("lamp", "Lamp ring, 12 V 10 W warm white, IP67, 226 mm, with diffuser", 1, 250, 35, "generic", "estimate; dimmable by the computer")
A.buy("coax", "LMR-400 class coaxial cable, 6 m, N male both ends", 2, 650, 38, "generic", "estimate; about 0.8 dB loss at 868 MHz")
A.buy("cat6", "Outdoor shielded Cat6 cable, 6 m, for camera and video module", 2, 300, 9, "generic", "estimate")
A.buy("box", "Fibox ARCA 403021 polycarbonate box 400x300x210 mm, IP66, IK10, lockable", 1, 3200, 134, "https://ie.rs-online.com/web/p/wall-boxes/8697891", "size, rating and 133.49 EUR from shop, "+D+"; mass is an estimate", origin="Finnish brand, factory unverified", alt="already non-Chinese brand")
A.buy("backplate", "Mounting plate for the box, galvanised steel 2 mm", 1, 1500, 18, "generic", "estimate")
A.buy("computer", "NVIDIA Jetson Orin Nano 8 GB module with Forecr DSBOARD-ORNXS carrier, active heat sink and 2230 SSD", 1, 125.0, 650, "https://www.forecr.io", "module 28 g, 399 USD; carrier 91x61 mm, 43 g; heat sink 49 g; SSD 5 g; prices of the small parts are estimates", origin="module USA design, carrier Turkey (unverified)", alt="already non-Chinese")
A.buy("conv", "DC converter 12.8 V to 19 V, 45 W, for the computer alone, screwed on the plate", 1, 60, 18, "generic", "estimate; check the input range of the carrier first: it may take the battery voltage directly")
A.buy("aris", "ARIS Classic board with 868 MHz radio (backbone) and a second radio module in its slot (flock)", 1, 45, 60, "https://github.com/aris-radio", "76x50 mm, four M2.5 holes, SMA; board from the ARIS project; price is an estimate", origin="ARIS project")
A.buy("battery", "LiFePO4 battery 12.8 V 20 Ah (256 Wh), 181x77x170 mm, with BMS", 1, 2900, 120, "https://static.rapidonline.com/pdf/10-9034_v1.pdf", "2.9 kg from data sheet; price is an estimate", alt="open")
A.buy("ups", "DC UPS and charger for 12.8 V LiFePO4, DIN rail, 24 V input", 1, 450, 110, "generic", "estimate; must stop charging below 0 C")
A.buy("psu", "PoE++ splitter (802.3bt type 4, 71 W at the device) to 24 V, or 230 V to 24 V 100 W DIN supply", 1, 350, 95, "generic", "estimate")
A.buy("switch", "Industrial 5-port PoE+ switch, 12-48 V input with boost, DIN rail", 1, 450, 140, "generic", "estimate")
A.buy("arrester", "Coaxial gas-tube arrester, N female bulkhead, DC-3 GHz, 90 V", 2, 110, 28, "generic", "estimate")
A.buy("spd", "Surge protector for Ethernet with PoE, DIN rail", 1, 120, 45, "generic", "estimate")
A.buy("glands", "M20 cable glands IP68 (4) and M12 pressure-equalising vent (1)", 1, 90, 14, "generic", "estimate")
A.buy("bands", "Stainless band clamps for 76 mm mast, 20 mm wide", 2, 120, 6, "generic", "estimate")
A.buy("earth", "Earth lug, 16 mm2 copper lead 6 m, heat-shrink", 1, 1000, 30, "generic", "estimate; connection to the site earth by an electrician")
A.buy("wiring", "DIN rail, fuses, terminals, pigtails, ferrules", 1, 500, 40, "generic", "estimate")

H = 5000.0; P0 = H+8; P1 = P0+8        # P0/P1: faces of the spine plate
def axis_x(y, z, x0, x1, r): return Location((x0, y, z), (0, 90, 0)) * Cylinder(r, x1-x0, align=(Align.CENTER, Align.CENTER, Align.MIN))

# --- mast, cap and base adapter (same sleeve idea on both ends)
A.unit("mast", "mast", tube((0, 0, 12), (0, 0, H-1), 76.1, 66.1), "galv")
def sleeve(z0, z1, zs, plate, extra=()):
    s = tube((0, 0, z0), (0, 0, z1), 88.9, 80.9) + plate + list(extra)
    for z in zs:
        for k in range(3): s = s - Location((0, 0, z), (0, 90, k*120+30)) * Cylinder(4.25, 60, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return s - Location((0, 0, (zs[0]+zs[1])/2), (0, 90, 0)) * Cylinder(5.25, 120)
B4 = square(110)
cap_face = Sketch() + (RectangleRounded(150, 150, 18) - Circle(24) - [Location(p) * Circle(5.5) for p in B4])
cap = sleeve(H-180, H, (H-140, H-40), extrude(cap_face.moved(Location((0, 0, H))), 8, dir=(0, 0, 1)))
A.add("mast_cap", cap, "galv", "cut", note="welded: laser-cut 8 mm S235 plate and tube 88.9x4.0 mm, hot-dip galvanised"); A.dxf("mast_cap_plate_8mm", cap_face)
BS = square(210)
base_face = Sketch() + (RectangleRounded(300, 300, 24) - Circle(20) - [Location(p) * Circle(11) for p in BS])
gus = [Location((0, 0, 12), (0, 0, k*90+45)) * (Location((0, 4, 0)) * extrude(Plane.XZ * make_face(Polyline((43.6, 0), (124, 0), (124, 14), (52, 150), (43.6, 150), close=True)), 8)) for k in range(4)]
base = sleeve(12, 252, (60, 200), extrude(base_face, 12, dir=(0, 0, 1)), gus)
A.add("base_adapter", base, "galv", "cut", note="welded: 12 mm S235 plate, 8 mm gussets, tube 88.9x4.0 mm, hot-dip galvanised"); A.dxf("base_plate_12mm", base_face)
A.dxf("base_gusset_8mm", make_face(Polyline((0, 0), (80.4, 0), (80.4, 14), (8.4, 150), (0, 150), close=True)))
for x, y in BS: A.add(f"anchor_{x:.0f}_{y:.0f}", cyl(x, y, 12, 15, 18.5) + cyl(x, y, 15, 31, 15) + cyl(x, y, -4, 45, 9.9) , "steel", "fastener")

# --- spine plate: one swallow-tailed sheet carries everything
TX, TY = -330.0, 285.0
def feather(s):
    L, R_, _ = curve_arm((-40, s*46), (TX, s*TY), (-10, -s*42), 96, 46, power=0.8)
    return smooth_face(L, R_) + Location((TX, s*TY)) * Circle(27)
sp = feather(1) + feather(-1) + make_face([Edge.make_spline([Vector(-60, 70), Vector(60, 82), Vector(200, 78), Vector(318, 60)]), Edge.make_line((318, 60), (318, -60)),
     Edge.make_spline([Vector(318, -60), Vector(200, -78), Vector(60, -82), Vector(-60, -70)]), Edge.make_line((-60, -70), (-60, 70))])
CAMX = 296.0; V = (-205.0, 152.0)
sp = sp - [Location(p) * Circle(5.5) for p in B4] - Circle(24) - [Location((TX, s*TY)) * Circle(8.2) for s in (1, -1)] - [Location((V[0], s*V[1])) * Circle(8.2) for s in (1, -1)]
SHB = [(-108, 40), (-108, -40), (96, 74), (96, -74), (236, 66), (236, -66)]
sp = sp - [Location(p) * Circle(2.2) for p in SHB] - [Location((x, 0)) * SlotOverall(70, 40) for x in (100, 210)] - [Location((CAMX+a, b)) * Circle(2.7) for a, b in ((0, 50), (0, -50), (-35, 35), (-35, -35))]
sp = Sketch() + sp
A.add("spine_plate", extrude(sp.moved(Location((0, 0, P0))), 8, dir=(0, 0, 1)), "throat", "cut", mass=sum(f.area for f in sp.faces())*8/1000*2.68, note="aluminium 5083-H111 8 mm, laser or water cut, violet powder coat, bare metal under the antenna nuts"); A.dxf("spine_plate_8mm", sp)
for x, y in B4: A.add(f"cap_bolt_{x:.0f}_{y:.0f}", cyl(x, y, P1, P1+6.4, 8.5) + cyl(x, y, H-14, P1, 5) + cyl(x, y, H-9, H-.1, 8.5), "steel", "fastener")

# --- shells
W = 2.4; NB = 2.4
OUT = [(-175, 26, 16), (-60, 92, 50), (90, 116, 66), (270, 112, 60), (400, 58, 34)]
BEL = [(-175, 26, 14), (-60, 92, 34), (90, 116, 48), (270, 112, 50), (400, 58, 30)]
up_h = lambda **k: hull(OUT, P1+.1, 1, **k); dn_h = lambda **k: hull(BEL, P0-.1, -1, n=NB, **k)
co = up_h(); can = co - up_h(d=W, ends=(W, W)) + [cyl(x, y, P1+.1, P1+16, 6) & co for x, y in SHB] - [cyl(x, y, P1, P1+12, 2.8) for x, y in SHB]
can = can - [cyl(x, y, P1, P1+9, 10) for x, y in B4]
logo = (logo_prism(190, P1, P1+100, cx=95) & sym(co)) - sym(up_h(d=0.8, ends=(1, 1)))   # same mirrored skin as the canopy
can = sym(can) - logo
CX = (13.0, 205.0)
def pieces(name, sh, mats, **kw):
    for tag, a, b, m in (("rear", -500, CX[0], mats[0]), ("middle", CX[0]+.2, CX[1], mats[1]), ("front", CX[1]+.2, 700, mats[2])):
        A.add(f"{name}_{tag}", sh & box((a+b)/2, 0, H-200, b-a, 400, 400), m, "printed", **kw)
pieces("canopy", can, ("back",)*3, note="ASA, 2.4 mm wall (4 lines of 0.6 mm), vapour-smoothed or painted; joints glued on 20 mm overlap strips")
A.add("logo_inlay", logo, "logo", "printed", note="second colour, printed together with the canopy, cut at the joints")
cz = P0 - 58.0                                   # flat pad where camera and lamp sit
bo = dn_h(); outer = bo + cyl(CAMX, 0, cz, P0-.1, 94)
bos = [cyl(x, y, P0-90, P0, 6.5) for x, y in SHB]
inner = dn_h(d=W, ends=(W, W)) + cyl(CAMX, 0, cz+3, P0-.1, 91) - bos
be = outer - inner - [cyl(x, y, P0-100, P0, 2.2) for x, y in SHB] - [cyl(x, y, P0-100, P0-14, 4.2) for x, y in SHB]
be = be - cyl(0, 0, H-300, P0, 46) - box(0, 0, H-1, 152, 152, 20, 16) - [cyl(x, y, H-20, H+1, 11) for x, y in B4] - cyl(CAMX, 0, cz-1, P0, 22) - [cyl(CAMX+a, b, cz-1, P0, 2.7) for a, b in ((0, 50), (0, -50), (-35, 35), (-35, -35))]
be = be - [cyl(V[0], s*V[1], H-200, P0, 20) for s in (1, -1)]
pieces("belly", sym(be), ("belly", "belly", "throat"), rot=(180, 0, 0), note="ASA, 2.4 mm wall")
for i, (x, y) in enumerate(SHB):
    A.add(f"shell_screw_{i+1}", bolt(x, y, P0-14, 4, 30, down=False, head_h=2.4, head_d=7.6), "steel", "fastener")
    A.add(f"shell_insert_{i+1}", insert(x, y, P1+.3, 8, 5.6, 4), "brass", "fastener")

# --- camera, lamp, antennas, video module
cam = cyl(CAMX, 0, cz-46, cz-.1, 74.5); cam = fillet(cam.edges().group_by(Axis.Z)[0], 14)
A.unit("camera", "camera_body", cam, "petg_light", group="cam")
A.add("camera_dome", Location((CAMX, 0, cz-40)) * Sphere(30) & cyl(CAMX, 0, cz-90, cz-46.1, 40), "lens", mass=0, group="cam")
A.unit("lamp", "lamp_ring", cyl(CAMX, 0, cz-11, cz-.1, 92) - cyl(CAMX, 0, cz-20, cz+1, 77), "light")
for s in (1, -1):
    n = "backbone" if s > 0 else "flock"
    A.unit("ant868", f"antenna_868_{n}", cyl(TX, s*TY, P0-18, P1, 7.9) + cyl(TX, s*TY, P1, P1+34, 13) + cyl(TX, s*TY, P1+34, P1+300, 10) + Location((TX, s*TY, P1+300)) * Sphere(10), "belly", group=f"an{s}")
    A.add(f"antenna_nut_{n}", cyl(TX, s*TY, P0-8, P0-.05, 13) - cyl(TX, s*TY, P0-9, P0, 7.95), "steel", "fastener")
    A.unit("antvideo", f"antenna_video_{s}", cyl(V[0], s*V[1], P0, P1+12, 7.9) + cyl(V[0], s*V[1], P0-26, P0, 11) + cyl(V[0], s*V[1], P0-180, P0-26, 7) + Location((V[0], s*V[1], P0-180)) * Sphere(7), "belly")
    A.add(f"video_nut_{s}", cyl(V[0], s*V[1], P1+.05, P1+8, 13) - cyl(V[0], s*V[1], P1, P1+9, 7.95), "steel", "fastener")
A.unit("video", "video_module", box(165, 0, P1+3, 150, 100, 35, 6), "alu_black")

# --- equipment box, at hand height, door to +X
BZ = 1450.0; BX = 38.05+28
def bx(y, z, x0, ly, lz, lx, r=0): return box(x0+lx/2, y, BZ+z, lx, ly, lz, r)
body = bx(0, 0, BX, 300, 400, 170); body = fillet(body.edges().filter_by(Axis.X), 14) - fillet((bx(0, 4, BX+4, 292, 392, 200)).edges().filter_by(Axis.X), 11)
for q in ((-60, 0), (60, 0)): body = body - cyl(BX+60, q[0], BZ-5, BZ+10, 8.2)
for y in (-105, -20, 20, 105): body = body - cyl(BX+110, y, BZ-5, BZ+10, 10.2)
body = body - cyl(BX+145, 0, BZ-5, BZ+10, 6.2) - [Location((BX, y, BZ+z), (0, 90, 0)) * Cylinder(4.3, 30) for y in (-100, 100) for z in (90, 330)]
A.unit("box", "box_body", body, "petg_light", group="box")
door = bx(0, 0, BX+170.2, 300, 400, 40); door = fillet(door.edges().filter_by(Axis.X), 14); door = fillet(door.edges().group_by(Axis.X)[-1], 5) - fillet(bx(0, 4, BX+165, 292, 392, 41).edges().filter_by(Axis.X), 11)
A.add("box_door", door, "petg_light", mass=0, group="box")
sh_face = Sketch() + (RectangleRounded(290, 386, 40) - [Location((a*120, b*165)) * Circle(2.7) for a in (1, -1) for b in (1, -1)])
place = Location((BX+222, 0, BZ+200), (0, 90, 0)) * Location((0, 0, 0), (0, 0, 90))
A.add("sun_shield", place * extrude(sh_face, 2, dir=(0, 0, 1)), "back", "cut", mass=560, note="aluminium 2 mm, night-blue powder coat; keeps sun and stones off the door"); A.dxf("sun_shield_2mm", sh_face)
badge = [Location((BX+224.1, 0, BZ+215), (0, 90, 0)) * Location((0, 0, 0), (0, 0, 180)) * p for p in logo_prism(170, 0, 1.2)]
A.add("box_badge", badge, "logo", "printed", rot=(0, -90, 0), note="ASA white, glued; or white vinyl")
for a in (1, -1):
    for b in (1, -1):
        A.add(f"shield_spacer_{a}_{b}", axis_x(a*120, BZ+200+b*165, BX+210.3, BX+222, 6) - axis_x(a*120, BZ+200+b*165, BX+200, BX+230, 2.7), "aluminium", "fastener")
        A.add(f"shield_screw_{a}_{b}", axis_x(a*120, BZ+200+b*165, BX+224.05, BX+227, 5) + axis_x(a*120, BZ+200+b*165, BX+198, BX+224.05, 2.5) , "steel", "fastener", group="box")
marking(A, Location((BX+224.65, 0, BZ+66), (0, 90, 0)) * Location((0, 0, 0), (0, 0, 90)), 72, 44, "CENTINELA")   # riveted to the shield, under the swallow
# mast brackets: a cut and bent saddle, held by band clamps
for k, z in enumerate((90, 330)):
    br = box(BX-3.1, 0, BZ+z-30, 6, 240, 60) + [Location((38.05+11, s*24, BZ+z-30)) * Box(24.5, 6, 60, align=(Align.CENTER, Align.CENTER, Align.MIN)) for s in (1, -1)]
    br = br - cyl(0, 0, BZ, BZ+500, 38.2) - [Location((BX, y, BZ+z), (0, 90, 0)) * Cylinder(4.3, 60) for y in (-100, 100)] - [Location((36+13, 0, BZ+z)) * Box(5, 90, 21)]
    A.add(f"box_bracket_{k+1}", br, "galv", "cut", pn="box_bracket", note="welded from 6 mm S235 strip, galvanised")
    A.unit("bands", f"band_clamp_{k+1}", (cyl(0, 0, BZ+z-10, BZ+z+10, 39.2) - cyl(0, 0, BZ+z-11, BZ+z+11, 38.2)) - box(50, 0, BZ+z-12, 45, 60, 24) + [Location((44, s*25, BZ+z)) * Box(4, 14, 20) for s in ()], "steel")
    for y in (-100, 100): A.add(f"box_bolt_{k}_{y}", axis_x(y, BZ+z, BX-12, BX+18, 4) + axis_x(y, BZ+z, BX-14, BX-6.2, 6.5) + axis_x(y, BZ+z, BX+4.05, BX+6, 8), "steel", "fastener", group="box")
XP = BX+20
A.unit("backplate", "back_plate", bx(0, 30, XP, 270, 345, 2) - [axis_x(y, BZ+z, XP-1, XP+9, 9) for y in (-100, 100) for z in (90, 330)], "galv", group="box")
A.unit("battery", "battery", bx(-42, 46, XP+2.2, 181, 170, 77, 4) , "battery")
A.add("battery_strap", bx(-42, 120, XP+79.4, 190, 22, 2) + [bx(-42+s*92.6, 120, XP+2.2, 3.8, 22, 79.2) for s in (1, -1)], "steel", "fastener")
def dev(key, name, y, z, ly, lz, lx, mat="alu_black", x0=10): A.unit(key, name, bx(y, z, XP+x0, ly, lz, lx, 3), mat)
A.add("din_rail_top", bx(0, 335, XP+2.2, 260, 35, 7.5), "galv", "fastener"); A.add("din_rail_side", bx(98, 176, XP+2.2, 70, 35, 7.5), "galv", "fastener")
dev("switch", "poe_switch", -100, 284, 42, 105, 95); dev("ups", "dc_ups", -46, 284, 50, 105, 95); dev("psu", "power_supply", 12, 289, 54, 95, 90, "petg_light"); dev("spd", "ethernet_surge", 56, 291, 22, 90, 60, "throat")
A.add("fuses", bx(98, 292, XP+10, 48, 88, 62, 3), "petg_light", mass=0)
tray = bx(99, 34, XP+2.2, 66, 132, 3, 0) + [bx(99+a, 34+b, XP+5, 7, 7, 8) for a in (-28.5, 28.5) for b in (5, 127-5)]
A.add("board_tray", tray, "petg", "printed", rot=(0, -90, 0), note="PETG, 3 mm")
A.unit("aris", "aris_classic", bx(99, 48, XP+13.2, 50, 76, 1.6) , "pcb", free=True); A.add("aris_radio_modules", [bx(99-10, 88, XP+14.9, 17, 17, 3), bx(99+12, 62, XP+14.9, 14, 18, 2)], "chip", mass=0, free=True)
A.unit("computer", "computer", bx(100, 47, XP+26, 61, 91, 38), "pcb", free=True)
A.add("computer_stand", [bx(100+a, 47+b, XP+13.1, 5, 5, 12.8) for a in (-28.4, 28.4) for b in (4, 81)], "aluminium", "fastener")
for s in (1, -1):
    A.unit("arrester", f"arrester_{'backbone' if s > 0 else 'flock'}", cyl(BX+60, s*60, BZ-46, BZ-.2, 12) + cyl(BX+60, s*60, BZ-.2, BZ+16, 7.9), "brass")
A.unit("glands", "glands_and_vent", [cyl(BX+110, y, BZ-24, BZ-.2, 12.5) + cyl(BX+110, y, BZ-.2, BZ+12, 9.9) for y in (-105, -20, 20, 105)] + [cyl(BX+145, 0, BZ-7, BZ-.2, 10) + cyl(BX+145, 0, BZ-.2, BZ+10, 5.9)], "petg")

if __name__ == "__main__":
    if "views" not in sys.argv:
        A.main()
    # close views: only the parts of one area
    zc = {p.name: p.shape.bounding_box() for p in A.parts}
    head = lambda n: zc[n].min.Z > H-260
    area = lambda n: 1300 < zc[n].min.Z < 2000
    allp = list(A.parts); draft = "views" in sys.argv; kw = dict(size=(800, 550), spp=3, tol=.3) if draft else {}
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    if (sys.argv[1] if len(sys.argv) > 1 else "all") in ("all", "views"):
        cut_mast = lambda a, b: (tube((0, 0, a), (0, 0, b), 76.1, 66.1))
        mast = next(p for p in A.parts if p.name == "mast"); full = mast.shape
        mast.shape = cut_mast(H-420, H-1); A.parts = [mast]+[p for p in allp if head(p.name)]
        A.render(views=[("head_three_quarter", 35, 22, 1), ("head_below", 30, -28, 1), ("head_top", .01, 89, 1), ("head_side", 90, 6, 1)], only=only, **kw)
        mast.shape = cut_mast(BZ-120, BZ+520); A.parts = [mast]+[p for p in allp if area(p.name)]
        A.render(views=[("box_closed", 35, 18, 1), ("box_behind", 150, 18, 1)], only=only, **kw)
        A.parts = [p for p in A.parts if p.name not in ("box_door", "sun_shield", "box_badge") and "shield" not in p.name and "marking" not in p.name]
        A.render(views=[("box_open", 25, 14, 1)], only=only, **kw)
        mast.shape = cut_mast(12, 420); A.parts = [mast]+[p for p in allp if zc[p.name].min.Z < 300 and p.name != "mast"]
        A.render(views=[("base", 35, 24, 1)], only=only, **kw)
