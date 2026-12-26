"""python concepts/pronum.py   The Pro: old and new with the same method, the three lidars, and what the cameras and the lidar can see."""
import importlib, os, json
from kit import *
import run, drag, calc, trimesh
RHO, G = 1.2, 9.81; CDT = dict(body=.40, arms=.8, motors=1.0, legs=.6, gimbal=.8, lidar=.8, tail=.6)
def power(m, cda, avi, v=0, k=1.0):
    """Hover: maker's table of motor and propeller. Forward: same formula as calc.py"""
    W = m/1000*G; T = W/4; A = math.pi*(.2667)**2; hov = 4*float(np.interp(m/4, calc.PRO[:, 0], calc.PRO[:, 1]))*k*calc.BENCH['table']
    if not v: return hov*1.0+avi
    vh = math.sqrt(T/(2*RHO*A)); et = 4*T*vh/hov; tip = math.pi*.5334*math.sqrt(T/(RHO*.10*.5334**4)); dr = .5*RHO*v*v*cda; Tt = math.hypot(W, dr); vi = calc.induced(Tt/4, A, v); return hov*(.7*Tt*vi/(W*vh)+.3*(1+3*(v/tip)**2))+dr*v/et*.9+avi
def cda(T, m, v=14):
    W = m/1000*G; c = .02; up = np.array([0, 0, 1.])
    for _ in range(3): th = math.atan(.5*RHO*v*v*c/W); d = np.array([math.cos(th), 0, math.sin(th)]); ar = {g: drag.silhouette(q, d, up, .5) for g, q in T.items()}; c = sum(a*CDT[g] for g, a in ar.items())/1e6
    return c, ar
E_ = 976.8*calc.AGE*(1-calc.RESERVE)*60
def line(t, m, c, avi): print(f"{t:46s} {m:6.0f} g  CdA {c*1e4:4.0f} cm2  avi {avi:4.1f} W  hover {E_/power(m, c, avi):5.1f}  14 m/s {E_/power(m, c, avi, 14):5.1f}  18 m/s {E_/power(m, c, avi, 18):5.1f}  T/W {4*5838/m:.2f}")
def view(A, at, fov, up, dist=60., n=60000):
    """share of its field that is hidden, and by what. fov: function of the elevation"""
    M = []; own = []
    for p in A.parts:
        if p["g"] == "prop" or p["name"].startswith(at[1]): continue
        q = p["m"].to_mesh(); f = np.asarray(q.tri_verts); M.append(trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], f, process=False)); own += [p["g"] if p["g"] not in ("in", "body") else "body"]*len(f)
    mesh = trimesh.util.concatenate(M); k = np.arange(n)+.5; z = 1-2*k/n; ph = np.pi*(1+5**.5)*k; r = np.sqrt(1-z*z); D = np.column_stack([r*np.cos(ph), r*np.sin(ph), z]); el = np.degrees(np.arcsin(z)); use = fov(el); t = mesh.ray.intersects_first(np.repeat(np.array(at[0], float)[None], n, 0), D); hit = t >= 0
    who = {}; own = np.array(own)
    for g in set(own): who[g] = float((use & hit & (own[np.maximum(t, 0)] == g)).sum()/use.sum()*100)
    return D, use & ~hit, use, who
