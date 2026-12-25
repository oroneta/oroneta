"""Small studio renderer on top of Embree: soft key light, ambient occlusion, glossy reflection."""
import math
import numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
from PIL import Image

def norm(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)

STUDIO = False     # True: strip lights that draw the edges, brighter room

def studio(d):
    """Two long strip lights over the sides, one behind, soft ceiling: they draw the crisp lines of dark bodies."""
    z = d[:, 2]; t = np.clip(z*0.5+0.5, 0, 1)[:, None]
    c = (1-t)*np.array([.20, .19, .25]) + t*np.array([.62, .63, .72])
    y = np.abs(d[:, 1]); up = np.clip((z-.25)/.12, 0, 1)*np.clip((.80-z)/.12, 0, 1)
    c += (np.clip((y-.45)/.12, 0, 1)*up)[:, None]*np.array([2.5, 2.5, 2.8])
    c += (np.clip((-d[:, 0]-.55)/.15, 0, 1)*np.clip(1-abs(z-.35)/.3, 0, 1))[:, None]*np.array([1.6, 1.2, 2.8])
    c += (np.clip((d[:, 0]-.6)/.15, 0, 1)*np.clip(1-abs(z-.45)/.25, 0, 1))[:, None]*np.array([1.6, 1.8, 2.1])
    return c

def sky(d):
    if STUDIO: return studio(d)
    """Studio dome: dark violet room, soft box above, violet and cyan strips at the sides."""
    z = d[:, 2]; t = np.clip(z*0.5+0.5, 0, 1)[:, None]
    c = (1-t)*np.array([.10, .09, .14]) + t*np.array([.52, .53, .62])
    c += np.clip((z-0.72)/0.2, 0, 1)[:, None]*np.array([1.5, 1.5, 1.55])
    side = np.clip((np.abs(d[:, 1])-0.78)/0.15, 0, 1)*np.clip(1-abs(z-0.15)/0.45, 0, 1)
    c += (side*(d[:, 1] > 0))[:, None]*np.array([.75, .45, 1.6]) + (side*(d[:, 1] <= 0))[:, None]*np.array([.35, .95, 1.25])
    return c

CLEAR = False       # True: transparent background, for the panel
BACK = None         # colour of the light in the background; None: the usual one
def smooth(img, n, m, t):
    """Takes the grain of the few light samples away: mean of the neighbours with the same material, direction and depth. Three passes, wider each time."""
    img = img.astype(np.float32); hit = m >= 0
    for st in (1, 2, 4):
        s, k = img.copy(), np.ones(img.shape[:2], np.float32)
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                if not (dx or dy): continue
                r = lambda a: np.roll(a, (dy*st, dx*st), (0, 1)); g = (r(m) == m) & hit; g &= np.abs(r(t)-t) < .02
                w = np.where(g, np.clip((r(n)*n).sum(-1), 0, 1)**64, 0)*math.exp(-(dx*dx+dy*dy)/5); q = r(img); w = w*np.exp(-np.abs(q-img).sum(-1)*(1.2 if st == 1 else 3)); s += q*w[..., None]; k += w
        img = s/k[..., None]
    return img
def ball_dirs(rng, n, k, of):
    """Direction k of `of` on the unit sphere for n pixels: a Fibonacci spread turned by a random angle per pixel, much less grain than free random ones"""
    if k == 0 or not hasattr(ball_dirs, "s") or len(ball_dirs.s[0]) != n: ball_dirs.s = (rng.random(n), rng.random(n))
    a, b = ball_dirs.s; z = 1-2*((k+a) % of)/of; ph = 2*math.pi*(b+k*.61803398875); r = np.sqrt(np.maximum(0, 1-z*z)); return np.column_stack([r*np.cos(ph), r*np.sin(ph), z])
def smooth_light(E, n, m, t):
    """Diffuse light without the colour of the material: joined over the same wall only by direction and depth"""
    E = E.astype(np.float32); hit = m >= 0
    for st in (1, 2, 4, 6):
        s, k = E.copy(), np.ones(E.shape[:2], np.float32)
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                if not (dx or dy): continue
                r = lambda a: np.roll(a, (dy*st, dx*st), (0, 1)); g = (r(m) == m) & hit & (np.abs(r(t)-t) < .012); q = r(E)
                w = np.where(g, np.clip((r(n)*n).sum(-1), 0, 1)**128, 0)*math.exp(-(dx*dx+dy*dy)/6)*np.exp(-np.abs(q-E).sum(-1)*(.3 if st == 1 else .9)); s += q*w[..., None]; k += w
        E = s/k[..., None]
    return E
