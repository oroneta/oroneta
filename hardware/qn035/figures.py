"""python figures.py   Drag area, wind, heat, view of the cameras, landing in Nest S and arms of the QN035, from the CAD model. Writes figures.json, which calc/calc.py reads.
Drag coefficients, heat transfer and air flow are assumed. Nothing is measured."""
import json, math, os, sys
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HW, "common"), os.path.join(HW, "calc")]
sys.argv = sys.argv[:1]
import model as M, drag, calc
from solids import QUAD
A = M.A; G, RHO = 9.81, 1.2; CD = dict(body=.45, arms=.7, motors=1.0, legs=.6, tail=.45); T = {k: [] for k in CD}
tri = lambda m: (lambda q: (np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)))(m.to_mesh())
grp = lambda n: next((g for g, w in A.DRAG.items() if n.startswith(w) and "screw" not in n), None)
for p in A.parts:
    if grp(p.name): T[grp(p.name)].append(tri(p.m))
T = {k: q for k, q in T.items() if q}
m = json.load(open(os.path.join(HERE, "model.json")))["mass_total"]; W = m/1000*G; z = np.array([0, 0, 1.]); c = .06
for _ in range(4): th = math.atan(.5*RHO*9**2*c/W); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(q, d, z, .5) for g, q in T.items()}; c = sum(a*CD[g] for g, a in ar.items())/1e6
o = dict(mass_g=m, cda_cm2=round(c*1e4), drag_shares_cm2={g: round(a*CD[g]/100) for g, a in ar.items()}); allT = [x for q in T.values() for x in q]
top = drag.silhouette(allT, z, np.array([1., 0, 0]))/1e6; side = drag.silhouette(allT, np.array([0, 1., 0]), z)/1e6; o["top_cm2"], o["side_cm2"] = round(top*1e4), round(side*1e4)
# flight times with the common method of calc/calc.py
AVI = 5.25          # with 0.2 W for the flow sensor and 0.05 W for the landing sensor (ASSUMED)
def times(q, avi):
    calc.DR["QN035"].update(cda=c, avi=avi, wh=12.9); r = calc.drone("QN035", q); return dict(hover=round(r["t_hover"], 1), cruise_9=round(r["t_cruise"], 1)), r["hover"]+avi
o["times_min"] = {n: times(q, AVI)[0] for n, q in (("as drawn", m), ("with 5 % more mass", m*1.05))}; o["avionics_w"] = AVI
# heat, steady, at 35 C in full sun. ASSUMED: 5 W of electronics (3 W of them under the hood), 5 % of the motor power lost in the ESC, battery 0.052 ohm, 10 W/m2K inside, 40 outside in flight and 10 on the ground,
# sun 800 W/m2 on a surface square to it. The smoked hood lets 35 % of the sun through and keeps 55 %, light shell keeps 35 %, graphite 90 %
hood = lambda n: n.startswith(("hood_", "mask")); PL = {k: drag.silhouette([tri(p.m) for p in A.parts if p.name.startswith(k)], z, np.array([1., 0, 0]))/1e6 for k in ("hood_", "mask", "canopy")}
S_ = {k: sum(p.m.volume() for p in A.parts if p.name.startswith(k))/M.W/1e6 for k in ("hood_", "mask", "canopy", "belly")}; P0 = times(m, AVI)[1]; I = P0/14.2; o["heat"] = dict(hover_a=round(I, 1), battery_w=round(I*I*.052, 1), esc_w=round(.05*(P0-AVI), 1))
Q0 = AVI+I*I*.052+.05*(P0-AVI); sk = lambda h: 1/(1/(10*sum(S_.values()))+1/(h*sum(S_.values())))
def inside(q, h, litres, band=0.):
    """band: share of the hood that a white band behind it throws back"""
    g = .35*PL["hood_"]*800*(1-band); w = 800*(.55*PL["hood_"]+.9*PL["mask"]+.35*PL["canopy"])*10/(10+h); return 35+(q+g+w)/(sk(h)+litres*1e-3*1.15*1005)
# air through the slots: 14 inlets under chin and boards, 336 mm2, and 10 outlets of 2.3 x 13 mm behind, 299 mm2. In flight 30 % of the speed goes through (ASSUMED); in hover the wash of the propellers gives 1 m/s (ASSUMED); on the ground none
AIN = (10*2.3*11+4*2.3*9)*1e-6; o["heat"].update(hover_c=round(inside(Q0, 25, AIN*1.0*1000)), cruise_c=round(inside(Q0, 40, AIN*2.7*1000)), ground_all_on_c=round(inside(AVI, 10, 0)), ground_white_band_c=round(inside(AVI, 10, 0, .7)), ground_sleeping_c=round(inside(.5, 10, 0)), ground_sleeping_white_band_c=round(inside(.5, 10, 0, .7)), nest_fan_sleeping_c=round(inside(.5, 10, .3)))
MC = 73e-3*1000; F_ = o["times_min"]["as drawn"]["hover"]*60; tb = 35.; h_, a_ = 8., 2*(.073*.032+.073*.018+.032*.018)
for _ in range(int(F_)): tb += (I*I*.052-h_*a_*(tb-inside(Q0, 25, AIN*1000)))/MC
o["heat"]["cells_after_one_flight_from_35_c"] = round(tb)
# limits for the software. Air under the hood follows the weather degree by degree. BOARD: heat that boards, rack and hood store, 70 J/K (ASSUMED)
def flight(t0, amb, mins=None, watts=None):
    """cells after a hover that starts at t0 with air of amb, and the minutes until 45 C"""
    t, hit = t0, None
    for i in range(int(F_ if mins is None else mins*60)):
        t += (I*I*.052-h_*a_*(t-(inside(Q0, 25, AIN*1000)-35+amb)))/MC
        if t >= 45 and hit is None: hit = i/60
    return t, hit
