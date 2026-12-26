"""2 MANTA, second version. An eagle ray: the edge of the body follows the circles of the propellers, so almost nothing lies under them.
Six cells across in a diamond. Each arm is one standing carbon blade, 4 mm thick, that goes on down as the leg."""
from kit import *
MX, MY, RP = 95., 106., 76.2          # motors, propeller radius (6 inch)
RB = 78.5                              # radius of the free circle cut out of the body
P = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]
def outline(rb=RB):
    """Nose, bay of the front propeller, wing tip, bay of the rear propeller, tail"""
    a = lambda sx, t0, t1, n: [(sx*MX+rb*math.cos(math.radians(t)), MY+rb*math.sin(math.radians(t))) for t in np.linspace(t0, t1, n)]
    from scipy.interpolate import CubicSpline as Sp
    def soft(pts, t0, t1, n):                       # smooth line through points, with the given directions at both ends
        q = np.array(pts, float); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; f = Sp(k, q, bc_type=((1, np.array(t0)/np.linalg.norm(t0)), (1, np.array(t1)/np.linalg.norm(t1)))); return [tuple(v) for v in f(np.linspace(0, k[-1], n))]
    L = [(172, 0)]+soft([(170, 1.6), (152, 13.6), (128, 23.0), (MX, MY-rb)], (-1, .8), (-1, 0), 30)[:-1]+a(1, 270, 172, 34)           # front bay, up to the wing
    e0, e1 = L[-1], (-MX+rb*math.cos(math.radians(8)), MY+rb*math.sin(math.radians(8)))
    L += soft([e0, (10.5, 134), (0, 149), (-23, 163)], (-.14, 1), (-1, .42), 16)[1:]                 # leading edge of the wing, one swept point
    L += soft([(-23.4, 162.4), (-20.5, 142), e1], (.25, -1), (.139, -1), 12)[:-1]+a(-1, 8, -90, 34)[:-1]
    L += soft([(-MX, MY-rb), (-122, 22.0), (-146, 9.0), (-174, 1.4)], (-1, 0), (-1, .12), 26)
    return np.array(L+[(x, -y) for x, y in L[::-1] if y > 0])
