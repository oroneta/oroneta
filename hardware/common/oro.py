"""Shared CAD kit for the Oroneta family (build123d).

Axes: +X nose, +Y left, +Z up. Millimetres and grams.
Every product script fills an Assembly; Assembly.finish() exports and verifies it.
"""
import json, math, os, re, sys, time
import numpy as np
from build123d import *
from nanocct.gp import gp_Trsf, gp_Ax2, gp_Pnt, gp_Dir
from nanocct.BRepBuilderAPI import BRepBuilderAPI_Transform
from nanocct.BRepTools import BRepTools
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.IMeshTools import IMeshTools_Parameters

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
sys.path.insert(0, HERE)
BED = (256.0, 256.0, 256.0)

# name: (rgb, metallic, roughness, density g/cm3)
MATERIALS = {
    "back":     ((0.016, 0.018, 0.050), 0.10, 0.38, 1.07),  # ASA, night-blue back
    "belly":    ((0.70, 0.70, 0.75), 0.0, 0.50, 1.07),      # ASA, pearl belly
    "throat":   ((0.095, 0.030, 0.88), 0.0, 0.42, 1.07),      # ASA, Oroneta violet throat
    "night":    ((0.012, 0.015, 0.046), 0.05, 0.56, 1.07),  # ASA, night blue, matt
    "graphite": ((0.040, 0.042, 0.050), 0.05, 0.60, 1.07),  # ASA, graphite, matt
    "visor":    ((0.004, 0.004, 0.010), 0.25, 0.05, 1.20),  # clear polycarbonate over a black inside: looks like dark glass
    "shell":    ((0.012, 0.015, 0.046), 0.05, 0.56, 1.07),  # ASA, matt: night blue or pearl, see FINISH
    "code":     ((0.93, 0.93, 0.97), 0.0, 0.45, 1.07),      # stencil code, contrast to the shell
    "blade":    ((0.21, 0.22, 0.24), 0.0, 0.45, 1.2),
    "violet_light": ((0.17, 0.05, 1.0), 0.0, 0.40, 1.07),
    "logo":     ((0.93, 0.93, 0.97), 0.0, 0.35, 1.07),
    "tpu":      ((0.018, 0.018, 0.022), 0.0, 0.85, 1.21),
    "pa_cf":    ((0.030, 0.030, 0.036), 0.05, 0.62, 1.10),     # PA6-CF / PA12-CF
    "petg":     ((0.022, 0.022, 0.030), 0.0, 0.45, 1.27),
    "petg_light":((0.80, 0.80, 0.84), 0.0, 0.50, 1.27),
    "carbon":   ((0.014, 0.014, 0.018), 0.25, 0.33, 1.55),
    "aluminium":((0.74, 0.75, 0.78), 0.9, 0.35, 2.70),
    "alu_black":((0.03, 0.03, 0.04), 0.8, 0.38, 2.70),
    "steel":    ((0.62, 0.62, 0.65), 0.95, 0.30, 7.85),
    "brass":    ((0.85, 0.65, 0.30), 0.9, 0.35, 8.40),
    "gold":     ((0.95, 0.72, 0.30), 0.95, 0.25, 8.40),
    "motor":    ((0.06, 0.055, 0.08), 0.85, 0.32, 5.0),
    "motor_v":  ((0.13, 0.06, 0.75), 0.75, 0.30, 5.0),
    "prop":     ((0.035, 0.035, 0.045), 0.0, 0.35, 1.2),
    "pcb":      ((0.01, 0.09, 0.06), 0.1, 0.5, 1.9),
    "chip":     ((0.012, 0.012, 0.015), 0.1, 0.45, 2.0),
    "battery":  ((0.05, 0.04, 0.10), 0.0, 0.55, 2.5),
    "lens":     ((0.004, 0.004, 0.012), 0.3, 0.05, 2.5),
    "glass":    ((0.06, 0.07, 0.10), 0.2, 0.05, 1.2),
    "clear":    ((0.55, 0.60, 0.70), 0.0, 0.03, 1.20),   # clear window: left out of renders, see-through in the web model
    "light":    ((0.98, 0.97, 0.88), 0.0, 0.25, 1.2),
    "light_green":((0.10, 0.85, 0.45), 0.0, 0.3, 1.2),
    "light_red":((0.95, 0.15, 0.20), 0.0, 0.3, 1.2),
    "rubber":   ((0.012, 0.012, 0.012), 0.0, 0.9, 1.2),
    "galv":     ((0.60, 0.62, 0.64), 0.7, 0.5, 7.85),
}

FINISH = {"dark": {"shell": (0.012, 0.015, 0.046), "code": (0.80, 0.80, 0.86)}, "light": {"shell": (0.56, 0.57, 0.60), "code": (0.012, 0.013, 0.022)}}
def finish(name):
    for k, rgb in FINISH[name].items(): MATERIALS[k] = (rgb, *MATERIALS[k][1:])
if os.environ.get("FINISH"): finish(os.environ["FINISH"])

