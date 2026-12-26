"""QN020 Nano, second draft. The smallest brother of the Micro: a faceted head with one deep eye under a brow, smoked glass over the head, a line of light where the head ends,
a back that falls to a wedge tail with a strobe and two soft fins. Four open rings of one thin skin: a round bore, a twelve-sided lip that leans outwards and turns down at its edge, violet on the lower edge only.
The turned edge keeps the lip round and hides the antennas. A light net under each propeller; GUARD=0 leaves it out. Above, the rings are open."""
from kit import *
MX, MY, RI, RP = 29.9, 42.7, 26.7, 25.5; ZP, ZF, WALL, WR, LEAN = 8.6, -15.0, .55, .6, .03; GUARD = os.environ.get("GUARD", "1") == "1"      # motors, free bore, propeller; propeller plane, ground, wall of the body, wall of the ring
MATERIALS["smoke"] = ((.030, .026, .046), 0.0, .10, 1.27); GLASS = .74
hp = lambda P: Man.hull_points(np.asarray(P, float)); uni = lambda L: Man.batch_boolean(list(L), m3.OpType.Add)
# ---- body: x, roof z and half width, shoulder z y, waist z y, floor z y
ST = [(66, 21.5, 5.6, 15.0, 10.2, 3, 10.6, -7.0, 6.0), (47, 31.4, 8.6, 25.4, 12.8, 3, 13.2, -9.4, 8.4), (32, 34.3, 11.4, 29.5, 14.6, 3, 14.4, -9.6, 9.8), (-47, 27.5, 11.3, 23.0, 14.6, 3, 14.2, -9.6, 9.8), (-66, 13.0, 2.6, 11.0, 4.4, 6, 4.4, 2.0, 2.6)]
def sec(q, d=0.):
    x, zt, yt, zs, ys, zw, yw, zf, yf = q; return [(x, s*y, z) for s in (1, -1) for y, z in ((yt-d*.45, zt-d), (ys-d*1.05, zs-d*.35), (yw-d, zw), (yf-d*.6, zf+d))]
def loft(S, d=0.): return uni([hp(sec(a, d)+sec(b, d)) for a, b in zip(S, S[1:])])
def sq(ap, z): r = ap*math.sqrt(2); return [(r, 0, z), (-r, 0, z), (0, r, z), (0, -r, z)]
core_ = lambda d: hp(sq(19.2-d, -6.4+d)+sq(20.4-d, 1.5)+sq(20.4-d, 5.5)+sq(15.4-d, 11.9-d))                    # diamond in the middle: autopilot and radio, corners between the rings
XF = lambda z: 47.0+(z+9.6)*.27                                                                                  # front plane: the brow stands over the chin
def slant(d): return hp([(XF(z)-d if z < 40 else 0, y, z) for z in (-20, 39) for y in (-40, 40)]+[(-100, y, z) for z in (-20, 39) for y in (-40, 40)])
def win(d=0., back=45.6):
    """the deep eye: six sides, wide at the front"""
    f = [(9.6, 5), (7.4, 17.6), (-7.4, 17.6), (-9.6, 5), (-6.8, -2.2), (6.8, -2.2)]; b = [(6.4, 6), (5.4, 12.4), (-5.4, 12.4), (-6.4, 6), (-5.2, 1.2), (5.2, 1.2)]; g = lambda P: [(y*(1+d/8.), 7+(z-7)*(1+d/8.)) for y, z in P]
    return hp([(XF(z)+(0 if d else .3), y, z) for y, z in g(f)]+[(back-d, y, z) for y, z in g(b)])
