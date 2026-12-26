"""QN035 Micro, draft of the new shape. A tall short head that leans forward, with a smoked half-transparent hood over the electronics, a camera deep under a brow,
round carbon arms in a wide X, legs that go on down from the motors, two small fins with the antennas, and a line of light where head and back meet."""
from kit import *
MATERIALS["smoke"] = ((.060, .055, .085), 0.0, .10, MATERIALS["petg"][3]); GLASS = .60      # share of the picture that the hood keeps for itself
def build():
    A = Study(7, "Micro", "smoked head", "qn035/model.py"); A.fasteners = 6.5; U = A.unit; uni = lambda L: Man.batch_boolean(list(L), m3.OpType.Add)
    MX, MY, ZM, FX, FY, ZF, R = 50., 70., 6., 50., 62., -31., 44.45; W = .8; BX = 8.0       # the hull is drawn around its own zero, then moved forward by BX: mass on the centre of the motors
    # ---- body: x, top and its half width, shoulder, waist, chin, floor
    row = lambda x, zt, wt, zs, ws, zw, ww, zf, wf: (x, sym([(0, zt), (wt, zt-1.2), (ws, zs), (ww, zw), (wf, zf+.8), (0, zf)]))
    RW = [row(-72, 29, 7, 23, 11.5, 4, 12, -2, 7), row(-61, 34, 11.5, 29.5, 18.4, 3.5, 18.6, -8, 12), row(-20, 35, 12.5, 30.5, 19.4, 3.5, 20, -9.6, 14), row(2, 36, 12.5, 31, 19.6, 3.5, 20.2, -10, 14.5), row(20, 45, 12, 34, 20, 5, 20.8, -12, 14.5), row(38, 45.5, 11.5, 34, 19.8, 5, 20.4, -14, 13.5), row(72, 33, 8, 26, 13.5, 6, 14.5, -13, 9)]
    out, inn = shell(RW, W, 4, (W, W)); lean = lambda d: Man.extrude(poly([(120, 70), (69.5-d, 70), (69.5-d, 36), (66-d, 25.5+d), (56-d, 21.5+d), (47-d, -20), (120, -20)]), 200).rotate((90, 0, 0)).translate((0, 100, 0))
    out = out-lean(0); inn = inn-lean(W); skin = out-inn
    seam = lambda x: Man.extrude(poly([(x-26, -30), (300, -30), (300, 80), (x+18, 80), (x+4, 24), (x-10, 6)]), 200).rotate((90, 0, 0)).translate((0, 100, 0))      # head in front of the slanted seam
    up = box(0, 0, 2.0, 400, 200, 200); front = seam(4.); band = front-seam(5.6)
    # opaque crest from the brow over the head; chin and mask in dark
    crest = Man.extrude(poly([(80, 10.5), (30, 6.5), (0, 4), (0, -4), (30, -6.5), (80, -10.5)]), 90); mask = Man.extrude(poly([(42, -30), (80, -30), (80, 80), (59, 80), (54, 27), (44, 8), (30, 2), (30, -30)]), 200).rotate((90, 0, 0)).translate((0, 100, 0))
    hood = (skin ^ front ^ up)-crest-mask-band
    A.add("hood_glass", hood, "smoke", None, "body"); dark = ((skin ^ front)-hood-band) ^ (mask+crest+(box(0, 0, -100, 400, 200, 102)))
    # eye: one camera deep under the brow, inside a six sided tunnel
    YC, ZC = 0., 10.; pk = lambda e: Man.extrude(poly([(-12.5-e, 3), (-9.5-e, 19+e), (9.5+e, 19+e), (12.5+e, 3), (8+e, -5-e), (-8-e, -5-e)]), 60).rotate((90, 0, 90)).translate((44.5-e*1.0, 0, 0)); tun = ((pk(.9)-pk(0)) ^ out)-axx(30, 80, YC, ZC, 5.2)
    A.add("mask", (dark-pk(.0))+tun, "graphite", None, "body"); A.add("line", skin ^ band, "violet_light", .8, "body")
    back = skin-front; gills = uni([box(x, s*20, 9, 1.6, 20, 11).rotate((0, 0, 0)) for x in (-52, -48.5, -45, -41.5) for s in (1, -1)]); inlet = uni([box(x, s*8, -20, 1.8, 9, 14) for x in (24, 28, 32) for s in (1, -1)])
    A.parts[-2]["m"] = A.parts[-2]["m"]-inlet
    A.add("tail_cap", (back ^ box(-200, 0, -50, 266, 200, 200)), "graphite", None, "body"); back = back-box(-200, 0, -50, 266, 200, 200); A.add("canopy", (back ^ up)-gills, "shell", None, "body"); A.add("belly", (back-up), "graphite", None, "body")
    # ---- core: printed part that holds the four tubes, the boards and the battery
    ROOT = {1: np.array([1., 15., -3.4]), -1: np.array([-23., 15., -3.4])}; tubes = []
    core = plate([(24, 13), (24, -13), (-46, -13), (-46, 13)], -2.2, 2.2, 3, [circ(x, 0, 9.5) for x in (13, -9.5, -34)])
    for k, (sx, sy) in enumerate(QUAD):
        r = ROOT[sx].copy(); T = lambda m: mir(m, sx < 0, sy < 0).translate((-BX, 0, 0)); r[0] = (r[0]+BX)*sx; tip = np.array([MX, MY, ZM-7.4]); u = (tip-r)/np.linalg.norm(tip-r); L = np.linalg.norm(tip-r); g = f"arm{k}"; a = r-u*9
        t = rod(a, tip-u*1.5, 4.0)-rod(a-u, tip+u, 3.0); A.add("tube_"+g, T(t), "carbon", None, "arms", grp=g); ts = rod(a-u*.2, tip-u*1.4, 4.05); tubes.append(T(ts))
        core = core+T(rod(a, r+u*3, 5.3) ^ box(0, 0, -8.6, 300, 300, 8.6))
        o8 = lambda a_, b_: np.array([(a_, .4*b_), (.4*a_, b_), (-.4*a_, b_), (-a_, .4*b_), (-a_, -.4*b_), (-.4*a_, -b_), (.4*a_, -b_), (a_, -.4*b_)])[::-1]
        S = [(r+u*2, 9.0, 6.4), (r+u*17, 6.0, 5.4), (r+u*(L-16), 5.0, 4.75)]; sl = sweep([p for p, _, _ in S], [o8(p_, q) for _, p_, q in S])-sweep([S[0][0]-u*.1, S[1][0], S[2][0]+u*.1], [o8(p_-.55, q-.55) for _, p_, q in S])
        A.add("sleeve_"+g, (T(sl)-out)-T(ts), "shell", None, "arms", grp=g)
        # pod and leg in one: the leg goes on down from the motor, bends once and ends in the gold contact
        sec = lambda c, h, e=0: np.array([(.5, .06), (.28, .42), (-.05, .5), (-.34, .30), (-.5, .04), (-.5, -.04), (-.34, -.30), (-.05, -.5), (.28, -.42), (.5, -.06)])*[c-2*e, h-2*e]
        LP = [(np.array([MX, MY, ZM-1.0]), 20.5, 20.5), (np.array([MX, MY, ZM-7]), 18.5, 17.5), (np.array([MX, MY-1.0, ZM-15]), 14.5, 11), (np.array([MX, FY+3.2, ZF+13]), 11.5, 8.2), (np.array([FX, FY, ZF+3.2]), 7.4, 7.0)]
        q = lambda e: loft_v(np.array([c+np.array([a_, b_, 0]) for c, l, h in LP for a_, b_ in sec(l, h, e)]), 10); leg = (q(0)+cyl(MX, MY, ZM-3, ZM, 9.6, 10.2))-(q(.8) ^ box(MX, 0, ZF+7, 90, 300, 28))
        leg = (leg+(rod(tip-u*13, tip+u*4, 5.0) ^ (q(0)+rod(tip-u*13, tip-u*6, 5.0))))-ts-uni([cyl(MX+a_, MY+b_, ZM-2.5, ZM+1, 1.0) for a_, b_ in ((4.5, 0), (-4.5, 0), (0, 4.5), (0, -4.5))])-cyl(MX, MY, ZM-3, ZM+1, 2.4)
        A.add("leg_"+g, T(leg), "graphite", None, "legs", .92, grp=g); A.add(f"foot{k}", ball(sx*FX-BX, sy*FY, ZF+2.7, 2.7) ^ box(sx*FX-BX, sy*FY, ZF-3, 20, 20, 6.1), "gold", .5, "legs", grp=g)
    core = core-uni(tubes); A.add("core", core ^ inn, "pa_cf", None, "in", .9, grp="core"); A.trim(["canopy", "belly", "mask", "line", "hood", "tail_cap"], ["tube_", "sleeve_", "core"]); A.trim(["canopy", "belly", "mask", "line", "hood"], ["tube_"])
    # ---- motors, propellers
    b, bl, sh = [from_cad(q) for q in oro.motor(0, 0, 0, 17.9, 12.0, 1.5, 6, mount=(9, 2))]; P = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; PR = {}
    q = from_cad(oro.prop(0, 0, 12.1, 88.9, 50.8, 3, 9, 5, cw=-1, chord=10.5, rot=0, bore=1.5), .04); t = cyl(0, 0, 0, 40, 100)-cyl(0, 0, -1, 41, R-7); PR = {False: (q-t, q ^ t), True: ((q-t).mirror((0, 1, 0)), (q ^ t).mirror((0, 1, 0)))}
    for i, (x, y) in enumerate(P):
        at = (x-BX, y, ZM); g = f"rotor{i}"; q, t = PR[i < 2]; rot = (0, 0, [15, 40, 85, 60][i]); U("motor", f"motor{i}", b.translate(at), "motor", "motors", 1/4, g); A.add(f"bell{i}", bl.translate(at), "motor", 0, "motors", grp=g); A.add(f"shaft{i}", sh.translate(at), "steel", 0, "motors", grp=g); A.add(f"ring{i}", (cyl(0, 0, 3.2, 4.0, 9.35)-cyl(0, 0, 3, 5, 8.6)).translate(at), "violet_light", .05, "motors", grp=g)
        U("propeller", f"prop{i}", q.rotate(rot).translate(at), "blade", "prop", 1/4, g); A.add(f"tip{i}", t.rotate(rot).translate(at), "throat", 0, "prop", grp=g); A.discs.append((x, y, ZM+14.6, R))
    # ---- inside
    U("battery", "battery", box(-23, 0, 11.6, 73, 32, 18, 5), "battery"); U("aio", "aio", box(-4, 0, 2.4, 36, 36, 1.6, 3)+box(-4, 0, 4, 30, 30, 5, 1), "pcb"); U("pluma", "pluma", box(-39, 0, 2.4, 30, 30, 1.1, 3)+box(-39, 0, 3.5, 22, 24, 4.5, 1), "pcb")
    U("ave", "ave", box(41, 0, 1.4, 1.4, 17.5, 21), "pcb", grp="eye"); A.add("cam_body", box(37.4, 0, ZC-4.2, 5.6, 8.4, 8.4), "chip", 0, grp="eye"); A.add("cam_barrel", axx(41.8, 50.2, YC, ZC, 5.0)-axx(48.6, 51, YC, ZC, 3.7), "alu_black", .6, grp="eye"); A.add("cam_glass", ball(44.5, YC, ZC, 6.2) ^ axx(47, 60, YC, ZC, 3.65), "lens", 0, grp="eye"); A.add("cam_rim", axx(50.22, 50.9, YC, ZC, 5.0)-axx(50, 55, YC, ZC, 4.3), "aluminium", 0, grp="eye")
    U("gnss", "gnss", box(28, 0, 33.8, 21, 21, 8, 2), "belly"); U("rid", "rid", box(23, 0, 23.5, 13, 28, 6, 1), "throat"); U("charge", "charge", box(23, 0, 15.6, 14, 24, 3), "pcb"); U("rc", "rc", box(33, 0, -9, 11, 14, 3), "pcb")
    U("led", "led", (box(52, 0, -10.6, 18, 13, 3.0, .8) ^ out)-inn, "light", grp="lamp"); A.trim(["mask"], ["led"])
    # ---- fins with the antennas
    sc = lambda c, h: np.array([(.5, .06), (.30, .40), (.05, .5), (-.30, .32), (-.5, .05), (-.5, -.05), (-.30, -.32), (.05, -.5), (.30, -.40), (.5, -.06)])*[c, h]
    for s in (1, -1):
        F = [(np.array([-57., s*13, 27.]), 25, 4.2), (np.array([-72., s*17.5, 44.]), 15, 3.2), (np.array([-82., s*20.5, 56.]), 7.5, 2.4)]; c0, c1, c2 = [q for q, _, _ in F]; w = lambda r: rod(c0+(c1-c0)*.35, c1, r)+rod(c1, c1+(c2-c1)*.9, r); f = loft_v(np.array([c+np.array([a_, b_, 0]) for c, l, h in F for a_, b_ in sc(l, h)]), 10)
        A.add(f"fin{s}", f-out-w(.8), "shell", None, "tail", .7, grp=f"tail{s}"); U("ant868" if s > 0 else "antwifi", f"ant{s}", w(.7)-out, "rubber", grp=f"tail{s}")
        A.decal(f"code{s}", next(p["m"] for p in A.parts if p["name"] == "canopy"), on_side(text("QN035", 9.5), -23, 15.5, s, 0) ^ box(0, s*25, 0, 200, 20, 60), (0, s, 0)); A.decal(f"num{s}", next(p["m"] for p in A.parts if p["name"] == "canopy"), on_side(text("07", 9.5), -45, 0, s, 0) ^ box(0, s*25, -30, 200, 20, 60), (0, s, 0)) if 0 else None
    cb = next(p["m"] for p in A.parts if p["name"] == "canopy"); A.decal("num", cb, text("07", 9.5).rotate((0, 0, -90)).translate((-44, 0, 30)), (0, 0, 1)); A.decal("bird", next(p["m"] for p in A.parts if p["name"] == "mask"), (bird(6) ^ box(0, 0, -10, 50, 50, 40)).translate((52, 0, 45)), (0, 0, 1), "shell")
    for p in A.parts: p["m"] = p["m"].translate((BX, 0, 0))
    A.cd = dict(body=.45, arms=.7, motors=1.0, legs=.6, tail=.45); A.wash = 1.0; return A
