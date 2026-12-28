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
A.buy("controller", "Nest controller: ESP32-S3, Ethernet, isolated 12 V, switch in the line of the charger. 134x90 mm", 1, 95, 65, "hardware/boards/nest-controller (own design)", "parts 56 USD at LCSC in December 2026, board and assembly estimated; drawn, never built", origin="made by us")
A.buy("pluma", "Pluma ARIS-compatible radio, 868 MHz, 30x30x6 mm, in the controller box", 1, 5, 25, "hardware/pluma (own design)", "target", origin="made by us"); A.buy("ant868", "868 MHz whip, quarter wave, IP67, with 1 m cable, beside the deck", 1, 40, 12, "generic", "estimate")
A.buy("video", "Video radio module, replaceable, Ethernet and PoE, bay of 150x100x35 mm. First version: 2.4 GHz Wi-Fi access point limited to 100 mW EIRP. The same as in the Centinela", 1, 300, 90, "hardware/INTERFACES.md", "estimate; exact module to choose")
A.buy("antvideo", "2.4 GHz omni antenna, 5 dBi, N female, outdoor, on a post 1.5 m or more from the deck", 1, 90, 18, "generic", "estimate; lower the module power so that EIRP stays at 100 mW"); A.buy("coax", "Coaxial cable, low loss, 3 m, N and SMA, outdoor", 1, 220, 16, *est)
A.buy("net", "Ethernet switch, 3 ports, 24 to 57 V, one port with PoE of 15 W, -20 to 60 C", 1, 150, 55, *est)
A.buy("beacon", "Infrared LED 850 nm, one chip, 2.0 V or less at 0.35 A, 90 degrees or wider, on a 10 mm board, potted clear; five in series", 5, 1.5, 4, "generic", "estimate; eye safety by EN 62471 to check", origin="to choose")
A.buy("charger", "Charger module Sinilink XY-6020L, 6 to 70 V in, 60 V and 20 A out, orders by Modbus, with its own fan; 109x72x42 mm and a panel of 79x43x27 mm. It stands in its own cover beside the fan, on a drawer", 1, 300, 25, "https://laskakit.cz/user/related_files/xy6020l.pdf", "price of eBay Germany in December 2026, 82 USD at Newegg; mass estimated; the seller advises 10 A at most for long use: the Nest S asks 7.5 A and the Nest M 10 A; test it", origin="China")
A.buy("supply", "DC supply 36 V 480 W, Mean Well HLG-480H-36A, IP65, 262x125x44 mm", 1, 2500, 118, "https://www.meanwell.com/webapp/product/search.aspx?prod=HLG-480H", "price of RS in December 2026, without VAT; mass estimated; sits on the ground, away from the pad", origin="Taiwan")
A.buy("fan", "Fan 92x92 mm, 12 V, IP67 or better, blows up through the slots", 1, 110, 16, *est); A.buy("lights", "Green and amber status light strip, 12 V, IP67", 2, 15, 6, *est)
A.buy("frame", "Aluminium profile 20x20 mm with corner brackets and four levelling feet M12 x 130, stainless, pad of 30 mm", 1, 1720 if BIG else 1460, 44 if BIG else 40, *est); A.buy("wiring", f"Cable, connectors, {2*N} ring terminals", 1, 280 if BIG else 180, 18 if BIG else 12, *est); A.buy("seal", "EPDM foam strip 10x2 mm for the air box, neutral silicone along the edges of the strips", 1, 40, 8, *est)
A.buy("glands", "Cable glands IP68, polyamide: 7 x M20, six of them with an insert of four holes, 3 x M16, one with four holes, 3 x M12, and one M12 vent with a membrane", 1, 130, 30, *est); A.buy("boxseal", "EPDM foam 1.5 mm, one sheet for the seal of the controller box and the joints of the charger cover, and stainless mesh of 1 mm, 75 x 25 mm", 1, 15, 6, *est)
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
A.unit("frame", "frame", [p-[cyl(x, y, -60, 0, 2.6) for x, y in FB] for p in prof], "aluminium", group="frame"); ZB = Z0-23.2; FOOT = 110.0
bot = Sketch()+Rectangle(2*ox, 2*oy)-Location((30, 0))*Circle(43)-[Location((30+a*41.25, b*41.25))*Circle(2.2) for a in (1, -1) for b in (1, -1)]-[Location(q)*Circle(2.7) for q in FB]-[Location((-78, k*152))*Circle(14) for k in (1, -1)]-[Location(q)*Circle(2.2) for q in [(x, k*106.5) for x in (-199, -43) for k in (1, -1)]+[(-35, 128), (-35, 158), (92, 66), (92, 158)]]-[Location((-LX/2+34, y))*Circle(4) for y in ((-280, -140, 0, 140, 280) if BIG else (-200, -100, 0, 100, 200))]; bot = Sketch()+bot
A.add("base_plate", extrude(bot.moved(Location((0, 0, Z0-23.1))), 3, dir=(0, 0, 1)), "back", "cut", mass=sum(f.area for f in bot.faces())*3.8e-3, note="aluminium composite panel 3 mm: closes the air box; five drain holes at the tail"); A.dxf("base_plate_3mm", bot)
A.unit("fan", "fan", boxc(30, 0, ZB-25, 92, 92, 24.9)-cyl(30, 0, ZB-40, 0, 43)-[cyl(30+a*41.25, b*41.25, ZB-40, 0, 2.2) for a in (1, -1) for b in (1, -1)]+cyl(30, 0, ZB-22, ZB-4, 19), "petg")
for j, (a, b) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]): A.add(f"fan_screw_{j}", cyl(30+a*41.25, b*41.25, ZB-27, ZB+3.1, 1.95)+cyl(30+a*41.25, b*41.25, ZB+3.12, ZB+5.4, 3.8), "steel", "fastener")
# --- controller box, IP65: both boards and Pluma hang from its roof, parts down. The lid faces the ground
Q = (-135, 0, ZB-4); bz = Q[2]-30.5; ybox = lambda x0, x1, y0, y1, z0, z1: boxc((x0+x1)/2, (y0+y1)/2, z0, x1-x0, y1-y0, z1-z0); ycyl = lambda x, y0, y1, z, r: Location((x, (y0+y1)/2, z), (90, 0, 0))*Cylinder(r, y1-y0)
LUG = [(-239, 42), (-239, -42), (-31, -45)]; LS = [(-228.4, 92.4), (-228.4, -92.4), (-41.6, 92.4), (-41.6, -92.4), (-138, 92.4), (-145, -92.4)]+LUG; EAR = [(x, s*106.5) for x in (-199, -43) for s in (1, -1)]; ZG = ZB-20.5
GL = [(-213, 1, 10), (-181, 1, 12), (-158, 1, 8), (-108, 1, 12), (-72, 1, 12), (-213, -1, 10), (-189, -1, 8), (-166, -1, 10), (-121, -1, 12), (-92, -1, 12), (-63, -1, 12)]      # +y: supply, charger, its serial line, strips 8 to 13. -y: network, antenna, thermistors, fan and lights and beacon, strips 1 to 7
def flip(cx, cy, X, Y): return lambda x, y: (cx-(y-Y), cy-(x-X))        # board seen from below, turned by 90 degrees
CB, SB = flip(-186.5, -5, 167.1, -105.05), (lambda x, y: (-89.5+(x-150), 32-(y+100))); ZP = ZB-11.5                                              # ZP: side of the boards without parts
def board(at, X0, X1, Y0, Y1, parts, H):
    r = lambda x0, x1, y0, y1, z0, z1: (lambda a, b: ybox(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), ZP-z1, ZP-z0))(at(x0, y0), at(x1, y1))
    return r(X0, X1, Y0, Y1, 0, 1.6)-[cyl(*at(x, y), ZP-3, ZP+1, 1.65) for x, y in H], [r(x-a/2, x+a/2, y-b/2, y+b/2, 1.62, z) for x, y, a, b, z in parts]
