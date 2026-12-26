"""2 MANTA. Body and arms are one smooth wing, like a ray: two horns, a mouth with two eyes, a tail."""
from kit import *
def build():
    A = Study(2, "manta", "one continuous surface, like a ray"); P = [(88, -101), (-86, 101), (88, 101), (-86, -101)]
    H = [(113, 20), (129, 23.5), (136, 30), (121, 39), (106, 56), (100, 76), (103, 92), (102.5, 106), (94, 115.5), (82, 116), (73.5, 107), (69, 94), (57, 84), (30, 77), (0, 74.5), (-30, 77), (-56, 84), (-68, 94), (-72, 107), (-81, 116), (-92, 116), (-100.5, 107), (-100, 92), (-97, 70), (-98, 48), (-106, 28), (-122, 13), (-139, 5.0)]
    O = curve(H+[(x, -y) for x, y in H[::-1]], 9)
    sm = lambda t: np.clip(t, 0, 1)**2*(3-2*np.clip(t, 0, 1))
    zc = lambda x, y: 7.5*(np.abs(y)/100)**2
    def th(d, x, y):
        k = 1-.60*sm((np.abs(y)-64)/26); k = k*(1-.42*sm((np.abs(x)-88)/34)*(np.abs(y) < 60)); w = 19.0; return 14.3*np.sqrt(np.maximum(1-(1-np.minimum(d, w)/w)**2, 0))*k+.02
    O1 = np.array(poly(O).offset(-1.3, m3.JoinType.Round).to_polygons()[0])
    out = pillow(O, lambda d, x, y: zc(x, y)+th(d, x, y), lambda d, x, y: zc(x, y)-th(d, x, y))
    inn = pillow(O1, lambda d, x, y: zc(x, y)+np.maximum(th(d+1.3, x, y)-1.25, .05), lambda d, x, y: zc(x, y)-np.maximum(th(d+1.3, x, y)-1.25, .05))
    big = [(-200, -160), (200, -160), (200, 160), (-200, 160)]; cut = lambda dz: pillow(big, lambda d, x, y: zc(x, y)+dz, lambda d, x, y: 0*x-60, 5.0)
    def sq(a, b, n=3.0): t = np.linspace(0, 2*math.pi, 36, endpoint=False); c, s = np.cos(t), np.sin(t); return np.column_stack([a*np.sign(c)*abs(c)**(2/n), b*np.sign(s)*abs(s)**(2/n)])
    # the mouth: a rounded frame with both cameras
    F = [(84, sq(24.5, 11.4)), (104, sq(25.6, 12.9)), (117, sq(24.8, 12.7))]; mo = loft_x(F); mi = loft_x([(x-(.5 if x < 90 else -.5), inset(p, 1.3)) for x, p in F])
    out2 = out+mo-Man.batch_boolean([cyl(x, y, 12.55, 60, 15.3) for x, y in P], m3.OpType.Add); inn2 = inn+mi; skin_ = out2-inn2
    pmt = Man.batch_boolean([cyl(x, y, 8.3, 12.5, 14.35) for x, y in P], m3.OpType.Add); pads = Man.batch_boolean([cyl(x, y, 4, 12.6, 20, 15.2) for x, y in P], m3.OpType.Add); post = Man.batch_boolean([cyl(x, y, 3, 60, 14.4) for x, y in P], m3.OpType.Add)
    low = cut(-.9); hi = cut(.9); lid = Man.extrude(poly(curve([(74, 0), (60, 21), (0, 30), (-58, 19), (-84, 0), (-58, -19), (0, -30), (60, -21)], 12)), 90)
    edge = skin_ ^ (hi-low) ^ (out2-Man.extrude(poly(O).offset(-1.35, m3.JoinType.Round), 100).translate((0, 0, -50)))
    front = box(150, 0, -50, 200, 400, 100); edge = edge-box(112, 0, -50, 14, 42, 100)
    top = (skin_-hi+(pads-inn2-post.translate((0, 0, 9.4))-pmt))-lid; glass_ = (skin_-hi) ^ lid; bot = (skin_ ^ low)-box(-58, 0, -40, 25, 14, 34)
    A.add("canopy", top-edge-(skin_ ^ (hi-low))-low, "shell", None, "wing"); A.add("glass", glass_, "visor", None, "wing"); A.add("belly", bot, "graphite", None, "wing")
    mid = (skin_ ^ (hi-low))-edge; A.add("rim", mid, "shell", None, "wing"); A.add("edge_front", edge ^ front, "light", None, "wing"); A.add("edge_rear", edge-front, "throat", None, "wing")
    # carbon skeleton inside
    c = CS.batch_boolean([bar2((sx*44, sy*70), (x, y), 15, 15) for (x, y) in P for sx, sy in ((np.sign(x), np.sign(y)),)]+[circ(x, y, 13) for x, y in P], m3.OpType.Add)
    sk = Man.extrude(c, 3.0).translate((0, 0, 5.2)) ^ inn2; A.add("skeleton", sk, "carbon", None, "in")
    ro = [cyl(x, y, 8.3, 12.5, 14.25) for x, y in P]; A.add("mounts", [r-cyl(x, y, 0, 40, 11.5) for r, (x, y) in zip(ro, P)], "aluminium", 12, "in", grp="skeleton")
    A.rotors(P, 12.65, spin=True)
    A.cells([(-35.1, y, 0) for y in (-54.75, -32.85, -10.95, 10.95, 32.85, 54.75)])
    A.boards(dict(computer=(52, 0, 5.2, (0, 0, 90)), video=(53, 0, -5.6, (0, 0, 90)), halt=(55, 48.5, 2.6, (0, 0, 90)), charge=(53, -49, 2.2, (0, 0, 90)), autopilot=(-55, 0, 5), switch=(-52, 33, 2), ave=(-52, -31, 2, (0, 0, 90)), pluma=(-89, 14, 1.4), gnss=(-87, -13.5, 2.4), rid=(-78, -33, 1.2, (0, 0, 90)), flow=(-58, 0, -6.4), rc=(76, 22, 0)))
    A.add("face", loft_x([(112.2, inset(F[2][1], 1.5)), (113.4, inset(F[2][1], 1.5))])-axx(100, 130, 9.6, 0, 6.2)-axx(100, 130, -9.6, 0, 4.9), "visor", None, "in")
    A.eye(114.4, 9.6, 0); A.eye(114.4, -9.6, 0, 0, 4.7, "thermal")
    # tail: both antennas
    ax = np.array([-.62, 0, .785]); antennas(A, [((-128, 0, 2), ax, 85, 13, 4.2, "ant868", 82)]); A.unit("antwifi", "ant_short", rod((-118, 0, -5), (-118, 0, 5), .5), "rubber")
    for k, (sx, sy) in enumerate(QUAD):
        T = np.linspace(0, 1, 7); p, f = np.array([sx*56., sy*70, -2]), np.array([sx*50., sy*62, -40]); m = sweep([p+(f-p)*t+np.array([0, sy*3*math.sin(math.pi*t), 0]) for t in T], [ell(8.5-4.3*t**.6, 5.0-1.4*t**.6, 20)[:, ::-1] for t in T], up=(1, 0, 0)); A.add(f"leg{k}", m-out2, "graphite", None, "legs"); A.foot(k, f[0], f[1], -39.6)
    A.decal("code", top+glass_, text("QN050", 14).rotate((0, 0, 90)).translate((-6, 52, 35)), (0, 0, 1)); A.decal("num", top+glass_, text("07", 14).rotate((0, 0, 90)).translate((-6, -52, 35)), (0, 0, 1)); A.decal("bird", glass_, bird(11).translate((60, 0, 35)), (0, 0, 1), "shell")
    A.trim(["canopy", "rim", "belly", "edge"], ["mounts", "tail_blade", "antenna"]); A.trim(["canopy", "belly", "rim"], ["edge", "face"])
    A.cd = dict(wing=.26, body=.3, arms=.6, motors=1.0, legs=.5, tail=.45); A.wash = 1.2
    A.how = "top and bottom each in 4 printed pieces glued on a carbon skeleton; later one moulded shell"; A.weak = "the wing sits under the propellers and catches side wind; a broken wing tip means a new shell"
    return A
