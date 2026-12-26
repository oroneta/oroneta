"""python concepts/run.py quick NAME.. | full NAME.. | table   quick: small pictures. full: large pictures and numbers"""
import sys, json, time, importlib
from kit import *
import drag, calc
# the Mini before the QN060: the studies were compared with it
calc.DR.setdefault("QN050", dict(name="Mini", dir="qn050", n_in=5.0, blades=3, wh=108.0, tmax=1300, tsrc="bench tests of similar 2207 motors, about 1350 g, cut to 1300 g (ASSUMED)", fm=0.55, eta=0.75, duct=1.0, avi=14.0, cda=0.013, ct=0.16, cruise=12, vmax=25, para=False)); calc.BATT.setdefault("QN050", (60, 20.4))
def numbers(tris, W_g, discs, cd, washcd):
    """Same method as calc/drag.py and calc/calc.py. tris: group -> list of (v, f). Coefficients are assumed."""
    W = W_g/1000*9.81; up = np.array([0, 0, 1.0]); cda = .01
    for _ in range(3):
        th = math.atan(.5*1.2*144*cda/W); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(m, d, up) for g, m in tris.items() if g in cd}; cda = sum(a*cd[g] for g, a in ar.items())/1e6
    whole = drag.silhouette([x for g, m in tris.items() if g in cd for x in m], d, up); plan = 0
    for x, y, z, R in discs:
        L = []
        for g, m in tris.items():
            if g in ("motors", "tail", "prop", "in") or g not in cd: continue
            for v, f in m:
                e = np.linalg.norm(v[f[:, 1]]-v[f[:, 0]], axis=1).max() if len(f) else 0
                if e > 8: import trimesh; v, f = trimesh.remesh.subdivide_to_size(v, f, 8, max_iter=12)
                c = v[f].mean(1); k = np.hypot(c[:, 0]-x, c[:, 1]-y); k = (k < R) & (k > 15) & (c[:, 2] < z+5)
                if k.any(): L.append((v, f[k]))
        if L: plan += drag.silhouette(L, up, np.array([1.0, 0, 0]))
    vi = math.sqrt(W/4/(2*1.2*math.pi*.0635**2)); down = .5*1.2*(1.3*vi)**2*plan/1e6*washcd/W
    if os.environ.get('SHOW'): print('   CdA cm2', {g: (round(a/100, 1), round(a*cd[g]/100, 1)) for g, a in ar.items()})
    return dict(mass=W_g, whole=whole/100, body=sum(ar.get(g, 0) for g in ("body", "wing", "open"))/100, cda=cda*1e4, down=down*100, plan=plan/100)
def times(N, base):
    """Flight times with 20 % kept. The wash above that of the old Mini costs power, below it gives some back."""
    d = calc.DR["QN050"]; keep = dict(d); info = json.load(open(os.path.join(HW, "qn050", "model.json"))); info["mass_total"] = N["mass"]; real = json.load; calc.json.load = lambda f: info; w = ((1-base/100)/(1-N["down"]/100))**1.5; E = d["wh"]*calc.AGE*(1-calc.RESERVE)*60
    try:
        for v, k in ((12, "t12"), (18, "t18")):
            d["cda"] = N["cda"]/1e4; d["cruise"] = v; r = calc.drone("QN050"); N["hover"] = E/(r["hover"]*w+d["avi"]); N[k] = E/((r["cruise"]-d["avi"])*w+d["avi"]); N["vhold"] = r["vhold"]
    finally: calc.json.load = real; d.clear(); d.update(keep)
    return N
def tris(A):
    T = {}
    for p in A.parts: q = p["m"].to_mesh(); T.setdefault(p["g"], []).append((np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)))
    return T
BASE = 6.3        # wash of the old Mini in calc/drag.py, per cent
def do(name, full):
    t = time.time(); A = importlib.import_module(name).build(); bad, gap, tips = A.check(); c = A.cg(); B = np.array([p["m"].bounding_box() for p in A.parts]); dk = A.dock(); miss = [k for k in A.bom if k not in A.used]
    N = times(numbers(tris(A), A.mass(), A.discs, A.cd, A.wash), BASE); X = B.max(0)[3:]-B.min(0)[:3]
    own = sum(p["mass"] for p in A.parts if not any(p["name"].startswith(k) for k in list(BOARD)+["cell", "motor", "prop", "camera", "thermal", "antenna"]))
    mx = np.mean([d[0] for d in A.discs]); N.update(name=name, clash=len(bad), gap=gap, tips=round(tips, 1), cg=[round(float(q), 1) for q in c], off=round(float(c[0]-mx), 1), size=[round(float(q)) for q in X], dock=[round(q, 1) for q in dk], how=A.how, weak=A.weak, own=round(own))
    print(name, f"{time.time()-t:.0f}s", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in N.items() if k not in ("how", "weak")}); print("  clash", sorted(bad, key=lambda q: -q[2])[:12]); print("  not placed", miss)
    json.dump(N, open(os.path.join(HERE, "render", name+".json"), "w"), default=float)
    M = A.scene(); np.savez_compressed(os.path.join(os.environ.get("TMP_DIR", HERE), "mesh_"+name+".npz"), *M)
    if full != "none": shots(name if full else "q_"+name, M, size=(1200, 760) if full else (900, 570), spp=8 if full else 3)
if __name__ == "__main__":
    for n in sys.argv[2:]: do(n, {"full": True, "quick": False, "check": "none"}[sys.argv[1]])