def look(A, fn, *a, **k):
    """Half-transparent hood: the same picture with and without it, mixed. fn(mesh, path, ...) draws one."""
    from PIL import Image
    S = os.environ.get("TMP_DIR", "/tmp"); p = k.pop("path"); fn(A.scene(), S+"/m1.png", *a, **k); fn(A.scene(skip=("hood_glass",)), S+"/m2.png", *a, **k); Image.blend(Image.open(S+"/m2.png").convert("RGB"), Image.open(S+"/m1.png").convert("RGB"), GLASS).save(p)
def studio(mesh, path, az, el, zoom=1., size=(1200, 760), spp=6): render.Scene(*mesh, [MATERIALS[k] for k in MATERIALS]).shot(path, az, el, zoom, size, spp)
def photo_(mesh, path, az, el, zoom=1., size=(1800, 1012), nd=40, ns=7):
    import photo; photo.Photo(*mesh, [MATERIALS[k] for k in MATERIALS], az).shot(path, az, el, zoom, size, nd, ns)
SIX = dict(three_quarter=(33, 16), front=(0, 4), side=(90, 3), rear=(147, 30), top=(.01, 89), below=(35, -30))
if __name__ == "__main__":
    A = build(); m = sys.argv[1] if len(sys.argv) > 1 else "q"
    if m == "six": [look(A, studio, az, el, path=os.path.join(HERE, "render", f"micro_{n}.png")) for n, (az, el) in SIX.items()]
    elif m == "hero": look(A, photo_, 32, 12, path=os.path.join(HERE, "micro-hero.png"))
    else: [look(A, studio, az, el, path=os.path.join(HERE, "render", f"q_micro{i}.png"), size=(900, 600), spp=3) for i, (az, el) in enumerate(((33, 14), (90, 3), (147, 28), (0, 4)))]
