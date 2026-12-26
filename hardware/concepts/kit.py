"""Kit for the five shape studies of the Mini (QN050). Every study uses the same bought parts, so that only the shape decides.
Solids are meshes (manifold3d): quick to build and to check. This is a study: no manufacturing files come out of here. Units mm and g."""
import math, os, re, sys
import numpy as np, manifold3d as m3
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE)
os.environ.setdefault("FINISH", "light")
sys.path[:0] = [os.path.join(HW, "common"), os.path.join(HW, "calc")]
import oro, render
from oro import MATERIALS
from solids import *
render.STUDIO = True
oro.MATERIALS["cells"] = ((0.10, 0.09, 0.16), 0.0, 0.40, 2.5)

# ---------- the study
def bom(path="qn050/concept/model.py"):
    """Bought parts with their masses: read from the model of a drone, so that all studies carry the same"""
    out = {}
    src = open(os.path.join(HW, path)).read()
    for k, q, m in re.findall(r'^A\.buy\("(\w+)", "[^"]*", (\d+), ([\d.]+),', src, re.M): out[k] = float(q)*float(m)
    return out
FASTENERS = 34.0        # screws, inserts, nuts and spacers of the worked out Mini: same allowance for all

class Study:
    def __init__(self, n, name, text, src="qn050/concept/model.py"):
        self.n, self.name, self.text = n, name, text; self.parts = []; self.bom = bom(src); self.discs = []; self.used = {}; self.note = {}
    def add(self, name, m, mat, mass=None, g="body", fill=1.0, grp=None):
        """g: body, arms, legs, motors, open, rings, tail, in (inside), prop. mass None: volume x density"""
        if isinstance(m, (list, tuple)): m = Man.batch_boolean(list(m), m3.OpType.Add)
        if m.is_empty(): raise ValueError(name+" is empty")
        self.parts.append(dict(name=name, m=m, mat=mat, mass=m.volume()/1000*MATERIALS[mat][3]*fill if mass is None else mass, g=g, grp=grp or name)); return m
    def trim(self, what, by, d=0.0):
        """Cut the parts called what.. by the parts called by.."""
        T = Man.batch_boolean([p["m"] for p in self.parts if p["name"].startswith(tuple(by))], m3.OpType.Add)
        for p in self.parts:
            if p["name"].startswith(tuple(what)):
                v = p["m"].volume(); p["m"] = p["m"]-T; p["mass"] *= p["m"].volume()/v
    def unit(self, key, name, m, mat, g="in", share=1.0, grp=None):
        self.used[key] = self.used.get(key, 0)+share; return self.add(name, m, mat, self.bom[key]*share, g, grp=grp)
    def mass(self): return sum(p["mass"] for p in self.parts)+sum(m*(1-min(self.used.get(k, 0), 1)) for k, m in self.bom.items() if k != "cell" or 1)+getattr(self, "fasteners", FASTENERS)
    def cg(self):
        M = 0; c = np.zeros(3)
        for p in self.parts:
            if p["mass"]: q = p["m"].to_mesh(); v = np.asarray(q.vert_properties)[:, :3]; M += p["mass"]; c += p["mass"]*centroid(p["m"])
        return c/M
    # --- the same bought parts
    def rotors(self, pos, z, tip="graphite", ring="throat", spin=True, D=127, pitch=109):
        """D, pitch: propeller in mm. 127 x 109 is the 5x4.3 of the first studies"""
        self.pos = pos; PRP = PROP if (D, pitch) == (127, 109) else make_prop(D, pitch)
        for i, (x, y) in enumerate(pos):
            zz = z[i] if isinstance(z, (list, tuple)) else z; cw = 1 if i in (0, 1) else -1; b, bl, sh = MOTOR; at = (x, y, zz)
            self.unit("motor", f"motor{i}", b.translate(at), "motor", "motors", 1/4, f"rotor{i}"); self.add(f"bell{i}", bl.translate(at), "motor", 0, "motors", grp=f"rotor{i}"); self.add(f"shaft{i}", sh.translate(at), "steel", 0, "motors", grp=f"rotor{i}")
            if ring: self.add(f"ring{i}", (cyl(0, 0, 3.4, 4.6, 14.35)-cyl(0, 0, 3, 5, 13.2)).translate(at), ring, .1, "motors", grp=f"rotor{i}")
            pr, tp = PRP[cw > 0]; pr, tp = pr.rotate((0, 0, 20*i)).translate(at), tp.rotate((0, 0, 20*i)).translate(at)
            self.unit("propeller", f"prop{i}", pr, "blade", "prop", 1/4, f"rotor{i}"); self.add(f"tip{i}", tp, tip, 0, "prop", grp=f"rotor{i}")
            if spin: self.add(f"spin{i}", ((cyl(0, 0, 25.2, 28.6, 6.5, 5.7)+cyl(0, 0, 28.6, 30.7, 5.7, 3.2))-cyl(0, 0, 25, 29.95, 4.6)).translate(at), "graphite", None, "motors", grp=f"rotor{i}")
            self.discs.append((x, y, zz+21.8, D/2))
    def cells(self, L):
        """L: (x, y, z) of the back end of each cell axis, or (x, y, z, 'y') for cells across"""
        for i, c in enumerate(L):
            m = axx(c[0], c[0]+70.2, c[1], c[2], 10.8) if len(c) == 3 else Man.cylinder(70.2, 10.8).rotate((-90, 0, 0)).translate(c[:3])
            self.unit("cell", f"cell{i}", m, "cells", "in", 1/6, "pack")
    def boards(self, at):
        for k, v in at.items():
            x, y, z = v[:3]; rot = v[3] if len(v) > 3 else (0, 0, 0); lx, ly, lz, mat, key = BOARD[k]; m = box(0, 0, -lz/2, lx, ly, lz, 1).rotate(rot).translate((x, y, z)); self.unit(key, k, m, mat)
    def eye(self, x, y, z, tilt=0, r=6.0, key="camera", big=0):
        """camera looking to +x; x is the front of its lens. big: diameter of a larger lens in front of the same sensor"""
        R = r; T = lambda m: m.rotate((0, tilt, 0)).translate((x, y, z))
        self.unit(key, key, T(box(-12, 0, -9.2, 1.6, 18.5, 18.4)), "pcb", grp=key); self.add(key+"_barrel", T(axx(-11.2, -.1, 0, 0, R)-axx(-1.2, 1, 0, 0, R*.8)), "alu_black", 0, grp=key); self.add(key+"_lens", T(axx(-1.2, -.7, 0, 0, R*.79)+ball(-1.2-R*.9, 0, 0, R*1.15) ^ axx(-1.2, 2, 0, 0, R*.79)), "lens", 0, grp=key)
        self.add(key+"_rim", T(axx(-.5, .1, 0, 0, R*1.0)-axx(-1, 1, 0, 0, R*.86)), "aluminium", 0, grp=key)
    def foot(self, i, x, y, z):
        self.add(f"foot{i}", ball(x, y, z, 4.2) ^ box(x, y, z-9, 20, 20, 9), "gold", 1.2, "legs", grp=self.parts[-1]["grp"])
    def decal(self, name, solid, prism, n, mat="code", t=.25):
        """prism cut to a thin layer on the surface of solid; n: direction out of it"""
        n = np.asarray(n, float); self.add(name, (solid.translate(tuple(n*t)) ^ prism)-solid, mat, .1, "in")
    # --- results
    def check(self):
        B = [(p, np.array(p["m"].bounding_box())) for p in self.parts]; bad = []
        for i, (p, a) in enumerate(B):
            for q, b in B[i+1:]:
                if p["grp"] == q["grp"] or (a[3:] <= b[:3]).any() or (b[3:] <= a[:3]).any(): continue
                v = (p["m"] ^ q["m"]).volume()
                if v > 1.0: bad.append((p["name"], q["name"], round(v, 1)))
        gap = 1e9
        for i, (x, y, z, R) in enumerate(self.discs):
            d = cyl(x, y, z-4.5, z+4.5, R)
            for p in self.parts:
                if p["grp"].startswith("rotor"): continue
                g = d.min_gap(p["m"], 12.0)
                if g < gap: gap, who = g, p["name"]
        D = self.discs; tips = min(math.hypot(a[0]-b[0], a[1]-b[1])-a[3]-b[3] for i, a in enumerate(D) for b in D[i+1:])
        return bad, f"{gap:.1f} mm to {who}", tips
    def dock(self, FX=50., FY=62., C=36., RS=5., F=12., rb=38., leg_r=10.2):
        import trimesh
        tan = math.tan(math.radians(25)); top = F+(C-RS)*tan; X = []
        for p in self.parts:
            q = p["m"].to_mesh(); v, f = np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts); X += [v, trimesh.sample.sample_surface(trimesh.Trimesh(v, f, process=False), 3000, seed=1)[0]]
        X = np.vstack(X); X[:, 2] -= X[:, 2].min(); leg = np.zeros(len(X), bool)
        for sx, sy in QUAD: leg |= np.hypot(X[:, 0]-sx*FX, X[:, 1]-sy*FY) < leg_r
        B = X[~leg]; out = []
        for r in (0, .5, .9):
            w = 1e9
            for a in range(0, 360, 30):
                e = r*(C-RS); dx, dy = e*math.cos(math.radians(a)), e*math.sin(math.radians(a)); zz = B[:, 2]+F+e*tan; w = min(w, (zz-6).min())
                for sx, sy in QUAD:
                    rr = np.hypot(B[:, 0]+dx-sx*FX, B[:, 1]+dy-sy*FY); q = rr < rb
                    if q.any(): w = min(w, (zz[q]-np.where(rr[q] > C, top+1.2, F+np.maximum(rr[q]-RS, 0)*tan)).min())
            out.append(float(w))
        return out
    def scene(self, skip=()):
        V, N, F, M = [], [], [], []; off = 0; keys = list(MATERIALS)
        for p in self.parts:
            if p["mat"] == "clear" or p["name"] in skip: continue
            q = p["m"].to_mesh(); v, f = crease(np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int)); V.append(v[0]); N.append(v[1]); F.append(f+off); M.append(np.full(len(f), keys.index(p["mat"]))); off += len(v[0])
        return np.vstack(V), np.vstack(N), np.vstack(F), np.concatenate(M)
