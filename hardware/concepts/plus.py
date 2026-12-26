"""QN100 PLUS, second round: the big sister of the QN060. Low and wide: 18 cells lie in one flat layer whose outline follows the circles of the propellers.
One crisp shoulder line runs from the brow over the arms to the tail, with the line of light on it. The front arms grow out of that line, the rear arms are open
triangles of two struts, the legs are slanted carbon blades under the motors."""
from kit import *
MX, MY = 134., 180.; P = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; RP = 127.; ZM = 17.; FX, FY = 105.1, 130.; ZF = -68.
#      x     roof  spine edge   spine foot  wing edge above  shoulder    below         keel
ROW = [(192, 25.5, 17, 24.5,   25, 20.5,   28, 18.5,        31, 13,     28, 6,        18, 3),
       (160, 33.0, 23, 31.5,   33, 21.5,   36, 17.5,        40, 8.5,    34, -5,       24, -8.5),
       (112, 42.5, 29, 40.5,   41, 21.0,   45, 15.6,        52, 5.0,    45, -12.2,    38, -14.4),
       (62,  49.0, 32, 47.0,   47, 20.0,   73, 15.0,        80, 3.0,    73, -12.8,    65, -14.4),
       (18,  51.0, 33, 49.0,   49, 19.6,   107.5, 14.7,     116, 2.0,   107.5, -12.8, 99, -14.4),
       (-8,  51.0, 33, 49.0,   49, 19.4,   112, 14.4,       124, 1.6,   112, -12.6,   101, -14.4),
       (-32, 49.5, 32, 47.5,   48, 19.2,   107.5, 14.6,     116, 1.6,   107.5, -12.8, 99, -14.4),
       (-74, 44.0, 30, 42.0,   44, 18.8,   73, 14.9,        80, 2.0,    73, -12.8,    65, -14.4),
       (-116, 36.5, 26, 34.5,  37, 18.0,   40, 14.9,        47, 3.0,    41, -12.2,    34, -14.0),
       (-158, 27.0, 19, 25.5,  27, 16.0,   30, 13.0,        35, 4.0,    29, -8.0,     22, -9.5),
       (-192, 18.5, 11, 17.5,  15, 13.0,   18, 11.0,        21, 6.0,    17, 0.5,      9, 0.0)]
