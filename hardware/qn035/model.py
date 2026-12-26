"""QN035 Micro. A short, tall head that leans forward: a camera deep under a brow, a smoked hood over the electronics, a line of light where head and back meet.
The back falls to a wedge that carries the strobe. Four stiff carbon tubes in one clamp; pods that grow out of the arms; legs that come off.
python qn035/model.py quick | check | web | all | draft      FINISH=dark for the night-blue finish"""
import os, sys
os.environ.setdefault("FINISH", "light"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "common"), HERE]
import oro, math, numpy as np
from oro import MATERIALS
from solids import *
from meshasm import MeshAssembly
D = "2026-12-24"; MATERIALS["smoke"] = ((.030, .026, .046), 0.0, .10, MATERIALS["petg"][3]); GLASS = .76      # share of the picture that the hood keeps for itself: shapes are guessed, not read
MATERIALS["titanium"] = ((.50, .49, .47), .95, .35, 4.5)
A = MeshAssembly("QN035", "Micro", os.path.basename(HERE)); uni = lambda L: Man.batch_boolean(list(L), m3.OpType.Add)
A.buy("motor", "T-Motor F1404 KV2900", 4, 9.34, 16, "https://www.ligpower.com/product/f1404-kv3800-fpv-motor.html", "mass, size and thrust table from maker; price 16.90 USD for the KV3800", origin='China (unverified)')
A.buy("propeller", "HQProp T3.5x2x3, 2 CW + 2 CCW", 4, 1.7, 0.8, "https://www.hqprop.com", "estimate, not checked", origin='China (unverified)')
A.buy("aio", "MicoAir743v2-AIO-35A: ArduPilot autopilot (target MicoAir743v2, 4.6.0+) and 4 ESC in one board", 1, 10.0, 82, "https://micoair.com/flightcontroller_micoair743v2_aio_35a/", "specs from maker; price 87.99 USD at pyrodrone.com, "+D, origin='China (unverified)', alt="ARK FPV, USA (https://docs.px4.io/main/en/flight_controller/ark_fpv.html); 30.5 mm pattern, needs an ESC, does not fit this body")
A.buy("battery", "GNB 850 mAh 4S LiHV 15.2 V 60C, XT30, 73x32x18 mm", 1, 73.0, 22, "https://pyrodrone.com/products/gaoneng-gnb-850mah-4s-15-2v-60c-120c-xt30", "73 g +/- 2 g from shop, "+D, origin='China (unverified)')
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm", 1, 5.0, 25, "hardware/pluma (own design)", "target, board not built", origin="made by us")
A.buy("ant868", "868 MHz wire, 45 mm, with a loading coil at its foot and a 60 mm copper strip in the tail as its other half, U.FL lead", 1, 2.0, 5, "generic", "estimate; shorter than a quarter wave, so it loses some range: measure match with a VNA")
A.buy("ave", "Seeed XIAO ESP32S3 Sense with OV3660 camera (Ave and 2.4 GHz video)", 1, 6.0, 15, "https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html", "size from shop; mass is an estimate", note="plugs into two 7-pin sockets: this is the replaceable video module of the Micro", origin='China (unverified)', alt="own board; the chip maker is also Chinese")
A.buy("antwifi", "2.4 GHz video antenna, U.FL lead", 1, 1.0, 3, "generic", "estimate")
A.buy("gnss", "Flywoo GOKU GM10 Mini V3 GNSS with compass", 1, 4.1, 20, "https://www.flywoo.net/products/goku-gm10-mini-v3-gps-w-compass", "18x18x4.8 mm, 4.1 g and price from maker, 2026-12-26", origin="China (unverified)", alt="u-blox MAX-M10S on our own carrier, Switzerland (https://www.u-blox.com)")
A.buy("flow", "MicoAir MTF-02P optical flow and 6 m lidar", 1, 1.6, 20.5, "https://www.rotorama.com/product/micoair-mtf-02p", "21.6x16x6.5 mm, 1.5 g and price from shop, 2026-12-24", origin="China (unverified)", alt="ARK Flow, USA (https://arkelectron.com)")
A.buy("landing", "Infrared landing sensor looking down: PixArt PAJ7025R3 (up to 16 points, 141 degrees) on our board of 12x12 mm, SPI to Ave", 1, 1.0, 14, "https://www.epsglobal.com/products/semiconductors/sensing-and-haptics/multi-object-tracking/paj7025r3", "field of view from the seller; mass, size and price are targets, no full data sheet found", origin="China (unverified)", alt="OV9281 camera board with an 850 nm filter; it needs a stronger computer")
A.buy("rid", "Dronetag BS direct remote ID", 1, 2.0, 85, "https://newbeedrone.com/products/dronetag-bs", "1 g without antennas, from shop", origin="Czechia (unverified)", alt="already non-Chinese")
A.buy("rc", "ELRS 2.4 GHz receiver for the safety pilot", 1, 1.0, 14, "https://www.expresslrs.org", "estimate; works with ArduPilot over CRSF")
A.buy("led", "White 0.5 W light under the eye, green strobe in the tail, red and green side lights, violet line", 1, 2.0, 6, "generic", "estimate")
A.buy("charge", "Charge board: four foot wires, ideal diode, cell balancer, foot ID resistor (for the Nest)", 1, 3, 10, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("wiring", "Wires, XT30, 220 uF 35 V capacitor, strap", 1, 11.0, 6, "generic", "estimate")
A.buy("tube", "Pultruded carbon tube 8x6 mm, high modulus (100 GPa along the tube), 71 mm. A common one of 60 GPa also passes, with less room", 4, 2.4, 3, "generic", "mass from volume; ask for the modulus in writing", origin="to choose")
A.buy("glue", "Epoxy, clear UV lacquer, silicone, thread lock", 1, 1.0, 4, "generic", "estimate")
# ---------------------------------------------------------------- sizes. The hull is drawn around its own zero and moved forward by BX at the end: mass on the centre of the motors
MX, MY, ZM, FX, FY, ZF, RP, W, BX = 50., 70., 6., 50., 62., -33., 44.45, .65, 8.
MOT = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]
prt = lambda name, m, mat, pn, g, un, rot=(0, 0, 0), fill=1.0, note="": A.add(name, m, mat, "printed", pn=pn, rot=rot, fill=fill, note=note, group=g, unit=un)
fast = lambda name, m, mass, g, un, mat="steel": A.add(name, m, mat, "fastener", mass=mass, group=g, unit=un)
extr = lambda pts: Man.extrude(poly(pts), 200).rotate((90, 0, 0)).translate((0, 100, 0))            # outline seen from the side
# ---------------------------------------------------------------- hull: x, top and its half width, shoulder, waist, floor. One shoulder line from the brow to the point of the tail
row = lambda x, zt, wt, zs, ws, zw, ww, zf, wf: (x, sym([(0, zt), (wt, zt-1.2), (ws, zs), (ww, zw), (wf, zf+.8), (0, zf)]))
RW = [row(-101, 18.4, 1.2, 16.2, 3.0, 13.5, 3.2, 11.0, 1.6), row(-79, 27.5, 6.5, 23.0, 11.6, 7.5, 12.0, -1.5, 6.5), row(-59, 34, 11.3, 29.6, 18.6, 3.5, 18.9, -9.5, 12), row(-44, 34.8, 12.2, 30.3, 19.2, 3.5, 19.7, -12.6, 16), row(-20, 35, 12.5, 30.5, 19.4, 3.5, 20.2, -12.6, 16.5), row(2, 36, 12.5, 31, 19.6, 3.5, 20.4, -12.6, 16.5),
      row(20, 45, 12, 34, 20, 5, 20.8, -13.0, 15), row(38, 45.5, 11.5, 34, 19.8, 5, 20.4, -14, 13.5), row(72, 33, 8, 26, 13.5, 6, 14.5, -13, 9)]
