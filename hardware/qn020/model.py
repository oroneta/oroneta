"""QN020 Nano. The smallest brother of the Micro, for indoors: a faceted head with one deep eye under a brow, smoked glass over the boards, a line of light where the head ends,
a back that falls to a wedge tail with a strobe and two small fins. Four open rings of one thin skin: a round bore, a twelve-sided lip that leans outwards and turns down at its edge.
The turned edge keeps the ring round and hides the antennas. The propellers are open from above. A light net under each one; NET=0 leaves it out.
python qn020/model.py quick | check | web | all | draft      FINISH=dark for the night-blue finish"""
import os, sys
os.environ.setdefault("FINISH", "light"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "common"), HERE]
import oro, math, numpy as np
from oro import MATERIALS
from solids import *
from meshasm import MeshAssembly
D = "2026-12-26"; MATERIALS["smoke"] = ((.030, .026, .046), 0.0, .10, 1.27); GLASS = .74; NET = os.environ.get("NET", "1") == "1"      # GLASS: share of the picture that the hood keeps for itself
MATERIALS["titanium"] = ((.50, .49, .47), .95, .35, 4.5); CN = "China (unverified)"
A = MeshAssembly("QN020", "Nano", os.path.basename(HERE)); uni = lambda L: Man.batch_boolean(list(L), m3.OpType.Add); hp = lambda P: Man.hull_points(np.asarray(P, float))
A.buy("motor", "BETAFPV LAVA 1104 7200KV", 4, 5.3, 13, "https://betafpv.com/collections/1102-1104-motors/products/lava-series-1104-brushless-motors", "mass, 9 mm bolt circle and 230 g maximum thrust with a 2.2 in propeller at 12 V, from maker", origin=CN)
A.buy("propeller", "Gemfan D51 ducted 5-blade, 51 mm, 1.5 mm shaft, 2 CW + 2 CCW", 4, 0.9, 0.7, "https://www.gfprops.com", "estimate, not checked", origin=CN)
A.buy("aio", "MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board", 1, 10.0, 82, "https://micoair.com/flightcontroller_micoair743v2_aio_35a/", "specs from maker; price 87.99 USD at pyrodrone.com, 2026-12-24", origin=CN)
A.buy("battery", "GNB 850 mAh 3S LiHV 11.4 V 60C (GNB8503S60AHV), XT30, 73x24x18 mm", 1, 56.0, 13, "https://www.hobbyrc.co.uk/gnb-850mah-3s-60c-lihv-battery-xt30", "size, mass (56 g, 1 %) and price (10.95 GBP) from shop, in stock on 2026-12-26; the capacity is not measured", origin=CN)
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm", 1, 5.0, 25, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz quarter-wave wire, 82 mm, laid under the lip of the left front ring, U.FL lead", 1, 2.0, 4, "generic", "estimate; the wire is bent round the ring, so it loses some range: measure match with a VNA")
A.buy("ave", "Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video)", 1, 6.0, 15, "https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html", "size from shop; mass is an estimate", note="replaceable: plugs into two 7-pin sockets", origin=CN)
A.buy("antwifi", "2.4 GHz video antenna, wire of 31 mm under the lip of the right front ring, U.FL lead", 1, 0.8, 3, "generic", "estimate")
A.buy("flow", "MicoAir MTF-02P optical flow and 6 m lidar", 1, 1.6, 20.5, "https://www.rotorama.com/product/micoair-mtf-02p", "21.6x16x6.5 mm, 1.5 g and price from shop, 2026-12-24", origin=CN, alt="ARK Flow, USA (https://arkelectron.com)")
A.buy("landing", "Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave", 1, 1.0, 14, "https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3", "field of view from the seller; mass, size and price are targets, no full data sheet found", origin=CN, alt="OV9281 camera board with an 850 nm filter; it needs a stronger computer")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("led", "White 0.5 W light under the eye, green strobe in the tail, violet line", 1, 1.2, 5, "generic", "estimate")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 2, 8, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, XT30, 220 uF 25 V capacitor, strap", 1, 8.0, 5, "generic", "estimate"); A.buy("glue", "Epoxy, clear UV lacquer, silicone, thread lock", 1, 1.0, 4, "generic", "estimate")
# ---------------------------------------------------------------- sizes: motors, free bore, propeller, propeller plane, ground, wall of the body and of the ring, lean of the lips
MX, MY, RI, RP, ZP, ZF, WALL, WR, LEAN = 29.9, 42.7, 26.7, 25.5, 8.6, -15.0, .55, .6, .03; FX, FY = MX, MY+RI-.9; MOT = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; ZL, LA = 12.8, 4.0      # ZL: where the lip begins. LA: its width and height
prt = lambda name, m, mat, pn, g, un, rot=(0, 0, 0), note="": A.add(name, m, mat, "printed", pn=pn, rot=rot, note=note, group=g, unit=un); fast = lambda name, m, mass, g, un, mat="titanium": A.add(name, m, mat, "fastener", mass=mass, group=g, unit=un)
# ---------------------------------------------------------------- body: x, roof z and half width, shoulder z y, waist z y, floor z y
ST = [(66, 21.5, 5.6, 15.0, 10.2, 3, 10.6, -7.0, 6.0), (47, 31.4, 8.6, 25.4, 12.8, 3, 13.2, -9.4, 8.4), (32, 34.3, 11.4, 29.5, 14.6, 3, 14.4, -9.6, 9.8), (-47, 27.5, 11.3, 23.0, 14.6, 3, 14.2, -9.6, 9.8), (-66, 13.0, 2.6, 11.0, 4.4, 6, 4.4, 2.0, 2.6)]
def sec(q, d=0.): x, zt, yt, zs, ys, zw, yw, zf, yf = q; return [(x, s*y, z) for s in (1, -1) for y, z in ((yt-d*.45, zt-d), (ys-d*1.05, zs-d*.35), (yw-d, zw), (yf-d*.6, zf+d))]
def loft(S, d=0.): return uni([hp(sec(a, d)+sec(b, d)) for a, b in zip(S, S[1:])])
def sq(ap, z): r = ap*math.sqrt(2); return [(r, 0, z), (-r, 0, z), (0, r, z), (0, -r, z)]
core_ = lambda d: hp(sq(19.2-d, -6.4+d)+sq(20.4-d, 1.5)+sq(20.4-d, 5.5)+sq(15.4-d, 11.9-d))                    # diamond in the middle for autopilot and radio, corners between the rings
XF = lambda z: 47.0+(z+9.6)*.27                                                                                  # front plane: the brow stands over the chin
slant = lambda d: hp([(XF(z)-d, y, z) for z in (-20, 39) for y in (-40, 40)]+[(-100, y, z) for z in (-20, 39) for y in (-40, 40)])
def win(d=0., back=45.6):
    """the deep eye: six sides, wide at the front"""
    f = [(9.6, 5), (7.4, 17.6), (-7.4, 17.6), (-9.6, 5), (-6.8, -2.2), (6.8, -2.2)]; b = [(6.4, 6), (5.4, 12.4), (-5.4, 12.4), (-6.4, 6), (-5.2, 1.2), (5.2, 1.2)]; g = lambda P: [(y*(1+d/8.), 7+(z-7)*(1+d/8.)) for y, z in P]
    return hp([(XF(z)+(0 if d else .3), y, z) for y, z in g(f)]+[(back-d, y, z) for y, z in g(b)])
