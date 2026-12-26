"""python figures.py   Drag area, wind, heat, view of the cameras, landing in Nest L and parachute of the QN210, from the CAD model. Writes figures.json, which calc/calc.py reads.
Drag coefficients, heat transfer and air flow are assumed. Nothing is measured."""
import json, math, os, sys
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HW, "common"), os.path.join(HW, "calc")]
sys.argv = sys.argv[:1]
import model as M, drag, calc
from solids import QUAD
A = M.A; G, RHO = 9.81, 1.2; CD = dict(body=.40, arms=.8, motors=1.0, legs=.6, gimbal=.8, lidar=.8, tail=.6); T = {k: [] for k in CD}
tri = lambda m: (lambda q: (np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)))(m.to_mesh())
grp = lambda n: next((g for g, w in A.DRAG.items() if n.startswith(w) and "screw" not in n), None)
for p in A.parts:
    if grp(p.name): T[grp(p.name)].append(tri(p.m))
m = json.load(open(os.path.join(HERE, "model.json")))["mass_total"]; W = m/1000*G; z = np.array([0, 0, 1.]); c = .06
for _ in range(4): th = math.atan(.5*RHO*14**2*c/W); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(q, d, z, .5) for g, q in T.items()}; c = sum(a*CD[g] for g, a in ar.items())/1e6
o = dict(mass_g=m, cda_cm2=round(c*1e4), drag_shares_cm2={g: round(a*CD[g]/100) for g, a in ar.items()}); allT = [x for q in T.values() for x in q]
top = drag.silhouette(allT, z, np.array([1., 0, 0]))/1e6; side = drag.silhouette(allT, np.array([0, 1., 0]), z)/1e6; o["top_cm2"], o["side_cm2"] = round(top*1e4), round(side*1e4)
# flight times with the maker's table of motor and propeller, x 1.05
AVI = dict(mid360=59.0, os0=70.0)[M.LIDAR]
def times(q, avi):
    calc.DR["QN210"].update(cda=c, avi=avi); r = calc.drone("QN210", q); return dict(hover=round(r["t_hover"], 1), cruise_14=round(r["t_cruise"], 1)), r["hover"]+avi
o["times_min"] = {n: times(q, AVI)[0] for n, q in (("as drawn", m), ("with 5 % more mass", m*1.05))}; o["avionics_w"] = AVI
if M.LIDAR == "mid360": o["times_os0_min"] = dict(mass_g=round(m+182), **times(m+182, 70.0)[0])
# heat, steady, at 35 C in full sun. ASSUMED: 45 W of electronics in the body, battery 0.036 ohm, 10 W/m2K inside, 40 outside, sun 800 W/m2, 1.25 litres of air per second and fan
skin = sum(p.m.volume() for p in A.parts if p.name.startswith(("canopy_", "belly_", "nose_glass", "face", "battery_tray")))/M.WALL/1.05/1e6; plan = drag.silhouette([tri(p.m) for p in A.parts if p.name.startswith(("canopy_", "nose_glass"))], z, np.array([1., 0, 0]))/1e6
I = times(m, AVI)[1]/44.4; Q = 45+I*I*.036; sk = 1/(1/(10*skin)+1/(40*skin)); sun = lambda a: 800*a*plan/(40*skin); o["heat"] = dict(watt=round(Q), skin_m2=round(skin, 3)); fl = 1.25e-3*1.15*1005
for n, a in (("dark", .9), ("light", .35)):
    for t, k in (("both_fans", 2), ("one_fan", 1), ("no_fan", 0)): o["heat"][f"{n}_{t}"] = round(35+sun(a)+Q/(sk+k*fl))
o["switch_plate"] = dict(watt_at_60A=6.6, k_per_w=round(1/(20*2*.046*.074), 1), hover_current_a=round(I, 1), rise_at_60A=round(6.6/(20*2*.046*.074)), rise_in_hover=round(6.6*(I/60)**2/(20*2*.046*.074), 1))
# what the two 360 lenses and the lidar cannot see
def view(at, own, use):
    L = [(tri(p.m), p.unit) for p in A.parts if not p.name.startswith((own, "prop")) and p.kind != "fastener" and not p.unit.startswith("propeller")]; mesh = trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for (v, f), _ in L]); n = 60000; k = np.arange(n)+.5; zz = 1-2*k/n; ph = np.pi*(1+5**.5)*k; r = np.sqrt(1-zz*zz); D = np.column_stack([r*np.cos(ph), r*np.sin(ph), zz]); u = use(np.degrees(np.arcsin(zz)))
    return u, ~mesh.ray.intersects_any(np.repeat(np.array(at, float)[None], n, 0), D)
