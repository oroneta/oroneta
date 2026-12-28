"""How fast can a drone charge on its Nest? Cell data, heat, contacts and mains.

  python hardware/calc/charge.py      prints the tables. calc.py puts them in CALCULATIONS.md and in spec/fleet.json

Nothing is measured. MAKER: data sheet. SHOP: a seller's page. ASSUMED: an engineering guess.
"""
import json, math, os
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import numpy as np

# open voltage of one cell against charge, 0 to 100 % in steps of 10. Read by eye from the 0.2C curve of the P50B sheet, moved up a little (ASSUMED for the others)
OCV = np.array([2.9, 3.18, 3.35, 3.48, 3.57, 3.67, 3.78, 3.87, 3.95, 4.06, 4.18])
SOC = np.linspace(0, 100, 11)
FROM, TO = 20.0, 90.0
# s, ah: cells in series, pack capacity. rv(i): ohm for the voltage limit. rh: ohm for heat, whole cell group in parallel. c: J/K of the pack
# ain: pack surface that sees air inside, aout: shell surface, plan: shell seen from above, m2, from the CAD. c_rate: chosen charge. full, taper: C where the current starts to fall and where it is zero
P50 = dict(cut=4.2, taper=(50, 60), src="MAKER data sheet v1.1, Molicel INR-21700-P50B: standard 1C (5 A), maximum 5C (25 A), 70 C cut-off, ambient -20 to 60 C, 12.8 mohm DC")
LIHV = dict(cut=4.35, taper=(40, 45), src="SHOP: 1C to 5C. No data sheet found. Temperature limits ASSUMED")
PACK = {
 "QN020": dict(LIHV, name="Nano", nest="S", s=3, ah=0.85, rh=.013, c=56, ain=.007, aout=.016, plan=.007, now=1.0, c_rate=2.0, cycles=(150, 300)),
 "QN035": dict(LIHV, name="Micro", nest="S", s=4, ah=0.85, rh=.013, c=73, ain=.0085, aout=.020, plan=.008, now=1.0, c_rate=2.0, cycles=(150, 300)),
 "QN060": dict(P50, name="Mini", nest="S", s=6, ah=5.0, rh=.016, c=446, ain=.024, aout=.069, plan=.028, now=1.0, c_rate=1.5, cycles=(500, 1000)),
 "QN100": dict(P50, name="Plus", nest="M", s=6, ah=15.0, rh=.0053, c=1342, ain=.067, aout=.126, plan=.062, now=1.0, c_rate=10/15, cycles=(500, 1000)),
 "QN210": dict(cut=4.2, taper=(40, 45), src="MAKER page of the series says 2C and over 1,200 cycles, but gives no charge figure for this pack; a sister pack says 300 cycles. No data sheet found. 1C and the temperature limits ASSUMED",
               name="Pro", nest="L", s=12, ah=22.0, rh=.003, c=3600, ain=.115, aout=.246, plan=.100, now=12/22, c_rate=1.0, cycles=(300, 1200)),
}
H_IN, H_OPEN, H_STILL, H_FAN, H_FLY = 10.0, 20.0, 8.0, 20.0, 40.0   # W/m2K ASSUMED: inside with radiation, inside with air moving through the openings, outside in still air, with a fan below, in flight
OPEN = ("Nano", "Micro", "Mini", "Plus", "Pro")               # shells where moving air reaches the pack (ASSUMED)
DARK, PEARL = 800*0.9, 800*0.35                               # W/m2 taken from the sun at noon in summer by a night-blue and by a pearl back (ASSUMED)
R_CONTACT = 0.020                                              # ohm of one foot, worn and dirty (ASSUMED)
EFF = 0.88                                                     # mains to battery, with the losses of cable and contacts (ASSUMED)

def over(p, i):
    """Volts above the open voltage at charge current i: fitted to the 5 A and 25 A curves of the P50B, scaled by C rate for the others."""
    c = i/p["ah"]; return 0.1825*min(1, c/0.5)+0.0275*c

def ua(p, h): return 1/(1/((H_OPEN if h > H_STILL and p["name"] in OPEN else H_IN)*p["ain"])+1/(h*p["aout"]))

