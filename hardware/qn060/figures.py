"""python qn060/figures.py   Drag area, wash, wind, gusts, cold battery and heat of the QN060, from the CAD model. Writes figures.json, which calc/calc.py reads.
Drag coefficients are assumed. Nothing is measured."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HW, "common"), os.path.join(HW, "concepts"), os.path.join(HW, "calc")]
sys.argv = sys.argv[:1]
import model as M, drag, run
from solids import box
A = M.A; G, RHO = 9.81, 1.2; CD = dict(wing=.30, arms=.6, motors=1.0, legs=.8); T = {k: [] for k in CD}
def tri(m): q = m.to_mesh(); return np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)
for p in A.parts:
    for g, w in A.DRAG.items():
        if p.name.startswith(w) and "screw" not in p.name: T[g].append(tri(p.m))
    if p.name.startswith("blade_"): T["legs"].append(tri(p.m ^ box(0, 0, -60, 400, 400, 48.5)))
info = json.load(open(os.path.join(HERE, "model.json"))); m = info["mass_total"]; N = run.numbers(T, m, [d[:4] for d in A.discs], CD, .8); W = m/1000*G; cda = N["cda"]/1e4
allT = [x for v in T.values() for x in v]; z = np.array([0, 0, 1.]); top = drag.silhouette(allT, z, np.array([1., 0, 0]))/1e6; side = drag.silhouette(allT, np.array([0, 1., 0]), z)/1e6
o = dict(mass_g=m, cda_cm2=round(N["cda"], 1), wash_pc=round(N["down"], 2), wash_factor=round(((1-.063)/(1-N["down"]/100))**1.5, 3), top_cm2=round(top*1e4), side_cm2=round(side*1e4), wind={}, gust_vertical_pc={})
for v in (8, 12, 15):
    q = .5*RHO*v*v; th = 0
    for _ in range(60): a = math.radians(th); Fn = q*top*min(3*math.sin(a), 1.2); Fs = q*side*.7+Fn*math.sin(a); th = .5*th+.5*math.degrees(math.atan(Fs/(W+Fn*math.cos(a))))
    o["wind"][v] = dict(push_n=round(Fs, 2), roll_deg=round(th, 1), wing_presses_pc=round(100*Fn/W, 1))
for v in (3, 5, 8, 12): o["gust_vertical_pc"][v] = round(.5*RHO*v*v*top*1.2/W*100, 1)
# heat inside, steady, at 35 C in full sun. All ASSUMED but the areas: electronics 15 W, 5 % of the motor power lost in the ESC, battery 0.096 ohm
import calc, charge
json.dump(o, open(os.path.join(HERE, "figures.json"), "w"), indent=1); calc.FIG.update(o); calc.DR["QN060"].update(duct=o["wash_factor"], cda=cda); r = calc.drone("QN060")
heat = 15+.05*r["hover"]+.096*r["ihov"]**2; skin = 1/(1/(10*.069)+1/(40*.069)); ram = 230e-6*.6*math.sqrt(.3)*12*1.15*1005; fan = .4e-3*1.15*1005
o["heat"] = dict(watt=round(heat, 1), **{f"{f}_{n}": round(35+800*a*top/(40*.069)+heat/(skin+k)) for f, a in (("light", .35), ("dark", .9)) for n, k in (("closed", 0), ("hover_with_fan", fan), ("cruise", ram))})
# thrust left with 20 % in the battery: the cell must stay over 2.9 V. 12.8 mohm from the data sheet at 25 C, times 1.7 at 0 C and 2.5 at -10 C (ASSUMED), 3 mohm of pack
o["low_battery"] = {}
for t, k in (("25 C", 1), ("0 C", 1.7), ("-10 C", 2.5)): I = .45/(.0128*k+.003); P = 6*2.9*I-15; w = (P/r["hover"])**(2/3); o["low_battery"][t] = dict(watt=round(P), thrust_to_weight=round(w, 2), climb_ms=round(max(0, (P-r["hover"])*.5/W), 1))
# antennas: share of the wire that stands up, and distance between both
P_, _ = M.tip(1); q = [P_[i+1]-P_[i] for i in range(1, 11)]; v = sum(q); up_ = abs(v[2])/np.linalg.norm(v); mid = np.mean([P_[i] for i in range(1, 12)], 0); d = 2*mid[1]/1000
o["antennas"] = dict(tilt_from_vertical_deg=round(math.degrees(math.acos(up_)), 1), loss_db=round(-20*math.log10(up_), 1), apart_mm=round(d*1000), free_space_between_db=round(20*math.log10(4*math.pi*d/.345), 1))
json.dump(o, open(os.path.join(HERE, "figures.json"), "w"), indent=1); print(json.dumps(o)); print({k: round(v, 1) for k, v in N.items()})
B = np.array([p.m.bounding_box() for p in A.parts if not (p.group or "").startswith("rotor")]); print("size without propellers", (B.max(0)[3:]-B.min(0)[:3]).round(0), "lowest", B.min(0)[2], "highest", B.max(0)[5])
