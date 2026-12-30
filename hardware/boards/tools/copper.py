#!/usr/bin/env python3
"""copper.py <board> [ounces outside] [ampere]   Resistance, heat and current density of the heavy copper of a finished board of the Nest: strip switch, from the charger to every strip; controller, from the supply to the charger. Calculated, not measured.
Reads the filled copper with the Python of KiCad 8 and solves it as a net of resistors of 0.2 mm. Needs numpy, scipy and pillow. The transistors are not in it: they are in calc.py."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); L = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")

if sys.argv[1] == "--read":                                          # runs inside KiCad
    import pcbnew
    b = pcbnew.LoadBoard(sys.argv[2]); out = {"poly": [], "via": [], "pad": []}; ids = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu); at = lambda p: (p.x / 1e6 - 100, p.y / 1e6 - 60)
    xy = lambda c: [at(c.CPoint(i)) for i in range(c.PointCount())]
    for z in b.Zones():
        for k, l in enumerate(ids):
            if z.GetNetname() in ("/PWR", "GND", "/VSUP", "/SNS", "/MID", "/VCHG", "/RGND", "/BT", "/BF", "/VB", "/M1A", "/M1B", "/M2A", "/M2B") and not z.GetIsRuleArea() and z.IsOnLayer(l):
                f = z.GetFilledPolysList(l); out["poly"] += [(z.GetNetname(), k, xy(f.Outline(i)), [xy(f.Hole(i, j)) for j in range(f.HoleCount(i))]) for i in range(f.OutlineCount())]
    out["via"] = [(t.GetNetname(), *at(t.GetPosition()), t.GetDrill() / 1e6) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    for p in b.GetPads(): q = p.GetBoundingBox(); out["pad"].append((p.GetParentFootprint().GetReference(), p.GetNumber(), p.GetNetname(), *at(p.GetPosition()), q.GetWidth() / 1e6, q.GetHeight() / 1e6, p.GetDrillSize().x / 1e6, p.IsOnLayer(pcbnew.F_Cu)))
    json.dump(out, open(sys.argv[3], "w")); sys.exit()

import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
N = sys.argv[1]; oz, amp = (float(a) for a in (sys.argv[2:4] + ["1", "7.5"][len(sys.argv) - 2:])); f = "%s/../%s/work/copper.json" % (HERE, N)
subprocess.run([os.environ.get("KICAD_PY", "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"), __file__, "--read", "%s/../%s/%s.kicad_pcb" % (HERE, N, N), f], check=True, capture_output=True); d = json.load(open(f))
G, K = .2, 4; NX, NY = (670, 450) if N == "nest-controller" else (500, 400); rho = 1.72e-8 * 1.24; thick = (35e-6 * oz, 17.5e-6, 17.5e-6, 35e-6 * oz); depth = (0, .21, 1.39, 1.6)             # copper at 80 C; 20 um in the holes


def solve(net, source, targets):
    m = np.zeros((4, NY, NX), bool)
    for n, k, o, holes in d["poly"]:
        if n != net: continue
        im = Image.new("1", (NX * K, NY * K)); q = ImageDraw.Draw(im); q.polygon([(x / G * K, y / G * K) for x, y in o], fill=1); [q.polygon([(x / G * K, y / G * K) for x, y in h], fill=0) for h in holes]
        m[k] |= np.asarray(im, float).reshape(NY, K, NX, K).mean((1, 3)) >= .5
    span = lambda x, y, w, h: (slice(max(0, int((y - h / 2) / G)), int((y + h / 2) / G) + 1), slice(max(0, int((x - w / 2) / G)), int((x + w / 2) / G) + 1)); holes = [v[1:] for v in d["via"] if v[0] == net]
    for ref, num, n, x, y, w, h, dr, top in d["pad"]:
        if n != net: continue
        if top: m[(0, *span(x, y, w, h))] = 1
        if dr > 2: holes += [(x + (w / 2 - .4) * np.cos(t), y + (w / 2 - .4) * np.sin(t), .5) for t in np.arange(0, 6.28, .39)]                        # ring of a screw
        elif dr: holes.append((x, y, dr))
    idx = -np.ones(m.shape, int); idx[m] = np.arange(m.sum()); a, b, g = [], [], []
    for k in range(4):
        for p, q in ((idx[k, :, :-1], idx[k, :, 1:]), (idx[k, :-1], idx[k, 1:])): s = (p >= 0) & (q >= 0); a.append(p[s]); b.append(q[s]); g.append(np.full(s.sum(), thick[k] / rho))
    for x, y, dr in holes:
        ks = [k for k in range(4) if idx[k, int(y / G), int(x / G)] >= 0]
        for p, q in zip(ks, ks[1:]): a.append([idx[p, int(y / G), int(x / G)]]); b.append([idx[q, int(y / G), int(x / G)]]); g.append([np.pi * dr * 20e-9 / rho / ((depth[q] - depth[p]) * 1e-3)])
    a, b, g = map(np.concatenate, (a, b, g)); n = m.sum(); A = coo_matrix((np.r_[-g, -g, g, g], (np.r_[a, b, a, b], np.r_[b, a, a, b])), (n, n)).tocsr(); lab = connected_components(A)[1]
    cells = lambda ref: np.unique(np.concatenate([idx[(0, *span(*p[3:7]))].ravel() for p in d["pad"] if p[0] == ref and p[2] == net]))
    s = cells(source); s = s[s >= 0]; keep = np.flatnonzero(lab == lab[s[0]]); at = -np.ones(n, int); at[keep] = np.arange(len(keep)); hold = np.zeros(len(keep)); hold[at[s]] = 1e9
    lu = splu((A[keep][:, keep] + diags(hold)).tocsc()); out = []
    for ref in targets:
        t = cells(ref); t = at[t[t >= 0]]
        if (t < 0).any() or not len(t): sys.exit("%s has no way to %s" % (ref, source))
        j = np.zeros(len(keep)); j[t] = 1 / len(t); v = lu.solve(j); full = np.full(n, np.nan); full[keep] = v * amp; top = 0
        for k in range(4):
            q = np.full((NY, NX), np.nan); q[m[k]] = full[idx[k][m[k]]]; e = np.hypot(np.nan_to_num(np.diff(q, axis=1)[:-1]), np.nan_to_num(np.diff(q, axis=0)[:, :-1])); e = e[e > 0]; top = max(top, np.percentile(e, 99.9) * thick[k] / rho / G if len(e) else 0)
        out.append((v[t].mean() * 1e3, v[t].mean() * amp ** 2, top))
    return out


if N == "nest-controller":
    way = [("supply to R1", "/VSUP", "J1", "R1"), ("R1 to Q1", "/SNS", "R1", "Q1"), ("Q1 to Q2", "/MID", "Q1", "Q2"), ("Q2 to the charger", "/VCHG", "Q2", "J2"), ("back", "/RGND", "J1", "J2")]; res = [(w[0], solve(w[1], w[2], [w[3]])[0]) for w in way]
    print("%s, %g oz outside, %g A, copper at 80 C, calculated" % (N, oz, amp)); [print("%-18s %5.2f milliohm %.2f W   at most %.1f A for each mm of width" % (n, *q)) for n, q in res]; print("all: %.2f milliohm, %.2f W" % (sum(q[0] for _, q in res), sum(q[1] for _, q in res))); sys.exit()
if N == "nest-shell":                                                 # the way of the current of one motor at a time, there and back
    res = [("battery to F1", solve("/BT", "J1", ["F1"])[0]), ("F1 to Q1", solve("/BF", "F1", ["Q1"])[0])] + [("Q1 to " + u, solve("/VB", "Q1", [u])[0]) for u in ("U2", "U3")] + [("%s to %s, %s" % (u, j, n), solve("/" + n, u, [j])[0]) for u, j, n in (("U2", "J2", "M1A"), ("U2", "J2", "M1B"), ("U3", "J3", "M2A"), ("U3", "J3", "M2B"))] + [(u + " back", solve("GND", "J1", [u])[0]) for u in ("U2", "U3")]
    print("%s, %g oz outside, %g A, copper at 80 C, calculated" % (N, oz, amp)); [print("%-18s %5.2f milliohm %.2f W   at most %.1f A for each mm of width" % (n, *q)) for n, q in res]; sys.exit()
up, down = solve("/PWR", "Q34", ["Q%d" % i for i in range(1, 14)]), solve("GND", "P15", ["Q%d" % (13 + i) for i in range(1, 14)])
print("%s, %g oz outside, %g A, copper at 80 C, calculated" % (N, oz, amp))
for i, (p, q) in enumerate(zip(up, down), 1): print("strip %2d   as +: %5.2f milliohm %.2f W   as -: %5.2f milliohm %.2f W   at most %.1f A for each mm of width" % (i, p[0], p[1], q[0], q[1], max(p[2], q[2])))
print("the worst pair makes %.2f W" % (max(p[1] for p in up) + max(q[1] for q in down)))
