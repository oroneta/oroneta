"""How far from the middle does a drone touch the Nest? python calc/landing.py [--json]
A point mass with drag in gusts, a position loop like the one of ArduCopter, and a sensor with noise, rate and delay.
CALCULATED with ASSUMED gains, gusts and noise. It leaves out the wash of the propellers on the deck, so the truth is worse. Nothing is measured."""
import sys, json, math
import numpy as np
DT = .01
# k: acceleration for each m/s of wind, 1/s = rotor drag (ASSUMED .30 and .22) + body drag. tau: s, the drone leans. ve: error of the drone's own speed, m/s (both drones have optical flow; with GNSS alone it is about .12)
DRONES = dict(Micro=dict(k=.30+1.2*.0044*8/.228, tau=.10, ve=.05), Mini=dict(k=.22+1.2*.0100*8/.989, tau=.14, ve=.05), Plus=dict(k=.20+1.2*.030*8/2.92, tau=.20, ve=.05), Pro=dict(k=.15+1.2*.050*8/8.4, tau=.25, ve=.05), Nano=dict(k=.30+1.2*.0030*8/.153, tau=.08, ve=.05))
# rate Hz, delay s, noise of one reading at 1 m height (m), share of readings lost
WAYS = {"A, sensor in the drone, 50 Hz": (50, .04, .004, .02), "B, Nest camera, 5 Hz, 0.15 s": (5, .15, .003, .05), "B, Nest camera, 2 Hz, 0.4 s": (2, .4, .003, .1), "B, Nest camera, 1 Hz, 0.6 s": (1, .6, .003, .1), "Neither: GNSS alone": (5, .15, None, 0)}
def run(dr, way, wind, n=4000, seed=1, gate=.06, turb=.18, L=8.):
    d, (hz, lag, noise, loss) = DRONES[dr], WAYS[way]; R = np.random.default_rng(seed); Z = lambda: R.standard_normal((n, 2)); s = turb*wind*np.array([1, .8]); T = max(L/max(wind, 1), .3)
    x, v, a, I = Z()*.3, Z()*.1, np.zeros((n, 2)), np.zeros((n, 2)); w = Z()*s; e = Z()*d["ve"]; bias = Z()*(1.2 if noise is None else .008); mean = np.array([wind, 0.]); I[:, 0] = -d["k"]*wind; z = np.full(n, 2.0); hold = np.zeros(n); t = 0.; H = []; xe = x.copy(); down = np.zeros(n, bool); out = np.full((n, 2), np.nan); sp = np.zeros(n); when = np.zeros(n); step = max(1, round(1/hz/DT)); q = round(lag/DT)
    P, V, G = 1.6, 3.2, 1.0                                                            # position, speed and integral gain
    for i in range(int(60/DT)):
        t += DT; w += -w*DT/T+Z()*s*math.sqrt(2*DT/T); e += -e*DT/2+Z()*d["ve"]*math.sqrt(2*DT/2); vm = v+e; H.append((x.copy(), xe.copy())); H = H[-q-1:]
        xe = xe+vm*DT
        if i % step == 0 and i >= q:                                                   # an old reading corrects the old estimate; a filter averages the fast ones
            ok = R.random(n) > loss; g = min(1., 6./hz) if noise is not None else 1.; m = H[0][0]+bias+(Z()*noise*np.maximum(z, .3)[:, None] if noise is not None else 0); xe[ok] += g*(m-H[0][1])[ok]
        c = np.clip(-P*xe, -1.5, 1.5)-vm; I += G*c*DT; ac = V*c+I; a += (ac-a)*DT/d["tau"]; v += (a+d["k"]*(mean+w))*DT-d["k"]*v*DT; x = x+v*DT
        good = np.hypot(*xe.T) < gate; hold = np.where(good, hold+DT, 0); low = z < .4   # from 2 m to 0.4 m at 0.4 m/s; waits there for a calm moment (at most 20 s); then goes down at 0.5 m/s
        go = np.where(low, (hold > .4) | (z < .38) | (t > 26), True); z = z-np.where(go, np.where(low, .5, .4), 0)*DT; hit = (z <= 0) & ~down; out[hit] = x[hit]; sp[hit] = np.hypot(*v[hit].T); when[hit] = t; down |= hit
        if down.all(): break
    r = np.hypot(*out.T)*1000; return dict(median_mm=round(float(np.median(r))), p95_mm=round(float(np.percentile(r, 95))), p99_mm=round(float(np.percentile(r, 99))), inside={str(c): round(float((r < c).mean()*100), 1) for c in (22, 31, 45, 63, 85, 100, 140, 160, 180)}, side_speed_p95=round(float(np.percentile(sp, 95)), 2), time_s=round(float(when.mean()), 1), lean_deg=round(math.degrees(math.atan(d["k"]*wind/9.81))))
def slide(kg, side_cm2, height_mm, half_mm, mu=.25):
    """wind, m/s, that moves a drone standing on the deck, and that turns it over against the rim. ASSUMED: friction of wet gold on gold .25, drag coefficient 1.1 on the outline seen from the side, no lift"""
    a = side_cm2/1e4*1.1*.6; return dict(slides_ms=round(math.sqrt(mu*kg*9.81/a), 1), turns_over_ms=round(math.sqrt(kg*9.81*half_mm/height_mm/a), 1), force_15_ms_n=round(a*225, 1), force_20_ms_n=round(a*400, 1), grip_n=round(mu*kg*9.81, 1))
def leak(film_mm, ohm_m, gap=.006, length=.48, volts=25.2):
    """water film between a + and a - strip. The strip that is off between them is metal: the water only has to cross two gaps of 3 mm"""
    r = ohm_m*gap/(length*film_mm/1000); return dict(ohm=round(r), amps=round(volts/r, 3))
if __name__ == "__main__":
    J = {}
    for dr in DRONES:
        for wind in ((.5,) if dr == "Nano" else (3, 5.5, 8)):
            for w in (WAYS if dr in ("Micro", "Mini") else list(WAYS)[:1]): J[f"{dr} | {wind} m/s | {w}"] = r = run(dr, w, wind); print(f"{dr:6s}{wind} m/s  {w:34s} median {r['median_mm']:4d}  95 % {r['p95_mm']:4d}  99 % {r['p99_mm']:4d} mm  inside 31/63/85/100/160 mm:", *[f"{r['inside'][c]:5.1f}" for c in ("31", "63", "85", "100", "160")], f" side {r['side_speed_p95']} m/s, {r['time_s']} s, lean {r['lean_deg']}")
    J["slide"] = {"Micro": slide(.228, 79, 45, 50), "Mini": slide(.989, 107, 60, 50), "Plus": slide(2.924, 287, 83, 105)}; J["leak"] = {"sea water, film 0.3 mm": leak(.3, .2), "rain on salt dust, film 0.3 mm": leak(.3, 10), "clean rain, film 0.3 mm": leak(.3, 100)}
    c = leak(.3, .2)["amps"]; J["copper_lost_mg_per_minute_in_sea_water"] = round(c*1190/60, 1); print(json.dumps({k: v for k, v in J.items() if "|" not in k}, indent=1))
    if "--json" in sys.argv: json.dump(J, open("calc/landing.json", "w"), indent=1)
