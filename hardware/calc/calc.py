"""All sizing numbers of the Oroneta hardware, from the CAD models and the bills of materials.

  python hardware/calc/calc.py            prints the tables, writes hardware/CALCULATIONS.md
  python hardware/calc/calc.py --fleet    also writes the calculated values to spec/fleet.json

Nothing here is measured on an Oroneta aircraft. MAKER marks a figure from a data sheet, ASSUMED an engineering guess.
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beam

HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RHO, G = 1.225, 9.81                       # sea level, 15 C
RESERVE = 0.20
BENCH = {"formula": 1.20, "table": 1.05}   # the cautious step, see "Method": hover power of the formula x 1.20, of a maker's table x 1.05
AGE = 0.95                                 # ASSUMED usable share of the rated energy

# Pro: thrust (g) and electric power (W) of one MN6007 II KV160 with P21x6.3 at 12S. MAKER table
PRO = np.array([[1444, 126], [1760, 161], [2006, 199], [2125, 215], [2249, 233], [2355, 251], [2488, 270], [2624, 293], [2762, 314], [3030, 362], [4118, 569], [5838, 978]], float)

# wh: battery energy. tmax: static thrust of one motor, g, with the source. fm: figure of merit, eta: motor and ESC.
# k: factor on disc area for ducts. cda: drag area m2 ASSUMED from the CAD frontal area. ma: prop turns at 100 g used only for rpm via ct.
FIG = json.load(open(os.path.join(HW, "qn060", "figures.json")))     # drag area and wash of the QN060, from qn060/figures.py
FIGN = json.load(open(os.path.join(HW, "qn020", "figures.json")))    # the same of the QN020
FIGM = json.load(open(os.path.join(HW, "qn035", "figures.json")))    # the same of the QN035
FIGQ = json.load(open(os.path.join(HW, "qn100", "figures.json")))    # the same of the QN100
FIGP = json.load(open(os.path.join(HW, "qn210", "figures.json")))    # drag area and electronics of the QN210, from qn210/figures.py
DR = {
 "QN020": dict(name="Nano", dir="qn020", n_in=2.0, blades=5, wh=9.69, tmax=190, tsrc="MAKER 230 g with a 2.2 in propeller at 12 V, cut to 190 g for the smaller propeller (ASSUMED)", fm=0.50, eta=0.65, duct=FIGN["wash_factor"], avi=FIGN["avionics_w"], cda=FIGN["cda_cm2"]/1e4, ct=0.20, cruise=3, vmax=8, para=False),
 "QN035": dict(name="Micro", dir="qn035", n_in=3.5, blades=3, wh=12.9, tmax=320, tsrc="MAKER 350 g at 16.7 V, cut to 320 g for a loaded battery (ASSUMED)", fm=0.55, eta=0.72, duct=1.0, avi=FIGM["avionics_w"], cda=FIGM["cda_cm2"]/1e4, ct=0.14, cruise=9, vmax=18, para=False),
 "QN060": dict(name="Mini", dir="qn060", n_in=6.0, blades=3, wh=108.0, tmax=1300, tsrc="bench tests of similar 2207 motors, about 1350 g, cut to 1300 g (ASSUMED)", fm=0.583, eta=0.75, duct=FIG["wash_factor"], avi=15.0, cda=FIG["cda_cm2"]/1e4, ct=0.13, cruise=12, vmax=25, para=False),
 "QN100": dict(name="Plus", dir="qn100", n_in=10.0, blades=3, wh=324.0, tmax=2900, tsrc="MAKER 3.3 kg class at full 6S, cut to 2900 g (ASSUMED)", fm=0.62, eta=0.80, duct=1.0, avi=FIGQ["avionics_w"], cda=FIGQ["cda_cm2"]/1e4, ct=0.14, cruise=12, vmax=20, para=False),
 "QN210": dict(name="Pro", dir="qn210", n_in=21.0, blades=2, wh=976.8, tmax=5838, tsrc="MAKER table at 12S", fm=None, eta=None, duct=1.0, avi=FIGP["avionics_w"], cda=FIGP["cda_cm2"]/1e4, ct=0.10, cruise=14, vmax=20, para=True),
}
# battery: continuous current (A) and voltage under load (V). Cells: 60 A for the P50B (MAKER); packs: a cautious share of the printed C rate (ASSUMED); the Pro: its shop page
BATT = {"QN020": (42, 10.6), "QN035": (42, 14.2), "QN060": (60, 20.4), "QN100": (150, 20.8), "QN210": (90, 42.0)}
STEADY = {"QN210": 60}      # A without end. SHOP page of the Tattu 6S 22 Ah 10C: 60 A, and 90 A for 15 s
# arms: E (Pa), I (m4), c (m), free length (m), mass at the tip (kg), mass per metre (kg/m), strength allowed (Pa)
def tube_I(D, d): return math.pi*(D**4-d**4)/64
def rect_I(b, h): return b*h**3/12
def t_beam(b1, h1, b2, h2):
    """plate b1 x h1 on top of a rib b2 x h2: I and largest distance to the edge"""
    a1, a2 = b1*h1, b2*h2; y = (a1*(h2+h1/2)+a2*h2/2)/(a1+a2)
    return b1*h1**3/12+a1*(h2+h1/2-y)**2+b2*h2**3/12+a2*(y-h2/2)**2, max(y, h1+h2-y)
mm = 1e-3
ARM = {
 "QN035": dict(E=60e9, s=600e6, L=64*mm, mat="carbon tube 8x6 mm, counted with a common one of 60 GPa", geo=(tube_I(8*mm, 6*mm), 4*mm), mpl=0.055, tip=0.0150),
 "QN060": dict(E=50e9, s=350e6, L=96*mm, mat="woven carbon plate 4 mm standing on edge, 13.5 mm high at the root, E 50 GPa", geo=(rect_I(4*mm, 13.5*mm), 6.75*mm), mpl=0.12, tip=0.045),
 "QN100": dict(E=50e9, s=350e6, L=133*mm, mat="carbon blades standing on edge: one of 5 mm in front, two of 4 mm behind, E 50 GPa", geo=(rect_I(5*mm, 17*mm), 8.5*mm), mpl=0.15, tip=0.125),
 "QN210": dict(E=60e9, s=300e6, L=310*mm, mat="tube 30x27 in one piece, E 60 GPa", geo=(tube_I(30*mm, 27*mm), 15*mm), mpl=0.208, tip=0.31),
}

def induced(T, A, v):
    """Momentum theory in forward flight (Glauert): induced speed for thrust T, disc area A, speed v along the disc."""
    vh2 = T/(2*RHO*A); vi = math.sqrt(vh2)
    for _ in range(80): vi = 0.5*vi+0.5*vh2/math.sqrt(v*v+vi*vi)
    return vi

def drone(code, mass=None):
    d = DR[code]; info = json.load(open(os.path.join(HW, d["dir"], "model.json")))
    m = (mass or info["mass_total"])/1000; W = m*G; D = d["n_in"]*0.0254; A = math.pi*D*D/4
    T = W/4; r = dict(code=code, d=d, m=m, info=info)
    if d["fm"]: hov = 4*T*math.sqrt(T/(2*RHO*A))*d["duct"]/(d["fm"]*d["eta"])*BENCH["formula"]
    else: hov = 4*float(np.interp(m*1000/4, PRO[:, 0], PRO[:, 1]))*BENCH["table"]
    r["hover"] = hov; r["gw"] = m*1000/hov; r["twr_m"] = 4*d["tmax"]/(m*1000)
    amax, volt = BATT[code]; r["pmax"] = amax*volt; r["amax"] = amax
    r["twr_b"] = ((amax*volt-d["avi"])/hov)**(2/3)                   # thrust grows with power^(2/3)
    r["twr_steady"] = min(r["twr_m"], ((STEADY.get(code, amax)*volt-d["avi"])/hov)**(2/3))
    r["twr"] = min(r["twr_m"], r["twr_b"]); r["ihov"] = (hov+d["avi"])/(volt*1.05)
    E = d["wh"]*AGE*(1-RESERVE)*60
    r["t_hover"] = E/(hov+d["avi"])
    # cruise: induced power falls, blade profile power grows a little, body drag is added
    vh = math.sqrt(T/(2*RHO*A)); base = hov
    eta_tot = (4*T*vh)/base                  # total efficiency at hover, kept for the other terms
    def pw(v):
        drag = 0.5*RHO*v*v*d["cda"]; Tt = math.hypot(W, drag); vi = induced(Tt/4, A, v)
        ideal_share = 0.70                    # ASSUMED share of the hover shaft power that is induced; the rest is blade drag
        tip = 1+3*(v/r["tip"])**2
        return base*(ideal_share*(Tt*vi)/(W*vh)+(1-ideal_share)*tip)+drag*v/max(eta_tot, .3)*0.9
    r["rpm"] = 60*math.sqrt(T/(RHO*d["ct"]*D**4)); r["tip"] = math.pi*D*r["rpm"]/60
    r["amps"] = lambda v, climb=0.: (pw(v)+W*climb/max(eta_tot, .3)+d["avi"])/volt       # battery current at air speed v and climb, m/s
    r["cruise"] = pw(d["cruise"])+d["avi"]; r["t_cruise"] = E/r["cruise"]; r["range"] = r["t_cruise"]*60*d["cruise"]/1000
    # speed the aircraft can hold with 75 % of the maximum thrust and at most 35 degrees of tilt
    Tav = 0.75*r["twr"]*W; tilt = min(math.radians(35), math.acos(min(1, W/Tav)) if Tav > W else 0)
    r["tilt"] = math.degrees(tilt); r["vhold"] = math.sqrt(2*W*math.tan(tilt)/(RHO*d["cda"]))
    r["wind"] = 0.5*min(r["vhold"], 1e9)       # half of it: the rest is for gusts and for getting home
    if code in ARM:
        a = ARM[code]; I, c = a["geo"]; F = d["tmax"]/1000*G; M = F*a["L"]
        r["sig"] = M*c/I/1e6; r["sf"] = a["s"]/1e6/r["sig"]; r["defl"] = F*a["L"]**3/(3*a["E"]*I)*1000
        r["f1"] = math.sqrt(3*a["E"]*I/(a["L"]**3*(a["tip"]+0.236*a["mpl"]*a["L"])))/(2*math.pi)
        if code == "QN060": r["f1"] = beam.first(*beam.MINI)
        if code == "QN035": r["f1"] = FIGM["arm"]["common_60_gpa_hz"]
        if code == "QN100": r["f1"] = min(FIGQ["arm"]["front_hz"], FIGQ["arm"]["rear_hz"])
        if code == "QN210": r["f1"] = FIGP["arm"]["first_hz"]
        r["fp"] = r["rpm"]/60; r["fb"] = r["fp"]*d["blades"]; r["fmax"] = r["fp"]*math.sqrt(r["twr"])
    return r

def mast(v_kmh=150.0):
    v = v_kmh/3.6; q = 0.5*RHO*v*v; H = 5.0; D = 0.0761; t = 0.005
    items = [("mast", 1.2, D*H, H/2), ("equipment box and shield", 1.4, 0.30*0.40, 1.65), ("head shells, side view", 1.0, 0.57*0.105, H+.02),
             ("camera and lamp", 1.1, 0.0076+0.0025, H-.07), ("two 868 MHz antennas", 1.2, 2*0.020*0.30, H+.17), ("two 2.4 GHz antennas", 1.2, 2*0.014*0.18, H-.09), ("cap, plate edge and cables", 1.3, 0.02+0.008+0.022*3.2*.5, 3.9)]
    F = [(n, c, A, z, q*c*A) for n, c, A, z in items]
    M = sum(f[4]*f[3] for f in F); S = sum(f[4] for f in F); I = tube_I(D, D-2*t); Wel = I/(D/2)
    sig = M/Wel/1e6; E = 210e9
    defl = sum(f[4]*min(f[3], H)**2*(3*H-min(f[3], H))/(6*E*I) for f in F)
    head = 6.4+0.0; mpl = 8.77; fn = math.sqrt(3*E*I/(H**3*(head+0.236*mpl*H)))/(2*math.pi)
    vcr = fn*D/0.2                             # vortex shedding, Strouhal 0.2
    lever = 0.21*0.9; bolt = 1.5*M/(2*lever)/1000
    # square concrete block of side b and depth 0.8 m: overturning about its edge, factor 1.5, ground ignored
    b = 0.5
    while 2400*G*b*b*0.8*b/2+700*b/2 < 1.5*(M+S*0.8): b += 0.05
    return dict(q=q, F=F, S=S, M=M, sig=sig, util=1.5*sig/235, defl=defl*1000, fn=fn, vcr=vcr, bolt=bolt, block=b)

def centinela_power():
    L = [("NVIDIA Jetson Orin Nano 8 GB with its carrier", 18.0), ("ARIS Classic with two radios", 0.8), ("360 camera", 7.0), ("video module", 6.0), ("PoE switch, UPS, converter, losses", 9.0)]
    p = sum(x[1] for x in L); return L, p, 256*0.85/p, 256*0.85/(p+10)

def link(f_mhz, eirp_dbm, grx, sens, h1, h2, extra):
    """Two-ray ground range for a fade margin (extra), free space until the break point. Returns km."""
    pl = eirp_dbm+grx-sens-extra; lam = 299.792/f_mhz; dfs = 10**(pl/20)*lam/(4*math.pi); brk = 4*math.pi*h1*h2/lam
    return (dfs if dfs < brk else math.sqrt(10**(pl/20)*h1*h2))/1000

def main():
    R = [drone(c) for c in DR]; M = mast(); PL, PW, H1, H2 = centinela_power()
    fleet_path = os.path.join(os.path.dirname(HW), "spec", "fleet.json"); fl = json.load(open(fleet_path)); FM = {x["code"]: x for x in fl["models"]}
    tgt = {"QN020": (160, 6, 3), "QN035": (245, 15, 7), "QN060": (780, 30, 10), "QN100": (2300, 32, 12), "QN210": (9500, 45, 14)}   # first targets
    o = []; w = o.append
    w("# Calculations\n\n**Everything here is calculated. No Oroneta aircraft has been built or flown.** This file is written by `calc/calc.py`; do not edit it by hand.\n")
    w("Masses come from the CAD volumes and the bills of materials. Motor data marked *maker* come from data sheets. The rest are assumptions, listed at the end.\n\n## Drones\n")
    w("| | " + " | ".join(f"{r['d']['name']} {r['code']}" for r in R)+" |\n|---|"+"---|"*len(R))
    def row(t, f): w(f"| {t} | "+" | ".join(f(r) for r in R)+" |")
    row("Take-off mass", lambda r: f"**{r['m']*1000:.0f} g**"); row("First target", lambda r: f"{tgt[r['code']][0]} g")
    row("Battery", lambda r: f"{r['d']['wh']:.0f} Wh"); row("Thrust to weight", lambda r: f"{r['twr']:.1f}"+(f" for 15 s, {r['twr_steady']:.1f} steady" if r["code"] in STEADY else ""))
    row("Limited by", lambda r: "battery" if r["twr_b"] < r["twr_m"] else "motors"); row("Battery current in hover", lambda r: f"{r['ihov']:.0f} A"); row("Battery current limit", lambda r: f"{r['amax']} A"+(f" for 15 s, {STEADY[r['code']]} A steady" if r["code"] in STEADY else "")); row("Hover power, motors", lambda r: f"{r['hover']:.0f} W"); row("Hover efficiency", lambda r: f"{r['gw']:.1f} g/W"); row("Electronics", lambda r: f"{r['d']['avi']:.0f} W")
    row("Hover time, 20 % kept", lambda r: f"**{int(r['t_hover'])} min**"); row("Cruise time, 20 % kept", lambda r: f"{int(r['t_cruise'])} min at {r['d']['cruise']} m/s"); row("First target", lambda r: f"{tgt[r['code']][1]} min")
    row("Distance in cruise, still air", lambda r: f"{r['range']:.1f} km"); row("Steady speed it can hold", lambda r: f"{r['vhold']:.0f} m/s"); row("Wind limit proposed", lambda r: f"{min(r['wind'], WMAX[r['code']]):.0f} m/s")
    row("Propeller speed at hover", lambda r: f"{r['rpm']:.0f} rpm"); row("Centre of gravity from the centre", lambda r: f"{r['info']['cg'][0]:+.0f} mm in x"); row("Gap between propeller tips", lambda r: f"{r['info'].get('prop_gap', 0):.0f} mm")
    row("Parts cost, one unit", lambda r: f"{r['info']['cost_eur']} EUR")
    w("\n**Honest reading**\n"); [w("- "+x) for x in notes(R, tgt)]
    import charge; text, X = charge.section(R); w("\n"+text)
    w("\n## Arms\n\nOne motor at full thrust, arm fixed at the body. Safety factor against the allowed stress of the material.\n\n| | Material | Stress | Safety factor | Tip moves | First bending mode | Propeller turns at hover | Blades pass at hover |\n|---|---|---|---|---|---|---|---|")
    for r in R:
        if "sig" in r: w(f"| {r['d']['name']} | {ARM[r['code']]['mat']} | {r['sig']:.0f} MPa | {r['sf']:.1f} | {r['defl']:.1f} mm | {r['f1']:.0f} Hz | {r['fp']:.0f} Hz (up to {r['fmax']:.0f}) | {r['fb']:.0f} Hz |")
    w("\nThe Nano has no free arm: each ring is glued to its arm and to two spokes, so they form one closed frame. "+f"An arm alone, without its ring, would have {FIGN['arm']['alone_hz']} Hz, far under the {FIGN['arm']['propeller_hover_hz']} Hz of its propeller in hover: the propeller passes that point only while it starts."+"\n"); [w("- "+x) for x in arm_notes(R)]
    w("\n## Parachute\n"); [w("- "+x) for x in chute(R)]
    w(f"\n## Centinela mast in the wind\n\nSteel tube 76.1x5.0 mm, 5 m, S235, wind of 150 km/h ({150/3.6:.1f} m/s, pressure {M['q']:.0f} Pa).\n\n| Part | Drag factor | Area | Height | Force |\n|---|---|---|---|---|")
    for n, c, A, z, f in M["F"]: w(f"| {n} | {c} | {A:.3f} m2 | {z:.2f} m | {f:.0f} N |")
    w(f"\n| Result | |\n|---|---|\n| Total force | {M['S']:.0f} N |\n| Bending moment at the base | **{M['M']:.0f} Nm** |\n| Stress in the tube | {M['sig']:.0f} MPa |\n| Use of S235 with load factor 1.5 | **{M['util']*100:.0f} %** |\n| Top moves | {M['defl']:.0f} mm |\n| First natural frequency | {M['fn']:.1f} Hz |\n| Wind speed that makes it hum (vortices) | {M['vcr']:.1f} m/s |\n| Pull on each of two anchor bolts, factored | {M['bolt']:.1f} kN |\n| Concrete block, 0.8 m deep | {M['block']:.2f} x {M['block']:.2f} m |\n")
    w("This is a first check, not a structural project. A local engineer must sign each site: wind zone, ground, fatigue, and the wall or roof if there is no block.\n")
    w("## Centinela power\n\n| Load | |\n|---|---|"); [w(f"| {n} | {p:.1f} W |") for n, p in PL]
    w(f"| **Total without the lamp** | **{PW:.0f} W** |\n\nThe 256 Wh battery keeps the tower alive about **{H1:.0f} h** without the lamp, or {H2:.0f} h with it (10 W). The figure is calculated at 20 C.\n")
    w("## Coverage of one tower\n"); [w("- "+x) for x in cover()]
    w("\n## Method\n")
    [w("- "+x) for x in ["Hover power: momentum theory, P = T * sqrt(T / (2 * rho * A)) / (figure of merit * motor and ESC efficiency). For the Pro, the maker's thrust table instead.",
      "Cautious step, the same rule for every model: the formula's hover power is multiplied by 1.20, because two makers' tables of similar motors (EMAX ECOIII 2207 with a 5 inch propeller, 3.84 g/W at 350 g; EMAX 2807 with 7 inch, 5.07 g/W at 340 g) give 10 to 20 % less thrust for each watt than the formula. The Pro uses its own motor's table, so only 1.05 is added, for parts under the propellers (ASSUMED). A thrust stand will replace both.",
      "Usable energy: rated energy x 0.95 x 0.80. The last 20 % is never planned.", "Cruise: induced power after Glauert, 30 % of the hover shaft power taken as blade drag, body drag added. Expect errors of 20 %.",
      "Speed it can hold: tilt of at most 35 degrees and 75 % of the maximum thrust. Proposed wind limit: half of it, and never more than the ceiling in the script.", "Thrust to weight: the smaller of two limits, what the motors can give and what the battery can feed (current limit x voltage under load, thrust grows with power to the 2/3). Set the same current limit in the autopilot.", "Air at sea level and 15 C. Cold batteries, heat, height and rain make every time shorter.",
      "Arm mode: cantilever with the motor at the tip. A real joint is softer, so the real value is lower. Micro, Mini, Plus and Pro: a finite element beam in `calc/beam.py`, less 10 % for the joint."]]
    w("\n### Assumptions per drone\n\n| | Motor thrust | Figure of merit | Motor and ESC | Drag area |\n|---|---|---|---|---|")
    for r in R: d = r["d"]; w(f"| {d['name']} | {d['tsrc']} | {d['fm'] or 'in the table'} | {d['eta'] or 'in the table'} | {d['cda']} m2 |")
    w(f"\nThe rings of the Nano count as no help at all; only what stands under its propellers is counted: {FIGN["wash_factor"]}, for {FIGN["wash_pc"]} % of the thrust lost. If the rings give the 15 % that is usual for good ducts, it hovers {FIGN["times_min"]["if the rings help by 15 %"]["hover"]} min. With 5 % more mass and no help it hovers {FIGN["times_min"]["with 5 % more mass"]["hover"]} min; 7 min hold up to {FIGN["mass_limit_7_min_g"]} g. The QN060 counts {FIG["wash_factor"]} because less of its body stands under the propellers than in its predecessor ({FIG["wash_pc"]} % of the thrust lost, not 6.3 %).\n\n## How to replace these numbers\n\n1. Weigh every part and the whole aircraft.\n2. Run one motor and propeller on a thrust stand: thrust, volts, amps, rpm.\n3. Tap each arm and read the frequency with the autopilot's accelerometer.\n4. Fly a hover until 20 % and note the time.\n5. Write the measured value beside the calculated one, and say *measured*.")
    open(os.path.join(HW, "CALCULATIONS.md"), "w").write("\n".join(o)+"\n"); print("\n".join(o))
    if "--fleet" in sys.argv:
        fl["_"] = "Single source of the range. Masses, times and wind limits are CALCULATED by hardware/calc/calc.py. Nothing is measured and nothing has flown. Speeds are design targets. charge_min_20_90: charge from 20 to 90 % in shade at 20 C with the fan on, flights without a pause; _hot: the same at 35 C. In full sun it can be much longer."
        for r in R:
            x = FM[r["code"]]
            x["mass_g"] = int(round(r["m"]*1000)); x["flight_min"] = int(r["t_hover"]); x["wind_ms"] = int(min(r["wind"], WMAX[r["code"]]))
            x["battery_wh"] = r["d"]["wh"]; x["thrust_to_weight"] = round(r["twr"], 1); x["cruise_min"] = int(r["t_cruise"]); x["cost_parts_eur"] = r["info"]["cost_eur"]; x["figures"] = "calculated"; x.update(charge.fleet(X[r["code"]]))
        json.dump(fl, open(fleet_path, "w"), indent=1, ensure_ascii=False); open(fleet_path, "a").write("\n")

WMAX = {"QN020": 3, "QN035": 8, "QN060": 12, "QN100": 12, "QN210": 14}      # ceiling: more is not claimed before a wind test

def notes(R, tgt):
    out = []
    for r in R:
        c = r["code"]; m0, t0, w0 = tgt[c]; m = r["m"]*1000; t = r["t_hover"]
        s = f"**{r['d']['name']}**: {m:.0f} g against a first target of {m0} g, {int(t)} min of hover against {t0} min."
        s += " Heavier than the target: the target changes." if m > m0*1.01 else " Mass is inside the target."
        s += " Shorter than the target: the target changes." if int(t) < t0 else " Time is inside the target."
        if c == "QN035": s += f" It stays under 250 g with a margin of {250-m:.0f} g. Weigh the first one before saying so in public."
        if c == "QN060": s += " The mass is the price of a 108 Wh battery, a thermal camera, a computer and an independent flight termination."
        out.append(s)
    return out
def arm_notes(R):
    out = []
    for r in R:
        if "f1" not in r: continue
        if r["code"] in ("QN035", "QN060", "QN100", "QN210"):
            v = beam.speeds(r["fp"], r["twr"], r["d"]["blades"])
            out.append(f"**{r['d']['name']}**: {r['f1']:.0f} Hz with every mass at its place and 10 % taken off for a soft joint. The propeller turns at {v['hover']:.0f} Hz in hover and {v['normal']:.0f} Hz at 1.5 times the weight, the most in normal flight; 15 % more is {v['need']:.0f} Hz: {'the arm is over it' if r['f1'] >= v['need'] else '**the arm is under it**'}. The blades pass at {v['blades_low']:.0f} Hz or more, over the mode. {'At full thrust, %.0f Hz, the propeller crosses the mode: only for moments. ' % v['full'] if v['full'] >= r['f1']*.98 else ''}Tap test and notch filter all the same."); continue
        lo, hi = r["fp"]*0.85, r["fmax"]*1.1
        if lo <= r["f1"] <= hi: out.append(f"**{r['d']['name']}**: the first mode ({r['f1']:.0f} Hz) falls inside the range of propeller speeds ({r['fp']:.0f} to {r['fmax']:.0f} Hz). It can shake at some throttle. Balance the propellers, use the harmonic notch filter of ArduPilot, and tap-test the arm before the first flight.")
        else: out.append(f"**{r['d']['name']}**: the first mode ({r['f1']:.0f} Hz) is outside the range of propeller speeds ({r['fp']:.0f} to {r['fmax']:.0f} Hz).")
    return out
def chute(R):
    P = R[-1]["m"]; pl = next(r["m"] for r in R if r["code"] == "QN100"); out = []
    out.append(f"**Pro**: {P:.1f} kg. The DRS-10 class is made for 5 to 10 kg, so there are {10-P:.1f} kg left. A heavier payload needs the DRS-15 (10 to 15 kg), with the same listed size and mass. The minimum height to open must come from its maker.")
    q = FIGQ["with_pod"]; out.append(f"**Plus**: {pl:.2f} kg. As standard it has none. A pod is drawn as an option, 210 g with posts and lines (target, no product chosen): {q['mass_g']} g, {q['hover']} min of hover and {q['cruise_12']} min in cruise. A canopy of about {q['canopy_m2']} m2 (Cd 1.0) brings it down at {q['descent_ms']:.0f} m/s, {q['energy_j']} J.")
    v = FIGQ["free_fall_ms"]; out.append(f"Without one, a Plus with its motors cut falls at up to about {v} m/s ({.5*pl*v*v:.0f} J). So the standard version flies over ground and water without people below, and Halt only ends the flight. A parachute is needed before any flight over people.")
    return out
def cover():
    a = link(869.525, 22, 0, -123, 5.2, 40, 20); b = link(868.3, 16, 0, -104, 5.2, 40, 20)
    return [f"Backbone, LoRa SF7, 20 dBm and a 3 dBi antenna, drone at 40 m: about {min(a, 20):.0f} km in clear view with 20 dB of margin. Receiver sensitivity of -123 dBm at 125 kHz is the chip maker's.", f"Flock, FSK 50 kbit/s, 25 mW ERP: about {min(b, 20):.1f} km in the same conditions, with an assumed sensitivity of -104 dBm.", "Cranes, containers and ships shorten both a lot. Only a walk around the site with two radios gives the real figure."]

if __name__ == "__main__": main()