def lathe(P, n): return Man.revolve(CS([np.array(P, float)]), n)
lean_ = lambda m, sy: m.warp_batch(lambda v: np.column_stack([v[:, 0], v[:, 1], v[:, 2]-np.clip((v[:, 2]-9.5)/3, 0, 1)*LEAN*sy*v[:, 1]]))      # the lips lean outwards
def ring(sx, sy):
    """one skin: round bore up to the propeller, then a lip with twelve sides that leans outwards; its edge turns down by 2 mm and makes a channel"""
    q = np.radians(np.linspace(0, 90, 7)); R, Z0, ZL = RI, -3.2, 12.8; a, b = 4.0, 4.0; lip = lambda k: [(R+k+(a-0)*(1-math.cos(t)), ZL+(b)*math.sin(t)) for t in q]; wall = WR
    duct = lathe([(R, Z0), (R+wall, Z0), (R+wall, ZL+.2), (R, ZL+.2)], 96); n = 12; c = 1/math.cos(math.pi/n)
    out = lathe([(0, ZL-1.6)]+[(R+wall, ZL-1.6), (R+wall+.25, ZL)]+[((R+wall+a*(1-math.cos(t)))*(1+(c-1)*math.sin(t)), ZL+(b-.35*0)*math.sin(t)-wall*(1-math.cos(t))) for t in q[1:]]+[(0, ZL+b-wall)], n*8)
    inn = lathe([(0, ZL-2), (R, ZL-2)]+[(R+a*(1-math.cos(t)), ZL+b*math.sin(t)) for t in q]+[(0, ZL+b)], 96)
    poly_ = Man.extrude(CS([np.array([((R+a+1.0)*math.cos(2*math.pi*(i+.5)/n), (R+a+1.0)*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])]), 40).translate((0, 0, -10)); gon = lambda r: CS([np.array([(r*math.cos(2*math.pi*(i+.5)/n), r*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)])]); hem = Man.extrude(gon(R+a+1.0)-gon(R+a+1.0-wall*c), 2.0).translate((0, 0, ZL+b-wall-1.9)); m = duct+((out-inn) ^ poly_)+hem
    m = lean_(m, sy).translate((sx*MX, sy*MY, 0))
    return m ^ box(sx*50.04, 0, -50, 100, 300, 100)
def build():
    A = Study(9, "Nano", "deep eye and open rings", "qn020/model.py"); A.fasteners = 2.6; A.bom.update(battery=56.0, plate=.8, glue=1.0, landing=1.0); U = A.unit; P = [(MX, -MY), (-MX, MY), (MX, MY), (-MX, -MY)]; bores = uni([cyl(x, y, -40, 40, RI) for x, y in P])
    out = ((loft(ST) ^ slant(0))+core_(0))-bores; inn = ((loft(ST, WALL) ^ slant(WALL) ^ box(0, 0, -50, 131, 200, 200))+core_(WALL))-uni([cyl(x, y, -40, 40, RI+WR) for x, y in P]); A.sol, A.core = out, inn; up = box(0, 0, .6, 300, 300, 80); cut = lambda x, k: hp([(x+k*(z-10)+q, y, z) for z in (-30, 60) for y in (-60, 60) for q in (0, 120)])     # everything in front of a leaning plane
    skin = (out-inn)-win(); tun = (win(.9)-win()) ^ out; led = box(47, 0, -6.2, 7, 11.5, 2.4, .5) ^ out
    headp, frontp = cut(6.0, .22), cut(37.5, .30); band = headp-cut(7.5, .22); spn = loft(ST)-core_(0)                                                 # head ends here; face; line of light
    mask = (skin ^ frontp)+tun-led; back = skin-frontp; line = back ^ band ^ up ^ spn.translate((0, 0, 0)); hood = (back ^ headp ^ up)-line-core_(.0); rest = back-line-hood
    tail = cut(-61.0, -.25); strobe = rest-tail; rest = rest ^ tail; slots = uni([box(x, 0, 15.6, 1.5, 60, 6.2) for x in (-49.5, -46.3, -43.1, -39.9)])
    hole = box(-35.4, 0, -20, 19, 12.5, 14, 2)+uni([box(x, s*7, -20, 9, 1.6, 14) for x in (2, 14) for s in (1, -1)])
    A.add("shell", (rest ^ up)-slots, "shell", None, "body", grp="skin"); A.add("belly", rest-up-hole, "graphite", None, "body", grp="skin"); A.add("mask", mask, "graphite", None, "body", grp="skin"); A.add("hood", hood, "smoke", None, "body", grp="skin"); A.add("line", line, "violet_light", None, "body", grp="skin"); A.add("strobe", strobe, "light_green", None, "body", grp="skin")
    # ---- rings, webs between them, feet
    R = uni([ring(sx, sy) for sx, sy in QUAD]); web = uni([box(0, s*MY, -3.2, 5.6, 1.0, 17.0) for s in (1, -1)])-bores; legs = []
    for sx, sy in QUAD: q = lambda dx, y, z: (sx*MX+dx, sy*y, z); legs.append(hp([q(-7, MY+RI+.05, .5), q(7, MY+RI+.05, .5), q(-7, MY+RI+WR+.1, .5), q(7, MY+RI+WR+.1, .5), q(-2.2, MY+RI-2.4, ZF+1.4), q(2.2, MY+RI-2.4, ZF+1.4), q(-2.2, MY+RI+.6, ZF+1.4), q(2.2, MY+RI+.6, ZF+1.4)])-cyl(sx*MX, sy*MY, -4.2, 40, RI))
    R = (R+web)-inn; edge_ = lambda d: Man.extrude(poly([(-90, -40), (90, -40), (90, 8+d), (62, 4.2+d), (38, -3.2+d), (21, -3.2+d), (0, 1.5+d), (-21, -3.2+d), (-38, -3.2+d), (-62, 4.2+d), (-90, 8+d)]), 200).rotate((90, 0, 0)).translate((0, 100, 0)); R = R-edge_(0); low = edge_(1.5); A.add("rings", (R-low)-out, "shell", None, "body", grp="skin"); A.add("ring_edge", (R ^ low)-out-uni(legs), "throat", None, "body", grp="skin"); A.add("heels", uni(legs)-box(0, 0, -1.6, 300, 300, 20)-out, "graphite", None, "body", .7, grp="skin")
    for s in (1, -1): A.add(f"fin{s}", hp([(-44, s*7.2, 25.6), (-56, s*5.4, 18.6), (-44, s*8.6, 24.8), (-56, s*6.6, 17.8), (-57.5, s*11.2, 35), (-61.5, s*11.0, 33.6), (-57.5, s*11.9, 34.8), (-61.5, s*11.7, 33.4)])-out, "shell", None, "tail", grp="skin")
    # ---- frame: one printed piece, plate under the boards, four arms, seats, two thin spokes from each motor to the ring
    fr = Man.extrude(CS.square((33, 33), True).offset(1.5, m3.JoinType.Round).rotate(45)-circ(0, 0, 13)-CS.batch_boolean([circ(17.2*math.cos(t), 17.2*math.sin(t), 4.2) for t in np.radians((0, 90, 180, 270))], m3.OpType.Add), 1.4).translate((0, 0, -4.6)); L = [fr]; o6 = lambda a, b: np.array([(a, 0), (.55*a, b), (-.55*a, b), (-a, 0), (-.55*a, -b), (.55*a, -b)])
    for sx, sy in QUAD:
        c = np.array([sx*MX, sy*MY, -2.3]); r = np.array([sx*11.5, sy*13.0, -4.3]); L += [sweep([r, r+(c-r)*.5, c], [o6(4.0, 1.4), o6(3.1, 1.6), o6(3.6, 1.4)]), cyl(sx*MX, sy*MY, -3.6, -.42, 6.6)-cyl(sx*MX, sy*MY, -.41, 3, 9)]; g = math.atan2(sy, 0)
        for da in (-1.05, 1.05): q = c+np.array([26.1*math.cos(g+da), 26.1*math.sin(g+da), 3.4]); L.append(sweep([c, c+(q-c)*.5, q], [o6(2.0, 1.4), o6(1.4, 1.1), o6(1.5, 1.2)]))
    frame_ = uni(L)-uni([cyl(sx*MX+4.5*math.cos(t), sy*MY+4.5*math.sin(t), -6, 2, .85)+cyl(sx*MX+4.5*math.cos(t), sy*MY+4.5*math.sin(t), -6, -2.4, 1.7) for sx, sy in QUAD for t in np.radians((0, 90, 180, 270))])-uni([cyl(sx*MX, sy*MY, -9, 2, 2.2) for sx, sy in QUAD])
    A.add("frame", frame_, "pa_cf", None, "arms"); A.trim(["shell", "belly", "rings", "ring_edge", "mask", "hood"], ["frame"])
    # ---- motors and propellers
    b, bl, sh = [from_cad(q) for q in oro.motor(0, 0, 0, 14.2, 9.0, 1.5, 4.5, mount=(9, 2), base_d=12.4)]; PR = {c: from_cad(oro.prop(0, 0, 0, 51, 35, 5, 8, 3.4, cw=c, chord=8.0, rot=0, bore=1.5), .03) for c in (1, -1)}; t = cyl(0, 0, -10, 20, 60)-cyl(0, 0, -11, 21, RP-4.5)
    for i, (x, y) in enumerate(P):
        at = (x, y, -.4); g = f"rotor{i}"; q = PR[-1 if i < 2 else 1].rotate((0, 0, 15*i)).translate((x, y, ZP)); U("motor", f"motor{i}", b.translate(at), "motor", "motors", 1/4, g); A.add(f"bell{i}", bl.translate(at), "motor", 0, "motors", grp=g); A.add(f"shaft{i}", sh.translate(at), "steel", 0, "motors", grp=g); A.add(f"mring{i}", (cyl(0, 0, 2.6, 3.3, 7.4)-cyl(0, 0, 2, 4, 6.8)).translate(at), "violet_light", .03, "motors", grp=g)
        U("propeller", f"prop{i}", q-t.translate((x, y, ZP)), "blade", "prop", 1/4, g); A.add(f"tip{i}", q ^ t.translate((x, y, ZP)), "throat", 0, "prop", grp=g); A.discs.append((x, y, ZP+1.7, RP))
    # ---- inside
    U("battery", "battery", box(0, 0, -9, 73, 24, 18, 3).rotate((0, -5, 0)).translate((-8.5, 0, 19.7)), "battery"); r45 = lambda m: m.rotate((0, 0, 45))
    U("aio", "aio", r45(box(0, 0, -2.6, 36, 36, 1.4, 3)+box(0, 0, -1.2, 30, 30, 3.4, 1)), "pcb"); U("pluma", "pluma", r45(box(0, 0, 4.2, 30, 30, 1.0, 3)+box(0, 0, 5.2, 22, 22, 4.4, 1)), "pcb")
    U("flow", "flow", box(-35.4, 0, -8.3, 21.6, 16, 6.5, 1), "chip"); U("charge", "charge", box(-46, 0, 2.4, 10, 14, 3), "pcb"); U("rc", "rc", box(-34.5, 0, -.6, 11, 18, 2.6), "pcb")
    U("ave", "ave", box(39.6, 0, -4.5, 1.4, 17.5, 21), "pcb", grp="eye"); A.add("eye_body", box(42.4, 0, 2.8, 4.2, 8.4, 8.4), "chip", 0, grp="eye"); A.add("eye_barrel", axx(44.5, 47.4, 0, 7, 4.6)-axx(46, 48, 0, 7, 3.5), "alu_black", .3, grp="eye"); A.add("eye_lens", ball(42.0, 0, 7, 5.9) ^ axx(45, 49, 0, 7, 3.45), "lens", 0, grp="eye"); A.add("eye_rim", axx(47.42, 48.0, 0, 7, 4.6)-axx(47, 50, 0, 7, 3.9), "aluminium", .1, grp="eye")
    U("led", "led", led, "light", grp="skin2"); A.trim(["belly", "mask"], ["led", "eye_", "ave"])
    arc = lambda s, a0, a1, r: lean_(Man.revolve(CS.circle(r, 16).translate((29.25, 0)), 96, a1-a0).rotate((0, 0, a0)).translate((0, 0, 14.95)), s).translate((MX, s*MY, 0))-box(-50, 0, -50, 100.1, 300, 100)      # in the channel under the lip: nobody sees them from above or from the side
    for s, k, a0, a1, l0, l1 in ((1, "ant868", 0, 160, -70, 0), (-1, "antwifi", -121, -60, -60, 70)): U(k, k, arc(s, a0, a1, .42), "rubber", grp="skin"); A.add(k+"_lead", arc(s, l0, l1, .5), "rubber", 0, "in", grp="skin")
    for k, (sx, sy) in enumerate(QUAD): A.add(f"foot{k}", ball(sx*MX, sy*(MY+RI-.9), ZF+2.2, 2.2) ^ box(0, 0, ZF-1, 300, 300, 2.38), "gold", .3, "legs", grp="skin")
    A.trim(["rings", "belly", "heels"], ["foot", "ant"])
    U("plate", "plate", box(-8, 0, -9.95, 26, 16, .5, 1.5), "aluminium", "body", grp="skin"); A.trim(["belly"], ["plate"])
    U("landing", "landing", box(27, 0, -7.4, 12, 12, 1.0, 1), "pcb"); A.add("landing_lens", box(27, 0, -9.7, 5, 5, 2.2, .8), "lens", 0, "in", grp="in"); hl = box(27, 0, -20, 7, 7, 12.4, 1); [p.update(m=p["m"]-hl) for p in A.parts if p["name"] == "belly"]
    if GUARD:                                                                    # a net under each propeller, lines of 0.4 mm. Nothing stands over them
        for i, (x, y) in enumerate(P): A.add(f"net{i}", uni([cyl(0, 0, 2.7, 3.6, 15.2)-cyl(0, 0, 1.7, 4.7, 14.8)]+[box((7.6+26.9)/2, 0, 2.7, 26.9-7.6, .4, .9).rotate((0, 0, a)) for a in range(22, 382, 45)]).translate((x, y, 0)), "graphite", None, "arms", grp="guard")
        A.trim(["net"], ["rings", "ring_edge", "frame", "shell", "belly", "mask", "hood", "line", "heels", "ant"])
    # ---- code and bird
    sh_ = next(p["m"] for p in A.parts if p["name"] == "shell")
    for s in (1, -1): A.decal(f"code{s}", sh_, on_side(text("QN020", 5.4), -14, 20.0, s, 0) ^ box(0, s*14, 11, 200, 9, 40), (0, s, 0)); A.decal(f"num{s}", sh_, on_side(text("07", 5.4), -29 if s > 0 else 1, 20.0, s, 0) ^ box(0, s*14, 11, 200, 9, 40), (0, s, 0))
    A.decal("bird", next(p["m"] for p in A.parts if p["name"] == "mask"), bird(5).translate((47, 0, 40)) ^ box(0, 0, 18, 200, 60, 40), (0, 0, 1), "shell")
    A.cd = dict(body=.45, arms=.8, motors=1.0, legs=.6, tail=.45); A.wash = 1.0; return A
SIX = dict(three_quarter=(33, 20), front=(0, 5), side=(90, 4), rear=(147, 32), top=(.01, 89), below=(35, -32))
def glassy(A, shoot, path):
    """smoked glass: one picture with the hood and one without it, mixed"""
    from PIL import Image
    keep = A.parts; shoot(A.scene(), path); a = Image.open(path).convert("RGB"); A.parts = [p for p in keep if p["name"] != "hood"]; shoot(A.scene(), path); b = Image.open(path).convert("RGB"); A.parts = keep; Image.blend(b, a, GLASS).save(path, optimize=True)
if __name__ == "__main__":
    A = build(); m = sys.argv[1] if len(sys.argv) > 1 else "q"; mats = lambda: [MATERIALS[k] for k in MATERIALS]
    if m == "hero":
        import photo; glassy(A, lambda M, f: photo.Photo(*M, mats(), 32).shot(f, 32, 18, 1., (1800, 1012), 40, 7), os.path.join(HERE, "nano-hero.png"))
    else:
        L = SIX.items() if m == "six" else (("q0", (33, 20)), ("q1", (90, 4)), ("q2", (147, 32)), ("q3", (0, 5)), ("q4", (35, -32)))
        if m == "q": MATERIALS["smoke"] = ((.05, .045, .08), 0.0, .10, 1.27); M_ = A.scene(); sc = render.Scene(*M_, mats()); [sc.shot(os.path.join(HERE, "render", f"q_nano{n}.png"), az, el, 1.0, (900, 600), 1) for n, (az, el) in L]; sys.exit()
        for n, (az, el) in L: glassy(A, lambda M, f: render.Scene(*M, mats()).shot(f, az, el, 1.0, (1200, 760) if m == "six" else (900, 600), 5 if m == "six" else 2), os.path.join(HERE, "render", f"nano_{n}.png" if m == "six" else f"q_nano{n}.png"))
