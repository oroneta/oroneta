"""python concepts/photo.py NAME light|dark AZ EL [ZOOM] [SPP]   Picture like a product photograph: dark studio, large soft light above, edge lights behind, dark floor with a faint
reflection, camera near the ground. Writes concepts/NAME-hero.png. Our own renderer: light by ray casting, one bounce."""
import os, sys, time
if __name__ == "__main__": os.environ["FINISH"] = sys.argv[2] if len(sys.argv) > 2 else "dark"
import importlib
from kit import *
from PIL import Image
norm = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
st = lambda x, a, b: np.clip((x-a)/(b-a), 0, 1)**2*(3-2*np.clip((x-a)/(b-a), 0, 1))
class Photo:
    def __init__(self, V, N, F, M, mats, az):
        import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
        self.V, self.N, self.F, self.M = V, N, F, M; self.rgb = np.array([m[0] for m in mats]); self.met = np.array([m[1] for m in mats]); self.ro = np.array([m[2] for m in mats]); self.rt = RayMeshIntersector(trimesh.Trimesh(V, F, process=False)); self.rng = np.random.default_rng(5)
        self.gz = V[:, 2].min()-.2; self.L = np.linalg.norm(V.max(0)-V.min(0)); a = math.radians(az); self.fw = np.array([-math.cos(a), -math.sin(a), 0]); self.sd = np.array([-math.sin(a), math.cos(a), 0])     # away from the camera; to its right
        self.glow = [k for k, n in enumerate(MATERIALS) if n in ("violet_light", "light", "light_red", "light_green")]
    def env(self, d):
        """Light that comes from direction d"""
        z = d[:, 2]; f = d@self.fw; s = d@self.sd; c = np.full((len(d), 3), .012)+st(z, -.1, 1)[:, None]*np.array([.030, .031, .040])
        c += (st(z, .42, .60)*st(1-np.abs(s), .15, .40)*st(-f, -.75, -.45))[:, None]*np.array([3.6, 3.7, 4.0])                                   # soft box above
        c += (st(f, .48, .62)*st(z, .10, .20)*(1-st(z, .52, .62))*st(np.abs(s), .18, .30))[:, None]*np.array([6.0, 6.3, 7.6])                    # two edge lights behind
        c += (st(s, .80, .90)*st(z, -.02, .06)*(1-st(z, .34, .46)))[:, None]*np.array([.9, .95, 1.2])+(st(-s, .84, .93)*st(z, .0, .08)*(1-st(z, .26, .36)))[:, None]*np.array([.75, .55, 1.7])      # low strips at the sides, one a little violet
        return c
    def hit(self, o, d):
        t = self.rt.intersects_first(o, d); h = np.nonzero(t >= 0)[0]; t = t[h]; A, B, C = (self.V[self.F[t, k]] for k in range(3)); g = np.cross(B-A, C-A); den = (g*d[h]).sum(1); den[abs(den) < 1e-12] = 1e-12; p = o[h]+d[h]*(((A-o[h])*g).sum(1)/den)[:, None]
        v0, v1, v2 = B-A, C-A, p-A; a, b, c = (v0*v0).sum(1), (v0*v1).sum(1), (v1*v1).sum(1); e, f = (v2*v0).sum(1), (v2*v1).sum(1); dn = np.maximum(a*c-b*b, 1e-12); u, w = np.clip((c*e-b*f)/dn, 0, 1), np.clip((a*f-b*e)/dn, 0, 1)
        n = norm(self.N[self.F[t, 0]]*(1-u-w)[:, None]+self.N[self.F[t, 1]]*u[:, None]+self.N[self.F[t, 2]]*w[:, None]); g = norm(g); k = (g*d[h]).sum(1) > 0; g[k] *= -1; n[(n*g).sum(1) < 0] *= -1; return h, p, n, g, self.M[t]
    def shade(self, p, n, g, m, d, nd, ns, parts=False):
        base, met, ro = self.rgb[m], self.met[m][:, None], self.ro[m][:, None]; q = p+g*(self.L*2e-5+.02); E = np.zeros_like(p); S = np.zeros_like(p)
        for i in range(nd):
            l = norm(n+render.ball_dirs(self.rng, len(p), i, nd)*.999); b = self.rt.intersects_any(q, l); dn = l[:, 2] < 0; E += np.where(b[:, None], .02, np.where(dn[:, None], .035*np.array([1, 1, 1.15]), self.env(l)))
        E /= max(nd, 1); fr = (1-np.clip(-(n*d).sum(1), 0, 1))[:, None]**5; F0 = .04*(1-met)+base*met; Fs = F0+(np.maximum(1-ro, F0)-F0)*fr
        for i in range(ns):
            r = norm(d-2*(d*n).sum(1)[:, None]*n+self.rng.normal(size=d.shape)*ro**2*.55); b = self.rt.intersects_any(q, r); dn = r[:, 2] < 0; S += np.where(b[:, None], .03, np.where(dn[:, None], .03, self.env(r)))
        S /= max(ns, 1); c = Fs*S; B = base*(1-met); on = np.isin(m, self.glow); c[on] = np.minimum(base[on]*1.6+.05, 1.9); B = np.where(on[:, None], 0, B); return (c, B, E) if parts else c+B*E
    def shot(self, path, az, el, zoom=1.0, size=(1800, 1010), nd=24, ns=7, fov=.30, at=None):
        W, H = size; ss = 2; w, h = W*ss, H*ss; a, e = math.radians(az), math.radians(el); f = -np.array([math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)]); r = norm(np.cross(f, [0, 0, 1.])); u = np.cross(r, f); lo_, hi_ = self.V.min(0), self.V.max(0); C = (lo_+hi_)/2 if at is None else np.array(at)
        P = self.V-C; dist = self.L*2.0
        for _ in range(12):                                                                    # near camera with real perspective: find the distance that fills the frame
            z = P@f+dist; dist *= max(np.abs(P@r/z).max()/(fov*W/H), np.abs(P@u/z).max()/fov)*1.0
        dist *= 1.10/zoom; eye = C-f*dist; X, Y = np.meshgrid((np.arange(w)+.5)/w*2-1, 1-(np.arange(h)+.5)/h*2); X, Y = X.ravel(), Y.ravel(); img = np.zeros((h*w, 3), np.float32); gN = np.zeros((h*w, 3), np.float32); gM = np.full(h*w, -1, np.int16); gT = np.zeros(h*w, np.float32); gE = np.zeros((h*w, 3), np.float32); gB = np.zeros((h*w, 3), np.float32); R0 = self.L*.5; c0 = np.array([C[0], C[1]])
        for s in range(0, h*w, 250000):
            sl = np.arange(s, min(s+250000, h*w)); d = norm(f+(X[sl]*fov*W/H)[:, None]*r+(Y[sl]*fov)[:, None]*u); o = np.repeat(eye[None], len(d), 0)
            back = np.exp(-((X[sl]*1.0)**2/.55+(Y[sl]-.12)**2/.34))[:, None]*np.array([.060, .064, .092])+.0035; col = back.copy()
            k = d[:, 2] < -1e-3; t = np.where(k, (self.gz-eye[2])/np.where(k, d[:, 2], -1), 0); fl = np.nonzero(k & (t < dist+self.L*3.2))[0]; q = eye+d[fl]*t[fl][:, None]; rho = np.hypot(q[:, 0]-c0[0], q[:, 1]-c0[1])/R0; far = st(t[fl], dist+self.L*.9, dist+self.L*3.2)[:, None]
            H_, p, n, g, m = self.hit(o, d); fl_ = np.setdiff1d(np.arange(len(fl)), np.nonzero(np.isin(fl, H_))[0])
            if len(fl_):                                                                       # floor: light pool, soft shadow, faint mirror
                Q = q[fl_]+[0, 0, .05]; near = rho[fl_] < 2.2; ao = np.ones(len(Q)); i = np.nonzero(near)[0]; v = np.zeros(len(i))
                for _ in range(10): l = norm(np.array([0, 0, 1.])+self.rng.normal(size=(len(i), 3))*.55); v += ~self.rt.intersects_any(Q[i], l)
                ao[i] = v/10; pool = np.exp(-(rho[fl_]/1.7)**2)[:, None]*np.array([.060, .063, .080])*(.18+.82*ao[:, None])+.004; rd = d[fl[fl_]]*[1, 1, -1]; rd = norm(rd+self.rng.normal(size=rd.shape)*.012); refl = np.zeros_like(rd)
                hh, pp, nn, gg, mm = self.hit(Q, rd)
                if len(hh): refl[hh] = np.minimum(self.shade(pp, nn, gg, mm, rd[hh], 6, 2), .9)*np.exp(-(pp[:, 2]-self.gz)/(self.L*.22))[:, None]
                ff = .20+.5*(1-np.clip(-d[fl[fl_]][:, 2], 0, 1))[:, None]**6; col[fl[fl_]] = (pool+refl*ff)*(1-far[fl_])+back[fl[fl_]]*far[fl_]; ix = sl[fl[fl_]]; gN[ix] = [0, 0, 1]; gM[ix] = 200; gT[ix] = t[fl[fl_]]/self.L*.2
            if len(H_): ix = sl[H_]; col[H_], gB[ix], gE[ix] = self.shade(p, n, g, m, d[H_], nd, ns, True); gN[ix] = n; gM[ix] = m; gT[ix] = (p@f)/self.L
            img[sl] = col
        a_ = (gN.reshape(h, w, 3), gM.reshape(h, w), gT.reshape(h, w)); im = render.smooth(img.reshape(h, w, 3), *a_)+gB.reshape(h, w, 3)*render.smooth_light(gE.reshape(h, w, 3), *a_); gl = im.copy(); gl[~np.isin(gM.reshape(h, w), self.glow)] = 0
        from scipy.ndimage import gaussian_filter as G
        im = im+.5*G(gl, (7, 7, 0))+.35*G(gl, (26, 26, 0)); im = im*1.25; im = im*(2.51*im+.03)/(im*(2.43*im+.59)+.14); im = np.clip(im, 0, 1)**(1/2.2); im = im.reshape(H, ss, W, ss, 3).mean((1, 3)); im += self.rng.normal(size=im.shape[:2])[..., None]*.004; Image.fromarray((np.clip(im, 0, 1)*255).astype(np.uint8)).save(path, optimize=True)
if __name__ == "__main__":
    n = sys.argv[1]; az, el = float(sys.argv[3]), float(sys.argv[4]); zoom = float(sys.argv[5]) if len(sys.argv) > 5 else 1; q = len(sys.argv) > 6; A = importlib.import_module(n).build(); t = time.time()
    Photo(*A.scene(), [MATERIALS[k] for k in MATERIALS], az).shot(os.path.join(HERE, "render", "q_hero.png") if q else os.path.join(HERE, f"{n}-hero.png"), az, el, zoom, (900, 506) if q else (1800, 1012), 16 if q else 40, 3 if q else 7); print(f"{time.time()-t:.0f} s")
