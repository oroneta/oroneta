"""Solids made of meshes (manifold3d) for smooth bodies: quick to build, always closed, exact for printing. Units mm and g.
Flat parts that a workshop cuts are also written as CAD by the models."""
import math, os, sys
import numpy as np, manifold3d as m3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oro
from oro import MATERIALS
Man, CS = m3.Manifold, m3.CrossSection
seg = lambda r: int(min(160, max(24, 9*r**.6)))//4*4
# ---------- solids
def mesh_man(v, f): return Man(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))
def from_cad(shape, tol=.05, ang=.2):
    """CAD solid to mesh solid. A body whose mesh cannot be closed is built from its single solids; what stays open is refused."""
    import trimesh
    out = []
    for q in (shape.solids() if hasattr(shape, "solids") else [shape]):
        for k in (1, .5, 2, .25):
            v, f = oro.Assembly.tess(None, q, tol*k, ang*k); m = trimesh.Trimesh(v, f, process=True); m.merge_vertices(digits_vertex=4); m.update_faces(m.nondegenerate_faces())
            if m.is_watertight or oro.sew(m): break
        else: raise ValueError("open mesh")
        if m.volume < 0: m.invert()
        out.append(mesh_man(m.vertices, m.faces))
    return Man.batch_boolean(out, m3.OpType.Add)
def box(x, y, z, lx, ly, lz, r=0):
    """centre x, y; z is the bottom"""
    if r: return Man.extrude(CS.square((lx-2*r, ly-2*r), True).offset(r, m3.JoinType.Round), lz).translate((x, y, z))
    return Man.cube((lx, ly, lz), True).translate((x, y, z+lz/2))
def cyl(x, y, z0, z1, r, r1=None): return Man.cylinder(z1-z0, r, r if r1 is None else r1, seg(r)).translate((x, y, z0))
def ball(x, y, z, r): return Man.sphere(r, seg(r)*2).translate((x, y, z))
def axx(x0, x1, y, z, r, r1=None): return Man.cylinder(x1-x0, r, r if r1 is None else r1, seg(r)).rotate((0, 90, 0)).translate((x0, y, z))
def frame(d, up=(0, 0, 1)):
    d = np.asarray(d, float); d /= np.linalg.norm(d); up = np.asarray(up, float); u = up-d*(up@d)
    if np.linalg.norm(u) < 1e-6: u = np.array([1., 0, 0])-d*d[0]
    u /= np.linalg.norm(u); return np.cross(u, d), u, d           # side, up, along
def sweep(P, secs, up=(0, 0, 1)):
    """Loft of polygons along a path. P: points; secs: list of (n, 2) arrays in (side, up); all sections keep the plane across the whole path."""
    P = [np.asarray(p, float) for p in P]; V = []
    for i, p in enumerate(P):
        d = P[min(i+1, len(P)-1)]-P[max(i-1, 0)]; s, u, _ = frame(d, up); V += [p+s*a+u*b for a, b in secs[i]]
    return loft_v(np.array(V), len(secs[0]))
