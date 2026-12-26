"""python concepts/family.py [q]   The five drones together at the same scale. Reads fam_NAME.npz from TMP_DIR, one per model: arrays of scene() and the materials."""
import os, sys
from photo import *
PLACE = dict(qn210=(-420, 0, 0), qn100=(40, 450, 14), qn060=(180, -430, -16), qn035=(330, -110, -6), nano=(370, 150, 14))     # forward, left, turn; mm
if __name__ == "__main__":
    q = len(sys.argv) > 1; V, N, F, M, mats, glow, off = [], [], [], [], [], [], 0
    for k, (x, y, turn) in PLACE.items():
        d = np.load(os.path.join(os.environ["TMP_DIR"], f"fam_{k}.npz")); a = math.radians(turn); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); ids = []
        for n, m in zip(d["K"], d["mat"]):
            t = (tuple(m[:3]), m[3], m[4])
            if t not in mats: mats.append(t)
            ids.append(mats.index(t)); glow += [ids[-1]] if n in ("violet_light", "light", "light_red", "light_green") else []
        v = d["V"]@R.T; v[:, 2] -= v[:, 2].min(); V.append(v+[x, y, 0]); N.append(d["N"]@R.T); F.append(d["F"]+off); M.append(np.array(ids)[d["M"]]); off += len(v)
    P = Photo(*(np.concatenate(z) for z in (V, N, F, M)), mats, 0); P.glow = sorted(set(glow)); print(len(P.F), len(mats))
    P.shot(os.path.join(HERE, "render", "q_family.png") if q else os.path.join(HERE, "family.png"), 0, 17, 1.05, (900, 506) if q else (2000, 1125), 12 if q else 36, 3 if q else 6, at=(60, 20, 90))