out, inn = shell(RW, W, 4, (W, W)); lean = lambda d: extr([(120, 70), (69.5-d, 70), (69.5-d, 36), (66-d, 25.5+d), (56-d, 21.5+d), (47-d, -20), (120, -20)])
out = out-lean(0); inn = inn-lean(W); skin = out-inn
seam = lambda x: extr([(x-26, -30), (300, -30), (300, 80), (x+18, 80), (x+4, 24), (x-10, 6)]); up = box(0, 0, 2.0, 400, 200, 200); front = seam(4.); band = front-seam(5.6)
crest = Man.extrude(poly([(80, 10.5), (30, 6.5), (0, 4), (0, -4), (30, -6.5), (80, -10.5)]), 90); mask_ = extr([(42, -30), (80, -30), (80, 80), (59, 80), (54, 27), (44, 8), (30, 2), (30, -30)])
hood = (skin ^ front ^ up)-crest-mask_-band; dark = ((skin ^ front)-hood-band) ^ (mask_+crest+box(0, 0, -100, 400, 200, 102))
YC, ZC = 0., 10.; pk = lambda e: Man.extrude(poly([(-12.5-e, 3), (-9.5-e, 19+e), (9.5+e, 19+e), (12.5+e, 3), (8+e, -5-e), (-8-e, -5-e)]), 60).rotate((90, 0, 90)).translate((44.5-e, 0, 0)); tun = ((pk(.9)-pk(0)) ^ out)-axx(30, 80, YC, ZC, 5.2)
back = skin-front; gills = uni([box(x, s*14, 7.5+i*.6, 2.3, 20, 13) for i, x in enumerate((-61, -65, -69, -73, -77)) for s in (1, -1)]); inlet = uni([box(x, s*7.5, -20, 2.3, 11, 14) for x in (27.5, 31.2, 34.9, 38.6, 42.3) for s in (1, -1)]+[box(x, s*6, -20, 2.3, 9, 14) for x in (13.2, 16.9) for s in (1, -1)]); drain = uni([cyl(x, 0, -30, 0, 1.2) for x in (-58, 40)])
# ---------------------------------------------------------------- arms: root in the hull, tube, sleeve and neck as one line
ROOT = {1: np.array([1., 15., -3.4]), -1: np.array([-23., 15., -3.4])}; ZS = -3.5
o8 = lambda a_, b_: np.array([(a_, .4*b_), (.4*a_, b_), (-.4*a_, b_), (-a_, .4*b_), (-a_, -.4*b_), (-.4*a_, -b_), (.4*a_, -b_), (a_, -.4*b_)])[::-1]
SC = [(7, 9), (7, -9), (-30.5, 9), (-30.5, -9), (-11, 15.2), (-11, -15.2)]; BS = [(22, 9), (22, -9), (-47, 9), (-47, -9)]        # screws of the clamp, screws of the shells
Z1 = ZM-14.0; TIP = np.array([MX, MY, ZM-7.4]); sec = lambda c, h, e=0: np.array([(.5, .06), (.28, .42), (-.05, .5), (-.34, .30), (-.5, .04), (-.5, -.04), (-.34, -.30), (-.05, -.5), (.28, -.42), (.5, -.06)])*[c-2*e, h-2*e]
LP = [(np.array([MX, MY, ZM-1.0]), 20.5, 20.5), (np.array([MX, MY, ZM-7]), 18.5, 17.5), (np.array([MX, MY-.4, ZM-14.5]), 17.0, 14.4), (np.array([MX, FY+3.2, ZF+13]), 11.5, 8.4), (np.array([FX, FY, ZF+3.2]), 7.6, 7.4)]
q_ = lambda e: loft_v(np.array([c+np.array([a_, b_, 0]) for c, l, h in LP for a_, b_ in sec(l, h, e)]), 10); body = q_(0)+cyl(MX, MY, ZM-3, ZM, 9.6, 10.2); P45 = [(MX+4.5*math.cos(t), MY+4.5*math.sin(t)) for t in np.radians((45, 135, 225, 315))]
tubes, socks, KIT = [], [], {}
for k, (sx, sy) in enumerate(QUAD):
    r = ROOT[sx].copy(); T = lambda m: mir(m, sx < 0, sy < 0).translate((-BX, 0, 0)); r[0] = (r[0]+BX)*sx; u = (TIP-r)/np.linalg.norm(TIP-r); L = float(np.linalg.norm(TIP-r)); g = f"arm{k}"; i = MOT.index((sx*MX, sy*MY))+1; h = ("front" if sx > 0 else "rear")+"_"+("a" if sx*sy > 0 else "b"); a = r-u*9; KIT[sx] = dict(L=L, u=u)
    t = rod(a, TIP-u*6.5, 4.0)-rod(a-u, TIP+u, 3.0); full = rod(a-u*.2, TIP-u*6.3, 4.05); tubes.append(T(full)); socks.append(T(rod(a, r+u*3.5, 5.0)))
    A.unit("tube", f"arm_tube_{i}", T(t), "carbon", group=g, unit="arms")
    P_ = [(r+u*2, 9.0, 6.4), (r+u*17, 6.1, 5.6), (r+u*(L-20), 5.3, 5.1), (r+u*(L-11), 6.3, 5.7), (r+u*(L-4.5), 7.6, 6.1)]                      # one line from the hull to the pod: the colour changes, the shape does not
    line_ = lambda A_, d=0: sweep([p for p, _, _ in A_], [o8(p_-d, q-d) for _, p_, q in A_]); sl = line_(P_[:3])-line_([(P_[0][0]-u*.1, *P_[0][1:]), P_[1], (P_[2][0]+u*.1, *P_[2][1:])], .45)
    prt(f"arm_sleeve_{i}", (T(sl)-out)-T(full), "shell", "arm_sleeve_"+h, g, "arms", (0, 0, 0), 1, "ASA, one line of 0.45 mm: carries no load")
    neck = line_(P_[2:]); hollow = q_(.9) ^ box(MX, MY, Z1-1, 60, 60, ZM-3-Z1+1); pod = ((body ^ box(MX, MY, Z1, 90, 90, 60))-hollow)+(neck ^ box(MX, MY, Z1, 200, 200, 60))
    heads = uni([cyl(x, y, Z1-1, ZM-3, 2.15)+cyl(x, y, ZM-4, ZM+1, 1.1) for x, y in P45]); tab = np.array([MX+8.2, MY-.4, Z1+2.6]); tapp = axx(MX, MX+20, tab[1], tab[2], .85)
    pod = pod-full-heads-cyl(MX, MY, ZM-3.5, ZM+1, 2.4)-cyl(MX-6.0, MY+2.5, ZM-3.5, ZM+1, 1.6)-axx(MX, MX+20, tab[1], tab[2], 1.15)-axx(MX+7.6, MX+20, tab[1], tab[2], 2.0)
    if sx > 0:
        w = pod ^ box(MX, MY+9.5, ZM-9.5, 13, 8, 3.2)
        if not w.is_empty(): pod = pod-w; A.add("side_light_"+("left" if sy > 0 else "right"), T(w), "light_red" if sy > 0 else "light_green", mass=0, group=g, unit="lights")
    prt(f"pod_{i}", T(pod), "pa_cf", "pod_"+h, g, "arms", (180, 0, 0), 1, "PA6-CF, solid, 1.0 mm walls; the tube is glued 14 mm deep")
    sp = ((q_(1.1)-q_(2.1)) ^ box(MX, MY, Z1-2, 60, 60, 7))-rod(a, TIP, 6.6)-heads-tapp; sp = sp+(((q_(.3)-q_(2.1)) ^ box(MX, MY, Z1-2, 60, 60, 1.95))-heads); sp = max(sp.decompose(), key=lambda q: q.volume()) if len(sp.decompose()) > 1 else sp
    leg = ((body-(q_(.8) ^ box(MX, 0, ZF+7, 90, 300, 60))) ^ box(MX, 0, ZF-5, 90, 300, Z1-ZF+4.95))+(sp ^ box(MX, 0, Z1-2, 90, 300, 7))+((axx(MX+4.4, MX+7.6, tab[1], tab[2], 2.2)-tapp) ^ q_(1.1))
    prt(f"leg_{i}", T(leg-cyl(FX, FY, ZF-1, ZF+8, .8)), "graphite", "leg_"+h, g, "legs", (0, 0, 0), 1, "ASA, 0.8 mm wall, closed foot"); fast(f"leg_screw_{i}", T(axx(MX+4.8, MX+7.6, tab[1], tab[2], .84)+axx(MX+7.6, MX+8.6, tab[1], tab[2], 1.8)), .09, g, "legs", "titanium")
    A.add(f"foot_contact_{i}", T(ball(FX, FY, ZF+2.7, 2.7) ^ box(FX, FY, ZF-3, 20, 20, 6.1)), "gold", "fastener", mass=.3, group=g, unit="legs"); fast(f"motor_screws_{i}", T(uni([cyl(x, y, ZM-3, ZM+1.8, .98)+cyl(x, y, ZM-4.3, ZM-3, 1.8) for x, y in P45])), 4*.09, f"rotor{i-1}", "arms", "titanium")