def loft_v(V, n):
    k = len(V)//n; F = []
    for i in range(k-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n; c, d = a+n, b+n
            if np.linalg.norm(V[a]-V[d]) < np.linalg.norm(V[b]-V[c]): F += [(a, b, d), (a, d, c)]
            else: F += [(a, b, c), (b, d, c)]
    for j in range(1, n-1): F += [(0, j+1, j), ((k-1)*n, (k-1)*n+j, (k-1)*n+j+1)]
    m = mesh_man(V, F)
    return m if m.volume() > 0 else mesh_man(V, np.array(F)[:, ::-1])
def loft_x(rows, dense=0):
    """rows: (x, [(y, z)..]) with the same number of points. dense > 0: smooth curve through the rows, a section every dense mm."""
    if dense:
        from scipy.interpolate import PchipInterpolator
        X = np.array([r[0] for r in rows], float); Q = np.array([r[1] for r in rows], float); f = PchipInterpolator(X, Q, axis=0)
        xs = np.linspace(X[0], X[-1], int((X[-1]-X[0])/dense)+2); rows = [(x, f(x)) for x in xs]
    V = np.array([(x, y, z) for x, P in rows for y, z in P], float); return loft_v(V, len(rows[0][1]))
def inset(P, d):
    """Convex or gently concave polygon moved inwards by d, same number of points"""
    P = np.asarray(P, float); n = len(P); a = .5*sum(P[i][0]*P[(i+1) % n][1]-P[(i+1) % n][0]*P[i][1] for i in range(n)); L = []
    for i in range(n):
        t = P[(i+1) % n]-P[i]; t = t/max(np.linalg.norm(t), 1e-9); nrm = np.array([-t[1], t[0]])*(1 if a > 0 else -1); L.append((P[i]+nrm*d, t))
    out = []
    for i in range(n):
        (p, t), (q, s) = L[i-1], L[i]; D = np.array([t, -s]).T
        out.append(p+t*np.linalg.solve(D, q-p)[0] if abs(np.linalg.det(D)) > 1e-3 else q)
    return np.array(out)
def sym(P): return [tuple(p) for p in P]+[(-y, z) for y, z in P[::-1] if abs(y) > 1e-9]   # right half listed from the top middle to the bottom middle
def shell(rows, d, dense=0, ends=(1.2, 1.2), opn=0):
    """opn: -1 the lower side is open, 1 the upper side"""
    def inner(P):
        Q = inset(P, d); z = np.asarray(P)[:, 1]
        if opn: e = z.min() if opn < 0 else z.max(); Q[abs(z-e) < .01, 1] = e+3*opn
        return Q
    o = loft_x(rows, dense); r2 = [(x, inner(P)) for x, P in rows]; r2[0] = (r2[0][0]+ends[0], r2[0][1]); r2[-1] = (r2[-1][0]-ends[1], r2[-1][1]); return o, loft_x(r2, dense)
def plate(pts, z, t, r=0, holes=()):
    c = poly(pts)
    if r: c = c.offset(-r, m3.JoinType.Round).offset(2*r, m3.JoinType.Round).offset(-r, m3.JoinType.Round)
    for h in holes: c = c-h
    return Man.extrude(c, t).translate((0, 0, z))
def circ(x, y, r): return CS.circle(r, seg(r)).translate((x, y))
def poly(pts):
    p = np.asarray(pts, np.float64); x, y = p[:, 0], p[:, 1]; return CS([p if (x*np.roll(y, -1)-np.roll(x, -1)*y).sum() > 0 else p[::-1].copy()])
def bar2(p, q, w0, w1):
    p, q = np.asarray(p, float), np.asarray(q, float); d = (q-p)/np.linalg.norm(q-p); n = np.array([-d[1], d[0]]); return poly([p+n*w0/2, p-n*w0/2, q-n*w1/2, q+n*w1/2])
def box2(x, y, a, b): return CS.square((a, b), True).translate((x, y))
def rod(p, q, r, r1=None):
    p, q = np.asarray(p, float), np.asarray(q, float); s, u, d = frame(q-p); T = np.column_stack([s, u, d, p]); return Man.cylinder(float(np.linalg.norm(q-p)), r, r if r1 is None else r1, seg(r)).transform(T)
def ell(a, b, n=20): t = np.linspace(0, 2*math.pi, n, endpoint=False); return np.column_stack([a*np.cos(t), b*np.sin(t)])
def drop(c, h, n=24):
    """Streamlined section: chord c along side axis, thickness h"""
    t = np.linspace(0, 2*math.pi, n, endpoint=False); x = np.cos(t); return np.column_stack([c/2*x, h/2*np.sin(t)*(1.0+.35*x)])
def mir(m, x=False, y=False):
    if x: m = m.mirror((1, 0, 0))
    return m.mirror((0, 1, 0)) if y else m
QUAD = ((1, 1), (1, -1), (-1, 1), (-1, -1))
def pillow(outline, top, bot, step=3.0):
    """Closed smooth body over a flat outline. top(d, x, y), bot(d, x, y): heights as functions of the distance d to the edge."""
    import shapely, shapely.geometry as sg
    from scipy.spatial import Delaunay
    P = sg.Polygon(outline); B = [P.exterior.interpolate(s) for s in np.arange(0, P.exterior.length, 1.8)]; B = np.array([(p.x, p.y) for p in B]); I = []
    # sharp corners must be points of the edge
    o = np.asarray(outline, float); e0, e1 = o-np.roll(o, 1, 0), np.roll(o, -1, 0)-o; turn = np.abs(np.arctan2(e0[:, 0]*e1[:, 1]-e0[:, 1]*e1[:, 0], (e0*e1).sum(1)))
    for c in o[turn > .35]: B[np.argmin(((B-c)**2).sum(1))] = c
    # three points on one line give flat triangles: bend straight parts by a hair, outwards
    t = np.roll(B, -1, 0)-np.roll(B, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; sgn = 1 if sg.LinearRing(B).is_ccw else -1; B = B+np.column_stack([t[:, 1], -t[:, 0]])*sgn*(.004*(np.arange(len(B)) % 2))[:, None]
    P = sg.Polygon(B)
    for d in (.35, 1.0, 2.0, 3.4, 5.2, 7.4):
        q = P.buffer(-d)
        for g in (q.geoms if hasattr(q, "geoms") else [q]):
            if len(g.exterior.coords) > 3: I += [(p.x, p.y) for p in (g.exterior.interpolate(s) for s in np.arange(0, g.exterior.length, 2.0+d*.15))]
    x0, y0, x1, y1 = P.bounds; gx, gy = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)); gx[1::2] += step/2; G = np.column_stack([gx.ravel(), gy.ravel()]); q = P.buffer(-9.0)
    I = np.vstack([np.array(I), G[shapely.contains_xy(q, G[:, 0], G[:, 1])]])
    for k_ in range(30):
        nb = len(B); PB = sg.Polygon(B); A = np.vstack([B, I]); T = Delaunay(A).simplices; c = A[T].mean(1); q = A[T]; flat = np.abs((q[:, 1, 0]-q[:, 0, 0])*(q[:, 2, 1]-q[:, 0, 1])-(q[:, 1, 1]-q[:, 0, 1])*(q[:, 2, 0]-q[:, 0, 0])) < 1e-6; T = T[shapely.contains_xy(PB, c[:, 0], c[:, 1]) & ~flat]
        e, n = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0, return_counts=True); have = {tuple(q) for q, m in zip(e, n) if m == 1}
        miss = [i for i in range(nb) if tuple(sorted((i, (i+1) % nb))) not in have]; k = e[(e < nb).all(1) & (n > 1)]
        if not miss and not len(k): break
        if len(k): m = A[k].mean(1); I = np.vstack([I, m[shapely.distance(PB.exterior, shapely.points(m)) > .02]])
        if miss: B = np.insert(B, [i+1 for i in miss], (B[miss]+np.roll(B, -1, 0)[miss])/2, axis=0)
    else: raise ValueError(f"outline cannot be meshed near {B[miss][:4]}")
    a = A[T]; T = np.where(((lambda u, w: u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0])(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]) < 0)[:, None], T[:, ::-1], T); nb = len(B); n = len(A)
    d = np.concatenate([np.zeros(nb), shapely.distance(P.exterior, shapely.points(I))]); zt, zb = top(d, A[:, 0], A[:, 1]), bot(d, A[:, 0], A[:, 1])
    V = np.vstack([np.column_stack([A, zt]), np.column_stack([A[nb:], zb[nb:]])]); low = lambda i: np.where(i < nb, i, i+n-nb); return mesh_man(V, np.vstack([T, low(T)[:, ::-1]]))