def charge(p, c_rate, T, amb, fan, sun, to=TO, frm=FROM, dt=5.0):
    """Minutes from frm to `to` starting at pack temperature T. Returns minutes, final and highest temperature, mean current."""
    h = H_FAN if fan else H_STILL; k = ua(p, h); Ta = amb+sun*p["plan"]/(h*p["aout"])
    s, t, hot, lo, hi = frm, 0.0, T, *p["taper"]; imax = c_rate*p["ah"]
    while s < to and t < 6*3600:
        room = p["cut"]-float(np.interp(s, SOC, OCV))-(0.15 if p["cut"] > 4.3 else 0)
        i = imax
        while i > 0.02*p["ah"] and over(p, i) > room: i -= 0.01*p["ah"]
        i *= min(1, max(0, (hi-T)/(hi-lo)))
        s += 100*i*dt/3600/p["ah"]; q = p["s"]*p["rh"]*i*i
        T += (q-k*(T-Ta))*dt/p["c"]; hot = max(hot, T); t += dt
    return t/60, T, hot

def fly(p, amps, minutes, T, amb, sun):
    k = ua(p, H_FLY); Ta = amb+sun*p["plan"]/(H_FLY*p["aout"]); q = p["s"]*p["rh"]*amps*amps
    Te = Ta+q/k; return Te+(T-Te)*math.exp(-k*minutes*60/p["c"])

def duty(code, c_rate, amb, fan, sun, minutes, amps):
    """Flight and charge one after the other without rest, until the temperatures repeat. The hardest case."""
    p = PACK[code]; T = amb
    for _ in range(12):
        T0 = fly(p, amps, minutes, T, amb, sun); tc, T, hot = charge(p, c_rate, T0, amb, fan, sun)
    return dict(land=T0, min=tc, hot=max(hot, T0))

CASES = (("20 C, shade, fan", 20, True, 0), ("20 C, shade, no fan", 20, False, 0), ("35 C, shade, fan", 35, True, 0), ("35 C, shade, no fan", 35, False, 0), ("35 C, sun, fan, pearl back", 35, True, PEARL), ("35 C, sun, fan, night-blue back", 35, True, DARK), ("35 C, sun, no fan, night-blue back", 35, False, DARK))

def results(R):
    """R: the drones of calc.py. Everything the tables and fleet.json need."""
    out = {}
    for r in R:
        c = r["code"]; p = PACK[c]; fl = r["t_hover"]*(TO-FROM)/80; amps = p["c_rate"]*p["ah"]; volts = p["s"]*p["cut"]
        x = dict(p=p, fly=fl, amps=amps, volts=volts, amb=[duty(c, p["c_rate"], a, f, s, fl, r["ihov"]) for _, a, f, s in CASES])
        x["cell"] = charge(p, p["c_rate"], 25, 20, True, 0)[0]; x["full"] = charge(p, p["c_rate"], 25, 20, True, 0, to=99)[0]; x["now"] = charge(p, p["now"], 25, 20, True, 0)[0]
        x["mains"] = amps*volts/EFF+10; x["foot"] = amps/2; x["foot_w"] = R_CONTACT*(amps/2)**2; x["foot_w1"] = R_CONTACT*amps**2
        n = [int(round(k/((TO-FROM)/100), -1)) for k in p["cycles"]]; x["flights"] = n; x["hours"] = [k*fl/60 for k in n]
        out[c] = x
    return out

def mins(d): return "does not finish" if d["min"] > 350 else f"{d['min']:.0f} min"

PACK_EUR = dict(QN020=13, QN035=22, QN060=39, QN100=128, QN210=866)       # cells and extras, from the BOM; without the work of a battery workshop
def rounds(R):
    """wear by the rounds of the invented port, spec/port-llevant.json: 24 hours a day, first model of each route, 1.5 min to climb and land"""
    J = json.load(open(os.path.join(os.path.dirname(HW), "spec", "port-llevant.json"))); by = {r["code"]: r for r in R}; T = []
    for t in J["routes"]:
        c = t["models"][0]; q = [x["pos"] for x in t["points"]]; v = by[c]["d"]["cruise"]; k = 111320.; n = 1440/t.get("everyMin", 20)
        m = sum(math.hypot((a[0]-b[0])*k, (a[1]-b[1])*k*math.cos(math.radians(39.75))) for a, b in zip(q, q[1:]+q[:1])); mins_ = (m/v+sum(x["holdS"] for x in t["points"]))/60+1.5; full = by[c]["t_cruise"]*(TO-FROM)/80
        life = [z/((TO-FROM)/100) for z in PACK[c]["cycles"]]; use = n*365*mins_/full; T.append(dict(route=t["name"], c=c, n=n, m=m, min=mins_, full=full, use=use, packs=(use/life[1], use/life[0]), eur=(use/life[1]*PACK_EUR[c], use/life[0]*PACK_EUR[c]), guess="everyMin" not in t))
    return T

