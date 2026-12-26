"""3 HALO. Four rings tie the arms together and guard the propellers; a round body hangs in the middle with one big eye."""
from kit import *
def build():
    A = Study(3, "halo", "four rings are the frame, the body hangs between them"); X, Y = 69.2, 105.0; P = [(X, -Y), (-X, Y), (X, Y), (-X, -Y)]
    sec = [(65.8, 15.4), (67.0, 15.0), (68.0, 16), (68.3, 24), (69.2, 30.6), (68.9, 32.2), (67.4, 32.8), (66.2, 31.6), (65.6, 28)]
    rg = Man.revolve(poly(sec), 144); hl = Man.revolve(poly([(66.5, 32.2), (68.7, 32.2), (68.5, 33.5), (66.8, 33.5)]), 144)
    link = [box(0, s*Y, 16, 12, 24, 10, 3)-cyl(X, s*Y, 0, 60, 66.6)-cyl(-X, s*Y, 0, 60, 66.6) for s in (1, -1)]
    rings = Man.batch_boolean([rg.translate((x, y, 0)) for x, y in P]+link, m3.OpType.Add); hal = Man.batch_boolean([hl.translate((x, y, 0)) for x, y in P], m3.OpType.Add)
    A.add("rings", rings-hal, "shell", None, "rings"); fr = box(100, 0, 0, 200, 500, 100); A.add("halo_front", hal ^ fr, "light", None, "in"); A.add("halo_rear", hal-fr, "violet_light", None, "in")
    # body: smooth, round
    def se(w, t, b, n=2.9, k=44):
        a = np.linspace(0, 2*math.pi, k, endpoint=False); c, s = np.cos(a), np.sin(a); y = w*np.sign(c)*np.abs(c)**(2/n); z = np.sign(s)*np.abs(s)**(2/n); return np.column_stack([y, np.where(z > 0, z*t, z*b)-10])
    R = [(-92, se(6, 6, 6)), (-88, se(16, 12, 14)), (-76, se(28, 21, 23.5)), (-56, se(37, 25.4, 28.6)), (-30, se(41, 27.2, 29.8)), (0, se(41.8, 27.6, 30)), (32, se(41, 26.8, 29.8)), (50, se(35, 24.4, 28)), (63, se(27, 20.6, 25.5)), (68, se(23, 19.4, 23.5))]
    o, i = shell(R, 1.3, 2.5); EZ = -6.0
    ho = axx(48, 74, 0, EZ, 20.5, 19.6); hi = axx(46, 73, 0, EZ, 19.3, 18.4); o = o+ho; i2 = i+hi
    arms2 = []
    for sx, sy in QUAD:
        a, b = np.array([sx*17., sy*36.6]), np.array([sx*X, sy*Y]); arms2 += [bar2(a, b, 17, 11), circ(sx*X, sy*Y, 14.2)]
    c = CS.batch_boolean(arms2+[box2(0, 36.6, 62, 5.2), box2(0, -36.6, 62, 5.2)], m3.OpType.Add).offset(-3, m3.JoinType.Round).offset(6, m3.JoinType.Round).offset(-3, m3.JoinType.Round); c = c-CS.batch_boolean([circ(x, y, 3.2) for x, y in P], m3.OpType.Add)
    ar = Man.extrude(c, 4); A.add("arm_plates", ar, "carbon", None, "arms")
    # rising spokes from the motor to the ring
    for k, (x, y) in enumerate(P):
        sx, sy = np.sign(x), np.sign(y); base = math.atan2(-sy*(Y-36.6), -sx*(X-17)); L = []
        for da in (0, 2*math.pi/3, -2*math.pi/3):
            u = np.array([math.cos(base+da), math.sin(base+da), 0]); q = np.array([x, y, 0]); r0 = 15 if da else 44
            L.append(sweep([q+u*r0+np.array([0, 0, 2.2 if da else 5]), q+u*(r0+(66.6-r0)*.45)+np.array([0, 0, 5.2 if da else 8]), q+u*66.8+np.array([0, 0, 17.6])], [ell(3.6, 1.9), ell(3.2, 1.8), ell(4.2, 1.9)]))
        L.append(cyl(x, y, .2, 3.9, 16.6)-cyl(x, y, -1, 5, 14.3)); A.add(f"spokes{k}", Man.batch_boolean(L, m3.OpType.Add)-ar-rings, "pa_cf", None, "arms", grp="arm_plates")
    A.rotors(P, 4.0)
    sh = o-i2-ar.translate((0, 0, .25))-ar.translate((0, 0, -.25))-ar
    lid = Man.extrude(poly(curve([(48, 0), (38, 20), (0, 25), (-44, 18), (-60, 0), (-44, -18), (0, -25), (38, -20)], 12)), 60)
    up = box(0, 0, -4, 400, 200, 60); th = axx(40, 100, 0, -29.0, 5.4)
    A.add("glass", sh ^ lid, "visor"); A.add("canopy", (sh ^ up)-lid, "shell"); A.add("belly", (sh-up)-th-box(-62, 0, -60, 25, 14, 35), "graphite")
    # the eye
    A.add("eye_light", axx(72.2, 74.2, 0, EZ, 18.2)-axx(70, 80, 0, EZ, 15.6), "light", 1.5); A.add("eye_glass", axx(71.0, 73.4, 0, EZ, 15.4, 14.8)-axx(70, 80, 0, EZ, 8.1), "visor"); A.add("eye_rim", axx(71, 75.0, 0, EZ, 8.0)-axx(70, 80, 0, EZ, 6.4), "aluminium", None, grp="camera")
    A.eye(74.4, 0, EZ); A.eye(68.6, 0, -29.0+3.4 if False else -26.4, 0, 4.7, "thermal")
    A.cells([(-35.1, y, z) for y in (-21.9, 0, 21.9) for z in (-24.4, -2.6)])
    V = (90, 0, 90)
    A.boards(dict(computer=(40.5, 0, -13, V), video=(50, 0, -13, V), autopilot=(-40, 0, -11, V), pluma=(-48.5, 0, -12, V), halt=(-57, 0, -10.5, V), switch=(-64, 0, -9.5, V), charge=(-71, 0, -12, V), ave=(-77.5, 0, -12, V), flow=(-63.0, 0, -31.8), gnss=(-53.8, 0, 8.3), rid=(0, 0, 12.7), rc=(4, -36.8, -14, (90, 0, 0))))
    antennas(A, [((-79, 0, 6), (-.30, 0, .954), 84, 17, 4.0, "ant868", 82)]); A.unit("antwifi", "ant_short", rod((46, -28, -22), (46, -28, 6), .5), "rubber")
    for k, (sx, sy) in enumerate(QUAD):
        a = np.array([17., 36.6]); b = np.array([X, Y]); t = (62-36.6)/(Y-36.6); q = a+(b-a)*t; p, f = np.array([sx*q[0], sy*62., -.05]), np.array([sx*50., sy*62, -53]); T = np.linspace(0, 1, 7)
        A.add(f"leg{k}", sweep([p+(f-p)*t for t in T], [ell(7.0-3.2*t**.7, 4.4-1.2*t**.7)[:, ::-1] for t in T], up=(1, 0, 0))-ar, "graphite", None, "legs"); A.foot(k, sx*50., sy*62., -52.6)
    for s_ in (1, -1): A.decal(f"code{s_}", rings, on_side(text("QN050", 13.5), -X, 23.4, s_).translate((0, s_*130, 0)) ^ box(0, s_*(Y+45), 0, 500, 90, 60), (0, s_, 0), t=.4); b = bird(9.5); A.decal(f"bird{s_}", o, on_side(b if s_ < 0 else b.mirror((1, 0, 0)), 4, 6.0, s_), (0, s_, 0)); A.decal(f"num{s_}", rings, on_side(text("07", 13.5), X, 23.4, s_).translate((0, s_*130, 0)) ^ box(0, s_*(Y+45), 0, 500, 90, 60), (0, s_, 0), t=.4)
    A.trim(["belly", "canopy", "glass"], ["eye", "camera", "thermal", "tail_blade", "antenna"])
    A.cd = dict(body=.33, arms=1.0, rings=.8, motors=1.0, legs=.6, tail=.45); A.wash = 1.6
    A.how = "carbon plate 4 mm for the arms; rings in 8 half pieces and round body printed"; A.weak = "the rings weigh and brake: the first to leave the air, and side wind pushes it most"
    return A