TB, SO = uni(tubes), uni(socks)
# ---------------------------------------------------------------- core and clamp: the four tubes lie between them, six screws
lift = [box2(14.5, 0, 5, 16).offset(1.5, m3.JoinType.Round), box2(-11, 0, 15, 20).offset(1.5, m3.JoinType.Round), box2(-38.8, 0, 6, 20).offset(2, m3.JoinType.Round), box2(-52, 0, 2.5, 18).offset(1.5, m3.JoinType.Round)]; pl = plate([(24, 13), (24, -13), (13, -15.5), (-57, -15.5), (-57, 15.5), (13, 15.5)], -1.7, 1.7, 2, lift)+box(29, 12.2, -1.7, 15, 3.0, 1.7)+box(29, -12.2, -1.7, 15, 3.0, 1.7)
core = pl+(SO ^ box(0, 0, ZS, 300, 300, 5.5))+uni([cyl(x, y, ZS, 0, 2.5) for x, y in SC])+uni([cyl(x, y, -5, 0, 2.4) for x, y in BS])
core = core-TB-uni([cyl(x, y, -9, 3, .82) for x, y in SC+BS]); clamp = ((SO ^ box(0, 0, -8.7, 300, 300, 5.1))+uni([cyl(x, y, -8.7, ZS-.1, 2.7) for x, y in SC])+plate([(10, 9), (10, -9), (-8, -17), (-14, -17), (-33.5, -9), (-33.5, 9), (-14, 17), (-8, 17)], -8.7, 1.0, 1.5, [box2(-11, 0, 13, 17).offset(3, m3.JoinType.Round), box2(4, 0, 4, 11).offset(1, m3.JoinType.Round), box2(-27.5, 0, 4, 11).offset(1, m3.JoinType.Round)]))-TB-uni([cyl(x, y, -10, 0, 1.1)+cyl(x, y, -10, -7.4, 1.95) for x, y in SC])
prt("core", core ^ inn, "pa_cf", "core", "core", "frame", (180, 0, 0), 1, "PA6-CF, solid, 4 walls"); prt("clamp", clamp ^ inn, "pa_cf", "clamp", "core", "frame", (0, 0, 0), 1, "PA6-CF, solid: holds the four tubes")
fast("clamp_screws", [cyl(x, y, -7.4, .4, .81)+cyl(x, y, -8.6, -7.4, 1.8) for x, y in SC], 6*.14, "core", "frame", "titanium")
# ---------------------------------------------------------------- shells
boss = lambda P_: uni([cyl(x, y, -30, -5.05, 2.7) for x, y in P_]) ^ out; hole = lambda P_: uni([cyl(x, y, -30, 0, 1.1)+cyl(x, y, -30, -8.0, 2.0) for x, y in P_])
XT = -68.0; tpost = (cyl(XT, 0, .5, 9, 2.4)+cyl(XT, 0, 9, 60, 1.7) ^ out)-cyl(XT, 0, 0, 7.5, .82); mask = ((dark-pk(0))+tun+boss(BS[:2]))-hole(BS[:2])-inlet-drain; belly = ((back-up)+boss(BS[2:])+(cyl(XT, 0, -20, .45, 2.8) ^ out))-hole(BS[2:])-cyl(XT, 0, -20, 2, 1.1)-cyl(XT, 0, -20, -3.0, 2.0)-drain
strobe = skin ^ box(-101, 0, 0, 15, 40, 60); canopy = ((back ^ up)-gills-strobe)+tpost; rim = (inn-inn.translate((0, 0, 1.0))) ^ box(-60, 0, .4, 1, 1, 1)
prt("mask", mask, "graphite", "mask", "shell", "body", (0, 90, 0), 1, "ASA graphite, 0.65 mm wall: chin, eye tunnel, brow and crest in one"); prt("belly", belly, "graphite", "belly", "shell", "body", (0, 0, 0), 1, "ASA graphite, 0.65 mm wall"); prt("canopy", canopy, "shell", "canopy", "shell", "body", (180, 0, 0), 1, "ASA light grey, 0.65 mm wall; one screw, for the battery")
for s in (1, -1): prt("hood_"+("left" if s > 0 else "right"), hood ^ box(0, s*100, -50, 400, 200, 200), "smoke", "hood_"+("left" if s > 0 else "right"), "shell", "body", (s*90, 0, 0), 1, "smoked PETG, 0.65 mm; or polycarbonate sheet formed over this part")
prt("light_line", skin ^ band, "violet_light", "light_line", "shell", "lights", (0, 90, 0), 1, "PETG clear or violet, over a violet LED strip; glued on mask and hood"); A.add("strobe", strobe, "light_green", group="shell", unit="lights")
fast("shell_screws", [cyl(x, y, -8.0, -.6, .81)+cyl(x, y, -9.3, -8.0, 1.8) for x, y in BS]+[cyl(XT, 0, -3.0, 5.0, .81)+cyl(XT, 0, -4.3, -3.0, 1.8)], 5*.14, "shell", "body", "titanium")
A.trim(["canopy", "belly", "mask", "light_line", "hood_"], ["arm_tube_", "arm_sleeve_"])
SK = TB+uni([rod(p.m.bounding_box()[:3], p.m.bounding_box()[3:], .1) for p in []]) if 0 else TB
for n in ("belly", "mask", "light_line", "canopy"): p = A.get(n); p.m = p.m-SK
A.trim(["arm_sleeve_"], ["core", "clamp"])
# ---------------------------------------------------------------- motors, propellers
b0, bl0, sh0 = [from_cad(q) for q in oro.motor(0, 0, 0, 17.9, 12.0, 1.5, 6, mount=(9, 2))]; q = from_cad(oro.prop(0, 0, 12.1, 88.9, 50.8, 3, 9, 5, cw=-1, chord=10.5, rot=0, bore=1.5), .04).simplify(.03); t = cyl(0, 0, 0, 40, 100)-cyl(0, 0, -1, 41, RP-7); PR = {False: (q-t, q ^ t), True: ((q-t).mirror((0, 1, 0)), (q ^ t).mirror((0, 1, 0)))}
for i, (x, y) in enumerate(MOT):
    at = (x-BX, y, ZM); g = f"rotor{i}"; un, pu = f"motor_{i+1}", f"propeller_{i+1}"; r = (0, 0, [15, 40, 85, 60][i]); q, t = PR[i < 2]; A.disc(x, y, ZM+14.6, RP, 6)
    A.unit("motor", un+"_base", b0.translate(at)-A.get(f"motor_screws_{i+1}").m, "motor", group=g, unit=un); A.add(un+"_bell", bl0.translate(at), "motor", mass=0, group=g, unit=un); A.add(un+"_shaft", sh0.translate(at), "steel", mass=0, group=g, unit=un); A.add(un+"_ring", (cyl(0, 0, 3.2, 4.0, 9.35)-cyl(0, 0, 3, 5, 8.6)).translate(at), "violet_light", mass=.05, group=g, unit=un)
    A.unit("propeller", pu, q.rotate(r).translate(at), "blade", group=g, unit=pu); A.add(f"proptip_{i+1}", t.rotate(r).translate(at), "throat", mass=0, group=g, unit=pu)
