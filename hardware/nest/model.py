"""Nest: landing and charging pad in four sizes from one parametric design.
Usage: python nest/model.py XS|S|M|L [draft|check|all]
Passive self-centring: every foot slides down its own smooth cone onto a charging contact. No moving parts except spring contacts.
Deck top is z = 0, nose of the drone towards +X."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *
if sys.argv[1:2] and sys.argv[1].upper() == "S":      # S has a flat deck with strips: flat.py. The others still have cones
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv.pop(1); import flat; flat.main(); sys.exit()

# fx, fy: half spacing of the feet. cap: capture radius. dome: radius of the foot contact. amps, volts: charging limits. tag: visual tag side
SIZES = {
    "XS": dict(fx=31.0, fy=79.8, cap=26, dome=3.1, tag=70, tongue=84, amps=2, volts=13.05, drones=("qn020/web/QN020",), supply=("DC supply 15 V 40 W", 300, 18), cable=60, fan=60),
    "S": dict(fx=50.0, fy=62.0, cap=36, dome=4.2, tag=110, tongue=140, amps=8, volts=25.2, drones=("qn035/web/QN035", "qn060/web/QN060"), supply=("DC supply 28 V 320 W, outdoor, with ventilation or on a heat sink", 1500, 95), cable=110, fan=40),
    "M": dict(fx=105.1, fy=130.0, cap=70, dome=6.2, tag=150, tongue=166, amps=15, volts=25.2, drones=("qn100/web/QN100",), supply=("DC supply 28 V 600 W, outdoor, with ventilation or on a heat sink", 2500, 170), cable=260, fan=92),
    "L": dict(fx=165.0, fy=190.0, cap=95, dome=9.0, tag=220, tongue=240, amps=22, volts=50.4, drones=("qn210/web/QN210",), supply=("DC supply 54 V 1500 W, outdoor, with ventilation or on a heat sink", 4500, 420), cable=700, fan=120),
}
SLOPE = 25.0
size = sys.argv.pop(1).upper()
Q = SIZES[size]; FX, FY, C = Q["fx"], Q["fy"], float(Q["cap"]); tan = math.tan(math.radians(SLOPE))
RS = Q["dome"]+0.8; F = 12.0; TOPZ = F+(C-RS)*tan        # contact floor height and rim height above the deck
A = Assembly("NEST-"+size, "landing and charging pad", "nest/"+size.lower())
A.buy("contact", f"Spring contact with gold-plated button, {Q['amps']} A or more by itself, spring softer than a quarter of the drone's weight, M3 or M4 thread", 4, {"XS": 3, "S": 5, "M": 9, "L": 16}[size], {"XS": 3, "S": 5, "M": 9, "L": 14}[size], "generic", "estimate; test 1000 landings before choosing")
A.buy("controller", "Nest controller: ESP32-S3, contact switches off by default, foot ID check, current and temperature sensing, Ethernet", 1, 60, 45, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("charger", f"CC/CV charger module, {Q['volts']} V, {Q['amps']} A, current set per drone by the controller", 1, {"XS": 40, "S": 150, "M": 260, "L": 600}[size], {"XS": 15, "S": 45, "M": 80, "L": 160}[size], "generic", "estimate")
A.buy("supply", Q["supply"][0], 1, Q["supply"][1], Q["supply"][2], "generic", "estimate; sits on the ground, away from the pad")
A.buy("fan", f"Fan {Q['fan']}x{Q['fan']} mm, 12 V, IP67 or better, blows up at the drone", 1, {"XS": 40, "S": 20, "M": 110, "L": 220}[size], {"XS": 12, "S": 11, "M": 16, "L": 24}[size], "generic", "estimate")
A.buy("lights", "Green and amber status light strip, 12 V, IP67", 2, 15, 6, "generic", "estimate")
A.buy("frame", "Aluminium profile 20x20 mm with corner brackets and levelling feet", 1, {"XS": 450, "S": 550, "M": 1000, "L": 1500}[size], {"XS": 18, "S": 20, "M": 30, "L": 42}[size], "generic", "estimate")
A.buy("wiring", "Cable, glands, connectors", 1, Q["cable"], {"XS": 6, "S": 8, "M": 14, "L": 25}[size], "generic", "estimate")

m = 14.0; XF = FX+C+m; WY = FY+C+m; T = 4.0
tw = Q["tongue"]/2+6
EXT = 0.30*WY
P = [(XF+Q["tongue"], tw*0.80), (XF+Q["tongue"], -tw*0.80), (XF, -min(WY, tw*1.45)), (XF*.55, -WY), (-XF*.6, -WY), (-XF-EXT, -WY), (-XF-10, 0), (-XF-EXT, WY), (-XF*.6, WY), (XF*.55, WY), (XF, min(WY, tw*1.45))]
deck = Sketch() + make_face(Polyline(*P, close=True))
feet = [(sx*FX, sy*FY) for sx in (1, -1) for sy in (1, -1)]
rb = C+2.0; rh = RS+7.5; hx = 1.7
SC = [(x+(rb-6)*math.cos(a), y+(rb-6)*math.sin(a)) for x, y in feet for a in (math.radians(20), math.radians(140), math.radians(260))]
deck = deck - [Location(p) * Circle(RS+5) for p in feet] - [Location(p) * Circle(hx) for p in SC]
w0 = min(WY, tw*1.45); yb = min(w0-14, FY-RS-16, w0+(tw*.8-w0)*18/Q["tongue"]-11)   # the frame stays under the deck
FB = [(XF+8, yb), (XF+8, -yb), (-XF+2, yb), (-XF+2, -yb)]      # clear of the cones
deck = deck - [Location(p) * Circle(2.7) for p in FB]
fan = Q["fan"]; fx0 = .1*XF+fan/2; g = {40: 6, 60: 7, 92: 9, 120: 10}[fan]; k = int(fan/g)   # fan under a grille, between the cones, in front of the swallow
GR = [(fx0+g*(i+.5*(j % 2)), g*.866*j) for i in range(-k, k+1) for j in range(-k, k+1)]
GR = [q for q in GR if math.hypot(q[0]-fx0, q[1]) < fan/2-g*.45]; deck = deck - [Location(q) * Circle(g*.36) for q in GR]
FH = [(fx0+sx*fan*.41, sy*fan*.41) for sx in (1, -1) for sy in (1, -1)]; deck = deck - [Location(q) * Circle(1.7) for q in FH]
deck = Sketch() + deck
A.add("deck", extrude(deck.moved(Location((0, 0, -T))), T, dir=(0, 0, 1)), "back", "cut", mass=sum(f.area for f in deck.faces())*T/1000*1.40, note="HPL or glass laminate 4 mm, UV stable, not metal: the drone antennas stand above it"); A.dxf("deck_4mm", deck)

# --- cones
for i, (x, y) in enumerate(feet):
    k = i
    s = cyl(x, y, 0, TOPZ+1.2, rb) - cone(x, y, F, TOPZ, RS, C) - cyl(x, y, TOPZ-.01, TOPZ+5, C) - cyl(x, y, 5, F+1, RS-0.4) - cyl(x, y, -1, 5, RS+4)
    s = s - [cyl(px, py, -1, 8, 2.1) for px, py in SC[3*i:3*i+3]]
    sx, sy = math.copysign(1, x), math.copysign(1, y); a = math.degrees(math.atan2(sy, sx))
    s = s - Location((x, y, 0), (0, 0, a)) * (Location((0, 0, F-2.4), (0, 90, 0)) * Cylinder(1.5, C+20, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    A.add(f"cone_{i+1}", s, "throat" if sx > 0 else "belly", "printed", pn="cone_"+("a" if sx*sy > 0 else "b"), fill=0.22, note="ASA or PETG, 4 walls, 12 % infill, no supports; polish the slope or line it with PTFE tape")
    A.unit("contact", f"contact_{i+1}", cyl(x, y, F-4, F, RS-1.0) + cyl(x, y, -T-10, F-4, min(2.5, RS-2)), "gold")
    A.add(f"contact_holder_{i+1}", cyl(x, y, -T-6, 4.8, RS+3.6) - cyl(x, y, -T-12, 6, min(2.6, RS-1.9)), "petg", "printed", pn="contact_holder", rot=(0, 0, 0), note="PETG, solid")
    for j, (px, py) in enumerate(SC[3*i:3*i+3]): A.add(f"cone_screw_{i}{j}", bolt(px, py, -T, 3, 10, down=False, head_h=1.8, head_d=5.6), "steel", "fastener")
    for j, (px, py) in enumerate(SC[3*i:3*i+3]): A.add(f"cone_insert_{i}{j}", insert(px, py, .2, 5.7, 4.2, 3), "brass", "fastener")

# --- visual tag on the tongue. The pattern is for looks: print the real tag from the AprilTag project
tg = Q["tag"]; tx = XF+Q["tongue"]/2-2; n = 8; c = tg/(n+2)
A.add("tag_plate", box(tx, 0, .05, tg, tg, 1.0, 3), "logo", "printed", note="ASA white with black pattern, matt; print the real tag36h11 pattern")
pat = [0b11111111, 0b10010101, 0b10110001, 0b11001011, 0b10011101, 0b10101001, 0b11000111, 0b11111111]
cells = [Location((tx-tg/2+c*(r+1.5), -tg/2+c*(q+1.5), 1.06)) * Box(c*.999, c*.999, .4, align=(Align.CENTER, Align.CENTER, Align.MIN)) for r in range(n) for q in range(n) if pat[r] >> q & 1]
A.add("tag_pattern", Compound(children=cells), "chip", mass=1, free=True)
# --- swallow between the cones, status lights on the tail
gap = 2*(FY-rb)-8; Lg = min(gap/0.67, .95*XF-4, 235)
A.add("logo_inlay", [f for f in logo_prism(Lg, .05, 1.0, cx=.1*XF-4-Lg/2)], "logo", "printed", note="ASA white, glued; or white paint")
for s_ in (1, -1):
    A.unit("lights", f"status_light_{s_}", Location((-XF-EXT*.42, s_*(WY-EXT*.22), .05)) * Box(EXT*.55, 7, 5, align=(Align.CENTER, Align.CENTER, Align.MIN)), "light_green")
# --- frame, controller, feet
xb = [FB[0][0], FB[2][0]]; prof = []
for sy in (1, -1): prof.append(Location(((xb[0]+xb[1])/2, sy*yb, -T-20.1)) * Box(xb[0]-xb[1]+20, 20, 20, align=(Align.CENTER, Align.CENTER, Align.MIN)))
for x_ in xb: prof.append(Location((x_, 0, -T-20.1)) * Box(20, 2*yb-20.2, 20, align=(Align.CENTER, Align.CENTER, Align.MIN)))
hold = [cyl(x, y, -40, 0, RS+4) for x, y in feet] + [cyl(px, py, -T-4, 0, 3.4) for px, py in SC]
A.unit("frame", "frame", [q - hold - [cyl(px, py, -60, 0, 2.6) for px, py in FB] for q in prof] , "aluminium", group="frame")
for i, (px, py) in enumerate(FB):
    A.add(f"levelling_foot_{i+1}", cyl(px, py, -T-40, -T-32, 15) + cyl(px, py, -T-32, -T-20.2, 6), "rubber", mass=0, group="frame")
    A.add(f"deck_screw_{i+1}", bolt(px, py, 0, 5, 14, head_h=2.8, head_d=9), "steel", "fastener")
cw = min(2*yb-24, 110); A.unit("fan", "fan", box(fx0, 0, -T-(10 if fan == 40 else 25), fan, fan, 9.9 if fan == 40 else 24.9, 3) - cyl(fx0, 0, -T-30, 0, fan*.46) - [cyl(px, py, -T-30, 0, 1.7) for px, py in FH] + cyl(fx0, 0, -T-(9 if fan == 40 else 20), -T-2, fan*.2), "petg")
for i, (px, py) in enumerate(FH): A.add(f"fan_screw_{i+1}", bolt(px, py, 0, 3, T+(10 if fan == 40 else 25)-.5, head_h=1.8, head_d=5.6), "steel", "fastener")
bl = min(cw*1.2, .9*XF, fx0-fan/2-6+XF-13); A.add("controller_box", box(fx0-fan/2-6-bl/2, 0, -T-32, bl, cw, 27, 5), "petg", mass=0.01)

def docking():
    """Lower the web model of each drone into the cones, centred and shifted by the capture radius; smallest gap to the cones."""
    import trimesh
    out = []
    for d in Q["drones"]:
        fn = os.path.join(HW, d+".glb")
        if not os.path.exists(fn): out.append(f"Docking {d[-5:]}: model not found"); continue
        g = trimesh.load(fn).to_geometry(); pts = np.vstack([g.vertices, trimesh.sample.sample_surface(g, 60000, seed=1)[0]])*1000
        X = np.stack([pts[:, 2], pts[:, 0], pts[:, 1]], 1); X[:, 2] -= X[:, 2].min()      # feet at zero
        leg = np.zeros(len(X), bool)
        for x, y in feet: leg |= (np.hypot(X[:, 0]-x, X[:, 1]-y) < Q["dome"]+6)
        B = X[~leg]; res = {}
        for r in (0, 0.5, 0.9):
            worst = 1e9
            for a in range(0, 360, 30):
                e = r*(C-RS); dx, dy = e*math.cos(math.radians(a)), e*math.sin(math.radians(a)); zz = B[:, 2]+F+e*tan
                for x, y in feet:
                    rr = np.hypot(B[:, 0]+dx-x, B[:, 1]+dy-y); q = rr < rb
                    if q.any(): worst = min(worst, float((zz[q]-np.where(rr[q] > C, TOPZ+1.2, F+np.maximum(rr[q]-RS, 0)*tan)).min()))
                worst = min(worst, float((zz-6).min()))
            res[r] = worst
        good = min(res.values()) > 1
        out.append(f"Docking {d[-5:]}: smallest gap body to nest {res[0]:.0f} mm centred, {res[.5]:.0f} mm at half capture, {res[.9]:.0f} mm at 90 % capture: {'OK' if good else 'COLLIDES'}")
    return out

if __name__ == "__main__":
    A.info["capture_mm"] = C-RS; A.info["feet"] = [FX, FY]
    dk = docking(); A.log += [f"Capture radius (foot centre may miss by): {C-RS:.0f} mm. Slope {SLOPE:.0f} deg: slides when friction is below {tan:.2f}"]+dk
    if "dock" in sys.argv: print("\n".join(A.log)); sys.exit()
    A.VIEWS = [v for v in Assembly.VIEWS if v[0] in ("three_quarter", "top", "below", "side")]
    A.main()