if __name__ == "__main__":
    O = drag.load(os.path.join(HW, "qn210", "model.py")); T = {}
    grp = dict(body=("canopy", "belly", "waist", "wing_root", "parachute", "mask", "eye"), arms=("arm_", "joint", "motor_mount", "esc"), motors=("motor_",), legs=("leg_",), gimbal=("gimbal",), lidar=("lidar",), tail=("tail_", "antenna_868"))
    for p in O.parts:
        g = next((g for g in ("arms", "body", "motors", "legs", "gimbal", "lidar", "tail") if p.name.startswith(grp[g])), None)
        if g and "screw" not in p.name: v, f = O.tess(p.shape, .5, .6); T.setdefault(g, []).append((np.asarray(v, float), np.asarray(f, int)))
    m0 = O.total_mass(); c0, a0 = cda(T, m0); print("old", {g: round(a/100) for g, a in a0.items()}); line("old Pro, as published", m0, .085, 45); line("old Pro, drag from its silhouette", m0, c0, 45); line("old Pro with the Jetson", m0+49, c0, 54)
    for s, w, t in (("sf45", 0, "new Pro, LightWare SF45/B"), ("mid360", 4, "new Pro, Livox Mid-360"), ("os0", 15, "new Pro, Ouster OS0")):
        A = importlib.import_module("pro").build(s); T = {g: q for g, q in run.tris(A).items() if g in CDT}; m = A.mass(); c, ar = cda(T, m); line(t, m, c, 54+w+1.0); line("   the same with 5 % more mass", m*1.05, c, 54+w+1.0)
        if s == "mid360": keep = A; print("new", {g: round(a/100) for g, a in ar.items()})
    A = keep; D, ok1, u1, w1 = view(A, ((118, 0, 72.5), "eye_top"), lambda e: e > -20, 1); _, ok2, u2, w2 = view(A, ((-10, 0, -96.5), "eye_low"), lambda e: e < 20, -1); see = ok1 | ok2
    print(f"360: hidden {100*(1-see.mean()):.1f} % of the whole sphere. Upper lens loses {({str(k): round(v, 1) for k, v in w1.items() if v > .05})}, lower {({str(k): round(v, 1) for k, v in w2.items() if v > .05})}")
    h = ~see; az = np.degrees(np.arctan2(D[:, 1], D[:, 0])); el = np.degrees(np.arcsin(D[:, 2])); H, ye, xe = np.histogram2d(el[h], az[h], [range(-90, 91, 15), range(-180, 181, 30)]); N, _, _ = np.histogram2d(el, az, [range(-90, 91, 15), range(-180, 181, 30)])
    for i in range(12): 
        q = [(int(xe[j]), round(100*H[i, j]/max(N[i, j], 1))) for j in range(12) if H[i, j]/max(N[i, j], 1) > .08]
        if q: print(f"   elevation {int(ye[i])} to {int(ye[i])+15}: hidden (azimuth from, %) {q}")
    x, y, z = A.lidar; _, ok, u, w = view(A, ((x, y, z), "lidar"), lambda e: (e > -52) & (e < 7), -1); print(f"lidar, upside down: hidden {100*(1-ok.sum()/u.sum()):.1f} % of its field: {({str(k): round(v, 1) for k, v in w.items() if v > .05})}")
    print("feet at", importlib.import_module("pro").ZF, "lowest gimbal", min(p["m"].bounding_box()[2] for p in A.parts if p["g"] == "gimbal"))
    # heat inside the closed body at 35 C in full sun, steady. ASSUMED: 45 W of electronics in the body, 24 A through 0.036 ohm of battery, h 10 inside, 40 outside in flight, absorbed 0.9 dark, 0.35 light
    sk = sum(p["m"].volume() for p in A.parts if p["name"] in ("canopy", "belly", "glass", "face"))/1.7/1e6; pl = drag.silhouette([(np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)) for q in (p["m"].to_mesh() for p in A.parts if p["name"] in ("canopy", "belly", "glass"))], np.array([0, 0, 1.]), np.array([1., 0, 0]))/1e6
    Q = 45+24**2*.036; k = 1/(1/(10*sk)+1/(40*sk)); air = .0025*1.15*1005*.6; print(f"skin {sk:.3f} m2, from above {pl:.3f} m2, heat {Q:.0f} W")
    for n, a in (("dark", .9), ("light back", .35)): x = 35+800*a*pl/(40*sk); print(f"{n}: outer skin gains {x-35:.0f} C from the sun; inside closed {x+Q/k:.0f} C, with a fan of 40 mm and open path {x+Q/(k+air):.0f} C")
