"""1 BLADE. Racing frame: two carbon chevrons swept forward, a slim dagger of a body, the battery is the body. One fin."""
from kit import *
def build():
    A = Study(1, "blade", "racing frame, bare carbon, the battery is the body"); P = [(76, -98), (-70, 98), (76, 98), (-70, -98)]
    # chevrons and plates
    for n, (x0, x1) in (("front", (0, 76)), ("rear", (-118, -70))):
        d = np.array([x1-x0, 98.])/math.hypot(x1-x0, 98); c = bar2((x0, 0), (x1, 98), 21, 10.5)+bar2((x0, 0), (x1, -98), 21, 10.5)+circ(x1, 98, 14.4)+circ(x1, -98, 14.4)
        c = c.offset(-5, m3.JoinType.Round).offset(10, m3.JoinType.Round).offset(-5, m3.JoinType.Round)
        for s in (1, -1):              # long slots: lighter, and the frame shows
            a, b = np.array([x0, 0])+d*42, np.array([x0, 0])+d*80; c = c-(bar2((a[0], s*a[1]), (b[0], s*b[1]), 5.0, 2.8).offset(1, m3.JoinType.Round))-circ(x1, s*98, 3.2)-CS.batch_boolean([circ(x1+u, s*98+v, 1.6) for u, v in ((5.7, 5.7), (-5.7, 5.7), (5.7, -5.7), (-5.7, -5.7))], m3.OpType.Add)
        A.add("arm_"+n, Man.extrude(c, 5), "carbon", None, "arms")
    out = [(-124, -9), (-112, -21), (92, -21), (103, -13), (103, 13), (92, 21), (-112, 21), (-124, 9)]
    A.add("plate_low", plate(out, -1.5, 1.5, 3, [box2(x, 0, 26, 24) for x in (-70, -30, 45, 75)]), "carbon", None, "body"); A.add("plate_up", plate(out, 5, 1.5, 3, [box2(x, 0, 26, 24) for x in (-70, -30, 45, 75)]), "carbon", None, "body")
    A.rotors(P, 5.0)
    A.cells([(x, y, 18.0) for x in (-108.4, -38.0, 32.4) for y in (-10.95, 10.95)])
    top = lambda w, m, h, a, b, z0=6.6: sym([(0, h), (a, h), (w, m), (w-b, z0), (0, z0)])
    R = [(-153, top(5, 15, 21, 2.5, 1.5, 4)), (-134, top(14, 18, 28.0, 7, 2, -1.4)), (-126, top(17.5, 19, 29.6, 9, 2, -1.4)), (-125, top(18, 19, 29.8, 9.2, 2)), (-112.5, top(25.7, 21.2, 32.3, 13.6, 2)), (-30, top(25.6, 21.2, 32.4, 13.4, 2)), (70, top(25.6, 21.2, 31.8, 13.4, 2)), (104, top(25.6, 21.2, 31.8, 13.4, 2)), (104.8, top(25.4, 21, 31.5, 13.2, 2, -1.4)), (137.5, top(12.8, 16.5, 26.6, 7.2, 3, -1.4))]
    o, i = shell(R, 1.2, opn=-1); s = o-i
    glass_ = Man.extrude(poly([(200, -60), (200, 60), (112, 60), (80, 15.5), (30, 9.5), (-6, 0), (30, -9.5), (80, -15.5), (112, -60)]), 100)
    # oblique slots: the cells are seen, and cooled
    sl = Man.batch_boolean([Man.extrude(poly([(x, 9.4), (x+3.4, 9.4), (x+11.4, 25.5), (x+8, 25.5)]), 200, ).translate((0, 0, -100)).rotate((90, 0, 0)) for x in np.arange(-14, 32, 7.5)], m3.OpType.Add)
    hole = axx(120, 150, 0, 17.4, 7.6)
    gl = (s ^ glass_)-hole; up = s-glass_-sl-hole
    A.add("glass", gl-axx(130, 140, 0, 17.4, 8.7), "visor"); A.add("canopy", up, "shell")
    A.eye(136.4, 0, 17.4); A.add("bezel", axx(134.6, 138.2, 0, 17.4, 8.6)-axx(130, 140, 0, 17.4, 6.3) , "aluminium", None, "body", grp="camera")
    # tray under the frame
    tr = lambda w, z0, w2, h=-1.6: sym([(0, h), (w, h), (w, h-3), (w2, z0), (0, z0)])
    B = [(-138, tr(9, -7, 6)), (-114, tr(20, -15.5, 14)), (-44, tr(21.5, -21, 15)), (74, tr(21.5, -22, 15)), (104, tr(18, -19.5, 12.5)), (125, tr(12.8, -17.4, 9.5))]
    o2, i2 = shell(B, 1.1, opn=1); th = axx(100, 150, 0, -8.6, 5.5); A.add("belly", (o2-i2)-th-box(-103, 0, -40, 25, 14, 34), "graphite")
    A.eye(125.0, 0, -8.6, 0, 4.7, "thermal"); A.add("light_front", (o2.scale((1.0, 1.0, 1.0)) ^ box(118, 0, -4.4, 14, 60, 1.6))-i2 if False else axx(124.05, 125.3, 0, -8.6, 7.4)-axx(120, 130, 0, -8.6, 5.6), "light", .5)
    A.boards(dict(autopilot=(-3, 0, -5.6), computer=(50, 0, -4.8), pluma=(-39, 0, -6.4), charge=(-73, 0, -5.4), flow=(-103, 0, -8.6), video=(47, 0, -14.4), halt=(3, 0, -14.4), switch=(-27, 0, -13.6), ave=(-52.5, 0, -13), rc=(76, 0, -14), gnss=(-120.6, 0, 20.0), rid=(-125, 0, 11.0, (0, 0, 90))))
    # fin with the long antenna, short antenna upright in the plastic nose
    antennas(A, [((-141.5, 0, 17), (-.42, 0, .907), 84, 21, 4.4, "ant868", 82)]); A.unit("antwifi", "ant_nose", rod((107.5, 0, -14), (107.5, 0, 18), .5), "rubber")
    A.add("fin_edge", rod((-153.2, 0, 24.0), (-181.5, 0, 91.5), .8), "throat", .3, "tail", grp="ant0")
    # legs: blades, raked like the arms
    for k, (sx, sy) in enumerate(QUAD):
        p = np.array([48.5, 62, .2]) if sx > 0 else np.array([-87.6, 62, .2]); f = np.array([sx*50., 62, -37]); T = np.linspace(0, 1, 6); a = 32 if sx > 0 else 20
        m = sweep([p+(f-p)*t for t in T], [drop(17-9*t, 6.4-1.0*t)[:, ::-1] for t in T], up=(1, 0, 0)); A.add(f"leg{k}", mir(m-box(p[0], 62, 0, 60, 60, 20), y=sy < 0), "pa_cf", None, "legs"); A.foot(k, f[0], sy*62, -36.6)
        A.add(f"side_light{k}", box(P[0][0] if sx > 0 else P[1][0], sy*111.4, .6, 7, 1.8, 3), "light_red" if sy > 0 and sx > 0 else "light_green" if sx > 0 else "light", .1, "arms", grp="arm_front" if sx > 0 else "arm_rear")
    for s_ in (1, -1):
        A.decal(f"code{s_}", up, on_side(text("QN050", 13.5), -40, 14.0, s_), (0, s_, 0)); A.decal(f"num{s_}", up, on_side(text("07", 13.5), 53, 14.0, s_), (0, s_, 0)); b = bird(10); A.decal(f"bird{s_}", up, on_side(b if s_ < 0 else b.mirror((1, 0, 0)), -68, 14.0, s_), (0, s_, 0))
    A.trim(["belly", "canopy", "glass"], ["light_front", "tail_blade", "antenna", "thermal", "camera", "bezel"]); A.trim(["fin_edge"], ["tail_blade"])
    A.cd = dict(body=.36, arms=1.0, motors=1.0, legs=.6, tail=.45); A.wash = 1.9
    A.how = "two carbon plates 5 mm, two of 1.5 mm; shells, fin and legs printed"; A.weak = "the slimmest cover: boards in two layers, little room to grow, and an arm change opens the frame"
    return A