out = (loft(ST) ^ slant(0))+core_(0); in_ = lambda d: (loft(ST, d) ^ slant(d) ^ box(0, 0, -50, 131, 200, 200))+core_(d); inn = in_(WALL); wide = loft(ST, -.2)+core_(-.2); up = box(0, 0, .6, 300, 300, 80)
cut = lambda x, k: hp([(x+k*(z-10)+q, y, z) for z in (-30, 60) for y in (-60, 60) for q in (0, 120)])          # everything in front of a leaning plane
skin = (out-inn)-win(); tun = (win(.9)-win()) ^ out; led = box(47, 0, -6.2, 7, 11.5, 2.4, .5) ^ out; headp, frontp = cut(6.0, .22), cut(37.5, .30); band = headp-cut(7.5, .22); mask = (skin ^ frontp)+tun-led; back = skin-frontp
line = back ^ band ^ up ^ (loft(ST)-core_(0)); hood = (back ^ headp ^ up)-line-core_(0); rest = back-line-hood; tail = cut(-61.0, -.25); strobe = rest-tail; rest = rest ^ tail
slots = uni([box(x, 0, 13.4, 1.5, 60, 9.0) for x in (-49.5, -46.3, -43.1, -39.9)])                              # air goes in below, under the ESC, and out behind the battery
inlet = uni([box(x, 0, -20, 2.2, 15, 14, 1) for x in (6.4, 10.2, 14.0, 17.8)]+[box(s*5.6, t*14.5, -20, 1.8, 8.5, 15.5, .8) for s in (1, -1) for t in (1, -1)]); outlet = uni([box(x, 0, -20, 2.0, l, 24, .9) for x, l in ((-49.6, 13), (-52.8, 11))])
# ---------------------------------------------------------------- rings: round bore up to the propeller, then the lip; its edge turns down by 2 mm and makes a channel for the antennas
lathe = lambda P, n: Man.revolve(CS([np.array(P, float)]), n); lean_ = lambda m, sy: m.warp_batch(lambda v: np.column_stack([v[:, 0], v[:, 1], v[:, 2]-np.clip((v[:, 2]-9.5)/3, 0, 1)*LEAN*sy*v[:, 1]]))
def ring(sx, sy):
    q = np.radians(np.linspace(0, 90, 7)); R, w, n = RI, WR, 12; c = 1/math.cos(math.pi/n); gon = lambda r: CS([np.array([(r*math.cos(2*math.pi*(i+.5)/n), r*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])])
    duct = lathe([(R, -3.2), (R+w, -3.2), (R+w, ZL+.2), (R, ZL+.2)], 96); inside = lathe([(0, ZL-2), (R, ZL-2)]+[(R+LA*(1-math.cos(t)), ZL+LA*math.sin(t)) for t in q]+[(0, ZL+LA)], 96)
    outside = lathe([(0, ZL-1.6), (R+w, ZL-1.6), (R+w+.25, ZL)]+[((R+w+LA*(1-math.cos(t)))*(1+(c-1)*math.sin(t)), ZL+LA*math.sin(t)-w*(1-math.cos(t))) for t in q[1:]]+[(0, ZL+LA-w)], n*8)
    hem = Man.extrude(gon(R+LA+1)-gon(R+LA+1-1.1*c), 2.0).translate((0, 0, ZL+LA-w-1.9)); return lean_(duct+((outside-inside) ^ Man.extrude(gon(R+LA+1), 40).translate((0, 0, -10)))+hem, sy).translate((sx*MX, sy*MY, 0)) ^ box(sx*50.04, 0, -50, 100, 300, 100)
edge_ = lambda d: Man.extrude(poly([(-90, -40), (90, -40), (90, 8+d), (62, 4.2+d), (38, -3.2+d), (21, -3.2+d), (0, 1.5+d), (-21, -3.2+d), (-38, -3.2+d), (-62, 4.2+d), (-90, 8+d)]), 200).rotate((90, 0, 0)).translate((0, 100, 0))
bores = uni([cyl(x, y, -40, 40, RI) for x, y in MOT]); half = lambda s: box(0, s*100, -50, 300, 200, 100); wall_ = uni([cyl(x, y, -40, 40, RI+WR+.03) for x, y in MOT]); R_ = (uni([ring(*q) for q in QUAD])+(uni([box(0, s*MY, -3.2, 5.6, 1.0, 17.0) for s in (1, -1)])-bores))-edge_(0)
legs = []
for sx, sy in QUAD:                                                                                              # the heel: outside it begins under the violet edge; a tongue goes up inside the bore and is glued there
    q = lambda dx, y, z: (sx*MX+dx, sy*y, z); o = hp([q(-7, MY+RI+.05, .5), q(7, MY+RI+.05, .5), q(-7, MY+RI+WR+.1, .5), q(7, MY+RI+WR+.1, .5), q(-2.4, FY-1.5, ZF+1.4), q(2.4, FY-1.5, ZF+1.4), q(-2.4, FY+1.5, ZF+1.4), q(2.4, FY+1.5, ZF+1.4)])-cyl(sx*MX, sy*MY, -4.2, 40, RI)-box(0, 0, -1.6, 300, 300, 40)
    legs.append(o+((cyl(sx*MX, sy*MY, -4.6, 3.0, RI-.03)-cyl(sx*MX, sy*MY, -5, 4, RI-.75)) ^ box(sx*MX, sy*(MY+30), -5, 11, 20, 20)))
LEG = uni(legs); low = edge_(1.5); edge = ((R_ ^ low)-wide)-LEG; rings = (R_-low)-wide-LEG
# ---------------------------------------------------------------- frame: one printed piece. Deck under the boards, four arms, motor seats, two thin spokes from each motor to its ring, and a third point where the arm passes under the ring
ZD = -3.2; SX = [(18.03, 0), (-18.03, 0), (0, 18.03), (0, -18.03)]; HX = 35.5
fr = Man.extrude(CS.square((33, 33), True).offset(1.5, m3.JoinType.Round).rotate(45)-circ(0, 0, 14), 1.4).translate((0, 0, ZD-1.4)); L = [fr]+[cyl(x, y, -5.7, ZD, 2.4) for x, y in SX]+[box((HX+20)/2, 0, ZD-1.4, HX-20, 5, 1.4), cyl(HX, 0, -8.6, ZD, 2.4)]; o6 = lambda a, b: np.array([(a, 0), (.55*a, b), (-.55*a, b), (-a, 0), (-.55*a, -b), (.55*a, -b)])
seg_ = lambda x, y, r0, r1, z0, z1, ang, w: (cyl(x, y, z0, z1, r1)-cyl(x, y, z0-1, z1+1, r0)) ^ box(r1, 0, z0-1, 8, w, z1-z0+2).rotate((0, 0, math.degrees(ang))).translate((x, y, 0))
for sx, sy in QUAD:
    c = np.array([sx*MX, sy*MY, -2.3]); r = np.array([sx*11.5, sy*13.0, -4.3]); L += [sweep([r, r+(c-r)*.5, c], [o6(4.0, 1.4), o6(3.1, 1.6), o6(3.6, 1.4)]), cyl(*c[:2], -3.6, -.42, 6.6)]; g = math.atan2(sy, 0)
    for da in (-1.05, 1.05): q = c+np.array([26.1*math.cos(g+da), 26.1*math.sin(g+da), 3.4]); L += [sweep([c, c+(q-c)*.5, q], [o6(2.0, 1.4), o6(1.4, 1.1), o6(1.5, 1.2)]), seg_(*c[:2], RI-.9, RI-.03, -.4, 2.4, g+da, 4.0)]
    L.append(seg_(*c[:2], RI+WR+.03, RI+WR+1.0, -4.4, 2.0, math.atan2(r[1]-c[1], r[0]-c[0]), 5.0))
P45 = [(4.5*math.cos(t), 4.5*math.sin(t)) for t in np.radians((0, 90, 180, 270))]
frame_ = uni(L)-uni([cyl(x+a, y+b, -6, 2, 1.1)+cyl(x+a, y+b, -6, -2.4, 2.0) for x, y in MOT for a, b in P45])-uni([cyl(x, y, -9, 2, 2.2) for x, y in MOT])-uni([cyl(x, y, -9, 0, .82) for x, y in SX+[(HX, 0)]])-uni([cyl(x, y, -.41, 9, 9) for x, y in MOT])
prt("frame", frame_, "pa_cf", "frame", "frame", "arms", (0, 0, 0), "PA6-CF, solid, 4 walls; supports under arms and spokes")
fast("motor_screws", uni([cyl(x+a, y+b, -2.4, 1.4, .98)+cyl(x+a, y+b, -3.5, -2.4, 1.8) for x, y in MOT for a, b in P45]), 16*.08, "frame", "arms")
for s in (1, -1):
    n = "left" if s > 0 else "right"; prt("rings_"+n, rings ^ half(s), "shell", "rings_"+n, "rings", "rings", (180, 0, 0), "ASA, two lines of 0.3 mm, printed on its lip; never carbon filled: it holds an antenna"); prt("ring_edge_"+n, edge ^ half(s), "throat", "ring_edge_"+n, "rings", "rings", (180, 0, 0), "ASA violet, second colour of the ring: load both files together, or paint it")
for k, (sx, sy) in enumerate(QUAD):
    i = MOT.index((sx*MX, sy*MY))+1; h = "a" if sx*sy > 0 else "b"; prt(f"heel_{i}", (legs[k]-cyl(sx*FX, sy*FY, ZF-1, ZF+8, .8))-frame_, "graphite", "heel_"+h, "rings", "legs", (0, 0, 0), "ASA, solid; its tongue is glued inside the ring")
    A.add(f"foot_contact_{i}", ball(sx*FX, sy*FY, ZF+2.2, 2.2) ^ box(sx*FX, sy*FY, ZF-1, 20, 20, 2.38), "gold", "fastener", mass=.3, group="rings", unit="legs")
# ---------------------------------------------------------------- shells. Belly, frame and rings are glued to one piece; the back comes off for the battery (one screw), the head for the boards (one screw)
XT, FL_ = -57.0, -9.6; tab = ((in_(WALL+.1)-in_(WALL+.9)) ^ box(0, 0, .4, 300, 300, 3.6))+((in_(WALL)-in_(WALL+.9)) ^ box(0, 0, -2.4, 300, 300, 3.0)); tabs = tab ^ uni([box(x, s*14, -5, 9, 5, 12) for x in (17, -31) for s in (1, -1)])
post = (cyl(XT, 0, 1.0, 9, 2.4)+cyl(XT, 0, 9, 60, 1.7) ^ out)-cyl(XT, 0, 0, 7.5, .82); boss = cyl(XT, 0, -20, .95, 2.6) ^ out; hx = cyl(HX, 0, -20, 0, 1.1)+cyl(HX, 0, -20, -8.9, 1.95); pad = (cyl(HX, 0, -20, -8.65, 2.8) ^ out)
fw = box(-35.4, 0, -20, 19, 12.5, 14, 2); lw = box(27, 0, -20, 7, 7, 12.4, 1)
belly = ((rest-up)+boss+tabs)-fw-lw-inlet-outlet-cyl(XT, 0, -20, 2, 1.1)-cyl(XT, 0, -20, -1.9, 1.95); mask = (mask+(pad ^ frontp))-hx; canopy = ((rest ^ up)-slots)+post
prt("belly", belly-frame_, "graphite", "belly", "shell", "body", (0, 0, 0), "ASA graphite, 0.55 mm wall"); prt("mask", mask-frame_, "graphite", "mask", "shell", "body", (0, 90, 0), "ASA graphite, 0.55 mm wall: chin, eye tunnel and brow in one"); prt("canopy", canopy, "shell", "canopy", "shell", "body", (180, 0, 0), "ASA light grey, 0.55 mm wall; one screw, for the battery")
for s in (1, -1): n = "left" if s > 0 else "right"; prt("hood_"+n, hood ^ box(0, s*100, -50, 400, 200, 200), "smoke", "hood_"+n, "shell", "body", (s*90, 0, 0), "smoked PETG, 0.55 mm; or polycarbonate sheet formed over this part")
prt("light_line", line, "violet_light", "light_line", "shell", "lights", (0, 90, 0), "PETG clear or violet, over a violet LED strip; glued on the hood"); A.add("strobe", strobe, "light_green", mass=strobe.volume()/1000*1.2, group="shell", unit="lights"); A.unit("led", "front_light", led, "light", group="lamp", unit="lights")
fast("shell_screws", [cyl(XT, 0, -1.9, 6.0, .81)+cyl(XT, 0, -3.1, -1.9, 1.8), cyl(HX, 0, -8.9, -4.0, .81)+cyl(HX, 0, -10.0, -8.9, 1.8)], 2*.13, "shell", "body"); A.trim(["mask", "belly"], ["front_light"])
for s in (1, -1): n = "left" if s > 0 else "right"; prt("fin_"+n, hp([(-44, s*7.2, 25.6), (-56, s*5.4, 18.6), (-44, s*8.6, 24.8), (-56, s*6.6, 17.8), (-57.5, s*11.2, 35), (-61.5, s*11.0, 33.6), (-57.5, s*11.9, 34.8), (-61.5, s*11.7, 33.4)])-out, "shell", "fin_"+n, "shell", "fins", (90, 0, 0), "ASA or TPU; glued on the canopy, holds nothing")
# ---------------------------------------------------------------- motors and propellers
b0, bl0, sh0 = [from_cad(q) for q in oro.motor(0, 0, 0, 14.2, 9.0, 1.5, 4.5, mount=(9, 2), base_d=12.4)]; PR = {c: from_cad(oro.prop(0, 0, 0, 51, 35, 5, 8, 3.4, cw=c, chord=8.0, rot=0, bore=1.5), .03) for c in (1, -1)}; t = cyl(0, 0, -10, 20, 60)-cyl(0, 0, -11, 21, RP-4.5); SCR = A.get("motor_screws").m
for i, (x, y) in enumerate(MOT):
    at, g, un, pu = (x, y, -.4), f"rotor{i}", f"motor_{i+1}", f"propeller_{i+1}"; q = PR[-1 if i < 2 else 1].rotate((0, 0, 15*i)).translate((x, y, ZP)); T = t.translate((x, y, ZP)); A.disc(x, y, ZP+1.7, RP, 5)
    A.unit("motor", un+"_base", b0.translate(at)-SCR, "motor", group=g, unit=un); A.add(un+"_bell", bl0.translate(at), "motor", mass=0, group=g, unit=un); A.add(un+"_shaft", sh0.translate(at), "steel", mass=0, group=g, unit=un); A.add(un+"_ring", (cyl(0, 0, 2.6, 3.3, 7.4)-cyl(0, 0, 2, 4, 6.8)).translate(at), "violet_light", mass=.03, group=g, unit=un)
    A.unit("propeller", pu, q-T, "blade", group=g, unit=pu); A.add(f"proptip_{i+1}", q ^ T, "throat", mass=0, group=g, unit=pu)
if NET:                                                                                                          # lines of 0.4 mm under each propeller. Nothing stands over the propellers
    n0 = uni([cyl(0, 0, 2.7, 3.6, 15.2)-cyl(0, 0, 1.7, 4.7, 14.8)]+[box((7.6+RI-.05)/2, 0, 2.7, RI-.05-7.6, .4, .9).rotate((0, 0, a)) for a in range(22, 382, 45)])
    for i, (x, y) in enumerate(MOT): prt(f"net_{i+1}", n0.rotate((0, 0, 0 if y > 0 else 180)).translate((x, y, 0))-frame_, "graphite", "net", "rings", "rings", (0, 0, 0), "ASA or PETG, one line of 0.4 mm; glued in the ring, under the propeller")
# ---------------------------------------------------------------- boards: autopilot with its ESC side down, over the slots of the belly; radio over it
r45 = lambda m: m.rotate((0, 0, 45)); ZA, ZB = -1.6, 4.4; H4 = uni([cyl(x, y, -20, 20, 1.1) for x, y in SX])
def brd(key, name, m, un, chips=(), plugs=(), grp=None):
    A.unit(key, name, m, "pcb", group=grp or name, unit=un)
    if chips: A.add(name+"_chips", uni(chips), "chip", mass=0, group=grp or name, unit=un)
    if plugs: A.add(name+"_plugs", uni(plugs), "petg_light", mass=0, group=grp or name, unit=un)
brd("aio", "autopilot", r45(box(0, 0, ZA, 36, 36, 1.4, 3))-H4, "autopilot", [r45(box(0, 0, ZA+1.41, 9, 9, 1.4))]+[r45(box(a, b, ZA-1.21, 5, 4, 1.2)) for a in (-6, 6) for b in (-9, 9)], [r45(box(a, b, ZA+1.41, *l, 2.6)) for a, b, l in ((14.5, 0, (3.5, 11)), (-14.5, 0, (3.5, 11)))])
brd("pluma", "pluma", r45(box(0, 0, ZB, 30, 30, 1.0, 2))-H4, "radio", [r45(box(-3, 0, ZB+1.01, 16, 16, 3)), r45(box(9, 5, ZB+1.01, 6, 6, 1))], [r45(box(11.4, -7, ZB+1.01, 4, 8, 3.4))])
fast("board_mounts", [cyl(x, y, ZD+.02, ZA-.02, 2.1)-cyl(x, y, -9, 9, 1.05) for x, y in SX]+[cyl(x, y, ZA+1.42, ZB-.02, 2.1)-cyl(x, y, -9, 9, 1.05) for x, y in SX], 8*.05, "frame", "frame", "rubber")
# battery on a tilted tray that stands on the front and rear screws
BAT = lambda m: m.rotate((0, -5, 0)).translate((-8.5, 0, 19.9)); pk = lambda l, e: Man.extrude(CS.square((20, 14), True).offset(2+e, m3.JoinType.Round), l).translate((0, 0, -l/2)).rotate((0, 90, 0)).rotate((90, 0, 0)); A.unit("battery", "battery", BAT(pk(73, 0)), "battery", unit="battery"); A.add("battery_label", BAT((pk(34, .12)-pk(73, 0)) ^ box(0, 0, -7, 100, 60, 40)), "code", mass=0, group="battery", unit="battery")
A.add("battery_strap", BAT((box(9, 0, -10.75, 8, 25.8, 20.6, 3)-box(9, 0, -9.95, 40, 24.4, 18.98))) ^ inn, "rubber", mass=0, group="battery", unit="battery")
tray = BAT(plate([(35, 9), (35, -9), (-33, -9), (-33, 9)], -9.9, .8, 2, [box2(8, 0, 18, 9).offset(2, m3.JoinType.Round), box2(-23, 0, 13, 11).offset(1, m3.JoinType.Round)]))
prism = lambda x: hp([(x+a, b, ZB+1.02) for a in (-2.6, 2.6) for b in (-2.6, 2.6)]+[(x+a, b, 11.0 if x < 0 else 14.0) for a in (-2.6, 2.6) for b in (-2.6, 2.6)]); feet_ = uni([prism(x)-cyl(x, 0, ZB+2.0, 30, 2.0)-cyl(x, 0, 0, 30, 1.1) for x in (18.03, -18.03)])
tray = (tray+(feet_-BAT(box(0, 0, -9.1, 200, 60, 40))))-uni([cyl(x, 0, 0, 40, 2.0)-cyl(x, 0, 0, ZB+2.0, 3) for x in (18.03, -18.03)]); prt("battery_tray", tray-A.get("battery").m-A.get("battery_strap").m-A.get("pluma_chips").m-A.get("pluma_plugs").m, "petg", "battery_tray", "frame", "frame", (0, 5, 0), "PETG, 0.8 mm; held by the front and rear screws of the boards")
fast("board_screws", [cyl(x, y, -5.5, ZB+(2.0 if y == 0 else 1.02), .81)+cyl(x, y, ZB+(2.02 if y == 0 else 1.04), ZB+(3.1 if y == 0 else 2.1), 1.8) for x, y in SX], 4*.17, "frame", "frame")
A.unit("flow", "flow", box(-35.4, 0, -8.3, 21.6, 16, 6.5, 1), "chip", group="flow", unit="flow"); A.unit("landing", "landing_sensor", box(27, 0, -7.4, 12, 12, 1.0, 1), "pcb", group="landing", unit="landing"); A.add("landing_lens", box(27, 0, -9.7, 5, 5, 2.28, .8), "lens", mass=0, group="landing", unit="landing")
brd("charge", "charge", box(-46.6, 0, .9, 10, 14, 1.0), "charge", [box(-48, 3, 1.91, 4, 4, 1.2)]); brd("rc", "rc", box(-34.5, 0, -.6, 11, 14, .8), "pilot_link", [box(-34.5, 1, .21, 5, 5, 1.0)])
# eye
A.unit("ave", "ave", box(39.6, 0, -4.5, 1.4, 17.5, 21), "pcb", group="eye", unit="ave"); A.add("camera_body", box(42.4, 0, 2.8, 4.18, 8.4, 8.4), "chip", mass=0, group="eye", unit="camera"); A.add("camera_barrel", axx(44.5, 47.4, 0, 7, 4.6)-axx(46, 48, 0, 7, 3.5), "alu_black", mass=0, group="eye", unit="camera")
A.add("camera_lens", ball(42.0, 0, 7, 5.9) ^ axx(45, 49, 0, 7, 3.45), "lens", mass=0, group="eye", unit="camera"); A.add("camera_rim", axx(47.42, 48.0, 0, 7, 4.6)-axx(47, 50, 0, 7, 3.9), "aluminium", mass=0, group="eye", unit="camera"); A.trim(["mask"], ["camera_", "ave"])
wire = lambda p, r: uni([rod(a, b, r) for a, b in zip(p, p[1:])]+[ball(*q, r) for q in p[1:-1]])
A.unit("wiring", "leads", uni([wire([(28.4, s*4, 22), (32, s*9, 17), (28, s*10.5, 8), (15, s*13, .6)], .9) for s in (1, -1)])+axx(-6, 6, 0, 0, 4).rotate((0, 0, 90)).translate((33.6, 0, 9)), "rubber", group="wiring", unit="wiring"); A.trim(["leads"], ["battery", "autopilot", "frame", "belly", "mask", "hood_", "ave", "board_"])
# ---------------------------------------------------------------- antennas in the channel under the lips: nobody sees them from above or from the side
arc = lambda s, a0, a1, r: lean_(Man.revolve(CS.circle(r, 16).translate((29.0, 0)), 96, a1-a0).rotate((0, 0, a0)).translate((0, 0, 14.75)), s).translate((MX, s*MY, 0))-box(-50, 0, -50, 100.1, 300, 100)
for s, k, n, a0, a1, l0, l1 in ((1, "ant868", "flock", 0, 160, -66, 0), (-1, "antwifi", "video", -121, -60, -60, 66)): A.unit(k, "antenna_"+n, arc(s, a0, a1, .42), "rubber", group="rings", unit="antenna_"+n); A.add("antenna_lead_"+n, arc(s, l0, l1, .5)-wide, "rubber", mass=0, group="rings", unit="antenna_"+n)
# ---------------------------------------------------------------- code, bird, marking plate
cb = A.get("canopy").m; side = lambda s: box(0, s*14, 11, 200, 9, 40)
for s in (1, -1): n = "left" if s > 0 else "right"; A.decal("code_"+n, cb, on_side(text("QN020", 5.4), -14, 20.0, s, 0) ^ side(s), (0, s, 0)); A.decal("number_"+n, cb, on_side(text("07", 5.4), -29 if s > 0 else 1, 20.0, s, 0) ^ side(s), (0, s, 0))
A.decal("bird", A.get("mask").m, bird(5).translate((47, 0, 40)) ^ box(0, 0, 18, 200, 60, 40), (0, 0, 1), "shell")
from build123d import Location
class _P:
    buy = lambda s, *a, **k: A.buy(*a, **k)
    def unit(s, key, name, shape, mat, **k): A.unit(key, name, from_cad(shape), mat, group="mark", unit="body")
    def add(s, name, shape, mat, **k): A.add(name, from_cad(shape), mat, mass=0, group="mark", unit="body")
oro.marking(_P(), Location((-10, 0, FL_-.57), (180, 0, 0)), 27, 18, "QN020")
A.clean()
A.DRAG = dict(body=("canopy", "belly", "mask", "hood_", "light_line", "strobe"), arms=("rings_", "ring_edge", "frame", "net_"), motors=("motor_1", "motor_2", "motor_3", "motor_4"), legs=("heel_",), tail=("fin_",))
def look(fn):
    """Half-transparent hood: the same pictures with and without it, mixed"""
    from PIL import Image
    keep = A.parts; files = fn(); a = [Image.open(f).copy() for f in files]; A.parts = [p for p in keep if not p.name.startswith("hood_")]; fn(); A.parts = keep
    for f, q in zip(files, a): b = Image.open(f); Image.blend(b.convert(q.mode), q, GLASS).save(f)
def shots(views=None, **k): A.render(views, **k); return [os.path.join(A.dir, "render", k.get("prefix", "")+v[0]+".png") for v in views or A.VIEWS]
def panel(): A.panel(side=.90); return [os.path.join(A.dir, "web", f"QN020_{n}.png") for n in ("photo", "side")]
def foot_step():
    """the turned contact, as a solid for the lathe"""
    from build123d import Sphere, Cylinder, Box, Pos, Align, export_step
    s = Sphere(2.2) & Pos(0, 0, -2.2)*Box(9, 9, 2.38, align=(Align.CENTER, Align.CENTER, Align.MIN)); export_step(s+Pos(0, 0, .18)*Cylinder(.75, 6, align=(Align.CENTER, Align.CENTER, Align.MIN)), os.path.join(A.dir, "step", "foot_contact.step"))
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "draft": look(lambda: shots([("q1", 33, 20, 1.0), ("q2", 147, 32, 1), ("q3", 90, 4, 1), ("q4", 35, -32, 1.0)], size=(900, 570), spp=2, prefix="draft_"))
    else:
        A.check(); A.write_bom(); print("\n".join(A.log)+"\n"+A.result) if mode == "quick" else None
        if mode != "quick":
            print("nodes", A.glb()); A.save(); foot_step(); wt = A.info["mass_total"]; bb = np.array([p.m.bounding_box() for p in A.parts if not (p.group or "").startswith("rotor")]); lo_, hi_ = bb.min(0), bb.max(0)
            A.drawing(dict(top=[("h", lo_[1], hi_[4], lo_[0]-14, f"{hi_[4]-lo_[1]:.0f} over the rings"), ("v", -MX, MX, lo_[1]-14, f"{2*MX:.0f}"), ("h", -MY, MY, lo_[0]-38, f"{2*MY:.0f} between motors"), ("v", lo_[0], hi_[3], hi_[4]+12, f"{hi_[3]-lo_[0]:.0f}")],
                           front=[("h", lo_[1], hi_[4], lo_[2]-14, f"{hi_[4]-lo_[1]:.0f}"), ("v", lo_[2], hi_[5], hi_[4]+8, f"{hi_[5]-lo_[2]:.0f}")], side=[("h", -FX, FX, lo_[2]-14, f"{2*FX:.0f} between feet (across {2*FY:.0f})")]),
                      "QN020 Nano", (f"Sizes in mm. Mass {wt:.0f} g, calculated from the design files.", "Four 2 inch propellers in open rings. Battery 3S, 0.85 Ah, 9.7 Wh. Feet for Nest S."))
            if mode in ("all", "web"): look(panel)
            if mode == "all": look(shots)
        print("total", A.total_mass(), A.info["cost_eur"])