# ---------------------------------------------------------------- boards, with what one sees of them through the hood
def brd(key, name, x, y, z, lx, ly, un, chips=(), plugs=(), th=1.0, r=1.0):
    """Board with chips (dx, dy, lx, ly, h) and light plugs"""
    A.unit(key, name, box(x, y, z, lx, ly, th, r), "pcb", group=name, unit=un)
    if chips: A.add(name+"_chips", uni([box(x+a, y+b, z+th+.01, c, d, h) for a, b, c, d, h in chips]), "chip", mass=0, group=name, unit=un)
    if plugs: A.add(name+"_plugs", uni([box(x+a, y+b, z+th+.01, c, d, h) for a, b, c, d, h in plugs]), "petg_light", mass=0, group=name, unit=un)
brd("aio", "autopilot", -4, 0, 2.9, 36, 36, "autopilot", [(-3, 0, 9, 9, 1.4), (5, 6, 4, 4, 1)]+[(a, b, 5, 4, 1.2) for a in (-13, 12) for b in (-12, -4, 4, 12)], [(15.5, 0, 3.5, 11, 3.6), (0, 16, 9, 3, 3.6), (0, -16, 9, 3, 3.6)], 1.4, 3)
brd("pluma", "pluma", -39, 0, 2.9, 30, 30, "radio", [(-4, 0, 16, 16, 3), (8, 7, 6, 6, 1)], [(11.5, -6, 4, 9, 3.6)], 1.1, 3)
TR = 1.0; pads = lambda x0, s: [(x0+a*s, b*s) for a in (12.75, -12.75) for b in (1, -1) for s in (s,)]
fast("board_mounts", [cyl(x+a, b, .02, 2.88, 2.0) for x in (-4, -39) for a in (12.75, -12.75) for b in (12.75, -12.75)], 8*.07, "core", "frame", "rubber")
A.unit("battery", "battery", box(-20, 0, 11.6, 73, 32, 18, 5), "battery", unit="battery"); A.add("battery_label", (box(-20, 0, 11.6, 34, 32.3, 18.15, 5)-box(-20, 0, 11.6, 73, 32, 18, 5)) ^ box(-20, 0, 12.5, 100, 60, 40), "code", mass=0, group="battery", unit="battery"); A.add("battery_strap", (box(-44, 0, 9.75, 9, 33.4, 20.6, 3)-box(-44, 0, 10.45, 40, 32.35, 19.2)) ^ inn, "rubber", mass=0, group="battery", unit="battery")
tray = plate([(15, 11), (15, -11), (-55, -14), (-55, 14)], 10.5, .8, 2, [box2(-4, 0, 28, 14).offset(2, m3.JoinType.Round), box2(-39, 0, 23, 19).offset(2, m3.JoinType.Round)])+uni([box(x, s*9, .02, 1.2, 4, 10.6) for x in (15.3, -23, -55.3) for s in (1, -1)]); prt("battery_tray", tray-A.get("battery_strap").m-A.get("autopilot_plugs").m-box(-4, 0, 2, 36.6, 36.6, 5), "petg", "battery_tray", "core", "frame", (180, 0, 0), 1, "PETG, 0.8 mm; glued on the core")
xr, posts = 26.0, [(35.4, 11.2), (35.4, -11.2), (17.6, 12.2), (17.6, -12.2)]; ring = lambda z, lx, ly, wx, wy: box(xr, 0, z, lx, ly, .9, 2)-box(xr, 0, z-1, wx, wy, 3, 2)
rack = uni([box(x, y, 0, 1.4, 1.5, 33.8) for x, y in posts])+ring(7.4, 20.4, 26, 9, 12)+ring(14.6, 20.4, 26, 10, 16)+ring(22.5, 20.4, 26, 8, 20)+ring(32.9, 20.4, 26, 14, 14); prt("board_rack", (rack ^ inn)-A.get("battery").m-box(37.4, 0, 5.3, 7, 9.6, 9.8), "petg", "board_rack", "core", "frame", (0, 0, 0), 1, "PETG black, 0.9 mm: one sees it through the hood, so print it clean")
brd("charge", "charge", xr, 0, 15.55, 14, 24, "charge", [(-2, 5, 5, 5, 1.2), (3, -4, 3, 6, 1)], [(-3, -8, 5, 5, 2.6)], 1.0); brd("rid", "remote_id", xr, 0, 23.45, 13, 25, "remote_id", [(0, 3, 9, 11, 2)], [(0, -8.5, 7, 5, 3)], 1.0)
brd("gnss", "gnss", xr+2, 0, 33.85, 18, 18, "gnss", [], [(-7.4, 0, 2.6, 7, 2.2)], 1.0, 2); A.add("gnss_patch", box(xr+3, 0, 34.9, 13, 13, 3.7, .6), "belly", mass=0, group="gnss", unit="gnss"); A.add("gnss_pin", cyl(xr+3, 0, 38.6, 39.0, 1.2), "gold", mass=0, group="gnss", unit="gnss")
# looks down: optical flow with lidar, and the infrared sensor that sees the beacon of the Nest
FXL, LXS = -58.0, 6.2; A.unit("flow", "flow", box(FXL, 0, -9.3, 16, 21.6, 6.5, 1), "chip", group="flow", unit="flow"); A.unit("landing", "landing_sensor", box(LXS, 0, -9.75, 12, 12, 1.0, 1), "pcb", group="landing", unit="landing"); A.add("landing_lens", box(LXS, 0, -11.4, 5, 5, 1.6, .8), "lens", mass=0, group="landing", unit="landing")
p = A.get("belly"); sk_ = lambda d, z: box(FXL, 0, z, 16.6+d, 22.2+d, 7.4, 1.5); p.m = ((p.m-sk_(0, -9.5))+(sk_(1.3, -10.1)-sk_(0, -9.5)-inn))-box(FXL, 0, -20, 9, 15.5, 11.5, 2)-A.get("flow").m; p = A.get("mask"); p.m = p.m-(box(LXS, 0, -20, 7, 7, 8.7, 1))
brd("rc", "rc", xr+1, 0, 8.35, 11, 14, "pilot_link", [(0, 2, 5, 5, 1)], (), .8)
A.unit("ave", "ave", box(41, 0, .6, 1.4, 17.5, 21), "pcb", group="eye", unit="ave"); A.add("ave_cover", box(39.6, 0, 9.2-6.0, 1.3, 12, 1.5)+box(39.5, 0, 14.9, 1.5, 11, 5), "aluminium", mass=0, group="eye", unit="ave"); A.add("camera_body", box(37.4, 0, ZC-4.2, 5.6, 8.4, 8.4), "chip", mass=0, group="eye", unit="camera")
A.add("camera_barrel", axx(41.8, 50.2, YC, ZC, 5.0)-axx(48.6, 51, YC, ZC, 3.7), "alu_black", mass=0, group="eye", unit="camera"); A.add("camera_lens", ball(44.5, YC, ZC, 6.2) ^ axx(47, 60, YC, ZC, 3.65), "lens", mass=0, group="eye", unit="camera"); A.add("camera_rim", axx(50.22, 50.9, YC, ZC, 5.0)-axx(50, 55, YC, ZC, 4.3), "aluminium", mass=0, group="eye", unit="camera")
A.unit("led", "front_light", (box(52, 0, -10.6, 18, 13, 3.0, .8) ^ out)-inn, "light", group="lamp", unit="lights"); A.trim(["mask"], ["front_light"])
wire = lambda p, r: uni([rod(a, b, r) for a, b in zip(p, p[1:])]+[ball(*q, r) for q in p[1:-1]])
A.unit("wiring", "leads", uni([wire([(17.9, s*4, 18), (20.5, s*14.2, 12), (19, s*14.4, 6.5), (13.0, s*17.0, 5.0)], .9) for s in (1, -1)]+[wire([(18, 1.6, 37), (15.9, 10, 33), (15.6, 14.2, 14), (13.4, 14.2, 6.5)], .7)]), "rubber", group="core", unit="wiring"); A.trim(["leads"], ["battery", "autopilot", "board_rack", "charge", "remote_id", "gnss", "battery_tray"])
# ---------------------------------------------------------------- fins with the antennas
sc = lambda c, h: np.array([(.5, .06), (.30, .40), (.05, .5), (-.30, .32), (-.5, .05), (-.5, -.05), (-.30, -.32), (.05, -.5), (.30, -.40), (.5, -.06)])*[c, h]
for s in (1, -1):
    n = "left" if s > 0 else "right"; F = [(np.array([-60., s*12.5, 26.]), 25, 4.2), (np.array([-75., s*17.0, 43.]), 15, 3.2), (np.array([-85., s*20.0, 55.]), 7.5, 2.4)]; c0, c1, c2 = [q for q, _, _ in F]; w = lambda r: rod(c0+(c1-c0)*.35, c1, r)+rod(c1, c1+(c2-c1)*.9, r); f = loft_v(np.array([c+np.array([a_, b_, 0]) for c, l, h in F for a_, b_ in sc(l, h)]), 10)
    prt("fin_"+n, f-out-w(.8), "shell", "fin_"+n, "fin"+n, "fins", (90, 0, 0), .7, "ASA, never carbon filled: it holds an antenna"); A.unit("ant868" if s > 0 else "antwifi", "antenna_"+("flock" if s > 0 else "video"), w(.7)-out, "rubber", group="fin"+n, unit="antenna_"+("flock" if s > 0 else "video"))
