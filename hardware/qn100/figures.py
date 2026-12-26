"""python figures.py   Drag area, wind, heat, view of the cameras, landing in Nest M, hard landing, arms and parachute pod of the QN100, from the CAD model. Writes figures.json, which calc/calc.py reads.
Drag coefficients, heat transfer and air flow are assumed. Nothing is measured."""
import json, math, os, sys
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HW, "common"), os.path.join(HW, "calc")]
sys.argv = sys.argv[:1]
import model as M, drag, calc
from solids import QUAD
A = M.A; G, RHO = 9.81, 1.2; CD = dict(body=.38, arms=.6, motors=1.0, legs=.8, tail=.45, para=.5); T = {k: [] for k in CD}
tri = lambda m: (lambda q: (np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)))(m.to_mesh())
grp = lambda n: next((g for g, w in A.DRAG.items() if n.startswith(w) and "screw" not in n), None)
for p in A.parts:
    if grp(p.name): T[grp(p.name)].append(tri(p.m))
T = {k: q for k, q in T.items() if q}
m = json.load(open(os.path.join(HERE, "model.json")))["mass_total"]; W = m/1000*G; z = np.array([0, 0, 1.]); c = .06
for _ in range(4): th = math.atan(.5*RHO*12**2*c/W); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(q, d, z, .5) for g, q in T.items()}; c = sum(a*CD[g] for g, a in ar.items())/1e6
o = dict(mass_g=m, cda_cm2=round(c*1e4), drag_shares_cm2={g: round(a*CD[g]/100) for g, a in ar.items()}); allT = [x for q in T.values() for x in q]
top = drag.silhouette(allT, z, np.array([1., 0, 0]))/1e6; side = drag.silhouette(allT, np.array([0, 1., 0]), z)/1e6; o["top_cm2"], o["side_cm2"] = round(top*1e4), round(side*1e4)
# flight times with the maker's table of motor and propeller, x 1.05
AVI = 34.0
def times(q, avi):
    calc.DR["QN100"].update(cda=c, avi=avi, wh=324.0); r = calc.drone("QN100", q); return dict(hover=round(r["t_hover"], 1), cruise_12=round(r["t_cruise"], 1)), r["hover"]+avi
o["times_min"] = {n: times(q, AVI)[0] for n, q in (("as drawn", m), ("with 5 % more mass", m*1.05))}; o["avionics_w"] = AVI
# heat, steady, at 35 C in full sun. ASSUMED: 26 W of electronics in the body, 5 % of the motor power lost in the ESC, battery 0.0256 ohm, 10 W/m2K inside, 40 outside, sun 800 W/m2, 1.25 litres of air per second and fan
skin = sum(p.m.volume() for p in A.parts if p.name.startswith(("canopy_", "belly_", "nose_glass")))/M.WALL/1.05/1e6; plan = drag.silhouette([tri(p.m) for p in A.parts if p.name.startswith(("canopy_", "nose_glass"))], z, np.array([1., 0, 0]))/1e6
P0 = times(m, AVI)[1]; I = P0/21.5; Q = 26+.05*(P0-AVI)+I*I*.0256; sk = 1/(1/(10*skin)+1/(40*skin)); sun = lambda a: 800*a*plan/(40*skin); o["heat"] = dict(watt=round(Q), skin_m2=round(skin, 3)); fl = 1.25e-3*1.15*1005
for n, a in (("light", .35), ("dark", .9)):
    for t, k in (("both_fans", 2), ("one_fan", 1), ("no_fan", 0)): o["heat"][f"{n}_{t}"] = round(35+sun(a)+Q/(sk+k*fl))
R20 = 26+I*I*.0256*0; o["heat"]["light_one_fan_after_shedding"] = round(35+sun(.35)+(Q-12)/(sk+fl))      # computer in its 7 W mode, detection off
o["switch"] = dict(hover_a=round(I, 1), hover_w=round(I*I*1.09e-3, 2), hover_rise=[round(I*I*1.09e-3*r) for r in (12, 20)], w_60a=3.9, rise_60a=[47, 78])
# what the two 360 lenses and the lidar cannot see
def view(at, own, use):
    L = [(tri(p.m), p.unit) for p in A.parts if not p.name.startswith((own, "prop")) and p.kind != "fastener" and not p.unit.startswith("propeller")]; mesh = trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for (v, f), _ in L]); n = 60000; k = np.arange(n)+.5; zz = 1-2*k/n; ph = np.pi*(1+5**.5)*k; r = np.sqrt(1-zz*zz); D = np.column_stack([r*np.cos(ph), r*np.sin(ph), zz]); u = use(np.degrees(np.arcsin(zz)))
    return u, ~mesh.ray.intersects_any(np.repeat(np.array(at, float)[None], n, 0), D)
