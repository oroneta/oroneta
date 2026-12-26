"""python concepts/steps.py   The Manta step by step: what each change gives. Same formulas as calc/calc.py and concepts/run.py, open to other propellers and cells."""
import json, math, os, sys, importlib
import numpy as np
from kit import *
import run, drag, calc
G, RHO = 9.81, 1.2
def fly(m, cda, down, D=5.0, fm=.55, wh=108.0, amax=60, ct=.16, avi=14.0, eta=.75, bench=1.0, tmax=1300, blades=3):
    W = m/1000*G; T = W/4; d = D*.0254; A = math.pi*d*d/4; vh = math.sqrt(T/(2*RHO*A)); w = ((1-run.BASE/100)/(1-down/100))**1.5; hov = 4*T*vh/(fm*eta)*w*bench; E = wh*calc.AGE*(1-calc.RESERVE)*60
    rpm = 60*math.sqrt(T/(RHO*ct*d**4)); tip = math.pi*d*rpm/60; et = 4*T*vh/hov
    def pw(v): dr = .5*RHO*v*v*cda/1e4; Tt = math.hypot(W, dr); vi = calc.induced(Tt/4, A, v); return hov*(.7*Tt*vi/(W*vh)+.3*(1+3*(v/tip)**2))+dr*v/max(et, .3)*.9
    twr = min(4*tmax/m, ((amax*20.4-avi)/hov)**(2/3)); Tav = .75*twr*W; tilt = min(math.radians(35), math.acos(min(1, W/Tav)) if Tav > W else 0)
    return dict(hover=E/(hov+avi), t12=E/(pw(12)+avi), t18=E/(pw(18)+avi), watt=hov, twr=twr, vhold=math.sqrt(2*W*math.tan(tilt)/(RHO*cda/1e4)), rpm=rpm, tip=tip, amps=(hov+avi)/21.4)
M65 = 108*(6.08*3.45)/(4.80*3.51)      # usable energy at 9 A, from the least capacities in both data sheets, less the drop on an ASSUMED 22 and 12.8 mohm
P6 = dict(D=6.0, fm=.583, ct=.13)
def show(rows):
    print(f"{'':58s}  mass  CdA wash | hover  12m/s  18m/s | W hover  T/W  hold  rpm")
    for t, k in rows: r = fly(**k); print(f"{t:58s} {k['m']:5.0f} {k['cda']:4.0f} {k['down']:4.1f} | {r['hover']:5.1f}  {r['t12']:5.1f}  {r['t18']:5.1f} | {r['watt']:5.0f}  {r['twr']:5.2f} {r['vhold']:5.1f} {r['rpm']:6.0f}")
if __name__ == "__main__":
    o = json.load(open(os.path.join(HERE, "render", "manta.json"))); n = json.load(open(os.path.join(HERE, "render", "ray.json"))); m0, m1 = o["mass"], n["mass"]
    a = dict(m=m0, cda=o["cda"], down=o["down"]); b = dict(a, down=n["down"]); c = dict(b, cda=n["cda"]); d = dict(c, m=m0+4.4, D=6.0, ct=.15); e = dict(d, **P6); f = dict(e, m=m0+4.4+27, wh=M65, amax=26); g = dict(f, m=m1)
    print("STEPS"); show([("0 first Manta", a), ("1 nothing wide under the propellers", b), ("  its price: arms and motors stand in the wind", c), ("2a propellers of 6 inch, same quality", d), ("2b 6x3x3: lower pitch, better figure", e), ("3 cells M65A, 6.5 Ah", f), ("4 one skin, blade arms, fewer screws", g)])
    print("CAUTIOUS: power x 1.20. Two makers' tables (EMAX ECOIII 2207 with 5 inch 3.84 g/W at 350 g, 2807 with 7 inch 5.07 g/W at 340 g), brought to our 239 g, give 10 to 20 % less thrust per watt than our formula"); show([("0 first Manta", dict(a, bench=1.2)), ("4 final", dict(g, bench=1.2))])
    json.dump({t: dict(k, **fly(**k)) for t, k in (("0", a), ("1", b), ("1b", c), ("2a", d), ("2b", e), ("3", f), ("4", g), ("4 cautious", dict(g, bench=1.2)))}, open(os.path.join(HERE, "render", "ray_steps.json"), "w"), default=float)
    x = dict(g); k = lambda **q: dict(x, **q)
    print("PROPELLERS, all else final"); show([("5 inch 5x4.3x3 (today)", k(m=m1-4.4, D=5., fm=.55, ct=.16)), ("5 inch, 3 blades, pitch 3", k(m=m1-4.4, D=5., fm=.583, ct=.13)), ("5 inch, 2 of the same blades", k(m=m1-6, D=5., fm=.583*.92, ct=.095)), ("5.5 inch, 3 blades, low pitch", k(m=m1-2, D=5.5)), ("6 inch 6x3x3", k()), ("6 inch, 2 of the same blades", k(m=m1-5, fm=.583*.92, ct=.095)), ("6 inch 6x3x3 without the gain of the pitch", k(fm=.55, ct=.15))])
    print("CELLS, all else final"); show([("P50B 5.0 Ah 6S1P (today)", k(m=m1-27, wh=108., amax=60)), ("P60B 6.0 Ah: no data sheet, 72 g ASSUMED", k(m=m1-15, wh=108*1.2, amax=60)), ("M65A 6.5 Ah 6S1P", k()), ("P50B 6S2P, one layer does not fit", k(m=m1-27+435, wh=216., amax=100, cda=n['cda']*1.35)), ("M65A 6S2P, one layer does not fit", k(m=m1+462, wh=2*M65*1.03, amax=52, cda=n['cda']*1.35))])
    for w in (12, 11, 10): r = fly(**k(avi=float(w))); print(f"electronics {w} W: hover {r['hover']:.1f}, 12 m/s {r['t12']:.1f}")
    # wind on the large surface
    A = importlib.import_module("ray").build(); T = run.tris(A); T = {q: v for q, v in T.items() if q in A.cd}; L = [x for v in T.values() for x in v]; z = np.array([0, 0, 1.]); top = drag.silhouette(L, z, np.array([1., 0, 0]))/1e6; side = drag.silhouette(L, np.array([0, 1., 0]), z)/1e6; W = m1/1000*G
    print(f"seen from above {top*1e4:.0f} cm2, from the side {side*1e4:.0f} cm2")
    for v in (8, 12, 15):
        q = .5*RHO*v*v; th = 0
        for _ in range(60): a_ = math.radians(th); Fn = q*top*min(3.0*math.sin(a_), 1.2); Fs = q*side*.7+Fn*math.sin(a_); th = .5*th+.5*math.degrees(math.atan(Fs/(W+Fn*math.cos(a_))))
        print(f"side wind {v} m/s: push {Fs:.2f} N, roll {th:.1f} deg, the wing presses down {Fn:.2f} N ({100*Fn/W:.0f} % of the weight)")
    for v in (3, 5): print(f"gust of {v} m/s straight up or down: {0.5*RHO*v*v*top*1.2/W*100:.1f} % of the weight")
    for t in (0, 2, 4, 6): d_ = np.array([math.cos(math.radians(t)), 0, math.sin(math.radians(t))]); print(f"body {t} deg down at the nose: CdA {sum(drag.silhouette(v, d_, z)*A.cd[q] for q, v in T.items())/100:.0f} cm2", end="; ")
    r = fly(**x); print(f"\nneeded at 12 m/s: {math.degrees(math.atan(.5*RHO*144*x['cda']/1e4/W)):.1f} deg.  hover current {r['amps']:.1f} A")