CH = [(167.1+a*63, -105.05+b*41) for a in (1, -1) for b in (1, -1)]; SH = [(150+a*46, -100+b*18) for a in (1, -1) for b in (1, -1)]; PH = (-62, -32)
cb, cp = board(CB, 100, 234.2, -150.1, -60, [(226.3, -77.6, 15.8, 16.5, 14.8), (146, -125, 25.4, 25.4, 14.5), (226.8, -116.6, 9.1, 25.4, 10.8), (109.8, -76, 17.2, 15.5, 10.1), (109.8, -134, 17.2, 15.5, 10.1), (166.1, -134.1, 10.3, 12, 11.7), (140, -107.2, 9.5, 8.3, 11.7), (129.8, -145.8, 17.4, 5.8, 8.7), (162.1, -145.7, 9.9, 5.8, 8.7), (181, -145.7, 9.9, 4.6, 7.7), (204, -77, 7.1, 12.7, 7.6)], CH)
sb, sp = board(SB, 100, 200, -140, -60, [(190.4, -100.4, 9.1, 25.4, 10.8), (153.2, -87.5, 7.4, 5.8, 8.7), (164.3, -87.5, 12.4, 5.8, 8.7), (130, -87.5, 14.9, 5.8, 8.7), (143.5, -87.5, 9.9, 5.8, 8.7)], SH)
A.unit("controller", "controller_board", cb, "pcb", group="controller", n=2); A.unit("controller", "controller_parts", cp, "chip", group="controller", n=2); A.unit("switches", "strip_board", sb, "pcb", group="switches", n=2); A.unit("switches", "strip_board_parts", sp, "chip", group="switches", n=2); A.unit("pluma", "pluma", boxc(*PH, ZP-6, 30, 30, 6), "pcb")
posts = [(q, 1.25) for q in [CB(*h) for h in CH]+[SB(*h) for h in SH]]
body = box(*Q[:2], bz, 200, 200, 30.5, 6)-boxc(*Q[:2], bz-1, 195, 195, 29)
for x, y in LS[:6]: body = body+boxc(x, y, bz, 9.2, 9.2, 29)
for x, y in LUG: body = body+boxc(x+(1 if x < -135 else -1), y, bz, 11, 11, 29)
for (x, y), r in posts: body = body+cyl(x, y, ZP+.02, ZB-6, 3.2)
body = body+boxc(*PH, ZP+.02, 24, 24, 6)+[boxc(x, y-math.copysign(2, y), Q[2]-5, 15, 16, 5) for x, y in EAR]
body = body-[cyl(x, y, bz-1, bz+12, 1.3) for x, y in LS]-[cyl(x, y, ZP-1, ZP+6, r) for (x, y), r in posts]-[cyl(x, y, ZB-20, ZB, 2.2) for x, y in EAR]-[ycyl(x, *sorted((s*90, s*101)), ZG, r-2) for x, s, r in GL]-Location((-35, -75, ZG), (0, 90, 0))*Cylinder(6, 12)
A.add("controller_box", body, "petg", "printed", rot=(180, 0, 0), note="ASA or PETG, 5 walls, solid roof: no board heat goes through a fan. Test it with a hose before the boards go in")
lid = Sketch()+(Location(Q[:2])*RectangleRounded(200, 200, 6))+[Location((x+(1 if x < -135 else -1), y))*Rectangle(11, 11) for x, y in LUG]; seal = Sketch()+lid-Location(Q[:2])*Rectangle(195, 195)+[Location(q)*Rectangle(9.2, 9.2) for q in LS[:6]]; lid, seal = [Sketch()+(k-[Location(q)*Circle(1.7) for q in LS]) for k in (lid, seal)]
A.unit("boxseal", "controller_box_seal", extrude(seal.moved(Location((0, 0, bz-1))), .98, dir=(0, 0, 1)), "rubber"); A.dxf("controller_box_seal_1p5mm", seal)
A.add("controller_box_lid", extrude(lid.moved(Location((0, 0, bz-3.02))), 2, dir=(0, 0, 1)), "aluminium", "cut", note="aluminium 5754, 2 mm: closes the controller box from below"); A.dxf("controller_box_lid_2mm", lid)
for j, (x, y) in enumerate(LS): A.add(f"lid_screw_{j+1}", cyl(x, y, bz-3.04, bz+9, 1.25)+cyl(x, y, bz-5.4, bz-3.04, 2.8), "steel", "fastener")
for j, ((x, y), r) in enumerate(posts): A.add(f"board_screw_{j+1}", cyl(x, y, ZP-1.62, ZP+4.4, 1.2)+cyl(x, y, ZP-3.6, ZP-1.62, 2.7), "steel", "fastener")
NUT = lambda x, y: cyl(x, y, ZB+3.12, ZB+6.3, 3.9)
for j, (x, y) in enumerate(EAR): A.add(f"box_screw_{j+1}", cyl(x, y, ZB-9.1, ZB+7, 1.95)+cyl(x, y, ZB-11.4, ZB-9.05, 3.6)+NUT(x, y), "steel", "fastener"); A.add(f"box_spacer_{j+1}", cyl(x, y, ZB-3.98, ZB-.02, 4)-cyl(x, y, ZB-5, ZB, 2.2), "petg", "fastener")
gland = lambda x, s, r, z, y0, w: ycyl(x, *sorted((s*(y0-w-5.5), s*(y0-w-.03))), z, r)+ycyl(x, *sorted((s*(y0-w-6), s*(y0+3))), z, r-2.15)+ycyl(x, *sorted((s*(y0+.03), s*(y0+20))), z, r)
CG = [(67.4, 1, 12, ZB-16.6), (67.4, 1, 8, ZB-37.4)]; A.unit("glands", "cable_glands", [gland(x, s, r, ZG, 100, 2.5) for x, s, r in GL]+[gland(x, s, r, z, 186.2, 3) for x, s, r, z in CG]+[Location((-32.4, -75, ZG), (0, 90, 0))*Cylinder(8, 5)+Location((-37, -75, ZG), (0, 90, 0))*Cylinder(5.8, 10)], "petg", group="cables")
# --- charger: its own cover, dry, between the outer side and the fan. The fan draws through it. It comes out to the side as a drawer
hx0, hx1, hz = -28.0, 85.0, ZB-51; TB = [(-35, 128), (-35, 158), (92, 66), (92, 158)]; EB = [(-33.5, ZB-26), (90.5, ZB-26)]
hood = ybox(hx0, hx1, 0, 183, hz, hz+2.5)+[ybox(a, a+2.5, 0, 183, hz, ZB-27.4) for a in (hx0, hx1-2.5)]+[ybox(a, a+2.5, 47, 183, hz, ZB-.05) for a in (hx0, hx1-2.5)]+ybox(hx0, hx1, 0, 2.5, hz, ZB-27.4)+ybox(hx0, hx1, 0, 49.5, ZB-29.4, ZB-27.4)+ybox(hx0, hx1, 47, 49.5, ZB-29.4, ZB-.05)+ybox(hx0, hx1, 50, 52.5, hz, hz+6)
hood = hood+[ybox(*((x-9, hx0+1) if x < 0 else (hx1-1, x+7)), y-8, y+8, ZB-5, ZB-.05) for x, y in TB]+[ybox(*((x-5.5, hx0+1) if x < 0 else (hx1-1, x+5.5)), 169, 183, z-6, z+6) for x, z in EB]
hood = hood-cyl(30, 0, ZB-30, ZB-27, 43)-[cyl(x, 10, hz-1, hz+3, 3) for x in (-15, 28, 71)]-[cyl(x, y, ZB-10, ZB, 2.2) for x, y in TB]-[ycyl(x, 172, 184, z, 2.6) for x, z in EB]
A.add("charger_cover", hood, "petg", "printed", rot=(0, 0, 0), note="ASA, 4 walls: rain and splash cover of the charger, and the way of its air to the fan")
for j, (x, y) in enumerate(TB): A.add(f"cover_screw_{j+1}", cyl(x, y, ZB-5.1, ZB+7, 1.95)+cyl(x, y, ZB-7.4, ZB-5.05, 3.6)+NUT(x, y), "steel", "fastener")
cap = ybox(hx0-11, hx1+11, 183.2, 186.2, ZB-34, ZB-18)+ybox(hx0, hx1, 183.2, 186.2, hz, ZB-.5)+ybox(-25.3, 82.3, 54, 184, hz+2.8, hz+5.3)+ybox(50.6, 52.4, 58, 184, hz+3, ZB-2)
cap = cap+(ybox(-27, 51, 185, 211.6, ZB-46, ZB-.5)-ybox(-24.6, 48.6, 186.2, 209.2, ZB-50, ZB-2.9))-ybox(-23, 48.6, 180, 186.3, ZB-24, ZB-3)-[ycyl(x, 180, 190, z, r-2) for x, s, r, z in CG]-[ycyl(x, 180, 190, z, 2.2) for x, z in EB]+[cyl(x, y, hz+5, hz+6.8, 4) for x in (-19, 44) for y in (68, 165)]
A.add("charger_drawer", cap, "petg", "printed", rot=(90, 0, 0), note="ASA, 4 walls: tray, front and hood of the air inlet in one piece. Drill the four holes with the charger as a guide")
for j, (x, z) in enumerate(EB): A.add(f"drawer_screw_{j+1}", ycyl(x, 173, 186.2, z, 1.95)+ycyl(x, 186.25, 192, z, 5), "steel", "fastener"); A.add(f"drawer_insert_{j+1}", ycyl(x, 174.5, 182.9, z, 2.6)-ycyl(x, 170, 184, z, 2), "brass", "fastener")
zc = hz+6.85; A.unit("charger", "charger", [ybox(-23.5, 48.5, 62, 171, zc, zc+1.6), ybox(-22, 10, 74, 160, zc+1.65, zc+30), ybox(14, 47, 64, 100, zc+1.65, zc+26), ybox(14, 47, 128, 169, zc+1.65, zc+20)], "chip", group="charger", n=3); A.unit("charger", "charger_fan", ybox(-22, 10, 74, 160, zc+30.1, zc+42), "petg", group="charger", n=3); A.unit("charger", "charger_panel", ybox(53.8, 80.8, 64, 143, hz+5.4, hz+48.4), "petg", group="charger", n=3)
# --- cables: each strip has its own wire to the board. Strips 1 to 7 leave the box at one side, the others at the other side
def pipe(P, r): return [Location((Vector(*a)+Vector(*b))*.5)*Location(Plane(origin=(0, 0, 0), z_dir=Vector(*b)-Vector(*a)))*Cylinder(r, (Vector(*b)-Vector(*a)).length) for a, b in zip(P, P[1:])]+([Location(p)*Sphere(r) for p in P[1:-1]] if r > 2.1 else [])
HX, HY = -78, 152; WR = 2.0 if BIG else 1.6; zw = -T-17.1; LEN = []; wires = []
for i, y in enumerate(YS):
    s = -1 if i < 7 else 1; e = (-XT-4.6, y); d = math.hypot(e[0]-HX, y-s*HY); u = ((e[0]-HX)/d, (y-s*HY)/d); P = [(HX, s*HY, ZB+1), (HX, s*HY, -T-7), (HX+24*u[0], s*HY+24*u[1], -T-7), (-XT+19, s*HY+(y-s*HY)*(-XT+19-HX)/(e[0]-HX), -T-9.5), (-XT+13, s*HY+(y-s*HY)*(-XT+13-HX)/(e[0]-HX), zw), (*e, zw), (*e, -T-9)]
    wires += pipe(P, WR); LEN.append(sum(math.dist(a, b) for a, b in zip(P, P[1:]))+150)