cen = lambda n: np.array(A.get(n).m.bounding_box()); q = cen("eye_top_lens"); u1, f1 = view(((q[0]+q[3])/2, 0, q[5]+.6), "eye_top", lambda e: e > -20); q = cen("eye_low_lens"); u2, f2 = view(((q[0]+q[3])/2, 0, q[2]-.6), "eye_low", lambda e: e < 20); u3, f3 = view(A.lidar, "lidar", lambda e: (e > -52) & (e < 7))
o["view"] = dict(sphere_hidden_pc=round(100*(1-((u1 & f1) | (u2 & f2)).mean()), 1), lidar_hidden_pc=round(100*(1-(u3 & f3).sum()/u3.sum()), 1))
# Nest L: smallest gap to the deck and cups, centred and moved by half and nine tenths of the capture radius
FX, FY, C, RS, F = M.FX, M.FY, 95., 9.8, 12.; tan = math.tan(math.radians(25)); X = []
for p in A.parts: v, f = tri(p.m); X += [v, trimesh.sample.sample_surface(trimesh.Trimesh(v, f, process=False), 3000, seed=1)[0]]
X = np.vstack(X); X[:, 2] -= X[:, 2].min(); leg = np.zeros(len(X), bool)
for sx, sy in QUAD: leg |= np.hypot(X[:, 0]-sx*FX, X[:, 1]-sy*FY) < 15
B = X[~leg]; o["nest_gap_mm"] = {}
for r in (0, .5, .9):
    w = 1e9
    for a in range(0, 360, 30):
        e = r*(C-RS); zz = B[:, 2]+F+e*tan; w = min(w, (zz-6).min())
        for sx, sy in QUAD: rr = np.hypot(B[:, 0]+e*math.cos(math.radians(a))-sx*FX, B[:, 1]+e*math.sin(math.radians(a))-sy*FY); q = rr < 97; w = min(w, (zz[q]-np.where(rr[q] > C, F+(C-RS)*tan+1.2, F+np.maximum(rr[q]-RS, 0)*tan)).min()) if q.any() else w
    o["nest_gap_mm"][str(r)] = round(float(w), 1)
# parachute: maker says 2 to 4 m/s for 5 to 10 kg. Speed grows with the square root of the mass, so both ends give nearly one canopy
k5, k10 = 5/2**2, 10/4**2; vd = lambda q: 2+(4-2)*(math.sqrt(q)-math.sqrt(5))/(math.sqrt(10)-math.sqrt(5)); M5 = m*1.05/1000
o["parachute"] = dict(margin_kg=round(10-m/1000, 2), margin_with_5pc_kg=round(10-M5, 2), descent_ms=round(vd(m/1000), 1), descent_with_5pc_ms=round(vd(M5), 1), energy_j=round(.5*m/1000*vd(m/1000)**2), energy_with_5pc_j=round(.5*M5*vd(M5)**2))
# arm: every mass at its place on the tube, measured from the end of the node
import beam
def arm(D, d, E=60e9):
    a = beam.area(D, d)*1550; at = lambda *w: sum(p.mass for p in A.parts if p.name.startswith(w))/4000; F = 5.838*G; L = .310; I_ = beam.tube(D, d)
    f = beam.first(E*I_, a, .318, [(.318, at("motor_", "propeller_")), (.268, at("esc_")), (.285, at("nacelle_")), (.222, at("leg_", "shoe_", "foot_")), (.12, at("sleeve_", "shoulder_")+.02)]); return round(f, 1), round(F*L*D/2000/I_/1e6), round(F*L**3/(3*E*I_)*1000, 1), a
R_ = calc.drone("QN210", m); q = R_["amps"]
o["battery"] = dict(steady_a=60, peak_15_s_a=90, twr_15_s=round(R_["twr"], 1), twr_steady=round(R_["twr_steady"], 1), hover_a=round(q(0)), hold_12_ms_a=round(q(12)), hold_12_climb_4_a=round(q(12, 4)), cruise_14_a=round(q(14)), air_20_ms_a=round(q(20)), air_26_ms_a=round(q(26)), brake_25_deg_a=round(q(0)/math.cos(math.radians(25))**1.5), climb_max_at_60_a_ms=next(x for x in range(20, 0, -1) if q(12, x) <= 60), full_throttle_a=round((4*float(calc.PRO[-1][1])+calc.DR['QN210']['avi'])/42))
sp = beam.speeds(R_["rpm"]/60, R_["twr"], 2); f, sg, bd, a = arm(2*M.RT, 2*M.RI); o["arm"] = dict(tube=f"{2*M.RT:.0f}x{2*M.RI:.0f}", first_hz=f, stress_mpa=sg, bend_mm=bd, old_tube_25x22_hz=arm(25, 22)[0], **{"propeller_"+k+"_hz": round(v, 1) for k, v in sp.items()})
# box for transport, without propellers and batteries, arms off
def bb(g, a=0): q = np.array([p.m.rotate((0, 0, a)).bounding_box() for p in A.parts if g(p)]); return [round(float(x)) for x in q[:, 3:].max(0)-q[:, :3].min(0)]
on = lambda p: (p.group or '').startswith(("arm", "rotor")) and not p.unit.startswith("propeller"); o["size_mm"] = dict(whole_without_propellers=bb(lambda p: not p.unit.startswith("propeller")), body=bb(lambda p: not (p.group or '').startswith(("arm", "rotor"))), one_arm=min((bb(lambda p: on(p) and p.name.endswith(tuple(f"{k}_1" for k in ("node", "nacelle", "leg", "shoe", "foot_contact", "tube", "sleeve", "shoulder", "arm_ring"))) or p.name.startswith("motor_1_"), a) for a in range(0, 180, 5)), key=lambda b: b[0]*b[1]))
json.dump(o, open(os.path.join(HERE, "figures.json"), "w"), indent=1); print(json.dumps(o, indent=1))