# ---------------------------------------------------------------- code, bird, marking plate
cb = A.get("canopy").m; side = lambda s: box(0, s*25, 0, 200, 20, 60)
for s in (1, -1): n = "left" if s > 0 else "right"; A.decal("code_"+n, cb, on_side(text("QN035", 9.5), -21 if s > 0 else -38, 15.5, s, 0) ^ side(s), (0, s, 0)); A.decal("number_"+n, cb, on_side(text("07", 9.5), -44 if s > 0 else -15, 15.5, s, 0) ^ side(s), (0, s, 0))      # code first, then number, from both sides
A.decal("bird", A.get("mask").m, (bird(6) ^ box(0, 0, -10, 50, 50, 40)).translate((52, 0, 45)), (0, 0, 1), "shell")
from build123d import Location
ZP = float((belly ^ box(-31, 0, -30, 1, 1, 30)).bounding_box()[2]); ML = Location((-31, 0, ZP-.02), (180, 0, 90))
class _P:
    buy = lambda s, *a, **k: A.buy(*a, **k)
    def unit(s, key, name, shape, mat, **k): A.unit(key, name, from_cad(shape), mat, group="mark", unit="body")
    def add(s, name, shape, mat, **k): A.add(name, from_cad(shape), mat, mass=0, group="mark", unit="body")
