"""4 RAPTOR. Dark core with light panels standing off it, stepped like feathers; gull arms with a brace; a ball eye."""
from kit import *
def build():
    A = Study(4, "raptor", "stepped panels over a dark core, gull arms, ball eye"); P = [(90, -106), (-84, 106), (90, 106), (-84, -106)]; ZM = 17.5
    s6 = lambda w, top, a, m, l, bot, b: sym([(0, top), (a, top), (w, m), (w*.99, l), (b, bot), (0, bot)])
    R = [(-104, s6(22, 21, 12, 13, 4, -4, 14)), (-74, s6(35.4, 31, 25.6, 21.6, 4, -15.5, 23)), (-30, s6(35.7, 31.3, 25.9, 21.7, 4, -18.6, 24)), (73, s6(35.7, 31.3, 25.9, 21.7, 4, -18.6, 24)), (84, s6(29, 27, 19, 18.5, 3, -13, 19))]
    co, ci = shell(R, 1.0); core = co-ci
    grow = lambda d: loft_x([(x+(-d if k == 0 else d if k == len(R)-1 else 0), inset(p, -d)) for k, (x, p) in enumerate(R)])
    def slab(x0, x1, lean, z0=-60, z1=80):          # between two raked planes
        t = math.tan(math.radians(lean)); k = .42 if lean > 0 else 0; q = Man.extrude(poly([(x0-z0*t, z0), (x1-z0*t, z0), (x1-z1*t, z1), (x0-z1*t, z1)]), 300, ).translate((0, 0, -150)).rotate((90, 0, 0)); H = [(q ^ Man.cube((900, 400, 900), True).translate((0, s*200, 0))).transform(np.array([[1, -s*k, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], float)) for s in (1, -1)]; return H[0]+H[1]
    keep = []; UP = box(0, 0, 7.5, 500, 300, 100); LO = box(0, 0, -90, 500, 300, 91.0)
    mid = box(0, 0, -100, 500, 2.4, 300)
    for n, (x0, x1, d, lean) in enumerate(((56, 300, 7.4, 24), (14, 52, 5.4, 24), (-28, 10, 3.7, 24), (-200, -32, 2.2, 24))):
        lay = grow(d)-grow(d-1.4); p = lay ^ slab(x0, x1, lean) ^ UP
        if n in (1, 2): roof = box(0, 0, 30.8, 500, 31, 60); p = p-roof                 # open back: the dark core is seen along the middle
        p = p-box(110+66, 0, -90, 200, 300, 400) if n == 0 else p
        A.add(f"panel{n}", p, "shell")
    for n, (x0, x1, d) in enumerate(((22, 200, 3.6), (-200, 14, 3.6))):
        lay = (grow(d)-grow(d-1.3)) ^ slab(x0, x1, -24) ^ LO; A.add(f"keel{n}", (lay-box(-88, 0, -60, 25, 14, 80)) ^ box(-9, 0, -100, 188, 300, 200), "graphite")
    A.add("violet_gap", [((grow(1.4)-grow(.05)) ^ slab(a, b, 24) ^ UP) for a, b in ((52.4, 55.6), (10.4, 13.6), (-31.6, -28.4))], "violet_light"); A.add("core", core-box(-88, 0, -60, 25, 14, 55)-axx(80, 90, 0, 6, 9), "graphite")
    # ribs: what holds the panels, seen in the open band under them
    ribs = [((grow(3.4)-grow(.05)) ^ box(x, 0, -4, 3, 200, 30)) for x in (-66, -34, -14, 10, 34, 58)]; A.add("ribs", [r ^ box(0, 0, 1, 400, 300, 12) for r in ribs], "aluminium")
    # arms: up, then flat
    ar = lambda w, h: np.array([(w/2, 0), (w*.28, h/2), (-w*.34, h/2), (-w/2, 0), (-w*.34, -h/2), (w*.28, -h/2)])
    pieces = []
    for k, (x, y) in enumerate(P):
        sx, sy = np.sign(x), np.sign(y); W = [(sx*30, sy*33.5, 4.2), (sx*36, sy*43, 5.0), (sx*58, sy*66, ZM-4.6), (x, y, ZM-4.6)]
        m = sweep(W, [ar(24, 8), ar(22, 9), ar(17, 9), ar(13, 8)])+cyl(x, y, ZM-9.5, ZM, 14.6)
        a, b = np.array(W[2]), np.array(W[3]); u = (b-a)/np.linalg.norm(b-a); hole = Man.extrude((bar2(a[:2]+u[:2]*3, a[:2]+u[:2]*30, 6, 4)).offset(1, m3.JoinType.Round), 60)
        m = (m-hole)-co-cyl(x, y, ZM-20, ZM-2, 11.5); A.add(f"arm{k}", m, "pa_cf", None, "arms", .62); pieces.append(m)
        A.add(f"collar{k}", cyl(x, y, ZM-6.2, ZM-4.6, 15.2)-cyl(x, y, 0, 40, 14.65), "throat", .3, "arms")
        b0, b1 = np.array([sx*22, sy*37.9, -5.5]), np.array([sx*62, sy*71.5, 9.0]); A.add(f"brace{k}", [rod(b0, b0+(b1-b0)*.55, 3.2)-co, rod(b0+(b1-b0)*.55, b1, 1.9)-m], "aluminium", 4.2, "arms", grp=f"arm{k}")
        p, f = np.array([sx*54., sy*61.5, 7.5]), np.array([sx*50., sy*62, -41]); T = [0, .35, .4, 1]; S = [ar(17, 8), ar(12, 7), ar(10.5, 6), ar(7.5, 6.5)]
        A.add(f"leg{k}", sweep([p+(f-p)*t for t in T], [q[:, ::-1] for q in S], up=(1, 0, 0))-m-rod(b0, b1, 3.4), "graphite", None, "legs", .7, grp=f"arm{k}"); A.foot(k, sx*50., sy*62., -40.6)
    for q in A.parts:
        if q["name"].startswith(("panel", "keel")): q["m"] = q["m"]-Man.batch_boolean([w for w in pieces], m3.OpType.Add).translate((0, 0, .4))-Man.batch_boolean(pieces, m3.OpType.Add)
    A.rotors(P, ZM)
    # head: ball in a fork
    B = (105.0, 0, 6.0); r = 20.0; eye_x = B[0]+r-1.2; hole = axx(B[0]+8, B[0]+30, 0, B[2], 7.6)
    bl = (ball(*B, r)-ball(*B, r-1.6))-hole-axx(70, 92, 0, 6, 8); A.add("ball", bl, "visor"); A.add("ball_rim", (axx(eye_x-1.8, eye_x+.4, 0, B[2], 10.2)-axx(100, 140, 0, B[2], 7.7))-ball(*B, r), "aluminium"); A.add("ball_light", (axx(eye_x-6.4, eye_x-4.6, 0, B[2], 15.0)-axx(100, 140, 0, B[2], 13.2))-ball(*B, r), "light", .6)
    A.add("neck", axx(83.9, B[0]-14, 0, B[2], 7.8)-ball(*B, r)-co-axx(80, 100, 0, B[2], 5.5), "aluminium"); fork = [mir(sweep([(80, 31, 6), (96, 27.5, 6), (107, 23.6, 6)], [np.array([(3.2, -8), (3.2, 9), (-2, 7), (-2, -7)])*[1, k] for k in (1.4, 1.15, .85)]), y=s < 0)-ball(*B, r+1)-co for s in (1, -1)]
    A.add("fork", [f-A.parts[0]["m"] for f in fork]+[rod((105, s*20.1, 6), (105, s*24, 6), 4) for s in (1, -1)], "graphite"); A.eye(eye_x+.2, 0, B[2])
    # second eye and lamp in the shoulders
    for key, s in (("thermal", 1), ("lamp", -1)):
        pass
    A.cells([(x, y, 18.4) for x in (-70.6, .4) for y in (-21.8, 0, 21.8)])
    A.boards(dict(computer=(38, -13.1, -4.6), autopilot=(-18, 0, -5), pluma=(-52.5, -11.5, -5), video=(40, 1, -13.2), charge=(-53, 14.0, -5.5), ave=(-18, 0, -12), switch=(20, 14, -5.6), halt=(50.5, 13.6, -6.2), flow=(-88, 0, -6), rid=(-80, 0, 7), gnss=(-88, 0, 16.4), rc=(76.6, -18, 10)))
    A.eye(83.4, 13.5, -8.4+0, 0, 4.7, "thermal") if False else A.eye(93.5, 0, -23.0, 0, 4.7, "thermal"); ch = loft_x([(28, sym([(0, -13), (13, -13), (21, -18), (17, -22), (0, -22)])), (74, sym([(0, -13), (13, -13), (16.5, -19), (11, -33.5), (0, -33.5)])), (93, sym([(0, -13.4), (10.6, -13.4), (12.4, -19), (10.8, -33.2), (0, -33.2)]))]); chi = loft_x([(74, sym([(0, -14), (11.8, -14), (13.8, -19), (10, -32.4), (0, -32.4)])), (94, sym([(0, -14.4), (9.6, -14.4), (11.2, -19), (9.6, -32.3), (0, -32.3)]))])
    A.add("chin_face", (box(92.4, 0, -40, 1.2, 60, 60) ^ chi)-axx(80, 100, 0, -23, 5.6), "visor"); A.add("chin", (ch-chi)-co-ball(*B, r+.6), "graphite")
    antennas(A, [((-97, s*17.5, 14), (-.40, s*.36, .843), 84, 17, 4.0, k, w) for s, k, w in ((1, "ant868", 82), (-1, "antwifi", 32))])
    sol = grow(3.5); s1 = grow(2.2)
    for s_ in (1, -1):
        A.decal(f"num{s_}", grow(7.4), on_side(text("07", 11), 55, 15.4, s_), (0, s_, 0)); A.decal(f"code{s_}", grow(3.7), on_side(text("QN050", 10.5), -38, 15, s_), (0, s_, 0)); b = bird(9.5); A.decal(f"bird{s_}", grow(5.4), on_side(b if s_ < 0 else b.mirror((1, 0, 0)), 16, 15.4, s_), (0, s_, 0))
    bw = [(80, 33, 39.5, 30.5), (98, 23.5, 34, 27.6), (116, 9.5, 27.8, 26.6)]; A.add("brow", (loft_x([(x, sym([(0, t), (w*.62, t-.8), (w, b), (0, b)])) for x, w, t, b in bw])-loft_x([(x, sym([(0, t-1.8), (w*.60, t-2.6), (w*.93, b-.5), (0, b-.5)])) for x, w, t, b in bw]))-co-ball(*B, r+1.5)-grow(7.5), "shell")
    A.trim(["panel"], ["ribs", "tail_blade", "violet"]); A.trim(["core", "panel"], ["tail_blade", "antenna", "chin", "thermal", "flow"]); A.trim(["arm"], ["collar"]); A.trim(["chin", "keel"], ["thermal"]); A.trim(["keel"], ["fork", "chin", "brace", "ribs", "leg"]); A.trim(["ribs"], ["arm", "brace"]); A.trim(["fork"], ["panel", "brow"]); A.trim(["violet"], ["ribs", "arm"])
    A.cd = dict(body=.52, arms=.75, motors=1.0, legs=.6, tail=.45); A.wash = 1.5
    A.how = "dark core box printed or moulded; panels flat sheet or printed, each held by clips; arms printed with carbon or moulded"; A.weak = "the gaps between panels brake and hold dirt and salt; the most parts"
    return A