lim = lambda amb: next(t0/2 for t0 in range(140, 0, -1) if flight(t0/2, amb)[0] <= 45.0); top_, now, BOARD, k_ = inside(AVI, 10, 0), inside(Q0, 25, AIN*1000), 70., 0
rate = (top_-now)*(sk(10))/BOARD; tau_ = BOARD/sk(10); sleep_s = -tau_*math.log((top_-60)/(top_-now))
o["limits"] = dict(cells_at_take_off_max_c={str(a): lim(a) for a in (15, 25, 30, 35)}, minutes_to_45_c_from_35_c_in_35_c=round(flight(35, 35)[1] or 99, 1), minutes_to_45_c_from_40_c_in_35_c=round(flight(40, 35)[1] or 99, 1), cells_at_landing_from_33_c=round(flight(33, 35)[0], 1), seconds_awake_on_ground_until_60_c=round(sleep_s), seconds_awake_until_60_c_after_cruise=round(-tau_*math.log((top_-60)/(top_-inside(Q0, 40, AIN*2.7*1000)))))
# Nest S, flat deck: how far the body stays over the strips and over the rim of 7 mm (6.2 mm over the strips)
X = np.vstack([tri(p.m)[0] for p in A.parts]); X[:, 2] -= X[:, 2].min(); leg = np.zeros(len(X), bool)
for sx, sy in QUAD: leg |= np.hypot(X[:, 0]-sx*M.FX, X[:, 1]-sy*M.FY) < 9
lo_ = float(X[~leg][:, 2].min()); o["nest_gap_mm"] = dict(over_strips=round(lo_, 1), over_rim=round(lo_-6.2, 1))
# arms: a tube clamped in the core and glued in the pod. Two moduli: the one we ask for and a common one
import beam
sp = (lambda r: beam.speeds(r["rpm"]/60, r["twr"], 3))(calc.drone("QN035", m)); at = lambda *w: sum(p.mass for p in A.parts if p.name.startswith(w))/4000; tip = at("motor_", "propeller_", "proptip_", "pod_")+at("leg_", "foot_"); Lm = (M.KIT[1]["L"]+M.KIT[-1]["L"])/2000-.0025; mpl = beam.area(8, 6)*1550+at("arm_sleeve")/Lm+.008
o["arm"] = {f"{n}_hz": round(beam.first(E*beam.tube(8, 6), mpl, Lm, [(Lm*.99, tip)])) for n, E in (("stiff_100_gpa", 100e9), ("common_60_gpa", 60e9))}; o["arm"].update({"propeller_"+k+"_hz": round(v) for k, v in sp.items()})
Fm = .32*G; o["arm"].update(free_length_mm=round(Lm*1000), tip_g=round(tip*1000, 1), stress_mpa=round(Fm*Lm*.004/beam.tube(8, 6)/1e6))
# free view of the camera: rays in a cone of 35 degrees around the nose, from the front of the lens, against every part but the propellers
mesh = trimesh.util.concatenate([trimesh.Trimesh(*tri(p.m), process=False) for p in A.parts if not p.name.startswith(("camera_", "prop"))]); b = A.get("camera_lens").m.bounding_box(); at_ = np.array([b[3]+.3, (b[1]+b[4])/2, (b[2]+b[5])/2]); rng = np.random.default_rng(1); D_ = np.column_stack([np.ones(20000), rng.uniform(-.72, .72, (20000, 2))]); D_ /= np.linalg.norm(D_, axis=1)[:, None]; e_ = np.degrees(np.arccos(D_[:, 0])); hit = mesh.ray.intersects_any(np.repeat(at_[None], len(D_), 0), D_)
o["camera_free_half_angle_deg"] = round(float(e_[hit].min()) if hit.any() else 35.0, 1); vol = {k: sum(p.m.volume() for p in A.parts if p.name.startswith(k))/1000 for k in ("hood_",)}; ar_ = vol["hood_"]/(M.W/10); o["hood"] = dict(area_cm2=round(ar_), petg_g=round(vol["hood_"]*1.27, 1), pc_05_g=round(ar_*.05*1.20, 1), pmma_15_g=round(ar_*.15*1.19, 1))
json.dump(o, open(os.path.join(HERE, "figures.json"), "w"), indent=1); print(json.dumps(o, indent=1))
