"""The Nest S on a post: the same deck, at the height of a street lamp, under a shell that opens in two halves.
Usage: python nest/post.py [draft|check|all]      Deck top is z = 0, nose of the drone towards +X. CALCULATED. Nothing is measured."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *
AX, AY, DOME, BOWL, EDGE, T = 332., 324., 172., 125., -34., 3.0; PLAN, PDOME = 4.8, 2.7          # half length and width of the shell, its height, depth of the bowl, where the bowl starts, wall
TOP, OD, WALL, OPEN = 4600., 114.3, 4.0, 178.                            # deck over the ground, post, travel of each half in degrees
GRP = 1.6                                                                # g/cm3, glass fibre and polyester
SAFE = 80.                                                              # the shell closes only over a drone that stands this near to the middle, mm
A = Assembly("NEST-S-POST", "post and opening shell for the Nest S", "nest/post")
A.buy("post", f"Steel tube EN 10219 S235, {OD}x{WALL:.1f} mm, 4.4 m, hot-dip galvanised, with a service door at 0.8 m", 1, 48000, 230, "generic", "estimate")
A.buy("base", "Hinged base 300x300x15 mm with four holes for M20 and a pin of 24 mm, galvanised: the post lies down for service", 1, 19000, 160, "generic, welded", "estimate")
A.buy("winch", "Hand winch with brake, 250 kg, and a removable strut to lay the post down. One for a whole site", 1, 0, 90, "generic", "estimate; not in the mass")
A.buy("drive", "Worm gear motor 12 V, 5 rpm, 40 Nm at the shaft, holds without power, current sensing, IP65 cover", 2, 1300, 62, "generic", "estimate")
A.buy("hinge", "Stainless hinge pin of 12 mm with two bushes and a bracket", 4, 180, 14, "generic", "estimate")
A.buy("switch", "Sealed limit switch, two for each half: fully open, fully closed", 4, 25, 9, "generic", "estimate")
A.buy("beam", "Infrared light barrier along each long side, 90 mm over the deck: blades in the way of the shell", 2, 40, 18, "generic", "estimate")
A.buy("shellboard", "Shell board: two motor bridges with current limit, switches, light barriers, supply of the beacon through both open switches", 1, 80, 60, "hardware/boards/nest-shell (own design)", "parts 15 USD at LCSC in December 2026, board and assembly estimated; drawn, never built", "", "made by us")
A.buy("battery", "LiFePO4 battery 12.8 V 6 Ah with its charger: shell, beacon and radio in a power cut", 1, 850, 58, "generic", "estimate")
A.buy("lamp", "Lamp ring 12 V 10 W warm white, IP67, as in the Centinela", 1, 250, 35, "generic", "estimate")
A.buy("seal", "EPDM lip seal for the edge and the joint of the halves, 3.5 m", 1, 300, 18, "generic", "estimate")
A.buy("cabinet", "Cabinet IP66 at the foot of the post for the 36 V supply, breaker and surge protection", 1, 3000, 75, "generic", "estimate")
A.buy("cables", "Outdoor cable inside the post: 2 x 2.5 mm2 for 36 V, Cat6 shielded, earth 16 mm2, 6 m", 1, 1500, 32, "generic", "estimate")

def ring(a, b, z, e=PLAN, n=48):
    p = []
    for i in range(n): t = 2*math.pi*i/n; c, s = math.cos(t), math.sin(t); p.append((a*math.copysign(abs(c)**(2/e), c), b*math.copysign(abs(s)**(2/e), s), z))
    return Wire([Edge.make_spline([Vector(*q) for q in p], periodic=True)])
def soft(h, p, z0, d=0., end=.93, M=9):
    """a soft box from its edge at z0; d: how much smaller, for the inner face"""
    L = []
    for j in range(M):
        t = end*j/(M-1)*math.pi/2; s, z = math.cos(t)**(2/p), math.sin(t)**(2/p); L.append(ring((AX-d)*s, (AY-d)*s, z0+(h-math.copysign(d, h))*z))
    return Solid.make_loft(L) if not hasattr(Solid, 'loft') else Solid.loft(L)
def half(g):
    s = soft(DOME, PDOME, 0)-soft(DOME, PDOME, -.5, T)
    return s & box(0, g*(AY/2+1.5), -1, 2*AX+20, AY+1, DOME+10)
HZ = 1.                                                                  # height of the hinge line
pin = lambda x, g, q=6., l=60.: Location((x, g*(AY+1), HZ))*Rotation(0, 90, 0)*Cylinder(q, l)
halves = {}
for g, n in ((1, "left"), (-1, "right")):
    s = half(g)-[Location((0, 0, -HZ))*pin(x, g, 7.5, 64) for x in (-170, 170)]; halves[g] = s; A.add(f"shell_{n}_open", Location((0, g*(AY+1), HZ))*Rotation(-g*OPEN, 0, 0)*Location((0, -g*(AY+1), 0))*s, "petg_light", "cut", mass=GRP*s.volume/1000, pn="shell_half", note="glass fibre and polyester 3 mm, white gelcoat, radio goes through it")
    for x in (-170, 170): A.unit("hinge", f"hinge_{n}_{'front' if x > 0 else 'rear'}", pin(x, g), "steel", free=True)
    A.unit("drive", f"drive_{n}", box(0, g*255, -96, 90, 70, 60, 4), "alu_black", free=True)
A.add("nest_s_deck", box(0, 0, -27, 548, 544, 26.9, 12), "petg", "bought", mass=0, free=True); A.add("nest_s_strips", [box(0, -231+i*42, 0, 478, 37, .8) for i in range(12)], "gold", "bought", mass=0, free=True)
bowl = soft(-BOWL, 2.5, EDGE)-soft(-BOWL, 2.5, EDGE+.5, T); A.add("bowl", bowl-cyl(0, 0, EDGE-BOWL-20, EDGE, 58), "petg_light", "cut", mass=GRP*bowl.volume/1000, note="glass fibre and polyester 3 mm, with the inlet of the air below")
A.add("band", (extrude(make_face(ring(AX-5, AY-5, EDGE)), 31)-extrude(make_face(ring(AX-9, AY-9, EDGE-1)), 40)-[pin(x, g, 7.5, 64) for x in (-170, 170) for g in (1, -1)]), "petg", "cut", note="aluminium 3 mm, bent, black: carries the hinges")
A.add("arms", [box(0, 0, -112, 540, 40, 6), box(0, 0, -106.0, 40, 540, 5.9)], "galv", "cut", note="steel 6 mm, a cross that carries the frame of the deck", free=True)
A.unit("post", "post", tube((0, 0, 200-TOP), (0, 0, -118.5), OD, OD-2*WALL), "galv", free=True)
A.unit("lamp", "lamp_ring", cyl(0, 0, EDGE-BOWL-14, EDGE-BOWL-2, 155)-cyl(0, 0, EDGE-BOWL-20, EDGE-BOWL, 140), "light", free=True)
A.unit("base", "base_plate", box(0, 0, 0-TOP, 300, 300, 15, 10)+cyl(0, 0, 15-TOP, 199.5-TOP, 70), "galv", free=True); A.unit("cabinet", "cabinet", box(130, 0, 700-TOP, 140, 300, 400, 6), "petg_light", free=True)

def clear(AX=None, AY=None, D=None, p=None, e=None):
    """does a closed shell touch a drone that stands off the middle and turned? The outside of its web model, and the circle of every propeller"""
    import trimesh; AX, AY, D, p, e = AX or globals()["AX"], AY or globals()["AY"], D or DOME, p or PDOME, e or PLAN; out = []
    for d in ("qn020", "qn035", "qn060"):
        sc = trimesh.load(os.path.join(HW, d, "web", d.upper()+".glb")); v = sc.to_geometry().vertices*1000; low = v[:, 1].min(); P = [v]; an = np.linspace(0, 2*math.pi, 48)
        for n in sc.graph.nodes_geometry:
            if n.startswith("propeller"):
                t, gn = sc.graph.get(n); w = (sc.geometry[gn].vertices @ t[:3, :3].T)*1000; r = np.hypot(w[:, 0], w[:, 2]).max(); o = t[:3, 3]*1000; P += [np.stack([o[0]+r*np.cos(an), np.full(48, o[1]+h), o[2]+r*np.sin(an)], 1) for h in (w[:, 1].min(), w[:, 1].max())]
        X = trimesh.convex.convex_hull(np.vstack(P)).vertices; X = np.stack([X[:, 2], X[:, 0], X[:, 1]-low], 1)
        def free(off):
            w = 999.
            for a in range(0, 360, 15):
                for y in (-15, 0, 15):
                    c, s = math.cos(math.radians(y)), math.sin(math.radians(y)); x, q = X[:, 0]*c-X[:, 1]*s+off*math.cos(math.radians(a)), X[:, 0]*s+X[:, 1]*c+off*math.sin(math.radians(a))
                    k = ((np.abs(x)/(AX-T))**e+(np.abs(q)/(AY-T))**e)**(1/e); rr = np.clip(1-np.clip((X[:, 2]+1)/(D-T), 0, 1)**p, 0, 1)**(1/p); w = min(w, float(((rr-k)*AY).min()))
            return w
        out.append((d.upper(), free(0), free(SAFE), max((o for o in range(0, 165, 5) if free(o) > 10), default=-1)))
    return out
def numbers():
    I = {}; head = sum(p.mass for p in A.parts if p.kind == "cut")/1000+sum(A.bom[k]["qty"]*A.bom[k]["mass"] for k in ("drive", "hinge", "switch", "beam", "shellboard", "battery", "lamp", "seal"))/1000+11.07-2.5; I["head_kg"] = round(head, 1)
    hs = halves[1]; mh = hs.volume/1000*GRP/1000; arm = (AY-hs.center(CenterOf.MASS).Y)/1000; I["half_kg"] = round(mh, 2)
    q = lambda v: .613*v*v; plate = 2*AX*AY/1e6*.92; wind = lambda v: 1.4*q(v)*plate*AY/2000                    # the half stands upright, wind square on it
    I["torque_weight_nm"] = round(mh*9.81*arm, 1); I["torque_15_nm"] = round(mh*9.81*arm+wind(15), 1); I["torque_20_nm"] = round(mh*9.81*arm+wind(20), 1); I["moves_up_to_ms"] = int(math.sqrt((40/1.5-mh*9.81*arm)/(wind(1))))
    v = 150/3.6; H = TOP/1000; side = 2*AX/1000*(DOME+BOWL-EDGE)/1000*.9; Fp, Fh = 1.2*q(v)*OD/1000*(H-.15), 1.0*q(v)*side; M = Fp*H/2+Fh*(H+.02); d, D = (OD-2*WALL)/1000, OD/1000; In = math.pi*(D**4-d**4)/64; E = 210e9
    I.update(wind_force_n=round(Fp+Fh), wind_moment_nm=round(M), stress_mpa=round(M*D/2/In/1e6), bolt_kn=round(1.5*M/.22/2/1000, 1)); k = 3*E*In/H**3; pm = 48*H/4.4; I["hz"] = round(math.sqrt(k/(head+.24*pm))/2/math.pi, 1)
    op = 1.3*q(12)*(2*AX/1000*.20)+0; I["sway_12_mm"] = round((op/k+1.2*q(12)*D*H**4/8/E/In)*1000, 1)
    # sun on the closed shell: white, 1000 W/m2. ASSUMED: takes 30 %, 15 W/m2K outside, 6 inside, 4 through the bowl
    flow, inside = 1.15*1007*4.9e-3, 21+10; a, b, c = 15*.75, 6*.7, flow+4*.75; S = .3*1000*.43; Ti = (b*S/(a+b)+inside)/(b+c-b*b/(a+b)); I["sun_inside_c"] = round(Ti)
    I["battery_h"] = round(12.8*6*.8/(2.5+3.5)); I["move_wh"] = round(2*2*I["torque_15_nm"]*math.pi/.35/3600, 2)
    return I
if __name__ == "__main__":
    N = numbers(); C = clear(); A.info.update(N, safe_mm=SAFE, deck_over_ground_mm=TOP)
    A.log += ["Figures: "+json.dumps(N)]+[f"Closed shell over {d}: {a:.0f} mm free in the middle, {b:.0f} mm at {SAFE:.0f} mm off, free up to {c} mm: {'OK' if b > 5 else 'REVIEW'}" for d, a, b, c in C]
    if "calc" in sys.argv or "scan" in sys.argv: print("\n".join(A.log))
    if "calc" in sys.argv: sys.exit()
    if "scan" in sys.argv: [print(a, d, p, e, [c[3] for c in clear(a, a-8, d, p, e)]) for a in (332, 345, 360) for d, p, e in ((172, 2.7, 4.8), (172, 3.4, 4.8), (172, 3.4, 6))]; sys.exit()
    A.VIEWS = [("whole", 35, 12, 1)]; draft = sys.argv[1:2] == ["draft"]; kw = dict(size=(800, 550), spp=3, tol=.4) if draft else {}
    if draft: A.render(**kw)
    else: A.main()
    if not draft and sys.argv[1:2] == ["check"]: sys.exit()
    next(p for p in A.parts if p.name == "post").shape = tube((0, 0, -750), (0, 0, -118.5), OD, OD-2*WALL); A.parts = [p for p in A.parts if p.name not in ("base_plate", "cabinet")]
    A.render(views=[("open", 35, 20, 1), ("below", 35, -28, 1)], **kw)
    for g, n in ((1, "left"), (-1, "right")): next(p for p in A.parts if p.name == f"shell_{n}_open").shape = Location((0, 0, HZ))*halves[g]
    A.render(views=[("closed", 35, 20, 1)], **kw)