def build(thin=None):
    A = Study(2, "ray", "an eagle ray between four circles"); A.bom["cell"] = 6*74.5; A.bom["propeller"] = 4*5.4; A.fasteners = 28.0
    O = outline(); sm = lambda t: np.clip(t, 0, 1)**2*(3-2*np.clip(t, 0, 1)); W = 13.0; TH = 1.0
    zc = lambda x, y: 13*(np.abs(y)/150)**2.4                                                        # tips a little up
    def kk(x, y): return (1-.58*sm((np.abs(y)-76)/62))*(1-.72*sm((-x-112)/50))
    prof = lambda d: 1-(1-np.minimum(d, W)/W)**2
    up = lambda d, x, y: zc(x, y)+12.9*prof(d)*kk(x, y)+.02+1.6*np.exp(-(y/26)**2)*sm(d/22)*(1-sm((-x-40)/70))   # a soft back line
    lo = lambda d, x, y: zc(x, y)-13.9*prof(d)*kk(x, y)-.02
    W = 12.0; O1 = max(poly(O).offset(-2.4, m3.JoinType.Round).offset(1.2, m3.JoinType.Round).to_polygons(), key=len)
    out = pillow(O, up, lo, 2.4); inn = pillow(O1, lambda d, x, y: np.maximum(up(d+1.2, x, y)-TH*1.08, zc(x, y)+.03), lambda d, x, y: np.minimum(lo(d+1.2, x, y)+TH*1.08, zc(x, y)-.03), 2.4)
    # the snout is cut by a leaning plane: a flat dark glass face, upper edge forward like a brow
    def snout(x0, lean=-7): return box(100, 0, -60, 200, 200, 120).rotate((0, lean, 0)).translate((x0, 0, 0))
    XN = 136.5; out = out-snout(XN); inn = inn-snout(XN-1.4); skin = out-inn
    big = [(-260, -200), (260, -200), (260, 200), (-260, 200)]; cut = lambda dz: pillow(big, lambda d, x, y: zc(x, y)+dz, lambda d, x, y: 0*x-70, 5.0)
    low, hi = cut(-1.0), cut(1.0)
    rim2 = Man.extrude(poly(O).offset(-1.9, m3.JoinType.Miter), 160).translate((0, 0, -80)); line = (out ^ (hi-low))-rim2
    lens2 = poly(curve([(150, 22), (118, 18.5), (70, 12.5), (10, 6.2), (-46, 0), (10, -6.2), (70, -12.5), (118, -18.5), (150, -22), (165, 0)], 14)); lens = Man.extrude(lens2, 90)
    face = out ^ snout(XN-1.3); face = face-axx(100, 170, 9.6, .4, 6.3)-axx(100, 170, -9.6, .4, 5.0)
    bezel = (out-snout(XN)) ^ snout(XN-1.4); bezel = bezel ^ (Man.extrude(poly(O), 200).translate((0, 0, -100)))
    top = (skin-hi)-lens-snout(XN-1.4); glass = ((skin-hi) ^ lens)-snout(XN-1.4); bot = (skin ^ low)-snout(XN-1.4); mid = ((skin ^ (hi-low))-line)-snout(XN-1.4)
    front = box(150, 0, -60, 300, 400, 120)-box(140, 0, -60, 70, 30, 120)
    bot = bot-box(107, 0, -40, 24.6, 13.6, 33); A.add("canopy", top, "shell", None, "wing"); A.add("glass", glass, "visor", None, "wing"); A.add("belly", bot+mid, "graphite", None, "wing")
    ln = line-snout(XN-1.4); A.add("edge_front", (ln ^ front) ^ box(100, 0, -60, 184, 400, 120), "violet_light", None, "wing"); A.add("edge_rear", ln-(front ^ box(100, 0, -60, 184, 400, 120)), "graphite", None, "wing"); A.add("face", face, "visor", None, "wing")
    # skeleton: one light carbon plate under the cells
    bp = (poly(np.array(poly(O).offset(-13.2, m3.JoinType.Round).to_polygons()[0]))) ^ box2(0, 0, 113, 150)-CS.batch_boolean([bar2((sx*20, sy*32), (sx*60, sy*71.6), 4.3, 4.3) for sx, sy in QUAD], m3.OpType.Add)
    for x, y, r in ((0, 0, 12), (0, 40, 8), (0, -40, 8), (31, 0, 9), (-31, 0, 9)): bp = bp-circ(x, y, r)
    A.add("skeleton", Man.extrude(bp, 1.4).translate((0, 0, -12.45)) ^ inn, "carbon", None, "in", grp="frame")
    # arm and leg: one blade of 4 mm carbon plate, standing. s runs along the arm, z up
    ZM = 13.0; r0 = np.array([26.8, 38.6]); m0 = np.array([MX, MY]); u = (m0-r0)/np.linalg.norm(m0-r0); L = float(np.linalg.norm(m0-r0)); sf = float((np.array([50., 62.])-r0)@u); off = float(np.cross(u, np.array([50., 62.])-r0)) if False else float(u[0]*(62-r0[1])-u[1]*(50-r0[0]))
    def zb(s): return 2.2+7.8*sm((s-8)/(L-30))           # top edge of the blade
    s_ = np.linspace(0, L-13, 16); up_ = [(s, zb(s)) for s in s_]; dn_ = [(s, zb(s)-12.5+3.5*sm((s-46)/40)) for s in s_]
    iq = [p for p in dn_ if p[0] > sf+7.5]; ir = [p for p in dn_ if p[0] < sf-9]
    prof2 = up_+iq[::-1]+[(sf+4.6, -16), (sf+3.0, -30), (sf+2.6, -38.6), (sf-2.6, -38.6), (sf-3.4, -30), (sf-5.2, -16)]+ir[::-1]
    blade = Man.extrude(poly(prof2), 4.0).translate((0, 0, -2)).rotate((90, 0, 0))                    # x = s, z = up
    ang = math.degrees(math.atan2(u[1], u[0])); put = lambda m: m.rotate((0, 0, ang)).translate((r0[0], r0[1], 0))
    fair = lambda w, h, t: np.array([(w/2*math.sin(a)*(1 if math.cos(a) > 0 else .72+.28*(1+math.cos(a))), h/2*math.cos(a)) for a in np.linspace(0, 2*math.pi, 28, endpoint=False)])
    S = np.linspace(4, L-3, 14); C = lambda e: sweep([np.array([s, 0, zb(s)-6.2+1.6*sm((s-46)/40)]) for s in S], [fair(9.6-2*e, (16.4-2.8*sm((s-40)/45))-2*e, 0)[:, ::1] for s in S], up=(0, 0, 1))
    cov, cin = C(0), C(.75)
    # motor pod: a cup with a pointed keel
    pod = cyl(L, 0, ZM-3.6, ZM-.05, 14.3)+cyl(L, 0, ZM-12, ZM-3.6, 5.5, 14.3); podi = cyl(L, 0, ZM-10.6, ZM-2.4, 3.6, 13.1)
    slot = box(L-8, 0, ZM-22, 14, 4.05, 18.8)
    for k, (sx, sy) in enumerate(QUAD):
        g = f"arm{k}"; T = lambda m: mir(put(m), sx < 0, sy < 0)
        full_ = T(blade); knee = box(0, 0, -100, 600, 600, 100-11.5); A.add("blade_"+g, full_-knee, "carbon", None, "in", grp=g); A.add("leg_"+g, full_ ^ knee, "carbon", None, "legs", grp=g)
        c = T((cov-cin)-blade-pod-podi-cyl(L, 0, ZM-3, 60, 14.35)); A.add("cover_"+g, c-out, "shell", None, "arms", grp=g)
        A.add("pod_"+g, T((pod-podi)-blade), "graphite", None, "arms", grp=g)
        f = r0+u*sf; A.foot(k, sx*f[0], sy*f[1], -38.2)
    A.rotors(P, ZM, spin=True, tip="violet_light", D=152.4, pitch=76)
    ch = [(0, 0.2), (0, -70.4), (21.65, -35.1), (-21.65, -35.1), (43.3, -35.1), (-43.3, -35.1)]; A.cells([(x, y, 0, "y") for x, y in ch])
    A.boards(dict(autopilot=(75.5, 0, 6.2), video=(75.5, 0, -5.6), switch=(108, 0, 7.4), flow=(107, 0, -7.0), computer=(-90, 0, -5.4), pluma=(-72, 0, 6.2), gnss=(-100, 0, 4.6), rc=(-118, 0, 2.2), halt=(0, 86.6, 3.6, (0, 0, 90)), charge=(0, -87.6, 3.8, (0, 0, 90)), rid=(-3, 117.5, 7.7), ave=(-2, -115, 6.8, (0, 0, 90))))
    A.eye(XN-1.1, 9.6, .4); A.eye(XN-1.1, -9.6, .4, 0, 4.7, "thermal")
    ax = np.array([-.55, 0, .835]); antennas(A, [((-146, 0, 1.5), ax, 72, 11, 3.4, "ant868", 66)]); A.unit("antwifi", "ant_short", rod((-134, 0, -2.5), (-134, 0, 4.5), .5), "rubber")
    # wing tips: own pieces, plugged in at 101.9 mm, with a fine joint
    gap = Man.batch_boolean([box(0, s*101.9, -60, 120, .45, 120) for s in (1, -1)], m3.OpType.Add); far = Man.batch_boolean([box(0, s*201.9, -60, 140, 200, 120) for s in (1, -1)], m3.OpType.Add)
    for n in ("canopy", "belly"):
        q = next(p for p in A.parts if p["name"] == n); t = q["m"] ^ far; q["m"] = q["m"]-far-gap; q["mass"] = q["m"].volume()/1000*MATERIALS[q["mat"]][3]; A.add("tip_"+n, t-gap, q["mat"], None, "wing")
    A.trim(["canopy", "glass", "belly", "edge"], ["blade_arm", "camera", "thermal"]); A.trim(["canopy", "belly", "edge"], ["tail_blade", "antenna"])
    both = top+glass
    A.decal("code", both, text("QN050", 10.5).rotate((0, 0, -90)).translate((3, 84, 35)), (0, 0, 1)); A.decal("num", both, text("07", 10.5).rotate((0, 0, -90)).translate((3, -84, 35)), (0, 0, 1)); A.decal("bird", glass, bird(8).translate((44, 0, 40)), (0, 0, 1), "shell")
    A.cd = dict(wing=.30, arms=.6, motors=1.0, legs=.8, tail=.45); A.wash = .8; A.out = out
    A.how = "two glass fibre half shells 0.6 mm or printed 1.0 mm; one carbon plate; four arm blades cut from 4 mm carbon, two screws each"; A.weak = "needs 6 inch propellers"
    return A