class Scene:
    def __init__(self, V, N, F, M, mats):
        self.ext = V.max(0)-V.min(0); self.c = (V.min(0)+V.max(0))/2
        self.V, self.N, self.F, self.M = V, N, F, M
        self.rgb = np.array([m[0] for m in mats]); self.met = np.array([m[1] for m in mats]); self.ro = np.array([m[2] for m in mats])
        self.rt = RayMeshIntersector(trimesh.Trimesh(V, F, process=False))
        self.rng = np.random.default_rng(3)

    def shot(self, path, az, el, zoom=1.0, size=(1200, 820), spp=8):
        W, H = size; ss = 2; w, h = W*ss, H*ss
        a, e = math.radians(az), math.radians(el)
        f = -np.array([math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)])
        up = np.array([1., 0, 0]) if abs(el) > 85 else np.array([0., 0, 1])
        r = norm(np.cross(f, up)); u = np.cross(r, f)
        P = self.V-self.c; px, py = P@r, P@u
        cen = self.c + r*(px.min()+px.max())/2 + u*(py.min()+py.max())/2
        half = max((px.max()-px.min())/2/(W/H), (py.max()-py.min())/2)*1.13/zoom
        L = np.linalg.norm(self.ext); dist = L*2.6; fov = half/dist
        X, Y = np.meshgrid((np.arange(w)+.5)/w*2-1, 1-(np.arange(h)+.5)/h*2); X = X.ravel(); Y = Y.ravel()
        img = np.clip(1-np.sqrt(X**2+Y**2)*0.56, 0, 1)[:, None]*(BACK if BACK is not None else np.array([.30, .30, .36]) if STUDIO else np.array([.085, .080, .125])) + np.array([.012, .011, .020])
        eye = cen - f*dist; gN = np.zeros((h*w, 3), np.float32); gM = np.full(h*w, -1, np.int16); gT = np.zeros(h*w, np.float32); gE = np.zeros((h*w, 3), np.float32); gB = np.zeros((h*w, 3), np.float32)
        key = norm(np.array([0.45, 0.55, 1.0])) if el >= 0 else norm(np.array([0.5, 0.5, -0.9]))
        for s in range(0, h*w, 300000):
            sl = slice(s, min(s+300000, h*w))
            D = norm(f + (X[sl]*fov*W/H)[:, None]*r + (Y[sl]*fov)[:, None]*u)
            tri = self.rt.intersects_first(np.repeat(eye[None], len(D), 0), D); hit = np.nonzero(tri >= 0)[0]
            if not len(hit): continue
            t = tri[hit]; d = D[hit]
            A, B, C = (self.V[self.F[t, k]] for k in range(3))
            gn = norm(np.cross(B-A, C-A)); den = (gn*d).sum(1); den[abs(den) < 1e-9] = 1e-9
            p = eye+d*(((A-eye)*gn).sum(1)/den)[:, None]
            v0, v1, v2 = B-A, C-A, p-A
            d00, d01, d11 = (v0*v0).sum(1), (v0*v1).sum(1), (v1*v1).sum(1); d20, d21 = (v2*v0).sum(1), (v2*v1).sum(1)
            dn = np.maximum(d00*d11-d01*d01, 1e-12); b1 = (d11*d20-d01*d21)/dn; b2 = (d00*d21-d01*d20)/dn
            n = norm(self.N[self.F[t, 0]]*(1-b1-b2)[:, None]+self.N[self.F[t, 1]]*b1[:, None]+self.N[self.F[t, 2]]*b2[:, None])
            n[(n*d).sum(1) > 0] *= -1; gn[(gn*d).sum(1) > 0] *= -1
            m = self.M[t]; base, met, ro = self.rgb[m], self.met[m][:, None], self.ro[m][:, None]
            q = p+gn*(L*2e-5+0.01); ix = np.arange(sl.start, sl.stop)[hit]; gN[ix] = n; gM[ix] = m; gT[ix] = (p@f)/L
            amb = np.zeros_like(p)
            for i_ in range(4*spp):
                l = norm(n+ball_dirs(self.rng, len(p), i_, 4*spp)*0.999)
                amb += (~self.rt.intersects_any(q, l))[:, None]*np.minimum(sky(l), 1.3)
            amb = amb/(4*spp) + 0.03
            sh = np.zeros(len(p))
            for _ in range(6): sh += ~self.rt.intersects_any(q, norm(key+self.rng.normal(size=p.shape)*0.07))
            nl = np.clip((n*key).sum(1), 0, 1)*sh/6
            nh = np.clip((n*norm(key-d)).sum(1), 0, 1)[:, None]; a2 = np.maximum(ro, .08)**4
            Dg = a2/np.maximum(math.pi*(nh*nh*(a2-1)+1)**2, 1e-6)
            fr = (1-np.clip(-(n*d).sum(1), 0, 1))[:, None]**5
            F0 = 0.04*(1-met)+base*met; Fs = F0+(np.maximum(1-ro, F0)-F0)*fr
            refl = 0
            for _ in range(5 if STUDIO else 1):
                rd = norm(d-2*(d*n).sum(1)[:, None]*n + self.rng.normal(size=d.shape)*ro**2*0.45)
                refl = refl + np.where((~self.rt.intersects_any(q, rd))[:, None], sky(rd), 0.05)
            refl = refl/(5 if STUDIO else 1)
            gE[ix] = amb*(1.1 if STUDIO else 0.62)+nl[:, None]*np.array([1.0, .97, .93]); gB[ix] = base*(1-met); img[ix] = Fs*refl*0.85 + Fs*Dg*nl[:, None]*0.35
        a_ = (gN.reshape(h, w, 3), gM.reshape(h, w), gT.reshape(h, w)); img = smooth(img.reshape(h, w, 3), *a_)+gB.reshape(h, w, 3)*smooth_light(gE.reshape(h, w, 3), *a_); img = np.clip(img/(1+img*0.18), 0, 1)**(1/2.2)
        if CLEAR:
            on = (gM >= 0).astype(np.float32).reshape(H, ss, W, ss); al = on.mean((1, 3)); c = (img.reshape(H, ss, W, ss, 3)*on[..., None]).sum((1, 3))/np.maximum(on.sum((1, 3)), 1)[..., None]
            Image.fromarray((np.dstack([c, al])*255).astype(np.uint8)).save(path, optimize=True); return
        img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
        Image.fromarray((img*255).astype(np.uint8)).save(path, optimize=True)
