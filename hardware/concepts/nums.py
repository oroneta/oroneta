"""python concepts/nums.py NAME CODE AVI   Present model and draft with one method (calc/calc.py), and the draft again with 5 % more mass. Drag coefficients are assumed; nothing is measured."""
import os, sys, importlib, json
from kit import *
import run, drag, calc
CD = dict(body=.40, arms=.6, motors=1.0, legs=.8, tail=.5, gimbal=.8)
GRP = dict(motors=("motor_1", "motor_2", "motor_3", "motor_4"), legs=("leg", "foot"), tail=("tail", "antenna", "fin"), arms=("arm", "motor_mount", "duct", "ring", "guard", "joint"), body=("canopy", "belly", "waist", "mask", "shell", "eye", "face", "cover", "frame", "hood"))
def wash(T, discs, m, washcd=1.0):
    """share of the thrust lost by what stands in the wash of the propellers: 1.3 x induced speed"""
    up = np.array([0, 0, 1.]); W = m/1000*9.81; plan = 0
    import trimesh
    for x, y, z, R in discs:
        L = []
        for g, q in T.items():
            if g in ("motors", "tail"): continue
            for v, f in q:
                if len(f) and np.linalg.norm(v[f[:, 1]]-v[f[:, 0]], axis=1).max() > 8: v, f = trimesh.remesh.subdivide_to_size(v, f, 8, max_iter=12)
                c = v[f].mean(1); k = np.hypot(c[:, 0]-x, c[:, 1]-y); k = (k < R) & (k > 15) & (c[:, 2] < z+5)
                if k.any(): L.append((v, f[k]))
        if L: plan += drag.silhouette(L, up, np.array([1., 0, 0]))
    A = math.pi*(discs[0][3]/1000)**2; vi = math.sqrt(W/4/(2*1.2*A)); return .5*1.2*(1.3*vi)**2*plan/1e6*washcd/W
def cda(T, m, v):
    W = m/1000*9.81; c = .01; up = np.array([0, 0, 1.])
    for _ in range(3): th = math.atan(.5*1.2*v*v*c/W); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(q, d, up, .5) for g, q in T.items()}; c = sum(a*CD[g] for g, a in ar.items())/1e6
    return c, {g: round(a*CD[g]/100, 1) for g, a in ar.items()}
def fly(code, m, c, avi, w=1.0, wh=None):
    d = calc.DR[code]; keep = dict(d); info = json.load(open(os.path.join(HW, d["dir"], "model.json"))); info["mass_total"] = m; real = json.load; calc.json.load = lambda f: info
    d.update(cda=c, avi=avi, duct=d["duct"]*w, wh=wh or d["wh"])
    try: return calc.drone(code)
    finally: calc.json.load = real; d.clear(); d.update(keep)
def row(t, r, w): print(f"{t:36s} {r['m']*1000:6.0f} g  CdA {r['d']['cda']*1e4 if 0 else 0:.0f}  wash {100*w:4.1f} %  hover {r['t_hover']:5.1f}  cruise {r['t_cruise']:5.1f}  T/W {r['twr']:.2f}  hover power {r['hover']:.0f} W")
if __name__ == "__main__":
    n, code, avi = sys.argv[1], sys.argv[2], float(sys.argv[3]); WH = float(sys.argv[4]) if len(sys.argv) > 4 else None; d = calc.DR[code]; O = drag.load(os.path.join(HW, d["dir"], "model.py")); T0 = {}; left = set()
    for p in O.parts:
        g = next((g for g in GRP if p.name.startswith(GRP[g])), None)
        if g: v, f = O.tess(p.shape, .4, .6); T0.setdefault(g, []).append((np.asarray(v, float), np.asarray(f, int)))
        else: left.add(p.name)
    A = importlib.import_module(n).build(); T = {g: q for g, q in run.tris(A).items() if g in CD}; m0, m = O.total_mass(), A.mass(); w0 = wash(T0, A.discs, m0); w = wash(T, A.discs, m); k = ((1-w0)/(1-w))**1.5
    c0, a0 = cda(T0, m0, d["cruise"]); c, a = cda(T, m, d["cruise"]); print("old drag shares", a0, "\nnew drag shares", a, "\nold parts left out", sorted(left)[:40]); print(f"CdA cm2: published {d['cda']*1e4:.0f}, old from silhouette {c0*1e4:.0f}, draft {c*1e4:.0f}")
    row("present, as published", fly(code, m0, d["cda"], d["avi"]), w0); row("present, drag from silhouette", fly(code, m0, c0, d["avi"]), w0); row("draft", fly(code, m, c, avi, k, WH), w); row("draft with 5 % more mass", fly(code, m*1.05, c, avi, k, WH), w); row("draft + 5 % + parachute 200 g", fly(code, m*1.05+200, c*1.06, avi, k, WH), w); print("dock:", end=" ")
    print({"QN100": lambda: A.dock(FX=105.1, FY=130, C=calcC["M"][0], RS=calcC["M"][1]+.8, F=12, rb=calcC["M"][0]+2)}.get(code, lambda: "-")() if (calcC := {"M": (70, 6.2)}) else "")