VIEWS = dict(low=(33, 7), rear=(147, 34), side=(90, 3), top=(.01, 89))
def shots(name, mesh, views=VIEWS, size=(1200, 760), spp=6, zoom=1.0):
    sc = render.Scene(*mesh, [MATERIALS[k] for k in MATERIALS]); out = []
    for k, (a, e) in views.items(): p = os.path.join(HERE, "render", f"{name}_{k}.png"); sc.shot(p, a, e, zoom, size, spp); out.append(p)
    return out
BOARD = dict(computer=(65, 30, 5, "pcb", "sbc"), autopilot=(36, 36, 6, "pcb", "aio"), pluma=(30, 30, 6, "pcb", "pluma"), video=(35, 25, 8, "aluminium", "video"), charge=(32, 20, 5, "pcb", "charge"), ave=(21, 17.8, 4, "pcb", "ave"),
             halt=(30, 21, 6, "throat", "halt"), switch=(24, 24, 3.6, "chip", "halt_switch"), flow=(24, 13, 10, "chip", "flow"), rid=(13, 29, 6, "throat", "rid"), gnss=(21, 21, 8, "belly", "gnss"), rc=(11, 18, 3, "pcb", "rc"))
def _bought():
    b, bl, sh = oro.motor(0, 0, 0, 27.6, 18.5, 5, 10.6, mount=(16, 3)); return [from_cad(k) for k in (b, bl, sh)], make_prop(127, 109)
MOTOR, PROP = _bought()
def antennas(A, blades, mat="shell", grp="ant"):
    """blades: list of (root, axis, length, chord, thickness, key). Wire of 66 or 82 mm inside, never carbon"""
    for i, (p, ax, L, c, h, key, w) in enumerate(blades):
        p = np.asarray(p, float); s, u, d = frame(ax, (1, 0, 0)); n = 5; T = np.linspace(0, 1, n); S = [np.column_stack([q[:, 1]*1.0, q[:, 0]]) for q in (np.array([(.42, 0), (.1, .5), (-.5, .12), (-.5, -.12), (.1, -.5)])*[c*(1-.62*t), h*(1-.35*t)] for t in T)]
        m = sweep([p+d*L*t for t in T], S, up=(1, 0, 0)); W = rod(p+d*1, p+d*(1+w), .5); A.add(f"tail_blade{i}", m-rod(p-d, p+d*(1.6+w), .62), mat, None, "tail", grp=grp+str(i)); A.unit(key, f"antenna{i}", W, "rubber", grp=grp+str(i))