# ---------------------------------------------------------------- outlines
LOGO_D = [
 "M608.925 284.38C466.323 398.999 336.702 443.919 50 506C154.565 456.105 212.55 427.729 300.867 367.568C192.884 354.535 149.086 328.154 76.6464 274.631C283.407 308.943 399.832 315.162 608.925 284.38Z",
 "M426.236 290.989C339.771 238.892 284.001 201.456 234.575 131C246.872 208.885 264.852 246.838 306.064 291.193C345.987 292.98 385.126 292.938 426.236 290.989Z",
 "M441.569 300.195C398.271 302.696 357.443 303.138 316.039 301.609C318.042 303.643 320.094 305.698 322.196 307.776L445.147 302.337C443.949 301.62 442.756 300.906 441.569 300.195Z",
]

def swallow(length, cx=0, cy=0):
    """The Oroneta swallow as flat faces, beak to +X, total length as given."""
    s = length / 559.0
    def p(x, y): return (cx + (x - 329.5) * s, cy - (y - 318.5) * s)
    faces = []
    for d in LOGO_D[:2]:
        tok = re.findall(r"[MCLZ]|-?\d+\.?\d*", d)
        i, cur, start, edges = 0, None, None, []
        while i < len(tok):
            c = tok[i]; i += 1
            if c == "M":
                cur = start = (float(tok[i]), float(tok[i+1])); i += 2
            elif c == "C":
                while i < len(tok) and tok[i] not in "MCLZ":
                    q = [(float(tok[i+2*k]), float(tok[i+2*k+1])) for k in range(3)]; i += 6
                    edges.append(Edge.make_bezier(p(*cur), *[p(*a) for a in q])); cur = q[-1]
            elif c == "L":
                q = (float(tok[i]), float(tok[i+1])); i += 2
                edges.append(Edge.make_line(p(*cur), p(*q))); cur = q
            elif c == "Z" and math.dist(cur, start) > 1e-3:
                edges.append(Edge.make_line(p(*cur), p(*start)))
        faces.append(Face(Wire(edges)))
    return faces

def logo_prism(length, z0, z1, cx=0, cy=0):
    out = [extrude(f.moved(Location((0, 0, z0))), z1 - z0, dir=(0, 0, 1)) for f in swallow(length, cx, cy)]
    return out[0] + out[1:]

def smooth(xs, ys, x):
    """Smooth curve through few control points (natural cubic, no curvature jumps)."""
    from scipy.interpolate import CubicSpline
    return CubicSpline(xs, ys, bc_type="natural")(x)

def half_section(x, w, h, z0, up=1, n=2.4, pts=11):
    """Closed face in the plane X=x: superellipse half, flat side at z0."""
    P = []
    for t in np.linspace(0, math.pi, pts):
        c, s = math.cos(t), math.sin(t)
        P.append((x, w * math.copysign(abs(c) ** (2 / n), c), z0 + up * h * abs(s) ** (2 / n)))
    top = Edge.make_spline([Vector(*q) for q in P], tangents=[Vector(0, 0, up), Vector(0, 0, -up)])
    return Face(Wire([top, Edge.make_line(P[-1], P[0])]))

def hull(ctrl, z0, up=1, d=0.0, n=2.4, stations=9, ends=None):
    """Loft of half sections. ctrl = [(x, half_width, height)...].
    d shrinks it evenly (inner surface of a shell of wall d); ends = (tail, nose) end offsets."""
    c = sorted(ctrl)
    X = [q[0] for q in c]
    da, db = (d, d) if ends is None else ends
    a, b = X[0] + da, X[-1] - db
    t = np.linspace(0, 1, stations)
    xs = a + (b - a) * t
    w = smooth(X, [q[1] for q in c], xs) - d
    h = smooth(X, [q[2] for q in c], xs) - d
    secs = [half_section(float(x), max(float(wi), 0.6), max(float(hi), 0.6), z0, up, n) for x, wi, hi in zip(xs, w, h)]
    return loft(secs)

def outline_plate(points, z0, t):
    return extrude(make_face(Polyline(*points, close=True)).moved(Location((0, 0, z0))), t, dir=(0, 0, 1))

