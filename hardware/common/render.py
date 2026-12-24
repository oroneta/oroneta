"""Small studio renderer on top of Embree: soft key light, ambient occlusion, glossy reflection."""
import math
import numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
from PIL import Image

def norm(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)

def sky(d):
    """Studio dome: dark violet room, soft box above, violet and cyan strips at the sides."""
    z = d[:, 2]; t = np.clip(z*0.5+0.5, 0, 1)[:, None]
    c = (1-t)*np.array([.10, .09, .14]) + t*np.array([.52, .53, .62])
    c += np.clip((z-0.72)/0.2, 0, 1)[:, None]*np.array([1.5, 1.5, 1.55])
    side = np.clip((np.abs(d[:, 1])-0.78)/0.15, 0, 1)*np.clip(1-abs(z-0.15)/0.45, 0, 1)
    c += (side*(d[:, 1] > 0))[:, None]*np.array([.75, .45, 1.6]) + (side*(d[:, 1] <= 0))[:, None]*np.array([.35, .95, 1.25])
    return c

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
        img = np.clip(1-np.sqrt(X**2+Y**2)*0.56, 0, 1)[:, None]*np.array([.085, .080, .125]) + np.array([.012, .011, .020])
        eye = cen - f*dist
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
            q = p+gn*(L*2e-5+0.01)
            amb = np.zeros_like(p)
            for _ in range(spp):
                l = norm(n+norm(self.rng.normal(size=p.shape))*0.999)
                amb += (~self.rt.intersects_any(q, l))[:, None]*np.minimum(sky(l), 1.3)
            amb = amb/spp + 0.03
            sh = np.zeros(len(p))
            for _ in range(3): sh += ~self.rt.intersects_any(q, norm(key+self.rng.normal(size=p.shape)*0.07))
            nl = np.clip((n*key).sum(1), 0, 1)*sh/3
            nh = np.clip((n*norm(key-d)).sum(1), 0, 1)[:, None]; a2 = np.maximum(ro, .08)**4
            Dg = a2/np.maximum(math.pi*(nh*nh*(a2-1)+1)**2, 1e-6)
            fr = (1-np.clip(-(n*d).sum(1), 0, 1))[:, None]**5
            F0 = 0.04*(1-met)+base*met; Fs = F0+(np.maximum(1-ro, F0)-F0)*fr
            rd = norm(d-2*(d*n).sum(1)[:, None]*n + self.rng.normal(size=d.shape)*ro**2*0.45)
            refl = np.where((~self.rt.intersects_any(q, rd))[:, None], sky(rd), 0.05)
            img[np.arange(sl.start, sl.stop)[hit]] = base*(1-met)*(amb*0.62+nl[:, None]*np.array([1.0, .97, .93])) + Fs*refl*0.85 + Fs*Dg*nl[:, None]*0.35
        img = img.reshape(h, w, 3); img = np.clip(img/(1+img*0.18), 0, 1)**(1/2.2)
        img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
        Image.fromarray((img*255).astype(np.uint8)).save(path, optimize=True)
