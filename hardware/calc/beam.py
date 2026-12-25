"""First bending mode of an arm, against the turning speeds of its propeller.  python hardware/calc/beam.py
Beam fixed at the body, with every mass at its real place. JOINT: a real joint is softer than a fixed end, so 10 % is taken off (ASSUMED)."""
import math
import numpy as np
from scipy.linalg import eigh
JOINT, NORMAL, ROOM = .90, 1.5, 1.15        # NORMAL: most thrust used in planned flight, in weights. ROOM: the mode must be 15 % over that turning speed
def first(EI, mpl, L, lumps, n=60):
    """EI in N m2, mpl in kg/m (both also as a function of the place), L in m, lumps: (place in m, kg). Hz, already with JOINT"""
    EI, mpl = (f if callable(f) else (lambda x, f=f: f) for f in (EI, mpl)); h = L/n; K = np.zeros((2*n+2,)*2); M = np.zeros_like(K)
    k = 1/h**3*np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h], [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]]); m = h/420*np.array([[156, 22*h, 54, -13*h], [22*h, 4*h*h, 13*h, -3*h*h], [54, 13*h, 156, -22*h], [-13*h, -3*h*h, -22*h, 4*h*h]])
    for i in range(n): s = slice(2*i, 2*i+4); x = (i+.5)*h; K[s, s] += k*EI(x); M[s, s] += m*mpl(x)
    for x, q in lumps: M[2*round(x/h), 2*round(x/h)] += q
    return JOINT*math.sqrt(eigh(K[2:, 2:], M[2:, 2:], eigvals_only=True, subset_by_index=(0, 0))[0])/2/math.pi
def speeds(hover_hz, twr, blades):
    """Turning speeds in Hz: hover, normal flight, full thrust, and the blades passing in a gentle descent (0.8 of the weight)"""
    return dict(hover=hover_hz, normal=hover_hz*math.sqrt(NORMAL), full=hover_hz*math.sqrt(twr), need=hover_hz*math.sqrt(NORMAL)*ROOM, blades_low=blades*hover_hz*math.sqrt(.8))
tube = lambda D, d: math.pi*(D**4-d**4)/64*1e-12
area = lambda D, d: math.pi*(D*D-d*d)/4*1e-6
HM = lambda x, h0=13.5: h0-3.5*float(np.clip((x*1000-46)/40, 0, 1))                 # height of the blade of the Mini, mm
MINI = (lambda x: 50e9*4*HM(x)**3/12*1e-12, lambda x: 4*HM(x)*1.55e-3+.02, .096, [(.096, .045)])
if __name__ == "__main__":
    print("Pro", {k: round(v) for k, v in speeds(45.5, 2.8, 2).items()})
    for D, d, E in ((25, 22, 60), (27, 24, 60), (28, 25, 60), (30, 27, 60), (30, 28, 60), (28, 25, 80)):
        a = area(D, d)*1550; print(f"  {D}x{d} E{E}", round(first(E*1e9*tube(D, d), a, .318, [(.318, .200), (.270, .0735), (.285, .045), (.222, .062), (.12, .045)]), 1), "Hz", round(a*1000*.343*4), "g for four")
    print("Mini", {k: round(v) for k, v in speeds(168, 3.5, 3).items()})
    for h0 in (12.5, 13.5, 14.5):
        hh = lambda x: h0-3.5*float(np.clip((x*1000-46)/40, 0, 1)); print(f"  4x{h0}", round(first(lambda x: 50e9*4*hh(x)**3/12*1e-12, lambda x: 4*hh(x)*1.55e-3+.02, .096, [(.096, .045)]), 1), "Hz")
    print("Plus", {k: round(v) for k, v in speeds(94, 2.8, 3).items()})
