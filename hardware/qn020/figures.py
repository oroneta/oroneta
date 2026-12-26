"""python figures.py   Flight time, drag area, rings, heat, view of the camera, landing in Nest S and arms of the QN020, from the CAD model. Writes figures.json, which calc/calc.py reads.
Drag coefficients, heat transfer, air flow and the stiffness of the plastic are assumed. Nothing is measured."""
import json, math, os, sys
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HW, "common"), os.path.join(HW, "calc")]
sys.argv = sys.argv[:1]; FJ = os.path.join(HERE, "figures.json")
if not os.path.exists(FJ): json.dump(dict(cda_cm2=21, avionics_w=6.1, wash_factor=1.0), open(FJ, "w"))      # first run: calc.py wants a file
import model as M, drag, calc, beam
from solids import QUAD, box, Man
A = M.A; G, RHO = 9.81, 1.2; CD = dict(body=.45, arms=.8, motors=1.0, legs=.6, tail=.45); AVI, WH = 6.1, 9.69          # W with 0.05 W for the landing sensor (ASSUMED); 3 x 3.8 V x 0.85 Ah
tri = lambda m: (lambda q: (np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)))(m.to_mesh()); z = np.array([0, 0, 1.]); X_ = np.array([1., 0, 0])
grp = lambda n: next((g for g, w in A.DRAG.items() if n.startswith(w) and "screw" not in n), None)
def groups(skip=()):
    T = {}
    for p in A.parts:
        if grp(p.name) and not p.name.startswith(tuple(skip) or ("-",)): T.setdefault(grp(p.name), []).append(tri(p.m))
    return T
def cda(T, m, v):
    c = .002
    for _ in range(4): th = math.atan(.5*RHO*v*v*c/(m/1000*G)); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(q, d, z, .25) for g, q in T.items()}; c = sum(a*CD[g] for g, a in ar.items())/1e6
    return c, {g: round(a*CD[g]/100, 1) for g, a in ar.items()}
def wash(T, m):
    """share of the thrust lost by what stands under the propellers, in air of 1.3 times the induced speed, drag coefficient 1.0 (ASSUMED)"""
    plan = 0
    for x, y, zz, R, h in A.discs:
        L = []
        for g, q in T.items():
            if g in ("motors", "tail"): continue
            for v, f in q:
                v, f = trimesh.remesh.subdivide_to_size(v, f, 4, max_iter=14); c = v[f].mean(1); k = np.hypot(c[:, 0]-x, c[:, 1]-y); k = (k < R) & (k > 7) & (c[:, 2] < zz)
                if k.any(): L.append((v, f[k]))
        plan += drag.silhouette(L, z, X_, .1)
    W = m/1000*G; vi = math.sqrt(W/4/(2*RHO*math.pi*(M.RP/1000)**2)); return .5*RHO*(1.3*vi)**2*plan/1e6/W