oro.marking(_P(), ML, 28, 18, "QN035"); p = A.get("belly"); p.m = (p.m+(box(-31, 0, ZP+.02, 21, 31, 1.2, 1.5) ^ out))-from_cad(oro.plate_recess(ML, 28, 18, .6))
A.trim(["belly", "mask", "light_line"], ["clamp"]); A.clean()
for p in A.parts: p.m = p.m.translate((BX, 0, 0))
A.TUBES = [("arm_tube", 8, 6, 71)]
A.DRAG = dict(body=("canopy", "belly", "mask", "hood_", "light_line", "strobe"), arms=("arm_sleeve", "arm_tube", "pod_"), motors=("motor_1", "motor_2", "motor_3", "motor_4"), legs=("leg_",), tail=("fin_",))
def look(fn):
    """Half-transparent hood: the same pictures with and without it, mixed"""
    from PIL import Image
    keep = A.parts; files = fn(); a = [Image.open(f).copy() for f in files]; A.parts = [p for p in keep if not p.name.startswith("hood_")]; fn(); A.parts = keep
    for f, q in zip(files, a): b = Image.open(f); Image.blend(b.convert(q.mode), q, GLASS).save(f)
def shots(views=None, **k): A.render(views, **k); return [os.path.join(A.dir, "render", k.get("prefix", "")+v[0]+".png") for v in views or A.VIEWS]
def panel(): A.panel(); return [os.path.join(A.dir, "web", f"QN035_{n}.png") for n in ("photo", "side")]
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "draft": look(lambda: shots([("q1", 33, 14, 1.0), ("q2", 147, 28, 1), ("q3", 90, 3, 1), ("q4", 38, -32, 1.0)], size=(900, 570), spp=2, prefix="draft_"))
    else:
        A.check(); print("\n".join(A.log[-60:])) if mode == "quick" else None
        A.write_bom(); A.save() if mode == "quick" else None
        if mode != "quick":
            print("nodes", A.glb()); A.save(); wt = A.info["mass_total"]; bb = np.array([p.m.bounding_box() for p in A.parts if not (p.group or "").startswith("rotor")]); lo_, hi_ = bb.min(0), bb.max(0); PX, PY = 2*(MX+RP), 2*(MY+RP)
            A.drawing(dict(top=[("h", -PY/2, PY/2, -MX-RP-16, f"{PY:.0f} over propellers"), ("v", -MX, MX, -MY-RP-14, f"{2*MX:.0f}"), ("h", -MY, MY, -MX-RP-40, f"{2*MY:.0f} between motors"), ("v", lo_[0], hi_[3], PY/2+12, f"{hi_[3]-lo_[0]:.0f}")],
                           front=[("h", lo_[1], hi_[4], lo_[2]-14, f"{hi_[4]-lo_[1]:.0f} without propellers"), ("v", lo_[2], hi_[5], PY/2+8, f"{hi_[5]-lo_[2]:.0f}")], side=[("h", -FX, FX, lo_[2]-14, f"{2*FX:.0f} between feet (across {2*FY:.0f})")]),
                      "QN035 Micro", (f"Sizes in mm. Mass {wt:.0f} g, calculated from the design files.", "Four 3.5 inch propellers. Battery 4S, 0.85 Ah, 12.9 Wh. Feet for Nest S."))
            if mode in ("all", "web"): look(panel)
            if mode == "all": look(shots)
        print("total", A.total_mass(), A.info["cost_eur"])