def curve_arm(p0, p1, bulge, w0, w1, n=14, power=1.0):
    """Two sides of a tapered arm along a quadratic curve. bulge = control point offset from the midpoint."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    c = (p0 + p1) / 2 + np.array(bulge, float)
    L, R = [], []
    for t in np.linspace(0, 1, n):
        q = (1-t)**2*p0 + 2*t*(1-t)*c + t*t*p1
        d = 2*(1-t)*(c-p0) + 2*t*(p1-c)
        nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        w = w0 + (w1 - w0) * t**power
        L.append(tuple(q + nrm*w/2)); R.append(tuple(q - nrm*w/2))
    return L, R, c

def smooth_face(L, R):
    """Face between two spline sides, facing up."""
    e = [Edge.make_spline([Vector(*p) for p in L]), Edge.make_line(L[-1], R[-1]),
         Edge.make_spline([Vector(*p) for p in R[::-1]]), Edge.make_line(R[0], L[0])]
    f = Face(Wire(e))
    return f if f.normal_at().Z > 0 else -f

def cyl(x, y, z0, z1, r):
    return Location((x, y, z0)) * Cylinder(r, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))

def cone(x, y, z0, z1, r0, r1):
    return Location((x, y, z0)) * Cone(r0, r1, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))

def sym(s):
    """Keep the left half (y > 0) and mirror it. Lofted shells: the kernel sometimes spoils one side only."""
    h = s & Location((0, 1000, 0)) * Box(4000, 2000, 20000)
    h = Compound(children=list(h)) if isinstance(h, (list, tuple)) else h
    t = gp_Trsf(); t.SetMirror(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)))
    m = Solid(BRepBuilderAPI_Transform(h.solids()[0].wrapped, t, True).Shape())
    return h.solids()[0].fuse(m)

def box(x, y, z0, lx, ly, lz, r=0):
    b = Box(lx, ly, lz, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if r: b = fillet(b.edges().filter_by(Axis.Z), r)
    return Location((x, y, z0)) * b

def holes(pts, z0, z1, r):
    return [cyl(x, y, z0, z1, r) for x, y in pts]

def tube(p0, p1, od, idia):
    p0, p1 = Vector(*p0), Vector(*p1)
    pl = Plane(origin=p0, z_dir=(p1 - p0))
    o = Solid.make_cylinder(od/2, (p1-p0).length, pl)
    return o - Solid.make_cylinder(idia/2, (p1-p0).length, pl) if idia else o

def square(p, cx=0, cy=0):
    h = p/2
    return [(cx+h, cy+h), (cx-h, cy+h), (cx-h, cy-h), (cx+h, cy-h)]

def bolt(x, y, z, d, L, down=True, head_h=None, head_d=None):
    """Socket head screw. z = underside of the head; shank goes down (or up)."""
    hh = head_h or d; hd = head_d or d * 1.8
    if down: return cyl(x, y, z, z+hh, hd/2) + cyl(x, y, z-L, z, d/2) - cyl(x, y, z+hh*0.45, z+hh, d*0.42)
    return cyl(x, y, z-hh, z, hd/2) + cyl(x, y, z, z+L, d/2) - cyl(x, y, z-hh, z-hh*0.45, d*0.42)

def insert(x, y, z0, h, od, d):
    return cyl(x, y, z0, z0+h, od/2) - cyl(x, y, z0, z0+h, d/2)

# ---------------------------------------------------------------- bought parts
def motor(x, y, z, d, h, shaft=5, shaft_h=12, base_d=None, mount=None):
    """Outrunner: stator base, slotted bell, shaft. mount = (bolt circle diameter, screw)."""
    bd = base_d or d*0.72
    base = cyl(x, y, z, z+h*0.22, bd/2)
    if mount: base = base - holes(square(mount[0]/2**.5, x, y), z-1, z+h*0.20, mount[1]/2+.02)
    bell = cyl(x, y, z+h*0.24, z+h, d/2)
    bell = chamfer(bell.edges().group_by(Axis.Z)[-1], d*0.05)
    cuts = [Location((x, y, 0), (0, 0, k*60)) * box(d*0.30, 0, z+h*0.88, d*0.20, d*0.13, h) for k in range(6)]
    core = cyl(x, y, z+h*0.2, z+h*0.3, bd*0.4)
    sh = cyl(x, y, z+h*0.9, z+h+shaft_h, shaft/2)
    return base + core, bell - cuts, sh

def prop(x, y, z, dia, pitch, blades, hub_d, hub_h, cw=1, chord=None, rot=0, bore=5):
    """Propeller with twisted blades. z = bottom of the hub. cw=+1 spins counter-clockwise seen from above."""
    R = dia/2; ch = chord or dia*0.11
    rs = np.array([hub_d*0.43, R*0.30, R*0.60, R*0.85, R*0.985])
    cs = np.array([0.62, 0.95, 1.0, 0.80, 0.42]) * ch
    cs[0] = min(cs[0], hub_d*1.9/blades)
    ts = np.array([0.17, 0.12, 0.09, 0.075, 0.08]) * ch
    secs = []
    for r, c, t in zip(rs, cs, ts):
        a = min(math.atan2(pitch, 2*math.pi*r), math.radians(38))
        P = []
        for u, v in [(-0.5, 0), (-0.30, 0.62), (0.0, 0.62), (0.5, 0), (0.0, -0.30), (-0.30, -0.36)]:
            yy, zz = -u*c, v*t               # leading edge towards +y for ccw
            y2 = yy*math.cos(a) - zz*math.sin(a); z2 = yy*math.sin(a) + zz*math.cos(a)
            P.append(Vector(r, y2*cw, z2))
        if cw < 0: P = P[::-1]
        secs.append(Face(Wire(Edge.make_spline(P, periodic=True))))
    b = loft(secs)
    out = cyl(0, 0, -hub_h/2, hub_h/2, hub_d/2)
    out = out + [Location((0, 0, 0), (0, 0, 360*k/blades)) * b for k in range(blades)]
    out = out - cyl(0, 0, -hub_h*3, hub_h*3, bore/2)
    return Location((x, y, z+hub_h/2), (0, 0, rot)) * out

def pcb(x, y, z, lx, ly, holes_xy=None, hole_r=1.6, t=1.6, chips=(), r=2):
    b = box(x, y, z, lx, ly, t, r)
    if holes_xy: b = b - holes(holes_xy, z-1, z+t+1, hole_r)
    return b, [box(x+cx, y+cy, z+t, cl, cw, ch) for cx, cy, cl, cw, ch in chips]

def whip(x, y, z, L, d=3.0, tilt=0, base=8, base_d=6):
    """Quarter wave whip on its base; tilt in degrees towards the tail."""
    s = cyl(0, 0, 0, base, base_d/2) + cyl(0, 0, base, L, d/2) + Location((0, 0, L)) * Sphere(d/2)
    return Location((x, y, z), (0, -tilt, 0)) * s

def sew(m, vol=None):
    """Close slits left between two faces: chain the open edges into loops and fill them with (almost flat) triangles."""
    import trimesh
    e = m.edges; key = np.sort(e, axis=1); _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    nxt = {}
    for a, b in e[cnt[inv.ravel()] == 1]: nxt.setdefault(int(b), []).append(int(a))      # reversed, to face the hole
    F = []
    while nxt:
        a = next(iter(nxt)); loop = [a]
        while True:
            c = nxt.get(loop[-1])
            if not c: break
            q = c.pop()
            if not c: del nxt[loop[-1]]
            if q == loop[0]: break
            if q in loop:                                       # small loop inside: close it first
                i = loop.index(q); small = loop[i:]; loop = loop[:i+1]
                F += [(small[0], small[k], small[k+1]) for k in range(1, len(small)-1)]
            else: loop.append(q)
        F += [(loop[0], loop[k], loop[k+1]) for k in range(1, len(loop)-1)]
    if not F: return False
    vol = abs(m.volume)                                         # closing a slit must not change the volume
    m.faces = np.vstack([m.faces, np.array(F)]); m.fix_normals()
    return bool(m.is_watertight and abs(abs(m.volume)-vol) < 0.01*vol)

# ---------------------------------------------------------------- marking plate
def plate_recess(loc, lx, ly, depth=0.6):
    """Pocket for the marking plate. loc: centre of the outer surface, local +Z pointing out of the product."""
    return loc * Location((0, 0, -depth)) * extrude(RectangleRounded(lx+.3, ly+.3, 1.6), depth+3)

def marking(A, loc, lx, ly, model, band="868 MHz"):
    """Laser-marked plate: place for the ARIS Alliance seal (left, EMPTY until the model is verified), model, ARIS v3, band, maker, serial."""
    D = max(12.0, ly-5)                                      # diameter kept free for the seal, 12 mm at least
    A.buy("marking", f"Marking plate {lx:.0f}x{ly:.0f}x0.5 mm, anodised aluminium, laser marked, 3M 200MP adhesive. Free place of {D:.0f} mm for the ARIS Alliance seal", 1, round(lx*ly*.5*2.7/1000+.1, 2), 4, "artwork: hardware/marking/", "estimate; the seal is added only after verification", origin="made by us")
    pl = extrude(RectangleRounded(lx, ly, 1.5), 0.5)
    A.unit("marking", "marking_plate", loc * Location((0, 0, -.55)) * pl, "alu_black", group="mark")
    x0 = -lx/2+1.2+D+1.3; w = lx/2-1.2-x0; f = min(w/6.6, (ly-2)/6.6)
    rows = [f"{model} rev A", "ARIS v3", band, "Oroneta", "S/N 0000"]
    tx = []
    for i, t in enumerate(rows):
        y = (2-i)*(ly-2.6)/5
        tx += [extrude(q, .05) for q in (Location((x0, y, 0)) * Text(t, font_size=f, font="Arial", align=(Align.MIN, Align.CENTER))).faces()]
    A.add("marking_text", loc * Location((0, 0, -.045)) * Compound(children=tx), "logo", mass=0, group="mark", free=True)

# ---------------------------------------------------------------- assembly
class Part:
    __slots__ = ("name", "pn", "shape", "mat", "kind", "mass", "rot", "fill", "note", "group", "free")

class Assembly:
    def __init__(self, code, title, folder):
        self.code, self.title = code, title
        self.dir = os.path.join(HW, folder)
        self.parts, self.discs, self.log, self.info, self.bom = [], [], [], {}, {}
        for d in ("step", "stl", "dxf", "web", "render"): os.makedirs(os.path.join(self.dir, d), exist_ok=True)

    def add(self, name, shape, mat, kind="bought", mass=None, pn=None, rot=(0, 0, 0), fill=1.0, note="", group=None, free=False):
        """kind: printed | cut | bought | fastener. mass in g overrides volume*density.
        group: parts of one bought unit (not checked against each other). free: board details."""
        if isinstance(shape, (list, tuple)): shape = Compound(children=list(shape))
        p = Part()
        p.name, p.shape, p.mat, p.kind, p.pn = name, shape, mat, kind, pn or name
        p.rot, p.fill, p.note, p.group, p.free = rot, fill, note, group, free
        p.mass = mass if mass is not None else shape.volume/1000*MATERIALS[mat][3]*fill
        self.parts.append(p); return p

    # -- bill of materials: key -> part, qty, unit mass, unit price, source, confidence
    def buy(self, key, part, qty, mass, price, source, conf, note="", origin="unknown", alt=""):
        self.bom[key] = dict(part=part, qty=qty, mass=mass, price=price, source=source, conf=conf, note=note, origin=origin, alt=alt)
    def unit(self, key, name, shape, mat, n=1, **kw):
        """Add one modelled bought unit whose mass comes from the BOM. n = pieces of the shape that share one unit."""
        return self.add(name, shape, mat, "bought", mass=self.bom[key]["mass"]/n, **kw)
    def total_mass(self):
        own = sum(p.mass for p in self.parts if p.kind != "bought")
        return own + sum(b["qty"]*b["mass"] for b in self.bom.values())
    def write_bom(self, plastic_eur_kg=45.0):
        import csv
        rows = []; seen = {}
        for p in self.parts:
            if p.kind in ("printed", "cut"):
                if p.pn in seen: seen[p.pn][2] += 1; continue
                price = p.mass/1000*plastic_eur_kg + 2.0 if p.kind == "printed" else (p.shape.volume/1000*MATERIALS[p.mat][3]*0.45 if p.mat == "carbon" else 15+p.mass*(0.007 if p.mat == "galv" else 0.015))
                src = "own part, stl/" if p.kind == "printed" else "own part, dxf/"
                r = [p.pn, f"{p.kind} part, {p.note or p.mat}", 1, round(p.mass, 1), round(price, 2), src, "calculated mass; price is an estimate", "made by us", ""]
                seen[p.pn] = r; rows.append(r)
        fm = sum(p.mass for p in self.parts if p.kind == "fastener")
        rows.append(["fasteners", f"modelled screws, inserts and spacers ({sum(p.kind=='fastener' for p in self.parts)} pieces), see README", 1, round(fm, 1), round(3+0.12*sum(p.kind=='fastener' for p in self.parts), 2), "generic metric stock", "calculated mass; price is an estimate", "unknown", "any metric supplier"])
        for k, b in self.bom.items(): rows.append([k, b["part"]+(f" ({b['note']})" if b["note"] else ""), b["qty"], b["mass"], b["price"], b["source"], b["conf"], b["origin"], b["alt"]])
        with open(os.path.join(self.dir, "BOM.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["ref", "part", "qty", "unit_mass_g", "unit_price_eur", "source", "confidence", "origin", "non_chinese_alternative"]); w.writerows(rows)
        self.info["cost_eur"] = round(sum(r[2]*r[4] for r in rows)); self.info["mass_total"] = round(self.total_mass(), 1)
        self.log.append(f"Take-off mass (modelled + BOM): {self.total_mass():.0f} g. Parts cost estimate: {self.info['cost_eur']} EUR")

    def disc(self, x, y, z, r, h=6): self.discs.append((x, y, z, r, h))

    def tess(self, shape, tol, ang=0.3):
        # tolerance in millimetres. The mesher of build123d takes it as a share of the edge length, which spoiled large shells by up to 1 mm
        q = IMeshTools_Parameters(); q.Deflection = tol; q.Angle = ang; q.Relative = False; q.InParallel = True
        BRepTools.Clean_s(shape.wrapped); BRepMesh_IncrementalMesh(shape.wrapped, q)
        v, f = shape.tessellate(1e3, 10)
        return np.array([tuple(q) for q in v], dtype=np.float64), np.array(f, dtype=np.int64)

    def mass(self): return sum(p.mass for p in self.parts)

    def cg(self):
        m = 0; c = np.zeros(3)
        for p in self.parts:
            q = p.shape.center(CenterOf.BOUNDING_BOX) if p.kind == "bought" else p.shape.center(CenterOf.MASS)
            c += p.mass*np.array(tuple(q)); m += p.mass
        return c/m

    def check(self):
        import trimesh
        ok = True; L = self.log
        bad = [p.name for p in self.parts if not p.shape.is_valid]
        L.append(f"Valid solids: {len(self.parts)-len(bad)}/{len(self.parts)}" + (f"  BAD: {bad}" if bad else ""))
        ok &= not bad
        bbs = [(p, p.shape.bounding_box()) for p in self.parts]
        hits = []; n = 0; cache = {}
        import manifold3d as mf
        def solid(p):                                           # closed mesh of a part, or None
            if id(p) not in cache:
                v, f = self.tess(p.shape, 0.05, 0.2); q = None
                try:
                    m = trimesh.Trimesh(v, f, process=True); m.merge_vertices(digits_vertex=4); m.update_faces(m.nondegenerate_faces())
                    if m.is_watertight and m.volume > 0:
                        q = mf.Manifold(mf.Mesh(np.array(m.vertices, np.float32), np.array(m.faces, np.uint32)))
                        if q.status() != mf.Error.NoError: q = None
                except Exception: q = None
                cache[id(p)] = q
            return cache[id(p)]
        for i in range(len(bbs)):
            for j in range(i+1, len(bbs)):
                a, A = bbs[i]; b, B = bbs[j]
                if a.free and b.free: continue
                if a.group and a.group == b.group: continue
                if (A.max.X <= B.min.X+.01 or B.max.X <= A.min.X+.01 or A.max.Y <= B.min.Y+.01 or B.max.Y <= A.min.Y+.01 or A.max.Z <= B.min.Z+.01 or B.max.Z <= A.min.Z+.01): continue
                n += 1; vol = 0.0
                ma, mb = solid(a), solid(b)                     # fast mesh test first; the exact kernel confirms what it finds
                if ma is not None and mb is not None and (ma ^ mb).volume() <= 1.0: continue
                try:
                    r = a.shape.intersect(b.shape)
                    if r is not None:
                        for q in (r if isinstance(r, (list, tuple, ShapeList)) else [r]): vol += sum(s.volume for s in q.solids())
                except Exception as e:
                    vol = -1
                if vol < 0 or vol > 1.001*min(abs(a.shape.volume), abs(b.shape.volume)):  # kernel gave an impossible answer: use meshes
                    ms = []
                    for q in (a, b):
                        v, f = self.tess(q.shape, 0.03, 0.2); m = trimesh.Trimesh(v, f, process=True); m.merge_vertices(digits_vertex=4)
                        if m.volume < 0: m.invert()
                        ms.append(m)
                    try: vol = abs(trimesh.boolean.intersection(ms, engine="manifold", check_volume=False).volume)
                    except Exception: vol = -1
                if vol <= 1.0 and ma is not None and mb is not None:     # the kernel sees nothing: believe the mesh, except for films thinner than 0.15 mm, which are its own error (0.05 mm on each side)
                    x = sum(c.volume() for c in (ma ^ mb).decompose() if 2*c.volume() > 0.15*c.surface_area()); vol = x if x > 5.0 else vol
                if vol > 1.0 or vol < 0: hits.append((a.name, b.name, round(vol, 1)))
        L.append(f"Interferences over 1 mm3: {len(hits)} (pairs tested: {n})")
        for h in hits: L.append(f"   {h[0]} / {h[1]}: {h[2]} mm3")
        ok &= not hits
        self.info["interferences"] = len(hits)
        if self.discs:
            gaps = [math.dist(a[:2], b[:2])-a[3]-b[3] for i, a in enumerate(self.discs) for b in self.discs[i+1:] if abs(a[2]-b[2]) < (a[4]+b[4])/2]
            L.append(f"Smallest gap between propeller tips: {min(gaps):.1f} mm")
            ok &= min(gaps) > 3
            body = []                                            # distance from sampled surfaces to the full disc (a short cylinder)
            for p in self.parts:
                if p.group and p.group.startswith("rotor"): continue
                v, f = self.tess(p.shape, 0.05, 0.2); t = trimesh.Trimesh(v, f, process=False)
                q = np.vstack([v, trimesh.sample.sample_surface(t, 20000, seed=1)[0]])
                for d in self.discs:
                    a = np.maximum(np.hypot(q[:, 0]-d[0], q[:, 1]-d[1])-d[3], 0); b = np.maximum(abs(q[:, 2]-d[2])-d[4]/2, 0)
                    body.append((float(np.hypot(a, b).min()), p.name))
            m = min(body)
            L.append(f"Smallest gap from a full propeller disc to the body: {m[0]:.1f} mm ({m[1]})")
            ok &= m[0] > 1.0
            self.info["prop_gap"] = round(min(gaps), 1); self.info["prop_body_gap"] = round(m[0], 1)
        done = {}
        for p in self.parts:
            if p.kind != "printed": continue
            if p.pn in done: done[p.pn]["n"] += 1; continue
            s = Location((0, 0, 0), p.rot) * p.shape
            bb = s.bounding_box()
            s = Location((-(bb.min.X+bb.max.X)/2, -(bb.min.Y+bb.max.Y)/2, -bb.min.Z)) * s
            for tol, ang, dig in ((.05, .25, 5), (.05, .25, 4), (.03, .2, 4), (.08, .3, 4), (.02, .15, 3), (.1, .35, 3)):
                v, f = self.tess(s, tol, ang)
                m = trimesh.Trimesh(v, f, process=True); m.merge_vertices(digits_vertex=dig)
                m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
                if m.is_watertight and m.is_winding_consistent: break
            repaired = False
            if not m.is_watertight:                      # tiny cracks between faces: close them and say so
                m.merge_vertices(digits_vertex=2); m.update_faces(m.nondegenerate_faces()); trimesh.repair.fill_holes(m); trimesh.repair.fix_normals(m)
                repaired = bool(m.is_watertight)
                if not repaired:
                    import manifold3d as mf   # merges coincident vertices and returns a closed mesh
                    try:
                        mm = mf.Mesh(np.array(m.vertices, np.float32), np.array(m.faces, np.uint32)); mm.merge(); g = mf.Manifold(mm)
                    except Exception: g = None
                    if g is not None and g.status() == mf.Error.NoError and abs(g.volume()-s.volume) < 0.01*s.volume:
                        q = g.to_mesh(); m = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False); repaired = bool(m.is_watertight)
                if not repaired and sew(m, s.volume): repaired = True
                if repaired: L.append(f"Note: small cracks closed in the mesh of {p.pn}; volume {m.volume/1000:.2f} cm3 against {s.volume/1000:.2f} cm3 in CAD")
            if m.is_watertight:                          # the mesh volume is safer than the kernel's on lofted shells
                mv = abs(m.volume)
                if abs(mv-p.shape.volume) > 0.015*mv:       # two independent ways to measure the same part
                    ok = False; L.append(f"Volume of {p.pn} does not agree: CAD {p.shape.volume/1000:.2f}, mesh {mv/1000:.2f} cm3")
                if abs(p.mass-p.shape.volume/1000*MATERIALS[p.mat][3]*p.fill) < 1e-6:
                    for q in self.parts:
                        if q.pn == p.pn: q.mass = mv/1000*MATERIALS[p.mat][3]*p.fill
            sz = (bb.max.X-bb.min.X, bb.max.Y-bb.min.Y, bb.max.Z-bb.min.Z)
            fits = all(a <= b for a, b in zip(sz, BED))
            # wall thickness by inward rays, area weighted
            k = 4000; idx = np.random.default_rng(1).choice(len(m.faces), k, p=m.area_faces/m.area)
            o = m.triangles_center[idx] - m.face_normals[idx]*1e-3
            loc, ri, _ = m.ray.intersects_location(o, -m.face_normals[idx], multiple_hits=False)
            t = np.linalg.norm(loc-o[ri], axis=1); tmin = float(np.percentile(t, 3)) if len(t) else 0
            nz = m.face_normals[:, 2]; low = m.triangles_center[:, 2] > 0.3
            over = float(m.area_faces[(nz < -0.72) & low].sum())/100
            m.export(os.path.join(self.dir, "stl", f"{p.pn}.stl"))
            wt = bool(m.is_watertight and m.is_winding_consistent)
            done[p.pn] = dict(n=1, size=[round(x, 1) for x in sz], watertight=wt, fits=fits, wall_p3=round(tmin, 2),
                              overhang_cm2=round(over, 1), mass=round(p.mass, 1), mat=p.mat, note=p.note)
            ok &= wt and fits
        L.append(f"Different printed parts: {len(done)}")
        for k, d in done.items():
            L.append(f"   {k} x{d['n']}: {d['size']} mm, {d['mass']} g, watertight={'yes' if d['watertight'] else 'NO'}, fits bed={'yes' if d['fits'] else 'NO'}, thinnest wall (3rd percentile)={d['wall_p3']} mm, overhang>45deg={d['overhang_cm2']} cm2")
        self.info["printed"] = done
        c = self.cg(); self.info["cg"] = [round(float(x), 1) for x in c]
        L.append(f"Mass of the modelled parts: {self.mass():.0f} g. Centre of gravity: x={c[0]:.1f} y={c[1]:.1f} z={c[2]:.1f} mm")
        self.info["mass_cad"] = round(self.mass(), 1); self.info["ok"] = bool(ok)
        L.append("RESULT: " + ("PASS" if ok else "REVIEW"))
        return ok

    def dxf(self, name, face):
        e = ExportDXF(unit=Unit.MM); e.add_shape(face); e.write(os.path.join(self.dir, "dxf", name+".dxf"))

    def step(self):
        kids = []
        for p in self.parts:
            if p.name == "marking_text": continue
            so = p.shape.solids()
            s = so[0] if len(so) == 1 else Compound(children=list(so))
            s.label = p.name; s.color = Color(*MATERIALS[p.mat][0]); kids.append(s)
        export_step(Compound(label=self.code, children=kids), os.path.join(self.dir, "step", f"{self.code}.step"))
        import zipfile                                          # whole assemblies are big: keep them zipped
        f = os.path.join(self.dir, "step", f"{self.code}.step")
        with zipfile.ZipFile(f+".zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z: z.write(f, f"{self.code}.step")
        os.remove(f)
        done = set()                                            # single metal and carbon parts, for the workshop
        for p in self.parts:
            if p.kind == "cut" and p.pn not in done:
                done.add(p.pn); export_step(p.shape, os.path.join(self.dir, "step", f"{p.pn}.step"))

    def glb(self, tol=0.5, ang=0.7):
        """Web model: metres, Y up, nose to +Z. Propellers are own nodes, centred on their axis."""
        import trimesh
        sc = trimesh.Scene(); mats = {}
        for k, (rgb, met, ro, _) in MATERIALS.items():
            mats[k] = trimesh.visual.material.PBRMaterial(name=k, baseColorFactor=[*[int(255*c) for c in rgb], 255], metallicFactor=met, roughnessFactor=ro)
        mats["clear"].alphaMode = "BLEND"; mats["clear"].baseColorFactor = [140, 155, 180, 45]
        Rm = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float)
        merged = {}
        for p in self.parts:
            fine = "logo" in p.name or "canopy" in p.name           # the inlay must not sink into the canopy
            v, f = self.tess(p.shape, tol*0.16 if fine else tol, min(ang*.3, .3) if fine else ang)
            if p.pn.startswith("propeller"):
                i = int(p.name.split("_")[-1])-1; o = np.array(self.discs[i][:3])
                m = trimesh.Trimesh((v-o)/1000, f, process=False); _ = m.vertex_normals
                m.visual = trimesh.visual.TextureVisuals(material=mats[p.mat])
                T = np.eye(4); T[:3, 3] = o/1000
                sc.add_geometry(m, node_name=p.name, geom_name=p.name, transform=Rm @ T)
            elif p.pn.startswith("proptip"):                 # painted tips turn with their propeller
                i = int(p.name.split("_")[-1])-1; m = trimesh.Trimesh((v-np.array(self.discs[i][:3]))/1000, f, process=False); _ = m.vertex_normals
                m.visual = trimesh.visual.TextureVisuals(material=mats[p.mat]); sc.add_geometry(m, node_name=p.name, geom_name=p.name, parent_node_name=f"propeller_{i+1}")
            else: merged.setdefault(p.mat, []).append((v/1000, f))
        for k, L in merged.items():
            off = 0; V = []; F = []
            for v, f in L: V.append(v); F.append(f+off); off += len(v)
            m = trimesh.Trimesh(np.vstack(V), np.vstack(F), process=False); _ = m.vertex_normals
            m.visual = trimesh.visual.TextureVisuals(material=mats[k])
            sc.add_geometry(m, node_name="body_"+k, geom_name="body_"+k, transform=Rm)
        data = sc.export(file_type="glb", include_normals=True)
        if len(data) > 2.8e6 and tol < 2.5:
            for p in self.parts: BRepTools.Clean_s(p.shape.wrapped)   # drop the cached finer mesh
            return self.glb(tol*1.4, ang*1.2)
        open(os.path.join(self.dir, "web", f"{self.code}.glb"), "wb").write(data)
        self.info["glb_mb"] = round(len(data)/1e6, 2); self.log.append(f"GLB: {len(data)/1e6:.2f} MB")

    def mesh_for_render(self, tol=0.12, ang=0.11, hide=()):
        V, N, F, M = [], [], [], []; off = 0; keys = list(MATERIALS)
        for p in self.parts:
            if p.pn in hide or p.name in hide or p.mat == "clear": continue
            if p.kind == "printed": BRepTools.Clean_s(p.shape.wrapped)      # do not reuse a coarser cached mesh
            v, f = self.tess(p.shape, tol, ang)
            if not len(f): continue
            fn = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); n = np.zeros_like(v)
            fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
            for k in range(3):                      # weight by corner angle: thin triangles then shade cleanly
                a, b = v[f[:, (k+1) % 3]]-v[f[:, k]], v[f[:, (k+2) % 3]]-v[f[:, k]]
                an = np.arccos(np.clip((a*b).sum(1)/np.maximum(np.linalg.norm(a, axis=1)*np.linalg.norm(b, axis=1), 1e-12), -1, 1))
                np.add.at(n, f[:, k], fn*an[:, None])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            V.append(v); N.append(n); F.append(f+off); M.append(np.full(len(f), keys.index(p.mat))); off += len(v)
        return np.vstack(V), np.vstack(N), np.vstack(F), np.concatenate(M)

    VIEWS = [("three_quarter", 35, 24, 1), ("top", 0.01, 89, 1), ("front", 0, 8, 1), ("side", 90, 8, 1), ("below", 35, -35, 1), ("rear", 145, 28, 1)]
    def render(self, views=None, size=(1200, 820), hide=(), prefix="", tol=0.12, spp=8, only=None):
        import render as R
        sc = R.Scene(*self.mesh_for_render(tol=tol, hide=hide), [MATERIALS[k] for k in MATERIALS])
        for name, az, el, zoom in views or self.VIEWS:
            if only and name not in only: continue
            sc.shot(os.path.join(self.dir, "render", f"{prefix}{name}.png"), az, el, zoom, size, spp)

    def save(self):
        self.log.insert(0, f"{self.code} {self.title}. Automatic check, {time.strftime('%Y-%m-%d %H:%M')}")
        open(os.path.join(self.dir, "verification.txt"), "w").write("\n".join(self.log)+"\n")
        self.info["parts"] = [dict(name=p.name, pn=p.pn, kind=p.kind, mat=p.mat, mass=round(p.mass, 2)) for p in self.parts]
        json.dump(self.info, open(os.path.join(self.dir, "model.json"), "w"), indent=1, ensure_ascii=False)
        print("\n".join(self.log))

    def main(self):
        """python model.py [draft|check|all] : draft = quick renders only."""
        mode = sys.argv[1] if len(sys.argv) > 1 else "all"
        if mode == "draft":
            self.render(size=(800, 550), spp=3, tol=0.25, only=sys.argv[2].split(",") if len(sys.argv) > 2 else None, prefix="draft_"); return
        self.glb(); self.check(); self.write_bom()
        if mode == "all": self.step()
        self.save()
        if mode == "all": self.render()