m = json.load(open(os.path.join(HERE, "model.json")))["mass_total"]; T = groups(); c, sh = cda(T, m, 3); w = wash(T, m)
# the common step of 1.20 holds 6.3 % of thrust lost under the propellers, the same base as in qn060/figures.py. The rings give NO help here: whatever they give comes on top
fac = lambda w: ((1-.063)/(1-w))**1.5; o = dict(mass_g=m, cda_cm2=round(c*1e4, 1), drag_shares_cm2=sh, wash_pc=round(100*w, 1), wash_factor=round(fac(w), 3), avionics_w=AVI)
calc.BATT["QN020"] = (42, 10.6)
def times(q, k, c_=c): calc.DR["QN020"].update(cda=c_, avi=AVI, wh=WH, duct=k); r = calc.drone("QN020", q); return dict(hover=round(r["t_hover"], 1), cruise_3=round(r["t_cruise"], 1)), r
n = sum(p.mass for p in A.parts if p.name.startswith("net_")); T0 = groups(("net_", )); w0 = wash(T0, m-n)
o["times_min"] = {"as drawn": times(m, fac(w))[0], "with 5 % more mass": times(m*1.05, fac(w))[0], "with 5 % more mass, without nets": times((m-n)*1.05, fac(w0))[0], "if the rings help by 15 %": times(m, fac(w)*.85)[0]}; o["nets_g"] = round(n, 1); r = times(m, fac(w))[1]
o["mass_limit_7_min_g"] = next(q for q in range(260, 100, -1) if times(q, fac(w))[1]["t_hover"] >= 7)
# rings: the section is cut out of the model. A ring pinched by two fingers (thin ring theory), the section counted at half its stiffness because it can change its shape (ASSUMED). ASA 1900 MPa (typical)
q = (M.ring(1, 1).translate((-M.MX, -M.MY, 0)) ^ box(0, 50, -50, 40, 100, 100)).rotate((0, 90, 0)).slice(0.); I = Ar = Sy = 0.; P = []
for p in q.to_polygons(): x, y = np.asarray(p)[:, 1], np.asarray(p)[:, 0]; x2, y2 = np.roll(x, -1), np.roll(y, -1); k = x*y2-x2*y; Ar += k.sum()/2; Sy += ((x+x2)*k).sum()/6; I += ((x*x+x*x2+x2*x2)*k).sum()/12
Rm = Sy/Ar; I = abs(I-Ar*Rm*Rm); pinch = lambda F, I_: .149*F*Rm**3/(1900*I_*.5); body = min((Man.cylinder(5, M.RP, M.RP, 128).translate((x, y, zz-2.5)).min_gap(p.m, 5) for x, y, zz, R, h in A.discs for p in A.parts if p.name.startswith("rings_")))
o["ring"] = dict(gap_to_propeller_mm=round(body, 2), section_mm2=round(abs(Ar), 1), stiffness_mm4=round(I, 1), plain_tube_mm4=round(17*M.WR**3/12, 2), pinch_10_n_mm=round(pinch(10, I), 2), closes_the_gap_at_n=round(2*body/pinch(1, I)))
# heat, steady, in a hall at 35 C without sun. ASSUMED: 5 % of the motor power lost in the ESC, battery 0.039 ohm, 10 W/m2K inside, 25 outside in hover, 10 on the ground; air in the slots: 1 m/s in hover from the wash, 0.1 on the ground, 0.5 over the fan of the Nest
P0 = r["hover"]+AVI; cur = P0/11.1; bw = cur*cur*.039; S = sum(p.m.volume() for p in A.parts if p.name.startswith(("canopy", "belly", "mask", "hood_")))/M.WALL/1e6; sk = lambda h: 1/(1/(10*S)+1/(h*S)); AIN = (4*2.2*15+4*1.8*8.5)*.95*1e-6
hot = lambda q, h, litres: 35+q/(sk(h)+litres*1e-3*1.15*1005); o["heat"] = dict(hover_a=round(cur, 1), battery_w=round(bw, 1), hover_c=round(hot(AVI+bw+.05*r["hover"], 25, AIN*1000)), ground_all_on_c=round(hot(AVI, 10, AIN*.1*1000)), ground_sleeping_c=round(hot(.5, 10, AIN*.1*1000)), ground_nest_fan_all_on_c=round(hot(AVI, 20, AIN*.5*1000)))
a_ = 2*(.073*.024+.073*.018+.024*.018)
def cells(amb, mins=None):
    """cells after a whole hover that starts at the temperature of the air, and the minutes until 45 C"""
    t, hit = float(amb), None
    for i in range(int((mins or o["times_min"]["as drawn"]["hover"])*60)):
        t += (bw-8*a_*(t-(o["heat"]["hover_c"]-35+amb)))/56
        if t >= 45 and hit is None: hit = round(i/60, 1)
    return round(t), hit
o["heat"].update(cells_after_one_flight={str(a): cells(a)[0] for a in (20, 25, 30, 35)}, minutes_to_45_c_from_35_c=cells(35)[1])
# Nest S, flat deck: how far the body stays over the strips
X = np.vstack([tri(p.m)[0] for p in A.parts if not p.name.startswith(("heel_", "foot_"))]); o["nest_gap_mm"] = dict(over_strips=round(float(X[:, 2].min())-M.ZF, 1)); o["fall_2_m_j"] = round(m/1000*G*2, 1)
# arm alone, without the help of its ring: carbon filled nylon 4.5 GPa (conditioned, ASSUMED), 10 % taken off for the joint
Lm = math.dist((11.5, 13), (M.MX, M.MY))/1000; b_, h_ = 7.0e-3, 2.9e-3; Iz = .6*b_*h_**3/12; at = lambda *w: sum(p.mass for p in A.parts if p.name.startswith(w))/4000; sp = beam.speeds(r["rpm"]/60, r["twr"], 5)
o["arm"] = dict(alone_hz=round(beam.first(4.5e9*Iz, .7*b_*h_*1100, Lm, [(Lm*.99, at("motor_", "propeller_")+.0004)])), stress_mpa=round(.19*G*Lm*(h_/2)/Iz/1e6, 1), **{"propeller_"+k+"_hz": round(v) for k, v in sp.items()}); o["thrust_to_weight"] = round(r["twr"], 1)
# free view of the camera: rays in a cone around the nose, from the front of the lens, against every part but the propellers
mesh = trimesh.util.concatenate([trimesh.Trimesh(*tri(p.m), process=False) for p in A.parts if not p.name.startswith(("camera_", "prop"))]); b = A.get("camera_lens").m.bounding_box(); at_ = np.array([b[3]+.3, (b[1]+b[4])/2, (b[2]+b[5])/2]); rng = np.random.default_rng(1); D_ = np.column_stack([np.ones(20000), rng.uniform(-.9, .9, (20000, 2))]); D_ /= np.linalg.norm(D_, axis=1)[:, None]; e_ = np.degrees(np.arccos(D_[:, 0])); hit = mesh.ray.intersects_any(np.repeat(at_[None], len(D_), 0), D_)
o["camera_free_half_angle_deg"] = round(float(e_[hit].min()) if hit.any() else 42.0, 1)
json.dump(o, open(FJ, "w"), indent=1); print(json.dumps(o, indent=1))
