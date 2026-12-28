"""Fine meshes of the approved drones for product.py.  Usage, from hardware/:  .venv/bin/python product/export.py qn020 OUT_FOLDER   (or qn035, qn060, qn100, qn210, nest)
Runs the model file of the drone, with more sides on the round parts than the web model, and saves each part on its own. Millimetres, nose to +X, up is +Z."""
import json, os, sys, types
import numpy as np
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); code, out = sys.argv[1:3]
os.environ.setdefault("FINISH", "dark" if code == "qn210" else "light")        # the approved finish: only the Pro is night blue
if code == "nest":                                                                      # the Nest S is made of CAD solids
    os.environ["NEST"] = "S"; sys.path[:0] = [os.path.join(HW, "common"), os.path.join(HW, "nest")]; sys.argv = ["model.py"]; import oro; oro.Assembly.dxf = lambda *a, **k: None      # do not write the drawings again
    import flat; D = {}; P = []
    for i, p in enumerate(flat.A.parts): v, f = flat.A.tess(p.shape, .03, .12); b = p.shape.bounding_box(); D[f"v{i}"], D[f"f{i}"] = v.astype(np.float32), f.astype(np.int32); P.append(dict(name=p.name, mat=p.mat, unit="body", box=[*map(float, b.min), *map(float, b.max)]))
    D["info"] = np.array(json.dumps(dict(parts=P, discs=[], mats={k: [list(map(float, v[0])), float(v[1]), float(v[2])] for k, v in flat.MATERIALS.items()}))); np.savez_compressed(os.path.join(out, "nest.npz"), **D); print("nest", len(P), "parts"); sys.exit()
sys.path[:0] = [os.path.join(HW, "common"), os.path.join(HW, code)]; sys.argv = ["model.py", "none"]
FINER = {"solids": [("P.exterior.length, 1.8)", "P.exterior.length, .9)"), ("2.0+d*.15", "1.1+d*.08")],              # the same curves with more points on them
    "qn060": [("up, lo, 2.4)", "up, lo, 1.2)"), ("-.03), 2.4)", "-.03), 1.2)"), ("n = 13; T", "n = 97; T"), ("np.linspace(-1, 1, 15)", "np.linspace(-1, 1, 49)"), ("range(1, 11)", "range(8, 88)"), ("range(0, 11)", "range(0, 88)"), ("2*math.pi, 28,", "2*math.pi, 84,"), ("(6, 40, 16)", "(6, 40, 48)"), ("(46, L-3, 9)", "(46, L-3, 40)")],
    "qn210": [("S_ = np.linspace(0, 1, 11)", "S_ = np.linspace(0, 1, 61)")]}
def load(name, path, key):
    t = open(path).read()
    for a, b in FINER.get(key, []): assert key == "solids" or a in t, a; t = t.replace(a, b)
    m = types.ModuleType(name); m.__file__ = path; sys.modules[name] = m; exec(compile(t, path, "exec"), m.__dict__); return m
solids = load("solids", os.path.join(HW, "common", "solids.py"), "solids"); coarse, cad = solids.seg, solids.from_cad
solids.seg = lambda r: max(int(coarse(r)*2.5)//8*8, 48); solids.from_cad = lambda s, tol=.05, ang=.2: cad(s, tol/2.5, ang/2)
model = load("model", os.path.join(HW, code, "model.py"), code)
from solids import cyl, ball, m3, Man
A = model.A; D = {}; P = []
def optics(p):
    """A camera lens as it is made: a front glass, a black barrel with steps, a second glass and the pupil. The outside does not change"""
    b = np.array(p.m.bounding_box()); d = b[3:]-b[:3]; k = int(np.argmin(d)); up = (b[k]+b[k+3])/2 > (0 if k == 2 else -1e9); c = (b[:3]+b[3:])/2; R = max(d)/2; c[k] = b[k+3] if up else b[k]
    turn = (lambda m: m.rotate((0, 90, 0))) if k == 0 else (lambda m: m) if up else (lambda m: m.rotate((180, 0, 0))); at = lambda m: turn(m).translate(tuple(c)); a = np.zeros(3); a[k] = 1 if up else -1
    deep = 1.45*R; hole = at(cyl(0, 0, -deep, 0, .97*R)); steps = [(.60, .86), (.78, .74), (.96, .64), (1.14, .54), (1.30, .30)]; cup = cyl(0, 0, -deep, -.5*R, .965*R)
    top = -.4*R
    for z, r in steps: cup = cup-cyl(0, 0, -z*R, top, r*R); top = -z*R+.01
    for q in A.parts:
        if q is not p and q.unit == p.unit: q.m = q.m-hole
    cap = lambda r, z, bulge: ball(0, 0, z*R-bulge*R, bulge*R) ^ cyl(0, 0, -3*R, 3*R, r*R)
    front = p.m-p.m.translate(tuple(-a*.17*R)); out = [("front_glass", front, "optic"), ("baffle", at(cup), "baffle"), ("second_glass", at(cap(.73, -.52, 1.2) ^ cyl(0, 0, -.74*R, 0, R)), "optic2"), ("pupil_glass", at(cap(.53, -.98, .8) ^ cyl(0, 0, -1.1*R, 0, R)), "optic3")]
    return [type("Q", (), dict(name=p.name+"_"+n, m=m, mat=t, unit=p.unit))() for n, m, t in out if not m.is_empty()]
for p in [p for p in A.parts if p.mat == "lens"]:
    if p.name.startswith("thermal"): p.mat = "germanium"
    elif not p.name.startswith("landing"): A.parts += optics(p); A.parts.remove(p)
A.parts = [p for p in A.parts if not p.m.is_empty()]
for i, p in enumerate(A.parts):
    q = p.m.simplify(.004).to_mesh(); D[f"v{i}"] = np.asarray(q.vert_properties)[:, :3].astype(np.float32); D[f"f{i}"] = np.asarray(q.tri_verts).astype(np.int32); b = p.m.bounding_box()
    P.append(dict(name=p.name, mat=p.mat, unit=p.unit, box=[round(float(x), 2) for x in b]))
import oro
D["info"] = np.array(json.dumps(dict(parts=P, discs=[[float(x) for x in d] for d in A.discs], mats={k: [list(map(float, v[0])), float(v[1]), float(v[2])] for k, v in oro.MATERIALS.items()})))
np.savez_compressed(os.path.join(out, code+".npz"), **D); print(code, len(P), "parts", sum(len(D[f"f{i}"]) for i in range(len(P))), "triangles")