cen = lambda n: np.array(A.get(n).m.bounding_box()); q = cen("eye_top_lens"); u1, f1 = view(((q[0]+q[3])/2, 0, q[5]+.6), "eye_top", lambda e: e > -20); q = cen("eye_low_lens"); u2, f2 = view(((q[0]+q[3])/2, 0, q[2]-.6), "eye_low", lambda e: e < 20)
o["view"] = dict(sphere_hidden_pc=round(100*(1-((u1 & f1) | (u2 & f2)).mean()), 1))
# Nest M: smallest gap to the deck and cups, centred and moved by half and nine tenths of the capture radius
FX, FY, C, RS, F = M.FX, M.FY, 70., 7.0, 12.; tan = math.tan(math.radians(25)); X = []
for p in A.parts: v, f = tri(p.m); X += [v, trimesh.sample.sample_surface(trimesh.Trimesh(v, f, process=False), 3000, seed=1)[0]]
X = np.vstack(X); X[:, 2] -= X[:, 2].min(); leg = np.zeros(len(X), bool)
for sx, sy in QUAD: leg |= np.hypot(X[:, 0]-sx*FX, X[:, 1]-sy*FY) < 12.2
B = X[~leg]; o["nest_gap_mm"] = {}
for r in (0, .5, .9):
    w = 1e9
    for a in range(0, 360, 30):
        e = r*(C-RS); zz = B[:, 2]+F+e*tan; w = min(w, (zz-6).min())
        for sx, sy in QUAD: rr = np.hypot(B[:, 0]+e*math.cos(math.radians(a))-sx*FX, B[:, 1]+e*math.sin(math.radians(a))-sy*FY); q = rr < 72; w = min(w, (zz[q]-np.where(rr[q] > C, F+(C-RS)*tan+1.2, F+np.maximum(rr[q]-RS, 0)*tan)).min()) if q.any() else w
    o["nest_gap_mm"][str(r)] = round(float(w), 1)
# parachute pod, an option: 210 g with posts and lines (target), 6 % more drag
c0 = c; c = c0*1.06; o["with_pod"] = dict(mass_g=round(m+210), **times(m+210, AVI)[0]); c = c0; W3 = (m+210)/1000; S5 = 2*W3*G/(RHO*1.0*5.0**2); o["with_pod"].update(canopy_m2=round(S5, 2), descent_ms=5.0, energy_j=round(.5*W3*25)); vf = math.sqrt(2*W/(RHO*top*1.1)); o["free_fall_ms"] = round(vf)
# arms: standing blades. The rear pair works as one beam with both stiffnesses. Heights read from the cut outline
import beam
from solids import CS, box2
def height(cs, x): q = cs ^ box2(x*1000, 0, .4, 200); return (lambda b: b[3]-b[1])(q.bounds()) if not q.is_empty() else 6.0
R_ = calc.drone("QN100", m); sp = beam.speeds(R_["rpm"]/60, R_["twr"], 3); at = lambda *w: sum(p.mass for p in A.parts if p.name.startswith(w))/4000; tip = [(1.0, at("motor_", "propeller_")+at("pod_")+at("leg_", "shoe_", "foot_"))]; o["arm"] = {}
for nm, key in (("front", True), ("rear", False)):
    L = [g for g in M.KIT[key][0]]; Lm = np.mean([g["L"] for g in L])/1000+.006; hs = [[height(g["solid"], x*g["L"]/1000/Lm-.006) for x in np.linspace(0, Lm, 41)] for g in L]; X_ = np.linspace(0, Lm, 41)
    EI = lambda x: sum(50e9*g["t"]*np.interp(x, X_, h)**3/12*1e-12 for g, h in zip(L, hs)); mp = lambda x: sum(4.5*np.interp(x, X_, h)*1.55e-3 for h in hs)+.06; o["arm"][nm+"_hz"] = round(beam.first(EI, mp, Lm, [(Lm*.995, tip[0][1])]))
    Fm = 2.9*G; o["arm"][nm+"_stress_mpa"] = round(max(Fm*(Lm-x)/len(L)*(h/2000)/(4*h**3/12*1e-12)/1e6 for hh in hs for x, h in zip(X_, hh)))
o["arm"].update({"propeller_"+k+"_hz": round(v) for k, v in sp.items()})
# hard landing on four feet: each leg is a flat blade that bends about its thin side. Energy method; E 50 GPa, 350 MPa allowed (ASSUMED)
lc = M.KIT[True][2]; n = 60; s_ = np.linspace(4, M.Lq-9, n); w_ = np.array([height(lc.rotate(90), 0) if 0 else (lambda q: (lambda b: b[2]-b[0])(q.bounds()) if not q.is_empty() else 12.)(lc ^ CS.square((400, .4), True).translate((M.MX-15, y))) for y in s_])
ds = (s_[1]-s_[0])/1000; arm_ = (M.Lq-s_)/1000; I_ = w_*M.LT**3/12*1e-12; sn = abs(float(M.e3[2])); flex = float((arm_**2/(50e9*I_)).sum()*ds)*sn**2; per_n = float((sn*arm_*(M.LT/2000)/I_).max()); k4 = 4/flex
def land(v, feet): k = feet/flex; F = math.sqrt(m/1000*v*v*k)+W; return round(F/feet*per_n/1e6), round(1000*F/k, 1)
o["landing"] = {f"{v}_ms_{ft}_feet": dict(zip(("stress_mpa", "bend_mm"), land(v, ft))) for v, ft in ((.5, 4), (1.0, 2), (1.5, 4), (2.0, 4))}; o["landing"]["limit_ms_four_feet"] = round(max(v for v in np.arange(.1, 4, .05) if land(v, 4)[0] <= 350), 2); o["landing"]["limit_ms_two_feet"] = round(max(v for v in np.arange(.1, 4, .05) if land(v, 2)[0] <= 350), 2)
json.dump(o, open(os.path.join(HERE, "figures.json"), "w"), indent=1); print(json.dumps(o, indent=1))
