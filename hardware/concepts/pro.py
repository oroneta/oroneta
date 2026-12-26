"""QN210 PRO, second round. A dark, calm machine: broad head with two deep eyes under a brow, one tense line from the head to the tail, arms that grow
out of a broad shoulder, short strong legs with one bend and a real foot. They still meet the cups of Nest L."""
from kit import *
P = [(285., -360.), (-285., 360.), (285., 360.), (-285., -360.)]; RP = 266.7; ZM = 66.0; ZF = -192.0; FX, FY = 165., 190.
if os.environ["FINISH"] == "dark": MATERIALS["graphite"] = ((.026, .026, .034), 0.0, .50, MATERIALS["graphite"][3])
def hexa(x, zt, w1, z1, w2, zm, w3, zl, zb, wb):
    """half outline from the top middle to the bottom middle: roof, shoulder, waist, keel"""
    return x, sym([(0, zt), (w1, z1), (w2, zm), (w3, zl), (wb, zb), (0, zb)])
def build(sensor="mid360"):
    A = Study(2, "pro", "heavy and calm", "qn210/model.py"); B = A.bom; A.fasteners = 95.0
    for k in ("computer", "ai"): B.pop(k)
    B["jetson"] = 28+49+5+43.; B["ave"] = 3.; B["front_camera"] = 8.
    if sensor == "mid360": B["lidar"] = 265.
    if sensor == "os0": B["lidar"] = 447.
    U = lambda key, name, m, mat, g="in", share=1.0, grp=None: A.unit(key, name, m, mat, g, share, grp)
    # ---- hull. x, roof height, half width of the roof, its height, half width of the shoulder, its height, waist, lower edge, keel, half width of the keel
    R = [hexa(-306, 50, 30, 45, 47, 14, 45, -12, -36, 26), hexa(-222, 60, 36, 53, 64, 19, 62, -24, -50, 42), hexa(-140, 66, 42, 58, 86, 26, 89, -28, -67.5, 78), hexa(-60, 68, 45, 59, 90, 27, 91, -32, -67.5, 80),
         hexa(20, 66, 46, 57, 90, 27, 91, -32, -67.5, 80), hexa(85, 60, 44, 51, 87, 23, 89, -32, -67.5, 80), hexa(130, 54, 40, 46, 73, 17, 72, -28, -58, 54), hexa(180, 45, 34, 39, 58, 11, 55, -22, -42, 40), hexa(232, 33, 27, 29, 44, 6, 40, -16, -26, 30)]
    out, inn = shell(R, 1.7, 9, (1.7, 1.7)); skin = out-inn
    split = box(0, 0, 1.0, 900, 400, 300)
    vis = Man.extrude(poly([(250, 70), (150, 70), (128, 30), (30, 0), (128, -30), (150, -70), (250, -70)]), 300)                    # dark glass over the whole head
    ca = math.radians(7); cb0, cd_ = np.array([-134., 0, -3.]), np.array([-math.cos(ca), 0, math.sin(ca)]); capx = lambda a, b, r: rod(cb0+cd_*a, cb0+cd_*b, r)
    chute = capx(0, 165, 37.5); hole = capx(150, 260, 39.2); tailcut = capx(168.5, 400, 130); out = out-tailcut; inn = inn-capx(166.7, 400, 130); skin = out-inn; lid = (out ^ capx(165.4, 168.5, 38.4))
    top = (skin ^ split)-vis-hole; glass = (skin ^ split ^ vis); bot = (skin-split)-hole
    # face: the brow stands forward, the eyes lie deep in one dark slot
    lean = rod((231, -200, 34), (231, 200, 34), .1); fc = Man.extrude(poly([(300, 60), (231, 60), (216, -80), (300, -80)]), 300).rotate((90, 0, 0)).translate((0, 150, 0))      # leaning plane: top forward
    slot = Man.extrude(CS.batch_boolean([poly([(-35, 1), (-28, 20), (28, 20), (35, 1), (24, -9), (-24, -9)])], m3.OpType.Add), 60).rotate((90, 0, 90)).translate((213, 0, 3)); EX = 215.0
    outn = out-fc; inn2 = inn-box(312+0, 0, -100, 200, 300, 300)-(Man.extrude(poly([(300, 60), (227.5, 60), (212.5, -80), (300, -80)]), 300).rotate((90, 0, 0)).translate((0, 150, 0)))
    pocket = Man.extrude(poly([(-37.5, 1), (-30, 22.5), (30, 22.5), (37.5, 1), (26, -11.5), (-26, -11.5)]), 24).rotate((90, 0, 90)).translate((206, 0, 3)) ^ outn
    eyes = Man.batch_boolean([axx(190, 240, s*14.5, 9, 9.2) for s in (1, -1)], m3.OpType.Add)
    top = (top-fc); bot = bot-fc; plug = (outn-inn2) ^ box(300, 0, -80, 174, 300, 200); face = ((plug ^ split)+pocket)-slot-eyes; glass = (glass-fc)-face-slot-eyes; face = face-glass; bot = bot-slot-pocket
    chin = ((plug-split)-pocket-slot-eyes); bot = (bot+chin); top = top-glass-face
    A.add("canopy", top, "shell", None, "body"); A.add("glass", glass, "visor", None, "body"); A.add("face", face, "visor", None, "body")
    # belly: middle part open to the battery, which is its own cooled wall
    A.add("belly", bot, "graphite", None, "body")
    A.unit("parachute", "chute", chute, "alu_black", "in", grp="chute"); A.add("chute_lid", lid, "graphite", 0, "body", grp="chute"); A.add("chute_ring", (out ^ capx(166.6, 168.5, 40.6))-capx(150, 170, 39.3), "violet_light", .5, "body", grp="chute"); top_hole = capx(160, 170, 40.7); q_ = next(p for p in A.parts if p["name"] == "canopy"); q_["m"] = q_["m"]-top_hole
    # ---- structure: two carbon plates, the shoulder between them
    pl = poly([(150, 40), (118, 62), (84, 80), (-100, 80), (-128, 66), (-128, -66), (-100, -80), (84, -80), (118, -62), (150, -40)]).offset(-1.8, m3.JoinType.Miter)
    holes = CS.batch_boolean([circ(x, y, 13) for x in (-62, 20, 58) for y in (0,)]+[circ(110, 0, 18)], m3.OpType.Add)
    A.add("plate_low", (Man.extrude(pl-holes, 2.0).translate((0, 0, -2.0))) ^ inn, "carbon", None, "in", grp="frame")
    # ---- arms
    C0 = np.array([92., 74., 17.]); J = np.array([112., 104., 23.]); M0 = np.array([285., 360., ZM-13.]); u = (M0-J)/np.linalg.norm(M0-J); La = np.linalg.norm(M0-J); ZB = ZM
    foot = np.array([FX, FY, ZF]); top_leg = J+u*218-np.array([0, 0, 4.]); dl = foot-top_leg; Ll = np.linalg.norm(dl)
    oct_ = lambda a, b, c=.42: np.array([(a, b*c), (a*c, b), (-a*c, b), (-a, b*c), (-a, -b*c), (-a*c, -b), (a*c, -b), (a, -b*c)])[::-1]
    # shoulder: one long shape, broad at the hull, that becomes the sleeve of the arm
    JR = J+u*22; SH = [(np.array([48., 40., 0.]), oct_(62, 25)), (np.array([70., 66., 8.]), oct_(50, 24.5)), (np.array([91., 86., 16.]), oct_(36, 22.5)), (J, oct_(27, 20.5)), (JR, oct_(23, 19))]
    shoulder = sweep([p for p, _ in SH], [q for _, q in SH]); shi = sweep([p for p, _ in SH], [inset(q, 1.4) for _, q in SH])
    SL = [(JR+u*8, oct_(22.6, 18.7)), (J+u*70, oct_(20, 17)), (J+u*130, oct_(17.5, 15.5)), (J+u*186, oct_(16.2, 15))]; sleeve = sweep([p for p, _ in SL], [q for _, q in SL])-sweep([p-u*.5 if i == 0 else p+u*.5 for i, (p, _) in enumerate(SL)], [inset(q, 1.0) for _, q in SL])
    tube_ = rod(J-u*22, M0-u*16, 12.5)-rod(J-u*30, M0, 11.0); tsol = rod(J-u*22, M0+u*0, 12.65)
    jo = sweep([JR+u*.4, JR+u*7.6], [oct_(23.8, 19.8), oct_(23.6, 19.6)])-rod(J-u*4, J+u*60, 12.65)
    # nacelle: ESC and motor seat in one long drop under the motor
    S_ = np.linspace(0, 1, 9); n0, n1 = M0-u*128, M0+u*42; nw = lambda t: 20*math.sin(math.pi*min(1, max(0, t*.93+.035)))**.62
    nac = sweep([n0+(n1-n0)*t+np.array([0, 0, -7-5*math.sin(math.pi*t)]) for t in S_], [oct_(max(3, nw(t)*1.05), max(3, nw(t)*.95), .5) for t in S_]); seat = cyl(M0[0], M0[1], ZM-24, ZM-.05, 31, 34.2)
    esc_c = M0-u*66; eang = math.degrees(math.atan2(u[1], u[0])); esc = box(0, 0, -7, 73, 30, 14, 2).rotate((0, -math.degrees(math.asin(u[2])), eang)).translate(tuple(esc_c+np.array([0, 0, -9.0])))
    # leg: two straight pieces and one bend. A blade section, wide in side view and thin from the front, so that it does not brake
    knee = np.array([FX+7, FY+9, ZF+76.]); ft = np.array([FX, FY, ZF+17.]); sec = lambda c, h, e=0: np.array([(.5, .06), (.30, .40), (.05, .5), (-.30, .32), (-.5, .05), (-.5, -.05), (-.30, -.32), (.05, -.5), (.30, -.40), (.5, -.06)])*[c-2*e, h-2*e]
    LP = [(top_leg+np.array([0, 0, -7.]), 60, 27), (knee, 46, 21), (ft, 35, 18)]; turn = lambda q: np.column_stack([q[:, 1], q[:, 0]])[::-1]
    def legs_(e):
        V = []
        for c, L, h in LP: q = sec(L, h, e); V += [c+np.array([a, b, 0]) for a, b in q]                       # horizontal cuts: the bend stays crisp
        return loft_v(np.array(V), 10)
    leg, legi = legs_(0), legs_(1.5); lt = None
    shoe = Man.hull(box(FX, FY, ZF+1.5, 40, 26, 7)+box(FX, FY, ZF+17, 33, 18, .5)+box(FX, FY, ZF, 27, 17, 1)); lshoe = shoe; lm = leg-shoe; lb = sweep([LP[0][0], knee, ft], [ell(4.5, 13)[::-1]]*2+[ell(4.5, 11)[::-1]], up=(1, 0, 0))
    for k, (sx, sy) in enumerate(QUAD):
        T = lambda m: mir(m, sx < 0, sy < 0); g = f"arm{k}"
        A.add("shoulder_"+g, T(shoulder-shi)-out, "shell", None, "arms", grp=g); A.add("sleeve_"+g, T(sleeve-nac-esc), "shell", None, "arms", grp=g)
        A.add("arm_"+g, T(tube_)-T(esc), "carbon", None, "in", grp=g)
        U("joint", "joint_"+g, T(jo), "alu_black", "arms", 1/4, g)
        U("esc", "esc_"+g, T(esc), "alu_black", "in", 1/4, g)
        A.add("nacelle_"+g, T((nac+seat)-tsol-esc), "graphite", None, "arms", .34, grp=g)
        A.add("leg_"+g, T(lm-legi-nac-seat-sleeve)-T(tsol), "shell", None, "legs", grp=g); A.add("legtube_"+g, T(lb)-T(nac)-T(tsol), "carbon", None, "in", .22, grp=g)
        A.add("shoe_"+g, T(lshoe-ball(FX, FY, ZF, 9.2)), "graphite", None, "legs", .6, grp=g); A.add(f"foot{k}", T(ball(FX, FY, ZF+2, 9.0) ^ box(FX, FY, ZF-14, 40, 40, 14)), "gold", 8, "legs", grp=g)
    # ---- motors and two-blade propellers
    b, bl, sh_ = [from_cad(q) for q in oro.motor(0, 0, 0, 67.2, 26, 6, 9, base_d=44)]; PR = {}
    for cw in (1, -1): q = from_cad(oro.prop(0, 0, 26.2, 533.4, 160, 2, 26, 8, cw=cw, chord=42, rot=0, bore=6), .08); t = cyl(0, 0, 0, 80, 400)-cyl(0, 0, -1, 81, RP-24); PR[cw > 0] = (q-t, q ^ t)
    for i, (x, y) in enumerate(P):
        cw = 1 if i < 2 else -1; at = (x, y, ZM); g = f"rotor{i}"; q, t = PR[cw > 0]; rot = (0, 0, [62, 118, 152, 28][i])
        U("motor", f"motor{i}", b.translate(at), "motor", "motors", 1/4, g); A.add(f"bell{i}", bl.translate(at), "motor", 0, "motors", grp=g); A.add(f"shaft{i}", sh_.translate(at), "steel", 0, "motors", grp=g); A.add(f"ring{i}", (cyl(0, 0, 3.0, 4.6, 34.0)-cyl(0, 0, 2, 6, 32.6)).translate(at), "violet_light", .4, "motors", grp=g)
        U("propeller", f"prop{i}", q.rotate(rot).translate(at), "blade", "prop", 1/4, g); A.add(f"tip{i}", t.rotate(rot).translate(at), "throat", 0, "prop", grp=g); A.discs.append((x, y, ZM+30, RP))
    # ---- inside
    for s in (1, -1): U("battery", f"battery{s}", box(-18, s*38.6, -64.0, 193, 76, 59, 3), "battery", "in", 1/2, "pack")
    U("autopilot", "autopilot", box(29, 38, 3, 70, 60, 34, 2), "belly"); U("jetson", "jetson", box(20, -41, 3, 91, 61, 21, 1), "pcb", grp="jet"); A.add("jetson_fins", Man.batch_boolean([box(18+i*4.6, -41, 24.4, 1.4, 38, 13) for i in range(-5, 6)]+[box(18, -41, 24, 58, 38, 3)], m3.OpType.Add), "aluminium", 0, "in", grp="jet")
    U("gnss", "gnss", box(-62, 0, 3, 48, 34, 20, 2), "belly", grp="gnss"); A.add("helix", cyl(-62, 0, 23, 53, 13.75), "belly", 0, "in", grp="gnss")
    U("power", "power", box(-62, 45, 3, 40, 40, 18, 1), "chip"); U("radio", "radio", box(-108, 44, 3, 36, 36, 8), "pcb"); U("ave", "ave", box(-108, -34, 3, 21, 18, 4), "pcb"); U("charge", "charge", box(-62, -46, 3, 22, 45, 10), "pcb")
    U("halt_switch", "switch", box(106, 0, -18, 50, 40, 12, 1), "chip", grp="sw"); A.add("switch_plate", box(110, 0, -5.6, 56, 74, 2.0), "aluminium", None, "in", grp="sw")
    U("halt", "halt", box(104, 0, 3, 34, 30, 9), "throat"); U("video", "video", box(118, 0, 15, 60, 45, 12), "aluminium"); U("rid", "rid", box(160, 0, 5, 30, 14, 6), "throat"); U("rc", "rc", box(160, 18, 4, 18, 11, 3), "pcb")
    U("speaker", "speaker", axx(82, 110, 0, -40, 14, 20).rotate((0, 0, 0)) ^ inn, "chip", "in")
    U("thermal", "thermal", box(194, 14.5, -1, 10, 20, 20), "chip", grp="eyeL"); A.add("thermal_lens", axx(199, 215, 14.5, 9, 8.2)-axx(212.5, 217, 14.5, 9, 6.6), "alu_black", 0, "in", grp="eyeL"); A.add("thermal_glass", ball(205, 14.5, 9, 9) ^ axx(206, 217, 14.5, 9, 6.5), "lens", 0, "in", grp="eyeL")
    U("front_camera", "frontcam", box(194, -14.5, -1, 10, 20, 20), "pcb", grp="eyeR"); A.add("front_barrel", axx(199, 215, -14.5, 9, 8.2)-axx(212.5, 217, -14.5, 9, 6.6), "alu_black", 0, "in", grp="eyeR"); A.add("front_glass", ball(205, -14.5, 9, 9) ^ axx(206, 217, -14.5, 9, 6.5), "lens", 0, "in", grp="eyeR")
    for s in (1, -1): A.add(f"eye_rim{s}", axx(215.05, 216.4, s*14.5, 9, 9.1)-axx(210, 220, s*14.5, 9, 7.9), "alu_black", .6, "in", grp="eyeL" if s > 0 else "eyeR")
    U("light", "light", box(219, 0, -15.5, 8, 34, 5, 1) ^ outn, "light"); A.trim(["belly", "face"], ["light"])
    # ---- outside: two 360 lenses, gimbal, lidar
    def fish(name, x, z, up):
        T = lambda m: (m if up else m.rotate((180, 0, 0))).translate((x, 0, z)); hs = T(cyl(0, 0, -16, 3, 17, 14)-cyl(0, 0, -20, 4, 10.6))
        U("fisheye", name, T(box(0, 0, -20, 24, 25, 1.6)), "pcb", "in", 1/2, name); A.add(name+"_barrel", T(cyl(0, 0, -18.4, 4, 10.4)), "alu_black", 0, "in", grp=name); A.add(name+"_lens", T(ball(0, 0, 1, 9.0) ^ cyl(0, 0, 4, 14, 9)), "lens", 0, "in", grp=name); return hs
    hs = fish("eye_top", 118, 63, True); A.add("eye_top_ring", hs-inn-top-glass, "graphite", None, "body", grp="eye_top"); hb = fish("eye_low", -10, -87, False); A.add("eye_low_ring", hb-out, "graphite", None, "body", grp="eye_low")
    GX, gz = 166., -44.; T = lambda m: m.translate((GX, 0, gz)); hz = -76.0                                  # axis of the head under the plate
    base = Man.extrude(poly([(-34, 18), (-20, 32), (20, 32), (34, 18), (34, -18), (20, -32), (-20, -32), (-34, -18)]), 5).translate((0, 0, -5))
    A.add("gimbal_plate", T(base)-out, "carbon", None, "in", grp="gim"); damp = Man.batch_boolean([cyl(x*22, y*20, -12, -5, 4.5) for x, y in QUAD], m3.OpType.Add); A.add("gimbal_damp", T(damp), "rubber", 0, "in", grp="gim")
    neck = cyl(0, 0, -28, -5, 19, 23)+Man.hull(box(-4, 0, -40, 44, 46, 14, 8)+box(-6, 45, -40, 34, 9, 12, 3))
    fork = Man.hull(box(-6, 45, -44, 34, 9, 6, 3)+Man.cylinder(9, 21, 21, 48).rotate((90, 0, 0)).translate((-2, 49.5, hz)))
    U("gimbal", "gimbal", T(neck), "alu_black", "gimbal", grp="gim"); A.add("gimbal_arm", T(fork), "alu_black", 0, "gimbal", grp="gim"); A.add("gimbal_cap", T(Man.cylinder(1.2, 15, 15, 48).rotate((90, 0, 0)).translate((-2, 50.8, hz))), "aluminium", 0, "gimbal", grp="gim")
    hp = [(-37, 14), (-28, 25), (20, 26), (32, 18), (32, -18), (20, -26), (-28, -25), (-37, -14)]; head = Man.hull(Man.extrude(poly(hp), 58).translate((0, 0, -29))+Man.extrude(poly(hp).offset(-7, m3.JoinType.Miter), 76).translate((0, 0, -38))).rotate((90, 0, 0)).translate((0, -2, hz))
    head = head-axx(28, 45, -4, hz, 21.5); A.add("gimbal_cam", T(head), "graphite", 0, "gimbal", grp="gim")
    A.add("gimbal_lens", T((axx(24, 40, -4, hz, 21.2)-axx(30, 42, -4, hz, 16.2, 18.4))), "alu_black", 0, "gimbal", grp="gim"); A.add("gimbal_ring", T(axx(39.95, 41, -4, hz, 20.6)-axx(39, 42, -4, hz, 18.8)), "aluminium", 0, "gimbal", grp="gim"); A.add("gimbal_glass", T(ball(8, -4, hz, 27) ^ axx(30, 45, -4, hz, 16.2)), "lens", 0, "gimbal", grp="gim"); A.add("gimbal_eye", T(axx(31.5, 33, 23, hz+4, 5)), "lens", 0, "gimbal", grp="gim")
    pack_box = box(-18, 0, -66, 196, 160, 62); LX, lz = -168., -58.
    if sensor == "mid360": low = box(LX, 0, lz-32, 65, 65, 32, 9); dome = cyl(LX, 0, lz-46, lz-32.2, 26, 29.5)+(ball(LX, 0, lz-32, 29.5) ^ cyl(LX, 0, lz-61, lz-45.9, 40))
    elif sensor == "os0": low = cyl(LX, 0, lz-24, lz, 42.5); dome = cyl(LX, 0, lz-73, lz-24.2, 42.5)
    else: low = box(LX, 0, lz-16, 48, 48, 16, 6); dome = cyl(LX, 0, lz-44, lz-16.2, 21)
    U("lidar", "lidar", low-out-pack_box, "graphite", "lidar", grp="lid"); A.add("lidar_dome", dome, "visor", 0, "lidar", grp="lid"); A.lidar = (LX, 0, lz-44)
    # ---- tail: both 868 antennas in thin blades, far from carbon
    for s in (1, -1):
        F = [(np.array([-228., s*52, 30.]), 92, 11), (np.array([-262., s*66, 78.]), 58, 8), (np.array([-292., s*79, 122.]), 30, 5)]; V = lambda e: loft_v(np.array([c+np.array([a, b, 0]) for c, L_, h in F for a, b in sec(L_, h, e)]), 10); fin = V(0)
        dn = [(np.array([-236., s*55, 14.]), 70, 9), (np.array([-262., s*66, -28.]), 46, 7), (np.array([-280., s*73, -58.]), 26, 5)]; F2 = loft_v(np.array([c+np.array([a, b, 0]) for c, L_, h in dn for a, b in sec(L_, h)]), 10); whole = fin+F2
        A.add(f"fin{s}", whole-out-rod((-238, s*56, 40), (-290, s*78.5, 118), 2.2)-rod((-240, s*57, 8), (-278, s*72.5, -54), 2.2), "shell", None, "tail", .35, grp=f"tail{s}")
        U("ant868", f"ant{s}", (rod((-238, s*56, 40), (-290, s*78.5, 118), 1.6)+rod((-240, s*57, 8), (-278, s*72.5, -54), 1.6))-out, "rubber", "in", 1/2, f"tail{s}")
        U("antvideo", f"antv{s}", rod((-150, s*66, -18), (-150, s*66, 14), 1.6), "rubber", "in", 1/2)
    # ---- line of light along the shoulder edge of the hull, code, bird
    XS = [r[0] for r in R]; WY = [r[1][2][0] for r in R]; WZ = [r[1][2][1] for r in R]; lx = np.linspace(138, 226, 12)
    lin = Man.batch_boolean([sweep([(x, s*(np.interp(x, XS, WY)-.2), np.interp(x, XS, WZ)) for x in lx], [ell(2.6, 1.0, 10)]*12) for s in (1, -1)], m3.OpType.Add)
    lt_ = (lin ^ out)-inn-fc; A.add("light_line", lt_-Man.batch_boolean([p["m"] for p in A.parts if p["name"].startswith("shoulder")], m3.OpType.Add), "violet_light", None, "body"); A.trim(["canopy", "belly", "glass", "face"], ["light_line"])
    A.trim(["canopy", "belly", "glass", "face"], ["chute", "eye_top", "eye_low", "gnss", "arm_", "gimbal"])
    cab = next(p["m"] for p in A.parts if p["name"] == "canopy")
    for s in (1, -1): A.decal(f"code{s}", cab, on_side(text("QN210", 24).translate((0, 0, 84)), -150, 8, s, -36), (0, s*.6, .8)); A.decal(f"num{s}", cab, on_side(text("07", 24).translate((0, 0, 84)), -62, 8, s, -36), (0, s*.6, .8))
    gl = next(p["m"] for p in A.parts if p["name"] == "glass"); A.decal("bird", gl, bird(13).translate((176, 0, 40)), (0, 0, 1), "code")
    A.cd = dict(body=.40, arms=.8, motors=1.0, legs=.6, gimbal=.8, lidar=.8, tail=.6); A.wash = 1.2
    A.how = "two carbon plates, printed hull, carbon tubes"; A.weak = "mass"
    return A
