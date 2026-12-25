"""Drag area of a drone from its CAD model: silhouettes of every part, seen from the front at the cruise tilt.
Usage: python calc/drag.py qn100/model.py [mass_g cruise_ms]
CdA = sum of frontal area x drag coefficient. The coefficients are ASSUMED from book values of similar shapes; no wind tunnel was used. Expect errors of 30 %."""
import importlib.util, math, os, sys
import numpy as np
RHO, G = 1.2, 9.81
# group: (words in the part name, coefficient for a lean shape, coefficient for a blunt one)
GROUPS = {"body": (("canopy", "belly", "throat", "mask", "visor", "glass", "light_line", "cut_", "logo", "marking_plate", "strobe"), 0.38, 0.45),      # lean: faceted, narrow nose, short cut tail
          "arms": (("arm_cover", "strut_", "arm_front", "arm_rear", "main_plate"), 0.60, 1.00),
          "motors": (("motor_",), 1.00, 1.00), "legs": (("leg_", "foot_contact"), 0.60, 0.60),
          "tail": (("tail", "fork", "fin_"), 0.45, 0.90), "antennas": (("antenna",), 1.10, 1.10)}

def silhouette(meshes, d, up, px=0.25):
    """Area in mm2 of the union of the shadows along the direction d."""
    from PIL import Image, ImageDraw
    d = d/np.linalg.norm(d); r = np.cross(d, up); r /= np.linalg.norm(r); u = np.cross(r, d)
    P = [(v@r, v@u, f) for v, f in meshes]
    x0 = min(p[0].min() for p in P); y0 = min(p[1].min() for p in P); W = int((max(p[0].max() for p in P)-x0)/px)+3; H = int((max(p[1].max() for p in P)-y0)/px)+3
    im = Image.new("1", (W, H)); dr = ImageDraw.Draw(im)
    for a, b, f in P:
        q = np.stack([(a-x0)/px+1, (b-y0)/px+1], 1)[f]
        for t in q: dr.polygon([tuple(k) for k in t], fill=1)
    return float(np.array(im).sum())*px*px

def load(path):
    sp = importlib.util.spec_from_file_location("m"+str(abs(hash(path))), path); m = importlib.util.module_from_spec(sp); a, sys.argv = sys.argv, ["m"]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); sp.loader.exec_module(m); sys.argv = a; return m.A

def analyse(path, blunt, v=12.0, drop=(), bare=False):
    """drop: parts left out; bare: arms are plain plates."""
    A = load(path); A.parts = [p for p in A.parts if not p.name.startswith(tuple(drop) or ("-",))]
    if any(p.name.startswith(("fin_", "tail_edge")) for p in A.parts): A.parts = [p for p in A.parts if not p.name.startswith("antenna") or p.kind == "x"]  # the antennas are inside the fins
    W = A.total_mass()/1000*G; M = {}
    outer = lambda p: next((g for g, (w, *_ ) in GROUPS.items() if any(p.name.startswith(k) for k in w)), None)
    for p in A.parts:
        g = outer(p)
        if g and "screw" not in p.name and "insert" not in p.name: M.setdefault(g, []).append(A.tess(p.shape, 0.3, 0.6))
    cda = 0.01
    for _ in range(3):
        th = math.atan(0.5*RHO*v*v*cda/W); d = np.array([-math.cos(th), 0, -math.sin(th)])*-1.0
        d = np.array([math.cos(th), 0, math.sin(th)])       # the air comes from the front and a little from above
        ar = {g: silhouette(m, d, np.array([0, 0, 1.0])) for g, m in M.items()}
        k_ = lambda g: GROUPS[g][2 if blunt or (bare and g == "arms") else 1]; cda = sum(a*k_(g) for g, a in ar.items())/1e6
    whole = silhouette([x for m in M.values() for x in m], d, np.array([0, 0, 1.0]))
    # wash of the propellers on the arms: area under the discs, seen from above
    plan = 0
    for x, y, z, R, h in A.discs:
        parts = []
        for vv, f in M["arms"]+M["legs"]:
            c = vv[f].mean(1); k = np.hypot(c[:, 0]-x, c[:, 1]-y) < R; k &= np.hypot(c[:, 0]-x, c[:, 1]-y) > 15
            if k.any(): parts.append((vv, f[k]))
        plan += silhouette(parts, np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))
    T = W/4; Ad = math.pi*(A.discs[0][3]/1000)**2; vi = math.sqrt(T/(2*RHO*Ad)); cd = 1.9 if blunt or bare else 1.3
    down = 0.5*RHO*(1.3*vi)**2*plan/1e6*cd/W                     # ASSUMED: wash at 1.3 times the induced speed where the arms are
    return dict(A=A, W=W, areas=ar, whole=whole, cda=cda, tilt=math.degrees(th), drag=0.5*RHO*v*v*cda, down=down, plan=plan)

if __name__ == "__main__":
    for path in sys.argv[1:]:
        blunt = path.endswith(":blunt"); r = analyse(path.replace(":blunt", ""), blunt)
        print(f"{path}: {r['W']/G*1000:.0f} g, silhouette {r['whole']/100:.0f} cm2, CdA {r['cda']*1e4:.0f} cm2, drag at 12 m/s {r['drag']:.2f} N, tilt {r['tilt']:.1f} deg, wash lost on the arms {r['down']*100:.1f} % (arms under the discs {r['plan']/100:.0f} cm2)")
        for g, a in r["areas"].items(): print(f"   {g:9s} {a/100:6.1f} cm2  Cd {GROUPS[g][2 if blunt else 1]:.2f}  CdA {a*GROUPS[g][2 if blunt else 1]/100:5.1f} cm2")