def section(R):
    X = results(R); C = list(X); o = []; w = o.append
    w("## Charging on the Nest\n\nFrom 20 % to 90 %. Above 90 % the charge is slow and wears the cells. **Nothing is measured.** The heat figures can be wrong by 30 % or more: a thermometer in the first pack decides.\n")
    w("| | "+" | ".join(X[c]["p"]["name"] for c in C)+" |\n|---|"+"---|"*len(C))
    def row(t, f): w(f"| {t} | "+" | ".join(f(X[c]) for c in C)+" |")
    row("Charge chosen", lambda x: f"{x['p']['c_rate']:.2g}C, **{x['amps']:.3g} A**"); row("First design", lambda x: f"{x['p']['now']*x['p']['ah']:.2g} A"); row("Voltage limit", lambda x: f"{x['volts']:.4g} V")
    row("20 to 90 %, cells alone, first design", lambda x: f"{x['now']:.0f} min"); row("20 to 90 %, cells alone", lambda x: f"{x['cell']:.0f} min"); row("20 to 99 %, cells alone", lambda x: f"{x['full']:.0f} min")
    row("Hover from 90 to 20 %", lambda x: f"{int(x['fly'])} min")
    w("\nThe cells are not the limit: heat is. A pack comes back warm from the flight and must cool while it charges. Below, flight and charge follow each other without a pause, for hours. In brackets, the highest temperature of the pack.\n")
    w("| Place | "+" | ".join(X[c]["p"]["name"] for c in C)+" |\n|---|"+"---|"*len(C))
    for k, q in enumerate(CASES): w(f"| {q[0]} | "+" | ".join(f"{mins(X[c]['amb'][k])} ({X[c]['amb'][k]['hot']:.0f} C)" for c in C)+" |")
    w("\n**Honest reading**\n")
    P, Q = X["QN100"], X["QN210"]
    for t in [f"In mild weather and shade the Plus needs about **{P['amb'][0]['min']:.0f} min** and the Pro **{Q['amb'][0]['min']:.0f} min**. In summer at 35 C, in shade, {P['amb'][2]['min']:.0f} and {Q['amb'][2]['min']:.0f} min, if they fly without a pause.",
              "A stronger charger does not help in summer. It only adds heat.", "**In full sun a night-blue drone hardly charges.** A light back solves most of it: Nano, Micro, Mini and Plus have one, and the Pro can be printed in light. A fixed roof is not safe, see [the Nest](nest/README.md).",
              "The Plus stays at 10 A because of the charger in the Nest: its seller advises half of its 20 A for long use. Its charge board is made for 13.5 A, which would save 15 min.",
              "Plus and Pro run their own two fans while they charge.",
              "Any temperature over 60 C in the table means that the drone lands already too hot, before charging. The Mini and the Plus need a rest or a shorter flight on such a day.",
              "The charge current falls from full at 50 C to zero at 60 C (P50B), and from 40 to 45 C for the other packs. The maker of the P50B stops at 70 C."]: w("- "+t)
    w("\n### Contacts and mains\n\n| | "+" | ".join(X[c]["p"]["name"] for c in C)+" |\n|---|"+"---|"*len(C))
    row("Current in each foot, two feet on each side", lambda x: f"{x['foot']:.2g} A"); row("Current if one foot fails", lambda x: f"{x['amps']:.3g} A"); row("Heat in a foot, 20 mohm", lambda x: f"{x['foot_w']:.2f} W ({x['foot_w1']:.2f} W if the other one fails)")
    row("Mains power while charging", lambda x: f"{x['mains']:.0f} W"); row("Nest", lambda x: x["p"]["nest"])
    w("\nEach contact is rated for the whole current. The controller measures each one and stops when the two feet of a side differ by more than a half, or at 60 C.\n\nIf somebody puts the Nest inside a closed cabinet, the air must take the heat out: about **3 m3/h for each watt, for one degree**. For 5 C more than outside, a Plus with its charger losses needs "+f"{2.98*(P['mains']*(1-EFF)+16)/5:.0f} m3/h and a Pro {2.98*(Q['mains']*(1-EFF)+25)/5:.0f} m3/h.\n")
    w("### How long the batteries last\n\n| | "+" | ".join(X[c]["p"]["name"] for c in C)+" |\n|---|"+"---|"*len(C))
    row("Full cycles until 80 %", lambda x: f"{x['p']['cycles'][0]} to {x['p']['cycles'][1]}"); row("Flights of 90 to 20 %", lambda x: f"{x['flights'][0]} to {x['flights'][1]}"); row("Hours of flight", lambda x: f"{x['hours'][0]:.0f} to {x['hours'][1]:.0f} h")
    a = P["fly"]+P["amb"][0]["min"]; w(f"\nThe P50B sheet shows about 90 % left after 500 cycles at 1C and nearly the same at 3C, with a gentle discharge, and 80 to 84 % with a hard one. The line is drawn on by us. A Plus that flies day and night makes about {1440/a:.0f} flights a day: its battery is worn in **{P['flights'][0]/(1440/a):.0f} to {P['flights'][1]/(1440/a):.0f} days**. The figures of the other packs are guesses or the seller's words.\n")
    T = rounds(R); w("**A year of rounds, not of flight without end.** The routes of the invented port in `spec/port-llevant.json`, 24 hours a day, each flown by the first drone of its list. A round uses only a part of the battery, and wear is counted by that part (ASSUMED).\n\n| Round | Drone | Rounds a day | One round | Of a flight 90 to 20 % | Batteries worn in a year | Cost in a year |\n|---|---|---|---|---|---|---|")
    for t in T: w(f"| {t['route']}{' (every 20 min: our guess)' if t['guess'] else ''} | {PACK[t['c']]['name']} | {t['n']:.0f} | {t['m']/1000:.1f} km, {t['min']:.1f} min | {100*t['min']/t['full']:.0f} % | {t['packs'][0]:.1f} to {t['packs'][1]:.1f} | {t['eur'][0]:.0f} to {t['eur'][1]:.0f} EUR |")
    w(f"| **All** | | | | | | **{sum(t['eur'][0] for t in T):.0f} to {sum(t['eur'][1] for t in T):.0f} EUR** |\n\nPrices of cells at one unit, without the work of welding a pack and without alarms. A round over 100 % needs a stop to charge or a second drone. Age wears a battery too: change it after three years at most (our guess).\n")
    w("The balancer of the charge board works only at 4.20 V in each cell. A drone that always stops at 90 % is never balanced: charge it to 100 % once a day, at a quiet hour.\n")
    w("Sources and assumptions:\n"); [w(f"- {X[c]['p']['name']}: {X[c]['p']['src']}.") for c in C]
    w(f"- Heat resistance of each pack, surfaces and heat transfer ({H_IN:.0f}, {H_OPEN:.0f}, {H_STILL:.0f}, {H_FAN:.0f} and {H_FLY:.0f} W/m2K) are ASSUMED, in `calc/charge.py`. Mains to battery: {EFF*100:.0f} % (ASSUMED).\n")
    return "\n".join(o), X

def fleet(x):
    return dict(nest=x["p"]["nest"], charge_a=round(x["amps"], 2), charge_min_20_90=round(x["amb"][0]["min"]), charge_min_20_90_hot=round(x["amb"][2]["min"]), charge_min_20_99=round(x["full"]), flight_min_90_20=int(x["fly"]), nest_mains_w=int(round(x["mains"], -1)), battery_flights=x["flights"])

if __name__ == "__main__":
    import calc
    t, X = section([calc.drone(c) for c in PACK]); print(t); [print(c, fleet(X[c])) for c in X]
