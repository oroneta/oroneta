"""Assembly of a product whose parts are closed meshes (common/solids.py). Same results as oro.Assembly: STL, DXF, STEP of the cut parts, GLB, BOM.csv,
model.json, verification.txt and pictures. The GLB has one node for each unit and material, named unit_material, so that the panel can light up one unit."""
import json, math, os, sys, time
import numpy as np, trimesh
import oro
from oro import MATERIALS, Assembly, BED
from solids import Man, CS, m3, crease, centroid, circ, cyl

class MeshAssembly(Assembly):
    def add(self, name, m, mat, kind="bought", mass=None, pn=None, rot=(0, 0, 0), fill=1.0, note="", group=None, unit="body", face=None):
        """unit: name of the node in the GLB. face: (CrossSection, thickness) of a cut part"""
        if isinstance(m, (list, tuple)): m = Man.batch_boolean(list(m), m3.OpType.Add)
        if m.is_empty(): raise ValueError(name+" is empty")
        p = type("P", (), {})(); p.name, p.m, p.mat, p.kind, p.pn, p.rot, p.fill, p.note, p.group, p.unit, p.face, p.own = name, m, mat, kind, pn or name, rot, fill, note, group, unit, face, mass is None
        p.mass = m.volume()/1000*MATERIALS[mat][3]*fill if mass is None else mass; self.parts.append(p); return p
    def get(self, n): return next(p for p in self.parts if p.name == n)
    def recount(self):
        for p in self.parts:
            if p.own: p.mass = p.m.volume()/1000*MATERIALS[p.mat][3]*p.fill
    def trim(self, what, by):
        T = Man.batch_boolean([p.m for p in self.parts if p.name.startswith(tuple(by))], m3.OpType.Add)
        for p in self.parts:
            if p.name.startswith(tuple(what)): p.m = p.m-T
        self.recount()
    def clean(self):
        """Crumbs left by cutting are taken away: a printed part is one body"""
        for p in self.parts:
            if p.kind != "printed": continue
            d = p.m.decompose()
            if len(d) > 1:
                v = max(q.volume() for q in d); k = [q for q in d if q.volume() > .02*v]; lost = p.m.volume()-sum(q.volume() for q in k); p.m = Man.batch_boolean(k, m3.OpType.Add)
                if len(k) > 1: self.log.append(f"Note: {p.name} has {len(k)} separate pieces")
                if lost > 30: self.log.append(f"Note: {lost:.0f} mm3 of crumbs taken from {p.name}")
        self.recount()
    def decal(self, name, solid, prism, n, mat="code", t=.2, **k): n = np.asarray(n, float); return self.add(name, (solid.translate(tuple(n*t)) ^ prism)-solid, mat, "bought", mass=.05, **k)
    def cg(self): M = sum(p.mass for p in self.parts); return sum(p.mass*centroid(p.m) for p in self.parts if p.mass)/M
    def check(self):
        L = self.log; ok = True; B = [(p, np.array(p.m.bounding_box())) for p in self.parts]; hits = []; n = 0
        bad = [p.name for p in self.parts if p.m.status() != m3.Error.NoError or p.m.volume() <= 0]; L.append(f"Closed solids: {len(self.parts)-len(bad)}/{len(self.parts)}"+(f"  BAD: {bad}" if bad else "")); ok &= not bad
        for i, (p, a) in enumerate(B):
            for q, b in B[i+1:]:
                if (p.group and p.group == q.group) or (a[3:] <= b[:3]+.01).any() or (b[3:] <= a[:3]+.01).any(): continue
                n += 1; v = (p.m ^ q.m).volume()
                if v > 1.0: hits.append((p.name, q.name, round(v, 1)))
        L.append(f"Interferences over 1 mm3: {len(hits)} (pairs tested: {n})"); L += [f"   {a} / {b}: {v} mm3" for a, b, v in sorted(hits, key=lambda h: -h[2])]; ok &= not hits; self.info["interferences"] = len(hits)
        D = self.discs; tips = min(math.dist(a[:2], b[:2])-a[3]-b[3] for i, a in enumerate(D) for b in D[i+1:]); body = (1e9, "")
        for x, y, z, r, h in D:
            d = cyl(x, y, z-h/2, z+h/2, r)
            for p in self.parts:
                if not (p.group or "").startswith("rotor"): body = min(body, (d.min_gap(p.m, 20.0), p.name))
        L += [f"Smallest gap between propeller tips: {tips:.1f} mm", f"Smallest gap from a full propeller disc to the body: {body[0]:.1f} mm ({body[1]})"]; ok &= tips > 3 and body[0] > 1; self.info["prop_gap"], self.info["prop_body_gap"] = round(tips, 1), round(body[0], 1)
        done = {}
        for p in self.parts:
            if p.kind != "printed": continue
            if p.pn in done: done[p.pn]["n"] += 1; continue
            m = p.m.rotate(p.rot); b = m.bounding_box(); m = m.translate((-(b[0]+b[3])/2, -(b[1]+b[4])/2, -b[2])); q = m.to_mesh(); t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False); wt = bool(t.is_watertight and t.is_winding_consistent)
            sz = np.array(b[3:])-np.array(b[:3]); fits = bool((sz <= np.array(BED)).all()); idx = np.random.default_rng(1).choice(len(t.faces), 4000, p=t.area_faces/t.area); o = t.triangles_center[idx]-t.face_normals[idx]*1e-3
            loc, ri, _ = t.ray.intersects_location(o, -t.face_normals[idx], multiple_hits=False); w = np.linalg.norm(loc-o[ri], axis=1); nz = t.face_normals[:, 2]; over = float(t.area_faces[(nz < -.72) & (t.triangles_center[:, 2] > .3)].sum())/100
            t.export(os.path.join(self.dir, "stl", p.pn+".stl")); done[p.pn] = dict(n=1, size=[round(float(x), 1) for x in sz], watertight=wt, fits=fits, wall_p3=round(float(np.percentile(w, 3)), 2), overhang_cm2=round(over, 1), mass=round(p.mass, 1), mat=p.mat, note=p.note); ok &= wt and fits
        L.append(f"Different printed parts: {len(done)}"); L += [f"   {k} x{d['n']}: {d['size']} mm, {d['mass']} g, watertight={'yes' if d['watertight'] else 'NO'}, fits bed={'yes' if d['fits'] else 'NO'}, thinnest wall (3rd percentile)={d['wall_p3']} mm, overhang>45deg={d['overhang_cm2']} cm2" for k, d in done.items()]
        self.info["printed"] = done; c = self.cg(); self.info["cg"] = [round(float(x), 1) for x in c]; self.info["mass_cad"] = round(self.mass(), 1); L.append(f"Mass of the modelled parts: {self.mass():.0f} g. Centre of gravity: x={c[0]:.1f} y={c[1]:.1f} z={c[2]:.1f} mm")
        self.info["ok"] = bool(ok); self.result = "RESULT: "+("PASS" if ok else "REVIEW"); return ok
    def write_bom(self, plastic_eur_kg=45.0):
        for p in self.parts: p.shape = type("S", (), dict(volume=p.m.volume()))()
        super().write_bom(plastic_eur_kg)
    def cut_files(self):
        """DXF and STEP of every cut part"""
        import ezdxf
        from build123d import Polyline, make_face, extrude, export_step, Sketch
        done = set()
        for p in self.parts:
            if p.face is None or p.pn in done: continue
            done.add(p.pn); c, t = p.face; doc = ezdxf.new(units=4); ms = doc.modelspace(); f = None; P = sorted((np.asarray(q) for q in c.to_polygons()), key=lambda q: -np.prod(np.ptp(q, axis=0)))
            for i, q in enumerate(P):
                r = np.hypot(*(q-q.mean(0)).T)
                if i and len(q) > 15 and np.ptp(r) < .02: ms.add_circle(tuple(q.mean(0)), float(r.mean()))
                else: ms.add_lwpolyline([tuple(v) for v in q], close=True)
                g = make_face(Polyline([tuple(v) for v in q], close=True)); f = g if f is None else f-g
            doc.saveas(os.path.join(self.dir, "dxf", f"{p.pn}_{str(t).replace('.', 'p')}mm.dxf")); export_step(extrude(Sketch()+f, t), os.path.join(self.dir, "step", p.pn+".step"))
        for pn, D, d, L in getattr(self, "TUBES", []):                     # bought tubes, cut to length: drawing of the end and solid
            from build123d import Circle
            doc = ezdxf.new(units=4); ms = doc.modelspace(); ms.add_circle((0, 0), D/2); ms.add_circle((0, 0), d/2); ms.add_text(f"{D:g} x {d:g} mm, length {L:g} mm", height=2, dxfattribs=dict(insert=(-D, -D-1)))
            doc.saveas(os.path.join(self.dir, "dxf", f"{pn}_{D:g}x{d:g}x{L:g}mm.dxf")); export_step(extrude(Circle(D/2)-Circle(d/2), L), os.path.join(self.dir, "step", pn+".step"))
    def arrays(self, m, ang=32): q = m.to_mesh(); return crease(np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int), ang)
    def glb(self, tol=.06):
        """Metres, Y up, nose to +Z. Nodes: propeller_1..4, centred on their axis; all others unit_material"""
        sc = trimesh.Scene(); mats = {k: trimesh.visual.material.PBRMaterial(name=k, baseColorFactor=[*[int(255*c) for c in v[0]], 255], metallicFactor=v[1], roughnessFactor=v[2]) for k, v in MATERIALS.items()}
        Rm = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float); G = {}
        for p in self.parts:
            m = p.m.simplify(tol) if p.m.num_tri() > 300 else p.m
            if p.unit.startswith("propeller_"): m = m.translate(tuple(-np.array(self.discs[int(p.unit[-1])-1][:3])))
            (v, n), f = self.arrays(m); G.setdefault((p.unit, p.mat), []).append((v, n, f))
        for (u, k), L in G.items():
            off = 0; F = []
            for v, n, f in L: F.append(f+off); off += len(v)
            V, N, F = np.vstack([q[0] for q in L])/1000, np.vstack([q[1] for q in L]), np.vstack(F); key = np.round(np.hstack([V*1e5, N*200])).astype(np.int64); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); V, N, F = V[i], N[i], inv.ravel()[F]
            m = trimesh.Trimesh(V, F, vertex_normals=N, process=False); m.visual = trimesh.visual.TextureVisuals(material=mats[k]); T = np.eye(4); prop = u.startswith("propeller_")
            if prop: T[:3, 3] = np.array(self.discs[int(u[-1])-1][:3])/1000
            sc.add_geometry(m, node_name=u if prop and k == "blade" else u+"_"+k, geom_name=u+"_"+k, transform=Rm @ T)
        data = sc.export(file_type="glb", include_normals=True)
        if len(data) > 2.8e6 and tol < .5: return self.glb(tol*1.5)
        open(os.path.join(self.dir, "web", self.code+".glb"), "wb").write(data); self.info["glb_mb"] = round(len(data)/1e6, 2); self.log.append(f"GLB: {len(data)/1e6:.2f} MB, {len(sc.graph.nodes_geometry)} nodes"); return sorted(sc.graph.nodes_geometry)
    def scene(self, skip=()):
        V, N, F, M = [], [], [], []; off = 0; keys = list(MATERIALS)
        for p in self.parts:
            if p.unit in skip or p.name in skip: continue
            (v, n), f = self.arrays(p.m); V.append(v); N.append(n); F.append(f+off); M.append(np.full(len(f), keys.index(p.mat))); off += len(v)
        return np.vstack(V), np.vstack(N), np.vstack(F), np.concatenate(M)
    def render(self, views=None, size=(1200, 820), spp=5, prefix="", skip=()):
        import render as R
        R.STUDIO = True; sc = R.Scene(*self.scene(skip), [MATERIALS[k] for k in MATERIALS])
        for name, az, el, zoom in views or self.VIEWS: sc.shot(os.path.join(self.dir, "render", f"{prefix}{name}.png"), az, el, zoom, size, spp)
    def save(self): self.log.append(self.result); super().save()

    def panel(self, studio=True, side=1.06):
        """Pictures without background for the panel: CODE_photo.png (three quarters) and CODE_side.png, 1600 px wide"""
        import render as R
        R.STUDIO, R.CLEAR = studio, True; sc = R.Scene(*self.scene(), [MATERIALS[k] for k in MATERIALS])
        for n, az, el, size, k in (("photo", 30, 16, (1600, 1000), 1.06), ("side", 90, 3, (1600, 700), side)):
            f = os.path.join(self.dir, "web", f"{self.code}_{n}.png"); sc.shot(f, az, el, k, size, 5)
        R.CLEAR = False
    def drawing(self, dims, title, sub=()):
        """Top, front and side view with the main sizes, as SVG in mm. dims: view -> list of (kind, a, b, at, text)"""
        G = {}; P = [p for p in self.parts if p.mass or p.kind != "bought" or "propeller" in p.name or "bell" in p.name]
        turn = dict(top=(0, 0, 90), front=None, side=None); view = {}
        for v in ("top", "front", "side"):
            f = {"top": lambda m: m.rotate((0, 0, 90)), "front": lambda m: m.rotate((0, 0, 90)).rotate((-90, 0, 0)), "side": lambda m: m.rotate((-90, 0, 0))}[v]; O = []; whole = []
            for p in P:
                if p.name.startswith(("code", "number", "bird", "cell", "marking", "motor_screws")): continue
                c = f(p.m).project(); whole.append(c)
                if p.kind == "printed" or p.unit.startswith("propeller") or "bell" in p.name or p.name.startswith(("blade", "eye_rims")): O.append((c.simplify(.08).to_polygons(), "p" if p.unit.startswith("propeller") else "l"))
            w = CS.batch_boolean(whole, m3.OpType.Add); view[v] = (O, w.simplify(.05).to_polygons(), w.bounds())
        Wd, Hd = 1000, 760; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd} {Hd}" font-family="Plus Jakarta Sans, DM Sans, Arial, sans-serif">', "<style>.l{fill:none;stroke:#8f8bb0;stroke-width:.5}.p{fill:#4318FF;fill-opacity:.06;stroke:#4318FF;stroke-width:.5}.o{fill:none;stroke:#1B2559;stroke-width:1.2;stroke-linejoin:round}.d{stroke:#4318FF;stroke-width:.7;fill:none}.t{fill:#1B2559;font-size:12px}.s{fill:#707EAE;font-size:11px}.h{fill:#1B2559;font-size:22px;font-weight:700}</style>"]
        at = dict(top=(300, 330), front=(745, 190), side=(745, 470)); k = 1.15; key = dict(top="Top, nose up", front="Front", side="Side, nose to the right")
        path = lambda L, X, Y, s=1: " ".join("M"+" L".join(f"{X+s*k*a:.1f} {Y-k*b:.1f}" for a, b in q)+" Z" for q in L)
        for v, (O, w, b) in view.items():
            X, Y = at[v]; yy = lambda b_: b_ if v != "top" else b_
            for L, c in O: o.append(f'<path class="{c}" d="{path(L, X, Y)}"/>')
            o.append(f'<path class="o" d="{path(w, X, Y)}"/><text class="s" x="{X}" y="{Y-k*b[3]-(34 if v == "top" else 26):.0f}" text-anchor="middle">{key[v]}</text>')
            for kind, a, c, p_, t in dims[v]:
                if kind == "h": x1, x2, y = X+k*a, X+k*c, Y-k*p_; o.append(f'<path class="d" d="M{x1:.1f} {y-5:.1f}v10M{x2:.1f} {y-5:.1f}v10M{x1:.1f} {y:.1f}H{x2:.1f}"/><text class="t" x="{(x1+x2)/2:.1f}" y="{y+15:.1f}" text-anchor="middle">{t}</text>')
                else: y1, y2, x = Y-k*a, Y-k*c, X+k*p_; o.append(f'<path class="d" d="M{x-5:.1f} {y1:.1f}h10M{x-5:.1f} {y2:.1f}h10M{x:.1f} {y1:.1f}V{y2:.1f}"/><text class="t" x="{x+(8 if p_ > 0 else -8):.1f}" y="{(y1+y2)/2+4:.1f}" text-anchor="{"start" if p_ > 0 else "end"}">{t}</text>')
        o.append(f'<text class="h" x="40" y="46">{title}</text>'); o += [f'<text class="s" x="40" y="{Hd-20-16*(len(sub)-1-i)}">{t}</text>' for i, t in enumerate(sub)]; o.append("</svg>")
        open(os.path.join(self.dir, "web", self.code+"_drawing.svg"), "w").write("\n".join(o))