def build():
    A = Study(1, "plus", "clear and quick", "qn100/model.py"); B = A.bom; A.fasteners = 52.
    for k in ("computer", "ai"): B.pop(k)
    B["jetson"] = 28+49+5+43.; B["ave"] = 3.; B["front_camera"] = 8.; B["fan"] = 12.; B["cell"] *= 1.5; B["pack"] = 75.
    B["gnss"] = 45.          # ARK RTK GPS, USA: 16 g from its maker, and a two-band patch antenna of about 25 g (estimate)
    U = lambda key, name, m, mat, g="in", share=1.0, grp=None: A.unit(key, name, m, mat, g, share, grp)
    from scipy.interpolate import PchipInterpolator
    R = [(r[0], sym([(0, r[1]), (r[2], r[3]), (r[4], r[5]), (r[6], r[7]), (r[8], r[9]), (r[10], r[11]), (r[12], r[13]), (0, r[13])])) for r in ROW][::-1]
    out, inn = shell(R, 1.2, 7, (1.2, 1.2)); X_ = [r[0] for r in ROW][::-1]; f = lambda k: PchipInterpolator(X_, [r[k] for r in ROW][::-1]); W, ZE, RO = f(8), f(9), f(1)
    # ---- brow: roof runs forward, the face below falls back, so that the camera shows from three quarters
    fc = lambda d: Man.extrude(poly([(300, 19.6-d*.4), (189, 19.6-d*.4), (166-d, 9), (158-d, -30), (300, -30)]), 400).rotate((90, 0, 0)).translate((0, 200, 0))
    out = out-fc(0); inn = inn-fc(1.3); skin = out-inn
    xs = np.linspace(-200, 200, 81); lowr = lambda dz: loft_v(np.array([(x, y, z) for x in xs for y, z in ((-200, -80), (200, -80), (200, float(ZE(np.clip(x, -192, 192)))+dz), (-200, float(ZE(np.clip(x, -192, 192)))+dz))]), 4)
    low, lowl = lowr(-.9), lowr(.9)
    vis = Man.extrude(poly([(260, 70), (150, 70), (137, 36), (112, 25), (60, 17), (-96, 0), (60, -17), (112, -25), (137, -36), (150, -70), (260, -70)]), 200)
    slits = Man.batch_boolean([box(x, 0, -4.2, 4.0, 300, 8.4).rotate((0, 18, 0)).translate((0, 0, 0)) for x in ()] or [Man.batch_boolean([Man.extrude(poly([(x-6, 24), (x-2.8, 24), (x+2.2, 33), (x-1, 33)]), 300).rotate((90, 0, 0)).translate((0, 150, 0)) for x in xx], m3.OpType.Add) for xx in ((96, 103, 110), (-104, -111, -118, -125))], m3.OpType.Add)
    up_ = (skin-lowl); line = (skin ^ lowl)-low; bel = skin ^ low
    glass = (up_ ^ vis)-slits; canopy = up_-vis-slits; frontl = box(62, 0, -60, 212, 400, 120)
    A.add("canopy", canopy, "shell", None, "body"); A.add("glass", glass, "visor", None, "body"); A.add("light_line", line ^ frontl, "violet_light", None, "body"); A.add("belly", bel+(line-frontl), "graphite", None, "body")
    # ---- battery: 18 cells across, one layer, in the outline of the QN060's diamond
    XC = -6.; N_ = 0; CH = []
    for i, n in ((0, 3), (1, 3), (2, 2), (3, 2), (4, 1), (5, 1)):
        x = XC+(10.9+21.8*(i//2))*(1 if i % 2 else -1); CH += [(x, -70.3*n/2+70.3*k) for k in range(n)]
    for i, n in ((6, 2), (7, 2), (8, 1), (9, 1)): pass
    CH = [(XC+s*(10.9+21.8*c), -70.3*n/2+70.3*k) for c, n in enumerate((3, 2, 2, 1, 1)) for s in (1, -1) for k in range(n)]; assert len(CH) == 18
    for i, (x, y) in enumerate(CH): A.unit("cell", f"cell{i}", Man.cylinder(70.0, 10.8).rotate((-90, 0, 0)).translate((x, y+.15, 0)), "cells", "in", 1/18, "pack")
    # ---- two thin plates over and under the cells
    xo = np.linspace(-116, 103, 60); side = [(x, float(W(x))-15.5) for x in xo]; pl = poly([(x, y) for x, y in side]+[(x, -y) for x, y in side[::-1]]); hol = CS.batch_boolean([circ(XC+x, y, r) for x, y, r in ((0, 0, 15), (0, 38, 13), (0, -38, 13), (38, 0, 15), (-38, 0, 15), (74, 0, 13), (-74, 0, 13), (36, 34, 10), (36, -34, 10), (-36, 34, 10), (-36, -34, 10), (0, 72, 13), (0, -72, 13), (22, 54, 7), (22, -54, 7), (-22, 54, 7), (-22, -54, 7), (56, 18, 7), (56, -18, 7), (-56, 18, 7), (-56, -18, 7))], m3.OpType.Add)
    ZU, ZL = 11.1, -12.2; A.add("plate_top", Man.extrude(pl-hol, .8).translate((0, 0, ZU)) ^ inn, "carbon", None, "in", grp="frame"); A.add("plate_low", Man.extrude(pl-hol, 1.0).translate((0, 0, ZL)) ^ inn, "carbon", None, "in", grp="frame")
    # ---- arms: standing carbon blades in a cover with the same crisp edge as the body
    M = np.array([MX, MY]); rh = lambda w, h, e=0: np.array([(0, h/2-e), (w*.30-e*.6, h/2-e), (w/2-e*1.2, 0), (w*.30-e*.6, -h/2+e), (-w*.30+e*.6, -h/2+e), (-w/2+e*1.2, 0), (-w*.30+e*.6, h/2-e)])[::-1]
    def strut(root, z0, z1, w0, h0, w1, h1, inside, flare=1.0):
        """root: point on the body edge (first quadrant), z0 height there, z1 at the motor"""
        r = np.array(root, float); L = np.linalg.norm(M-r); u = (M-r)/L; at = lambda s, z: np.array([*(r+u*s), z]); S = [-15, -5, 7, 24, L*.5, L-24, L-6]; k = [0, .10, .24, .45, .72, .95, 1.]
        w = [w0*flare, w0*(.2+.8*flare), w0*.78, w0*.56, (w1+w0*.45)/2, w1, w1]; h = [h0, h0*.99, h0*.95, h0*.9, (h0*.86+h1)/2, h1, h1]; z = [z0+(z1-z0)*sm_(q) for q in k]
        Q = [at(s, zz) for s, zz in zip(S, z)]; o = sweep(Q, [rh(a, b) for a, b in zip(w, h)]); i = sweep(Q, [rh(a, b, .8) for a, b in zip(w, h)])
        ts = np.linspace(-inside, L+6, 40); zz = np.interp(ts, S, z); hh = np.interp(ts, S, h)*.5-1.5; hh = np.where(ts < -8, 10.9, np.minimum(hh, 10.9)); zz = np.where(ts < -8, -.05, zz); c = poly([(a, b+d) for a, b, d in zip(ts, zz, hh)]+[(a, b-d) for a, b, d in list(zip(ts, zz, hh))[::-1]])
        a = math.degrees(math.atan2(u[1], u[0])); T = lambda m: m.rotate((90, 0, 0)).rotate((0, 0, a)).translate((r[0], r[1], 0)); bl = lambda e, t: T(Man.extrude(c.offset(e, m3.JoinType.Miter) if e else c, t).translate((0, 0, -t/2)))
        rb = lambda: T(Man.extrude(poly([(-inside+.5, ZU), (-9, ZU), (-9, ZL+1), (-inside+.5, ZL+1)]), 13).translate((0, 0, -6.5)))-bl(.08, 4.1); return o, i, bl, rb
    sm_ = lambda t: t*t*(3-2*t); ZP = ZM-9.5
    front = [strut((91.5, 60), 4.6, ZP, 46, 21, 13.5, 15, 21, 1.25)]; rear = [strut((103., 51.), 5.0, ZP, 34, 19, 13, 14.5, 13.5, 1.0), strut((42., 100.), -.5, ZP, 34, 19, 13, 13.5, 14, 1.0)]
    pod = cyl(MX, MY, ZM-7, ZM, 19.8)+cyl(MX, MY, ZM-19, ZM-7, 15.0, 19.8)-cyl(MX, MY, ZM-5, ZM+1, 5)
    # ---- leg: a flat blade that holds the x axis and leans inwards to the foot
    q0, q1 = np.array([MX, MY-3, ZM-15.]), np.array([FX, FY, ZF]); d = np.array([0, q1[1]-q0[1], q1[2]-q0[2]]); Lq = np.linalg.norm(d); e2 = d/Lq; e3 = np.cross([1., 0, 0], e2); TL = np.column_stack([[1., 0, 0], e2, e3, [0, q0[1], q0[2]]])
    lp = poly([(MX-15, -9), (MX+14, -9), (MX+15, 5), (MX+3, 24), (FX+10, Lq-22), (FX+5.5, Lq-4.5), (FX-5.5, Lq-4.5), (FX-7, Lq-20), (MX-20, 20), (MX-17, 5)]); lp = lp.offset(-3, m3.JoinType.Round).offset(3, m3.JoinType.Round)
    leg = lambda e, t: Man.extrude(lp.offset(e, m3.JoinType.Miter) if e else lp, t).translate((0, 0, -t/2)).transform(TL)
    shoe = (cyl(FX, FY, ZF+1.2, ZF+11, 7.2, 5.6)+ball(FX, FY, ZF+11, 5.6))-leg(.08, 4.1)-ball(FX, FY, ZF, 6.4)
    for k, (sx, sy) in enumerate(QUAD):
        T = lambda m: mir(m, sx < 0, sy < 0); g = f"arm{k}"; ST = front if sx > 0 else rear; O_ = Man.batch_boolean([s[0] for s in ST], m3.OpType.Add); I_ = Man.batch_boolean([s[1] for s in ST], m3.OpType.Add); BL = Man.batch_boolean([s[2](0, 4.0) for s in ST], m3.OpType.Add); BH = Man.batch_boolean([s[2](.1, 4.2) for s in ST], m3.OpType.Add); near = cyl(MX, MY, -60, 60, 24)
        A.add("blade_"+g, T(BL-cyl(MX, MY, ZM-3, ZM+20, 60)), "carbon", None, "in", grp=g); A.add("legb_"+g, T(leg(0, 4.0)-BH), "carbon", None, "legs", grp=g)
        P_ = (pod+(O_ ^ near))-BH-leg(.08, 4.1)-cyl(MX, MY, ZM, ZM+30, 60); A.add("pod_"+g, T(P_), "graphite", None, "arms", .55, grp=g)
        A.add("cover_"+g, T(O_-I_-near-BH)-out, "shell", None, "arms", grp=g); A.add("root_"+g, T(Man.batch_boolean([s[3]() for s in ST], m3.OpType.Add)) ^ inn, "pa_cf", None, "in", .7, grp=g)
        A.add("shoe_"+g, T(shoe), "petg", None, "legs", grp=g); fx, fy = sx*FX, sy*FY; A.add(f"foot{k}", ball(fx, fy, ZF+1.4, 6.2) ^ box(fx, fy, ZF-12, 30, 30, 12), "gold", 3, "legs", grp=g)
    A.trim(["canopy", "belly", "light_line", "plate"], ["blade_", "root_"])
    # ---- motors, propellers with violet tips
    b, bl_, sh_ = [from_cad(q) for q in oro.motor(0, 0, 0, 37.3, 25, 5, 9, mount=(19, 3))]; PR = {}
    for cw in (1, -1): q = from_cad(oro.prop(0, 0, 25.2, 254, 127, 3, 20, 7.5, cw=cw, chord=27, rot=0), .06); t = cyl(0, 0, 0, 80, 200)-cyl(0, 0, -1, 81, RP-13); PR[cw > 0] = (q-t, q ^ t)
    for i, (x, y) in enumerate(P):
        cw = 1 if i < 2 else -1; at = (x, y, ZM); g = f"rotor{i}"; q, t = PR[cw > 0]; rot = (0, 0, ROT[i])
        U("motor", f"motor{i}", b.translate(at), "motor", "motors", 1/4, g); A.add(f"bell{i}", bl_.translate(at), "motor", 0, "motors", grp=g); A.add(f"shaft{i}", sh_.translate(at), "steel", 0, "motors", grp=g); A.add(f"ring{i}", (cyl(0, 0, 4.6, 6.0, 19.2)-cyl(0, 0, 4, 7, 17.6)).translate(at), "violet_light", .2, "motors", grp=g)
        U("propeller", f"prop{i}", q.rotate(rot).translate(at), "blade", "prop", 1/4, g); A.add(f"tip{i}", t.rotate(rot).translate(at), "throat", 0, "prop", grp=g); A.discs.append((x, y, ZM+29.5, RP))
    # ---- inside, on the upper plate: autopilot, Jetson with a fan behind its heat sink, ESC, radio
    Z = ZU+1.6
    U("jetson", "jetson", box(2, 0, Z, 91, 61, 19, 1), "pcb", grp="jet"); A.add("jetson_fins", Man.batch_boolean([box(4, i*3.4, Z+22, 58, 1.2, 12) for i in range(-5, 6)]+[box(4, 0, Z+19.2, 58, 38, 2.9)], m3.OpType.Add), "aluminium", 0, "in", grp="jet")
    U("fan", "fan", box(-50, 0, Z+.5, 8, 61, 30), "chip"); U("autopilot", "autopilot", box(76, 0, Z, 53.3, 39, 16.2, 2), "belly"); U("gnss", "gnss", box(63, 0, Z+17.5, 24, 34, 8, 1), "belly"); U("halt", "halt", box(89, 0, Z+17.5, 21, 30, 7, 1), "throat")
    U("esc", "esc", box(-79, 0, Z, 45, 45, 8, 1), "pcb"); U("power", "power", box(-79, 0, Z+9, 40, 36, 12, 1), "chip"); U("radio", "radio", box(-122, 0, Z, 36, 36, 6, 1), "pcb"); U("halt_switch", "switch", box(-122, 0, Z+7, 26, 33, 8, 1), "chip")
    U("video", "video", box(131, 0, 8.7, 45, 60, 12, 1), "aluminium"); U("speaker", "speaker", cyl(121, 0, -10.0, 8.5, 16.6), "chip"); U("charge", "charge", box(-156, 0, 7, 20, 32, 7, 1), "pcb"); U("ave", "ave", box(-154, 0, 15, 21, 17.8, 4), "pcb"); U("rid", "rid", box(-174, 0, 8, 13, 24, 4), "throat"); U("rc", "rc", box(-154, 0, 20, 18, 11, 2.4), "pcb"); U("flow", "flow", box(-157, 0, -6.9, 13, 24, 10), "chip")
    # ---- face: camera under the brow, thermal beside it, bar of white light
    YC, ZC, XF = -7.6, 6.0, 181.
    fr = Man.extrude(poly([(-25, 15), (-21, 18.7), (21, 18.7), (25, 15), (23, -4), (17, -8.2), (-17, -8.2), (-23, -4)]), 40).rotate((90, 0, 90)).translate((138, 0, 0)) ^ Man.extrude(poly([(100, 30), (178, 30), (178, 17), (171, -20), (100, -20)]), 200).rotate((90, 0, 0)).translate((0, 100, 0))
    fr = fr-(inn ^ box(0, 0, -50, 2*154.6, 300, 100)); hc = axx(100, 220, YC, ZC, 12.7); ht = axx(100, 220, 14.2, 9.5, 6.5)
    A.add("face_block", fr-hc-ht-box(172, 13.6, -4.6, 20, 13, 4.4)-axx(100, 158, YC, ZC, 14), "visor", None, "body", .4, grp="face"); A.trim(["canopy", "glass", "belly", "light_line"], ["face_block"])
    U("front_camera", "frontcam", box(158, YC, ZC-12, 4, 24, 24), "pcb", grp="face"); A.add("front_barrel", axx(160.2, XF, YC, ZC, 12.5)-axx(XF-5, XF+1, YC, ZC, 9.2, 11), "alu_black", 0, "in", grp="face"); A.add("front_ring", axx(XF+.02, XF+.9, YC, ZC, 12.5)-axx(XF-1, XF+2, YC, ZC, 11.2), "aluminium", 0, "in", grp="face"); A.add("front_glass", ball(XF-18, YC, ZC, 17.5) ^ axx(XF-6, XF+10, YC, ZC, 9.3), "lens", 0, "in", grp="face")
    U("thermal", "thermal", box(158, 14.2, .5, 4, 17, 17), "chip", grp="face"); A.add("thermal_barrel", axx(160.2, 178.6, 14.2, 9.5, 6.3)-axx(177, 180, 14.2, 9.5, 4.8), "alu_black", 0, "in", grp="face"); A.add("thermal_glass", axx(176.6, 177, 14.2, 9.5, 4.7), "lens", 0, "in", grp="face"); U("light", "light", box(171.6, 13.6, -4.4, 5, 12.6, 4, .8), "light", grp="face")
    A.trim(["canopy", "glass", "belly", "light_line"], ["front_", "thermal", "frontcam"])
    # ---- two 360 lenses
    def fish(name, x, z, up):
        T = lambda m: (m if up else m.rotate((180, 0, 0))).translate((x, 0, z)); hs = T(cyl(0, 0, -14, 3, 16.5, 12.6)-cyl(0, 0, -20, 4, 10.6)); U("fisheye", name, T(box(0, 0, -20, 24, 25, 1.6)), "pcb", "in", 1/2, name); A.add(name+"_barrel", T(cyl(0, 0, -18.4, 4, 10.4)), "alu_black", 0, "in", grp=name); A.add(name+"_lens", T(ball(0, 0, 1, 9.0) ^ cyl(0, 0, 4, 14, 9)), "lens", 0, "in", grp=name); return hs
    hs = fish("eye_top", 122, 43.2, True); A.add("eye_top_ring", hs-inn, "graphite", None, "body", grp="eye_top"); hb = fish("eye_low", -128, -14.8, False); A.add("eye_low_ring", hb-inn, "graphite", None, "body", grp="eye_low"); A.trim(["canopy", "glass", "belly"], ["eye_"])
    # ---- two blades at the tail with the 868 MHz antennas, as on the Pro
    sec = lambda c, h: np.array([(.5, .06), (.30, .40), (.05, .5), (-.30, .32), (-.5, .05), (-.5, -.05), (-.30, -.32), (.05, -.5), (.30, -.40), (.5, -.06)])*[c, h]
    for s in (1, -1):
        F = [(np.array([-140., s*31, 8.]), 64, 8), (np.array([-170., s*43, 44.]), 40, 6), (np.array([-196., s*54, 78.]), 18, 4)]; c0, c1, c2 = [q for q, _, _ in F]; fin = loft_v(np.array([c+np.array([a, b, 0]) for c, L_, h in F for a, b in sec(L_, h)]), 10)
        w = lambda r: rod(c0+(c1-c0)*.42, c1, r)+rod(c1, c1+(c2-c1)*.9, r); A.add(f"fin{s}", fin-out-w(1.4), "shell", None, "tail", .5, grp=f"tail{s}"); U("ant868", f"ant{s}", w(1.2)-out, "rubber", "in", 1/2, f"tail{s}"); U("antvideo", f"antv{s}", rod((32, s*85, -2), (52, s*75, -2), 1.2), "rubber", "in", 1/2)
    both = Man.batch_boolean([p["m"] for p in A.parts if p["name"] in ("canopy",)], m3.OpType.Add)
    top_txt = lambda m, x, y: m.rotate((0, 0, -90)).translate((x, y, 60)) ^ box(0, 0, 0, 500, 500, 60); A.decal("code", both, top_txt(text("QN100", 15), -4, 84), (0, 0, 1)); A.decal("num", both, top_txt(text("07", 15), -4, -84), (0, 0, 1))
    A.decal("bird", next(p["m"] for p in A.parts if p["name"] == "glass"), bird(10).translate((74, 0, 60)), (0, 0, 1), "shell")
    A.cd = dict(body=.38, arms=.6, motors=1.0, legs=.8, tail=.45); A.wash = 1.0; A.how = "two thin carbon plates over and under the cells, standing carbon blades as arms"; A.weak = "mass"; return A
ROT = [25, 70, 150, 40]