A.unit("wiring", "strip_wires", wires, "rubber", group="cables", n=3)
A.unit("wiring", "strip_cables", [q for x, s in ((-108, 1), (-72, 1), (-92, -1), (-63, -1)) for q in pipe([(x, s*119, ZG), (x, s*134, ZG), (HX, s*HY, ZB-16), (HX, s*HY, ZB+1.5)], 5)], "rubber", group="cables", n=3)
A.unit("wiring", "charger_cables", pipe([(-181, 119, ZG), (-181, 176, ZG-6), (-60, 222, ZG-6), (67.4, 226, ZB-20), (67.4, 205, ZB-16.6)], 5)+pipe([(-158, 119, ZG), (-158, 166, ZG+6), (-60, 222, ZG-20), (67.4, 224, ZB-38), (67.4, 205, ZB-37.4)], 2.6), "rubber", group="cables", n=3)
for s in (1, -1): A.add(f"cable_collar_{s}", cyl(HX, s*HY, ZB+3.12, ZB+11, 17)-cyl(HX, s*HY, ZB, ZB+20, 14), "petg", "printed", pn="cable_collar", note="PETG, glued on the base plate: keeps the water out of the cable hole")
A.add("fan_collar", cyl(30, 0, ZB+3.12, ZB+11, 47)-cyl(30, 0, ZB, ZB+20, 44), "petg", "printed", note="PETG, glued on the base plate: the water runs to the drains and not into the fan")
A.unit("video", "video_module", box(165, 0, ZB-35.2, 150, 100, 35, 4), "aluminium")
for i, (x, y) in enumerate(FB):
    A.add(f"deck_screw_{i+1}", cyl(x, y, ZB-3, .05, 2.45)+cyl(x, y, .06, 2.8, 4.5), "steel", "fastener")
    if i < 4: A.add(f"levelling_foot_{i+1}", cyl(x, y, ZB-FOOT, ZB-FOOT+8, 15)+cyl(x, y, ZB-FOOT+8, ZB-3.1, 6), "rubber", mass=0, group="frame")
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
def service():
    """Air of the charger, temperatures, water, height. The curve of the fan is assumed: 75 m3/h free, 35 Pa at rest. Everything calculated, nothing measured"""
    heat = 28 if BIG else 21; slot = sum(l*GAP for _, _, l in slots); free = (76*48.5-72*42)+30*48.5-27*43+.5*72*42; way = [(1700, 1.5), (71.6*21, 1.5), (free, 2.0), (108*19, 1.5)]      # openings in mm2 and what each one loses; half of the section of the charger is taken as open
    f = lambda q: 35*(1-(q/10.4)**2)-sum(k*.575*(q*1000/a)**2 for a, k in way)-2.5*.575*(2*q*1000/slot)**2; lo, hi = 0, 10.4
    for _ in range(40): m = (lo+hi)/2; lo, hi = (m, hi) if f(m) > 0 else (lo, m)
    q = lo; rise = heat/(1.15*1.007*q); worst = 2*rise; low = FOOT-51; dr = [(-LX/2+34, y) for y in ((-280, -140, 0, 140, 280) if BIG else (-200, -100, 0, 100, 200))]; gap = min(math.hypot(max(x0-x, 0, x-x1), max(y0-y, 0, y-y1))-4 for x, y in dr for x0, x1, y0, y1 in [(-235, -35, -100, 100), (-244.5, -230, 36.5, 47.5), (-244.5, -230, -47.5, -36.5)]); A.info["height_mm"] = round(FOOT-ZB+ST); A.info["charger_air_l_s"] = round(q, 1); A.info["charger_air_rise_c"] = round(rise, 1); A.info["strip_wire_max_mm"] = round(max(LEN), -1)
    A.log += [f"Charger: {heat} W. The fan draws {q:.1f} l/s through its cover (curve of the fan assumed): the air gets {rise:.0f} C warmer, {worst:.0f} C with half of that air. At 45 C outside that leaves {80-45-worst:.0f} C for the charger itself, up to its limit of 80 C",
        f"Water: lowest point of the charger cover {low:.0f} mm over the ground, charger {low+6.85:.0f} mm. Rain has to climb {46-24} mm at the inlet. Drain holes of the base plate free: {'yes' if gap > 0 else 'NO'}, {gap:.0f} mm or more beside the controller box",
        f"Height of the deck over the ground {FOOT-ZB:.0f} mm, level. Longest wire from the board to a strip {max(LEN):.0f} mm", f"Drawer of the charger: front {LY/2-4-211.6:.0f} mm inside the edge, two thumb screws, comes out to the side; nothing above the deck changed"]
def main():
    service()
    A.info["capture_mm"] = CATCH; A.info["feet"] = [FX, FY]; dk = docking(); A.log += [f"Capture radius (foot centre may miss by): {CATCH:.0f} mm, turned by up to {YAW:.0f} degrees. Flat deck: nothing has to slide"]+dk
    if "dock" in sys.argv: print("\n".join(A.log)); sys.exit()
    A.VIEWS = [v if v[0] != "side" else ("side", 90, 8, .82) for v in Assembly.VIEWS if v[0] in ("three_quarter", "top", "below", "side")]; A.main()
if __name__ == "__main__": main()
