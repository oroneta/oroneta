"""5 SPINE. One long beam; everything hangs from it as modules with quick locks; two tubes to each motor; two blades on the back."""
from kit import *
def build():
    A = Study(5, "spine", "a long beam with modules hanging under it"); P = [(96, -102), (-96, 102), (96, 102), (-96, -102)]; ZM = 14.0
    # beam: carbon box with windows
    L0, L1 = -158, 150; bm = box((L0+L1)/2, 0, 0, L1-L0, 17, 16)-box((L0+L1)/2, 0, 1.6, L1-L0+2, 13.8, 12.8); w = []
    for k, x in enumerate(np.arange(L0+16, L1-10, 20.0)): w.append(Man.extrude(poly([(x-7, 3), (x+7, 3), (x+(3 if k % 2 else -3)+2, 13), (x+(3 if k % 2 else -3)-2, 13)]), 60).translate((0, 0, -30)).rotate((90, 0, 0)))
    bm = bm-Man.batch_boolean(w, m3.OpType.Add)-Man.batch_boolean([Man.extrude(circ(x, 0, 4), 50).translate((0, 0, -20)) for x in np.arange(L0+16, L1-10, 20.0) if abs(x+110) > 12], m3.OpType.Add); A.add("beam", bm, "carbon", None, "open")
    # double struts
    for k, (x, y) in enumerate(P):
        sx, sy = np.sign(x), np.sign(y); pod = cyl(x, y, 1, ZM-3, 15.0)+cyl(x, y, ZM-3, ZM, 15.0, 14.2); pod = pod-cyl(x, y, 3, ZM-3, 11.8); tb = []
        for a, r in ((20, 5.0), (72, 4.2)):
            p, q = np.array([sx*a, sy*7.0, 8.0]), np.array([x, y, 8.0]); d = (q-p)/np.linalg.norm(q-p); e = q-d*13.8; tb.append((p, e, r))
            A.add(f"tube{k}_{a}", (rod(p, e, r)-rod(p, e, r-1.0))-box(0, 0, -5, 400, 17.2, 30), "carbon", None, "arms", grp=f"arm{k}"); pod = pod+(rod(e-d*7, e+d*2, r+1.6)-rod(e-d*8, e, r+.05))
            A.add(f"grip{k}_{a}", rod(e-d*11, e-d*8, r+.8)-rod(e-d*12, e-d*7, r+.05), "throat", .2, "arms", grp=f"arm{k}")
        A.add(f"pod{k}", pod-cyl(x, y, 3, ZM-3, 11.8), "shell", None, "arms", .9, grp=f"arm{k}"); A.tb = tb
        p, e, r = tb[0]; t = (62-7)/(102-7); h = np.array([sx*(20+76*t), sy*62., 8.0]); f = np.array([sx*50., sy*62, -59]); T = [0, .12, .8, 1]
        A.add(f"leg{k}", (sweep([h+(f-h)*t for t in T], [ell(8.5, 8.0), ell(4.6, 4.0), ell(3.0, 3.0), ell(3.8, 3.8)], up=(1, 0, 0))-rod(p, e, r+.05)-rod(tb[1][0], tb[1][1], tb[1][2]+.05)), "graphite", None, "legs", grp=f"leg{k}"); A.foot(k, f[0], f[1], -58.6)
    A.rotors(P, ZM, tip="violet_light")
    for i, x in enumerate((20, 72, -20, -72)): A.add(f"clamp{i}", (box(x, 0, -3, 15, 31, 22, 3)-box(x, 0, 0, 40, 17.15, 16.0)-Man.batch_boolean([rod(*q[:2], q[2]+.06) for q in [(np.array([sx*a, sy*7., 8]), np.array([sx*96, sy*102., 8]), rr) for sx, sy in QUAD for a, rr in ((20, 5.0), (72, 4.2))]], m3.OpType.Add)), "graphite", None, "open", grp="clamp")
    # battery module: six cells in a triangle, two long
    tri = lambda g: [(0, -3.4), (9+g*.2, -3.4), (24.4+g, -29.6-g*.5), (24.4+g, -37), (17.5+g*.6, -48.6-g*0), (0, -48.6)]
    C0 = [(-76, sym(tri(0))), (76, sym(tri(0)))]; o, i = shell(C0, 1.3)
    o2, i2 = o, i; vents = Man.batch_boolean([box(x, 0, -44.4, 3, 200, 9.0) for x in np.arange(-60, 62, 12.0)], m3.OpType.Add) ^ Man.batch_boolean([box(0, s*40, -60, 300, 50, 60) for s in (1, -1)], m3.OpType.Add)
    bat = (o-i)-vents; clp = Man.batch_boolean([box(x, 0, -60, 15.6, 32, 57.15) ^ box(x, 0, -3.2, 15.6, 32, 20) for x in (20, 72, -20, -72)], m3.OpType.Add); A.add("module_battery", bat-clp, "shell", None, "mods")
    A.cells([(x, y, z) for x in (-71.2, .8) for y, z in ((0, -16.2), (-11.0, -35.2), (11.0, -35.2))])
    # head
    hx = lambda w, t, b, c: sym([(0, t), (w-c, t), (w, t-c), (w, b+c), (w-c, b), (0, b)])
    H = [(82, hx(24, -2.2, -45, 7)), (138, hx(24, -2.2, -45, 7)), (156, hx(15.5, -7, -42.5, 5))]; ho, hi = shell(H, 1.3); eyes = [(-15.4, 6.2), (-33.8, 4.9)]
    hd = ho-hi-axx(140, 170, 0, eyes[0][0], 9.0)-axx(140, 170, 0, eyes[1][0], 7.2); nose = box(200, 0, -100, 124, 200, 200).translate((0, 0, 0)); vz = hd ^ nose; A.add("module_head", hd-nose, "shell", None, "mods"); A.add("visor", vz, "visor", None, "mods")
    A.eye(156.4, 0, eyes[0][0]); A.eye(156.4, 0, eyes[1][0], 0, 4.7, "thermal"); A.add("rim1", axx(154.6, 158, 0, eyes[0][0], 8.9)-axx(150, 160, 0, eyes[0][0], 6.3), "aluminium", None, grp="camera"); A.add("rim2", axx(154.6, 157.4, 0, eyes[1][0], 7.1)-axx(150, 160, 0, eyes[1][0], 4.9), "light", .4, grp="thermal")
    # rear module
    Q = [(-152, hx(17, -4, -34, 5)), (-140, hx(23, -2.2, -40, 7)), (-82, hx(23, -2.2, -40, 7))]; qo, qi = shell(Q, 1.3); A.add("module_rear", qo-qi-box(-135, 0, -60, 25, 14, 30), "shell", None, "mods")
    A.add("locks", [box(x, 0, -30, 3.2, 40, 27.4)-box(x, 0, -60, 9, 34.5, 90) for x in (79.0, -79.0)]+[box(x, 0, -3.3, 3.2, 40, 3.2) for x in (79.0, -79.0)], "throat", 3, "open", grp="clamp")
    V = (90, 0, 90)
    A.boards(dict(computer=(115.9, 13.6, -23.5, (90, 0, 0)), video=(107, -3, -38.2), halt=(104, -2, -26), switch=(108, -2.5, -14), autopilot=(-103, 0, -9), pluma=(-104, 0, -18), charge=(-102, 0, -27), ave=(-102, 0, -35), flow=(-135, 0, -32.5), rid=(-135, 0, -10), rc=(-134, 0, -20)))
    A.unit("gnss", "gnss", box(-110, 0, 19.0, 21, 21, 8, 2), "belly"); cap = box(-110, 0, 16.05, 26, 26, 12.6, 5)-box(-110, 0, 15, 23.4, 23.4, 12.3, 3); A.add("gnss_cap", cap, "shell", None, "open")
    antennas(A, [((-142, 0, 16.2), (-.30, 0, .954), 84, 24, 4.4, "ant868", 82), ((-46-14, 0, 16.2), (-.30, 0, .954), 40, 18, 4.0, "antwifi", 32)])
    A.add("strobe", box(-46, 0, 16.05, 14, 9, 3.4, 2), "light_green", 1, "open")
    for s_ in (1, -1):
        n = math.degrees(math.atan2(15.4, 26.2)); a = math.radians(n); pr = text("QN050", 21).rotate((90-n, 0, 0)).rotate((0, 0, 180 if s_ > 0 else 0)); c0 = np.array([0, s_*16.8, -16.6]); nn = np.array([0, s_*math.cos(a), math.sin(a)])
        pr = pr.translate(tuple(c0)) ^ box(0, s_*30, -60, 300, 58, 80); A.decal(f"code{s_}", o, pr, nn, t=.3)
        A.decal(f"num{s_}", ho, on_side(text("07", 21), 111, -22, s_), (0, s_, 0), t=.3); b = bird(13); A.decal(f"bird{s_}", qo, on_side(b if s_ < 0 else b.mirror((1, 0, 0)), -106, -21, s_), (0, s_, 0), t=.3)
    A.trim(["beam", "clamp", "module"], ["tail_blade"]); A.trim(["visor"], ["thermal", "camera", "rim"])
    A.cd = dict(mods=.70, open=1.0, arms=.9, motors=1.0, legs=.9, tail=.45); A.wash = 1.2
    A.how = "carbon beam and tubes bought and cut; modules, clamps and pods printed"; A.weak = "long and open: the most drag, slow to turn, more joints to keep dry"
    return A