def curve(pts, n=12):
    """Smooth closed curve through points"""
    from scipy.interpolate import CubicSpline
    P = np.array(list(pts)+[pts[0]], float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)**.5)]); f = CubicSpline(s, P, bc_type="periodic"); return f(np.linspace(0, s[-1], n*len(pts), endpoint=False))

def crease(v, f, ang=32):
    """Corner normals: smooth over soft edges, sharp over hard ones"""
    fn = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-9; f, fn, ar = f[ok], fn[ok], ar[ok]; u = fn/ar[:, None]
    _, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True); inv = inv.ravel(); cor = inv[f].ravel(); face = np.repeat(np.arange(len(f)), 3); o = np.argsort(cor, kind="stable"); cs, fs = cor[o], face[o]
    st = np.r_[0, np.nonzero(np.diff(cs))[0]+1, len(cs)]; c = math.cos(math.radians(ang)); N = np.zeros((len(cs), 3))
    a3 = np.zeros((len(f), 3))
    for k in range(3):
        a, b = v[f[:, (k+1) % 3]]-v[f[:, k]], v[f[:, (k+2) % 3]]-v[f[:, k]]; a3[:, k] = np.arccos(np.clip((a*b).sum(1)/np.maximum(np.linalg.norm(a, axis=1)*np.linalg.norm(b, axis=1), 1e-12), -1, 1))
    w = a3.ravel()[o]
    for s, e in zip(st, st[1:]):
        q = u[fs[s:e]]; N[s:e] = ((q@q.T > c)*w[s:e][None])@q
    R = np.zeros_like(N); R[o] = N; R /= np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-12); return (v[f].reshape(-1, 3), R), np.arange(len(f)*3).reshape(-1, 3)
def centroid(m):
    q = m.to_mesh(); v, f = np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; d = np.einsum("ij,ij->i", a, np.cross(b, c)); return ((a+b+c)*d[:, None]).sum(0)/(4*d.sum())

def make_prop(D, pitch, n=3, chord=15):
    P = {}
    for cw in (1, -1):
        p = from_cad(oro.prop(0, 0, 18.6, D, pitch, n, 13, 6.5, cw=cw, chord=chord, rot=0), .06); t = cyl(0, 0, 0, 60, 120)-cyl(0, 0, -1, 61, D/2-10); P[cw > 0] = (p-t, p ^ t)
    return P
def text(t, size, slits=True):
    """Stencil text as a prism around z = 0, centred, reading along +x"""
    from build123d import Text, Align, Rectangle, Location, extrude
    f = Text(t, font_size=size, font="DIN Condensed", align=(Align.CENTER, Align.CENTER)); out = []
    for q in f.faces():
        b = q.bounding_box(); c = (b.min.X+b.max.X)/2; L = (q-Location((c, 0))*Rectangle(size*.06, 90)).faces() if slits and b.size.X > size*.2 else [q]
        out += [from_cad(extrude(k, 60, dir=(0, 0, 1), both=True), .05) for k in L]
    return Man.batch_boolean(out, m3.OpType.Add)
def bird(L):
    from build123d import extrude
    return Man.batch_boolean([from_cad(extrude(q, 60, dir=(0, 0, 1), both=True), .05) for q in oro.swallow(L)], m3.OpType.Add)
def on_side(m, x, z, s, lean=0):
    """Prism (text along +x, up +y) put on the left (s = 1) or right side, readable from outside"""
    return m.rotate((90+lean, 0, 0)).rotate((0, 0, 180 if s > 0 else 0)).translate((x, 0, z)) ^ Man.cube((900, 400, 900), True).translate((0, s*200, 0))
