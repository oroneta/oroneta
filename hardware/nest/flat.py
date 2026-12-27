"""Nest S and M with a flat deck: landing and charging pad for Nano, Micro and Mini (S) and Plus (M).
Usage: python nest/model.py S|M [draft|check|all]
Twelve or thirteen contact strips run from nose to tail. The feet may touch any of them: the controller finds which ones and makes each +, - or off.
The drone does not need to be centred, so the wind may move it. Nothing moves. Deck top is z = 0, nose of the drone towards +X (or -X)."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from oro import *
SIZE = os.environ.get("NEST", "S"); BIG = SIZE == "M"
FX, FY, N, PITCH, SL, T = (105.1, 130.0, 13, 50.0, 600.0, 5.0) if BIG else (50.0, 62.0, 12, 40.0, 480.0, 4.0); GAP, ST, ML = 3.0, .8, 38.0       # widest feet; strips: number, pitch, length; deck thickness; gap, strip thickness, plain edge
DRONES = {"qn100/web/QN100": (6.2, FX, FY)} if BIG else {"qn020/web/QN020": (2.2, 29.9, 68.5), "qn035/web/QN035": (2.7, FX, FY), "qn060/web/QN060": (4.2, FX, FY)}      # dome and feet of each drone
W = N*PITCH-GAP; LX, LY = SL+2*ML, W+2*ML; CATCH, YAW, RH = 160.0, 15.0, 7.0
YS = [(i-(N-1)/2)*PITCH for i in range(N)]; GY = [y+PITCH/2 for y in YS[:-1]]; IR = [(60, 40), (60, -40), (-60, 40), (-60, -40), (110, 0)]
A = Assembly("NEST-"+SIZE, "landing and charging pad", "nest/"+SIZE.lower()); boxc = lambda x, y, z, a, b, c: Location((x, y, z)) * Box(a, b, c, align=(Align.CENTER, Align.CENTER, Align.MIN)); est = ("generic", "estimate")
A.buy("strip", f"Contact strip {PITCH-GAP:.0f}x0.8 mm, {SL+2*13.2:.0f} mm flat length with the two ends that are folded, brass CW508L, 5 um nickel and 0.5 um hard gold, holes and folds as in the drawing", N, round((SL+26.4)*(PITCH-GAP)*ST*8.4e-3), 13 if BIG else 9, "generic", f"mass from volume; price is an estimate for {N}", origin="to choose")
A.buy("switches", "Strip switch board: 13 half bridges of 40 V, scan of the foot resistor, voltage of each strip, temperature, fan and beacon", 1, 60, 75, "hardware/INTERFACES.md (own design)", "parts 66 USD at LCSC in December 2026, board and assembly estimated; drawn, never built", origin="made by us")
A.buy("controller", "Nest controller: ESP32-S3, all strips off by default, Ethernet", 1, 60, 45, "hardware/INTERFACES.md (own design)", "target, board not designed", origin="made by us")
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm, in the controller box", 1, 5, 25, "hardware/pluma (own design)", "target", origin="made by us"); A.buy("ant868", "868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck", 1, 40, 12, "generic", "estimate")
A.buy("video", "Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm. First version: 2.4 GHz Wi-Fi access point limited to 100 mW EIRP. The same as in the Centinela", 1, 300, 90, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("antvideo", "2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck", 1, 90, 18, "generic", "estimate; lower the module power so that EIRP stays at 100 mW"); A.buy("coax", "Coaxial cable, low loss, 3 m, N and SMA, outdoor", 1, 220, 16, *est)
A.buy("net", "Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C", 1, 150, 55, *est)
A.buy("beacon", "Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series", 5, 1.5, 4, "generic", "estimate; eye safety by EN 62471 to check", origin="to choose")
A.buy("charger", f"CC/CV charger module, 25.2 V, {15 if BIG else 8} A, current set per drone by the controller, with an on/off input", 1, 260 if BIG else 150, 80 if BIG else 45, *est); A.buy("supply", f"DC supply 28 V {600 if BIG else 320} W, outdoor, with ventilation or on a heat sink", 1, 2500 if BIG else 1500, 170 if BIG else 95, "generic", "estimate; sits on the ground, away from the pad")
A.buy("fan", "Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots", 1, 110, 16, *est); A.buy("lights", "Green and amber status light strip, 12 V, IP67", 2, 15, 6, *est)
A.buy("frame", "Aluminium profile 20x20 mm with corner brackets and levelling feet", 1, 1240 if BIG else 980, 32 if BIG else 28, *est); A.buy("wiring", f"Cable, glands, connectors, {2*N} ring terminals", 1, 280 if BIG else 180, 18 if BIG else 12, *est); A.buy("seal", "EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips", 1, 40, 8, *est)
# --- deck
XT = SL/2; tabs = [(s*(XT-.4), y) for s in (1, -1) for y in YS]; slots = [(x, y, 34.0) for y in GY for x in range(-int(XT-40), int(XT-40)+1, 40) if all(abs(y-b) > 1 or abs(x-a) > 24 for a, b in IR)]
FB = [(sx*(LX/2-14), sy*(LY/2-14)) for sx in (1, -1) for sy in (1, -1)]+[(0, sy*(LY/2-14)) for sy in (1, -1)]; BS = [(s*(XT-8), y+PITCH/2) for s in (1, -1) for y in ([YS[0], YS[3], YS[5], YS[6], YS[8], YS[11]] if BIG else [YS[0], YS[3], YS[7], YS[10]])]
deck = Sketch()+RectangleRounded(LX, LY, 8)-[Location(q)*Rectangle(2.4, PITCH-7) for q in tabs]-[Location((x, y))*Rectangle(l, GAP) for x, y, l in slots]-[Location(q)*Circle(5.2) for q in IR]-[Location(q)*Circle(2.7) for q in FB]-[Location(q)*Circle(1.7) for q in BS]; deck = Sketch()+deck
A.add("deck", extrude(deck.moved(Location((0, 0, -T))), T, dir=(0, 0, 1)), "back", "cut", mass=sum(f.area for f in deck.faces())*T/1000*1.40, note=f"HPL or glass laminate {T:.0f} mm, UV stable, not metal: the drone antennas stand above it"); A.dxf(f"deck_{T:.0f}mm", deck)
# --- strips: flat, both ends folded down through the deck and screwed to an insulating bar under it
for i, y in enumerate(YS):
    s = boxc(0, y, .02, SL, PITCH-GAP, ST)
    for q in (1, -1): s = s+boxc(q*(XT-ST/2), y, -T-10, ST, PITCH-8, T+10.05)-Location((q*XT, y, -T-6), (0, 90, 0))*Cylinder(1.7, 6)
    A.unit("strip", f"strip_{i+1}", s-[cyl(a, b, -2, 3, 5.4) for a, b in IR], "gold", group="strips")
dv = Sketch()+Rectangle(SL+2*13.2, PITCH-GAP)-[Location((s*(XT+7), y))*Rectangle(12.6, 2.6) for s in (1, -1) for y in (PITCH/2-2.7, 2.7-PITCH/2)]-[Location((s*(XT+9.4), 0))*Circle(1.7) for s in (1, -1)]; A.dxf("strip_flat_0p8mm", Sketch()+dv)
for q in (1, -1):
    b = boxc(q*(XT-ST-6.2), 0, -T-14, 12, W, 13.95)-[cyl(x, y, -40, 0, 1.6) for x, y in BS if x*q > 0]-[Location((q*(XT-4), y, -T-6), (0, 90, 0))*Cylinder(1.6, 13) for y in YS]
    for k, (c, w, pn) in enumerate([(75+(W/2-75)/2, W/2-75, "terminal_bar"), (0, 150, "terminal_bar_mid"), (-75-(W/2-75)/2, W/2-75, "terminal_bar")] if BIG else [(W/4, W/2, "terminal_bar"), (-W/4, W/2, "terminal_bar")]):
        A.add(f"terminal_bar_{'front' if q > 0 else 'rear'}_{k+1}", b & boxc(0, c, -40, 2*LX, w-.3, 60), "petg", "printed", pn=pn, note="PETG, solid: holds and insulates the ends of the strips")
    for j, y in enumerate(YS): A.add(f"strip_screw_{q}_{j}", Location((q*(XT-4.4), y, -T-6), (0, 90, 0))*Cylinder(1.45, 8.6)+Location((q*(XT+1.0), y, -T-6), (0, 90, 0))*Cylinder(2.7, 1.9), "steel", "fastener")
for j, (x, y) in enumerate(BS): A.add(f"bar_screw_{j}", cyl(x, y, -T-12, -.05, 1.45), "steel", "fastener")
# --- rim, 7 mm high: a drone that the wind pushes stops there. The body passes over it. Water leaves through the joints
rail = lambda x, y, a, b: boxc(x, y, .03, a, b, RH)-[cyl(p, q, -1, 20, 5.4) for p, q in FB]
def run(h, g, n=3 if BIG else 2):
    """a row of n equal pieces from -h to h with a gap g: length, centres"""
    l = (2*h-(n-1)*g)/n; return l, [-h+l/2+i*(l+g) for i in range(n)]
for k in (1, -1):
    for key, (l, C), at in (("rim_side", run(LX/2-20.2, 7.6), lambda c, l: rail(c, k*(LY/2-7.5), l, 9)), ("rim_end", run(LY/2-18, 7), lambda c, l: rail(k*(LX/2-7.5), c, 9, l))):
        for i, c in enumerate(C): A.add(f"{key}_{k}_{i+1}", at(c, l), "throat", "printed", pn=key+("_mid" if key == "rim_side" and abs(c) < 1 else ""), fill=.45, note="ASA or PETG, 4 walls, 30 % infill; tape 3M VHB and silicone")
for s in (1, -1): A.unit("lights", f"status_light_{s}", boxc(-XT-14, s*120, .05, 8, 200, 4), "light_green")
A.add("logo_inlay", [f for f in logo_prism(20, .05, .8, cx=XT+13, cy=0)], "logo", "printed", note="ASA white, glued; or white paint")
for j, (x, y) in enumerate(IR): A.unit("beacon", f"beacon_{j+1}", cyl(x, y, -T-2.6, -T-.05, 6.4)+cyl(x, y, -T-.05, -.3, 4.9), "lens", group="beacon")
# --- air box: frame around, plate below, fan in the middle
Z0 = -T-.1; ox, oy = LX/2-4, LY/2-4; prof = [boxc(0, s*(oy-10), Z0-20, 2*ox, 20, 20) for s in (1, -1)]+[boxc(s*(ox-10), 0, Z0-20, 20, 2*oy-40.2, 20) for s in (1, -1)]
A.unit("frame", "frame", [p-[cyl(x, y, -60, 0, 2.6) for x, y in FB] for p in prof], "aluminium", group="frame"); ZB = Z0-23.2
bot = Sketch()+Rectangle(2*ox, 2*oy)-Location((30, 0))*Circle(43)-[Location((30+a*41.25, b*41.25))*Circle(2.2) for a in (1, -1) for b in (1, -1)]-[Location(q)*Circle(2.7) for q in FB]-Location((-150, 0))*Circle(12)-[Location((-LX/2+34, y))*Circle(4) for y in ((-280, -140, 0, 140, 280) if BIG else (-200, -100, 0, 100, 200))]; bot = Sketch()+bot
A.add("base_plate", extrude(bot.moved(Location((0, 0, Z0-23.1))), 3, dir=(0, 0, 1)), "back", "cut", mass=sum(f.area for f in bot.faces())*3.8e-3, note="aluminium composite panel 3 mm: closes the air box; five drain holes at the tail"); A.dxf("base_plate_3mm", bot)
A.unit("fan", "fan", boxc(30, 0, ZB-25, 92, 92, 24.9)-cyl(30, 0, ZB-40, 0, 43)-[cyl(30+a*41.25, b*41.25, ZB-40, 0, 2.2) for a in (1, -1) for b in (1, -1)]+cyl(30, 0, ZB-22, ZB-4, 19), "petg")
for j, (a, b) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]): A.add(f"fan_screw_{j}", cyl(30+a*41.25, b*41.25, ZB-27, ZB+3.1, 1.95)+cyl(30+a*41.25, b*41.25, ZB+3.12, ZB+5.4, 3.8), "steel", "fastener")
A.add("controller_box", box(-150, 0, ZB-30, 130, 150, 29.9, 5), "petg", mass=.01)
A.unit("video", "video_module", box(165, 0, ZB-35.2, 150, 100, 35, 4), "aluminium")
for i, (x, y) in enumerate(FB):
    A.add(f"deck_screw_{i+1}", cyl(x, y, ZB-3, .05, 2.45)+cyl(x, y, .06, 2.8, 4.5), "steel", "fastener")
    if i < 4: A.add(f"levelling_foot_{i+1}", cyl(x, y, ZB-46, ZB-38, 15)+cyl(x, y, ZB-38, ZB-3.1, 6), "rubber", mass=0, group="frame")
def strips(yaw, ex, ey, FX=FX, FY=FY, touch=1.5):
    """feet of a drone turned by yaw and moved by ex, ey: all on strips?, how many strips between + and -"""
    c, s_ = math.cos(yaw), math.sin(yaw); on, side = True, {}
    for s in (1, -1):
        q = [(ex+a*FX*c-s*FY*s_, ey+a*FX*s_+s*FY*c) for a in (1, -1)]; on &= all(abs(x) < XT-1 and abs(y) < W/2-touch for x, y in q); side[s] = {i for x, y in q for i in range(N) if abs(y-YS[i]) < (PITCH-GAP)/2+touch}
    a, b = side[1], side[-1]; return on, (max(min(a)-max(b), min(b)-max(a))-1 if a and b else -1)
def headings(FX, FY):
    """every heading that charges, wherever the drone stands inside the catch radius"""
    P = [(CATCH*r*math.cos(math.radians(a)), CATCH*r*math.sin(math.radians(a))) for r in (0, .25, .5, .75, 1) for a in range(0, 360, 10)]; return [d for d in range(-180, 180) if all((lambda q: q[0] and q[1] >= 1)(strips(math.radians(d), *p, FX, FY)) for p in P)]
def docking():
    """Put the web model of each drone on the strips, anywhere inside the catch radius and turned: which strips do the feet touch, and does the body clear the rim?"""
    import trimesh
    out = []; H = set.intersection(*(set(headings(a, b)) for _, a, b in set(DRONES.values()))); near = [d for d in H if abs(d) < 90]; out.append(f"Headings that charge anywhere inside {CATCH:.0f} mm: nose within {min(-min(near), max(near))} degrees of the line of the strips, to either end")
    for d, (dome, FX, FY) in DRONES.items():
        g = trimesh.load(os.path.join(HW, d+".glb")).to_geometry(); P = np.vstack([g.vertices, trimesh.sample.sample_surface(g, 60000, seed=1)[0]])*1000; X = np.stack([P[:, 2], P[:, 0], P[:, 1]], 1); X[:, 2] -= X[:, 2].min(); leg = np.zeros(len(X), bool)
        for sx in (1, -1):
            for sy in (1, -1): leg |= np.hypot(X[:, 0]-sx*FX, X[:, 1]-sy*FY) < dome+9
        belly = float(X[~leg][:, 2].min()); r = [strips(math.radians(y), k*CATCH*math.cos(math.radians(a)), k*CATCH*math.sin(math.radians(a)), FX, FY) for y in (-YAW, -8, 0, 8, YAW) for k in (0, .5, 1) for a in range(0, 360, 15)]; on, dead = all(q[0] for q in r), min(q[1] for q in r); rim = 99.; low = X[:, 2] < 70
        for y in (-YAW, -8, 0, 8, YAW):                                          # the true shape over the rim, in every pose
            c, s_ = math.cos(math.radians(y)), math.sin(math.radians(y)); qx, qy, z = X[low, 0]*c-X[low, 1]*s_, X[low, 0]*s_+X[low, 1]*c, X[low, 2]
            for k in range(0, 360, 15): o = (abs(qx+CATCH*math.cos(math.radians(k))) > LX/2-13) | (abs(qy+CATCH*math.sin(math.radians(k))) > LY/2-13); rim = min(rim, z[o].min()+ST-RH if o.any() else 99)
        ok = on and dead >= 1 and belly > ST+1 and rim > 3
        out.append(f"Docking {d[-5:]}: any place within {CATCH:.0f} mm and {YAW:.0f} degrees of turn: every foot on a strip = {'yes' if on else 'NO'}, strips left off between + and -: {dead} or more, body {belly:.0f} mm over the strips and {rim:.0f} mm or more over the rim: {'OK' if ok else 'COLLIDES'}")
    return out
def main():
    A.info["capture_mm"] = CATCH; A.info["feet"] = [FX, FY]; dk = docking(); A.log += [f"Capture radius (foot centre may miss by): {CATCH:.0f} mm, turned by up to {YAW:.0f} degrees. Flat deck: nothing has to slide"]+dk
    if "dock" in sys.argv: print("\n".join(A.log)); sys.exit()
    A.VIEWS = [v if v[0] != "side" else ("side", 90, 8, .82) for v in Assembly.VIEWS if v[0] in ("three_quarter", "top", "below", "side")]; A.main()
if __name__ == "__main__": main()
