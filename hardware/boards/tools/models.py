#!/usr/bin/env python3
"""models.py   Writes shared/3d: simple 3D models of the parts that KiCad 8 does not bring. RFM95W.step is the one of ARIS (CERN-OHL-S-2.0)."""
import math, os
SHARED = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/shared"

class Step:
    """AP214 file made of coloured prisms (polygon, z0, z1): enough for a module or a button."""

    def __init__(self): self.l, self.solids = [], []

    def e(self, s): self.l.append(s); return "#%d" % len(self.l)
    def pt(self, p): return self.e("CARTESIAN_POINT('',(%.5f,%.5f,%.5f))" % tuple(p))
    def dr(self, p): return self.e("DIRECTION('',(%.6f,%.6f,%.6f))" % tuple(p))

    def face(self, vs, normal, ref):
        """Planar face from vertex ids; edges are shared through self.edges."""
        o = []
        for a, b in zip(vs, vs[1:] + vs[:1]):
            if (b, a) in self.edges: o.append(self.e("ORIENTED_EDGE('',*,*,%s,.F.)" % self.edges[b, a])); continue
            if (a, b) not in self.edges:
                p, q = self.co[a], self.co[b]; L = math.dist(p, q); d = [(y - x) / L for x, y in zip(p, q)]
                line = self.e("LINE('',%s,%s)" % (self.pt(p), self.e("VECTOR('',%s,1.)" % self.dr(d))))
                self.edges[a, b] = self.e("EDGE_CURVE('',%s,%s,%s,.T.)" % (self.vx[a], self.vx[b], line))
            o.append(self.e("ORIENTED_EDGE('',*,*,%s,.T.)" % self.edges[a, b]))
        loop = self.e("FACE_BOUND('',%s,.T.)" % self.e("EDGE_LOOP('',(%s))" % ",".join(o)))
        ax = self.e("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (self.pt(self.co[vs[0]]), self.dr(normal), self.dr(ref)))
        return self.e("ADVANCED_FACE('',(%s),%s,.T.)" % (loop, self.e("PLANE('',%s)" % ax)))

    def prism(self, poly, z0, z1, rgb):
        n = len(poly); self.edges = {}; self.co = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
        self.vx = [self.e("VERTEX_POINT('',%s)" % self.pt(p)) for p in self.co]
        fs = [self.face(list(range(n, 2 * n)), (0, 0, 1), (1, 0, 0)), self.face(list(range(n - 1, -1, -1)), (0, 0, -1), (1, 0, 0))]
        for i in range(n):
            j = (i + 1) % n; dx, dy = poly[j][0] - poly[i][0], poly[j][1] - poly[i][1]; L = math.hypot(dx, dy)
            fs.append(self.face([i, j, n + j, n + i], (dy / L, -dx / L, 0), (dx / L, dy / L, 0)))
        b = self.e("MANIFOLD_SOLID_BREP('',%s)" % self.e("CLOSED_SHELL('',(%s))" % ",".join(fs)))
        col = self.e("COLOUR_RGB('',%.4f,%.4f,%.4f)" % rgb)
        st = self.e("SURFACE_STYLE_USAGE(.BOTH.,%s)" % self.e("SURFACE_SIDE_STYLE('',(%s))" % self.e("SURFACE_STYLE_FILL_AREA(%s)" % self.e("FILL_AREA_STYLE('',(%s))" % self.e("FILL_AREA_STYLE_COLOUR('',%s)" % col)))))
        self.solids.append((b, self.e("STYLED_ITEM('color',(%s),%s)" % (self.e("PRESENTATION_STYLE_ASSIGNMENT((%s))" % st), b))))

    def save(self, name):
        ap = self.e("APPLICATION_CONTEXT('automotive design')"); self.e("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,%s)" % ap)
        pd = self.e("PRODUCT_DEFINITION('design','',%s,%s)" % (self.e("PRODUCT_DEFINITION_FORMATION('','',%s)" % self.e("PRODUCT('%s','%s','',(%s))" % (name, name, self.e("PRODUCT_CONTEXT('',%s,'mechanical')" % ap)))), self.e("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % ap)))
        u = [self.e("(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))"), self.e("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))"), self.e("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")]
        un = self.e("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-5),%s,'distance_accuracy_value','')" % u[0])
        cx = self.e("(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s)) GLOBAL_UNIT_ASSIGNED_CONTEXT((%s)) REPRESENTATION_CONTEXT('',''))" % (un, ",".join(u)))
        o = self.e("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (self.pt((0, 0, 0)), self.dr((0, 0, 1)), self.dr((1, 0, 0))))
        rep = self.e("ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s),%s)" % (",".join([o] + [b for b, _ in self.solids]), cx))
        self.e("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (self.e("PRODUCT_DEFINITION_SHAPE('','',%s)" % pd), rep))
        self.e("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s)" % (",".join(s for _, s in self.solids), cx))
        with open("%s/3d/%s.step" % (SHARED, name), "w") as fh:
            fh.write("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nFILE_NAME('%s','2026-12-23T00:00:00',(''),('Oroneta'),'','','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n%s\nENDSEC;\nEND-ISO-10303-21;\n"
                     % (name, "\n".join("#%d=%s;" % (i + 1, x) for i, x in enumerate(self.l))))


def rrect(w, h, r, k=6, cx=0, cy=0):
    return [(cx + sx * (w / 2 - r) + r * math.cos(math.radians(a0 + 90 * i / k)), cy + sy * (h / 2 - r) + r * math.sin(math.radians(a0 + 90 * i / k)))
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(k + 1)]



GOLD, STEEL, IVORY = (.86, .68, .28), (.80, .81, .82), (.80, .76, .66)


def shell(m, x0, x1, back, front, h, wall, top, pins, pin_w, pin_z, tail):
    """Side-entry connector: floor, roof, two sides and a back wall around the cavity, pins and solder tabs. The opening looks to -y."""
    box = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
    m.prism(box(x0, x1, front, back), .05, wall, IVORY); m.prism(box(x0, x1, front, back), h - top, h, IVORY)
    for a, b in ((x0, x0 + wall), (x1 - wall, x1)): m.prism(box(a, b, front, back), wall, h - top, IVORY)
    m.prism(box(x0 + wall, x1 - wall, back - 1.2, back), wall, h - top, IVORY)
    for x in pins:
        m.prism(box(x - pin_w / 2, x + pin_w / 2, front + 1.2, back - 1.2), pin_z, pin_z + pin_w, GOLD)
        m.prism(box(x - pin_w / 2, x + pin_w / 2, back, tail), 0, .2, STEEL)


for n in (3, 5, 6):
    m = Step(); w = (n - 1) / 2 + 1.5; shell(m, -w, w, 1.675, -2.575, 2.95, .5, .45, [i - (n - 1) / 2 for i in range(n)], .25, 1.3, 2.5)
    for x in (-1, 1): m.prism([(x * (w - .2) - .35, -2.4), (x * (w - .2) + .35, -2.4), (x * (w - .2) + .35, -1.2), (x * (w - .2) - .35, -1.2)], 0, .25, STEEL)
    m.save("JST_SH%d" % n)

BODY, TIN = (.045, .045, .05), (.80, .81, .82); box = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
m = Step(); m.prism(box(-2.95, 2.95, -2.6, 2.6), .12, 1.04, BODY); m.prism(box(-1.1, 2.6, -1.9, 1.9), 0, .12, TIN)                      # PowerPAK SO-8 of Vishay: pin 1 at the left, above
for y in (-1.905, -.635, .635, 1.905): m.prism(box(-3.08, -2.4, y - .2, y + .2), 0, .25, TIN); m.prism(box(2.6, 3.08, y - .2, y + .2), 0, .25, TIN)
m.prism(rrect(.5, .5, .249, cx=-2.3, cy=1.95), 1.04, 1.05, (.75, .75, .72)); m.save("POWERPAK_SO8")
m = Step(); m.prism(box(-1.25, 1.25, -2.25, 2.25), .05, 1.5, BODY); m.prism(box(-2.1, 2.1, -.2, .2), 0, .4, TIN)
for x in (-1, 1):
    for y in (-1.5, 1.5): m.prism(box(min(x * 1.25, x * 2.1), max(x * 1.25, x * 2.1), y - .2, y + .2), 0, .4, TIN)
m.save("SOT89_5")
m = Step(); m.prism(box(-1.75, 1.75, -1.6, 1.6), .1, .95, (.10, .22, .12))
for x in (-1, 1): m.prism(box(min(x * 1.75, x * 2.25), max(x * 1.75, x * 2.25), -1.6, 1.6), 0, .95, TIN)
m.save("FUSE_1812")

YEL, ALU, NICKEL, WHITE, GOLDP = (.93, .74, .10), (.07, .07, .08), (.72, .72, .70), (.88, .88, .86), (.86, .68, .28)
m = Step(); m.prism(box(-12.7, 12.7, -12.7, 12.7), .8, 12.8, ALU)                                                                                    # the parts of the Nest controller, y up
for x, y in ((-2.54, -10.16), (2.54, -10.16), (10.16, 10.16), (0, 10.16), (-10.16, 10.16), (-10.16, -10.16)): m.prism(rrect(1, 1, .49, cx=x, cy=y), -3.2, .8, TIN)
m.save("DCDC_1x1in")
m = Step(); [m.prism(box(a, b, -2.5, 2.5), 0, 5, c) for a, b, c in ((-3.75, -3.35, TIN), (-3.35, -.75, (.16, .28, .62)), (-.75, .75, TIN), (.75, 3.35, (.16, .28, .62)), (3.35, 3.75, TIN))]; m.save("GDT_3R_5S")
def xt60(s, name, tail):
    """XT60 lying on the board; pad 1 at the origin, pad 2 at s x 7.2. The mouth looks to +y."""
    m = Step(); c = s * 3.6; m.prism(box(c - 7.75, c + 7.75, -1.8, tail), .2, 1.4, YEL); m.prism(box(c - 7.75, c + 7.75, -1.8, tail), 7.2, 8.4, YEL); m.prism(box(c - 7.75, c + 7.75, -1.8, 4), 1.4, 7.2, YEL)
    for q in (-1, 1): m.prism(box(min(c + q * 7.75, c + q * 6.4), max(c + q * 7.75, c + q * 6.4), 4, tail), 1.4, 7.2, YEL); m.prism(box(c + q * 6.75 - .35, c + q * 6.75 + .35, 5.2, 6.8), -2, .3, TIN)
    for x in (0, s * 7.2): m.prism(rrect(2.6, 2.6, 1.29, cx=x), -2.6, 1.4, GOLDP); m.prism(box(x - 1.75, x + 1.75, 4, tail - 2), 2.6, 6.1, GOLDP)
    m.save(name)
xt60(1, "XT60PW_M", 16.35); xt60(-1, "XT60PW_F", 15.4)
m = Step(); X0_, X1_ = -4.72, 11.83; m.prism(box(X0_, X1_, -7.6, 8.2), 12.2, 13.2, NICKEL); m.prism(box(X0_, X1_, -7.6, -7.2), .2, 12.2, NICKEL)                  # RJ45, mouth to +y
for a, b in ((X0_, X0_ + .4), (X1_ - .4, X1_)): m.prism(box(a, b, -7.2, 8.2), .2, 12.2, NICKEL)
m.prism(box(X0_ + .4, X1_ - .4, -7.2, 7.9), .2, 2.2, BODY); m.prism(box(X0_ + .4, X1_ - .4, -7.2, -3), 2.2, 12.2, BODY)
for a, b in ((X0_ + .4, X0_ + 2.4), (X1_ - 2.4, X1_ - .4)): m.prism(box(a, b, -3, 7.9), 2.2, 12.2, BODY)
for k in range(8): m.prism(box(k * 1.016 - .23, k * 1.016 + .23, -3, 5), 3.2, 3.6, GOLDP); m.prism(box(k * 1.016 - .23, k * 1.016 + .23, -(1.78 if k % 2 else 0) - .23, -(1.78 if k % 2 else 0) + .23), -3, .2, TIN)
m.save("RJ45_1x1")
m = Step(); m.prism(box(-9, 9, -9.6, 9.6), 0, .8, (.06, .06, .07)); m.prism(box(-8, 8, -8.2, 6.6), .8, 3.1, NICKEL); m.prism(rrect(2, 2, .99, cx=6.6, cy=8.0), .8, 2.0, GOLDP); m.save("ESP32_1U")
m = Step(); m.prism(box(-4.47, 4.47, -3.65, 3.35), .1, 3.2, NICKEL); m.prism(box(-4.1, 4.1, -3.68, -2.6), .5, 2.8, BODY); m.save("USB_C_16")
m = Step(); m.prism(box(-3.55, 3.55, -6.35, 6.35), .3, 5.9, BODY); [m.prism(box(x * 3.55 if x > 0 else -4.9, 4.9 if x > 0 else -3.55, y * 1.27 - .635 - .2, y * 1.27 - .635 + .2), 0, .3, TIN) for x in (-1, 1) for y in range(-3, 5)]; m.prism(rrect(.8, .8, .39, cx=-2.6, cy=5.3), 5.9, 5.92, WHITE); m.save("LAN_SO16")
m = Step(); m.prism(box(-2.55, 2.55, -2.55, 2.55), .05, 1.2, NICKEL); m.prism(rrect(2.6, 2.6, 1.29), 1.2, 1.5, BODY); [m.prism(box(x * 3 - .5, x * 3 + .5, y * 1.875 - .35, y * 1.875 + .35), 0, .3, TIN) for x in (-1, 1) for y in (-1, 1)]; m.save("TACT_5x5")
m = Step(); c = -2.5                                                                                                                                  # the parts of the shell board. XT30 lying on the board: pad 1 at the origin, pad 2 at -5, mouth to +y
m.prism(box(c - 5.2, c + 5.2, 1.8, 13.4), .2, 1.2, YEL); m.prism(box(c - 5.2, c + 5.2, 1.8, 13.4), 5.0, 6.0, YEL); m.prism(box(c - 5.2, c + 5.2, 1.8, 4.6), 1.2, 5.0, YEL)
for q in (-1, 1): m.prism(box(min(c + q * 5.2, c + q * 4.3), max(c + q * 5.2, c + q * 4.3), 4.6, 13.4), 1.2, 5.0, YEL); m.prism(box(c + q * 5.5 - .3, c + q * 5.5 + .3, 9.7, 10.3), -1.6, 1.0, YEL)
for x in (0, -5): m.prism(rrect(1.7, 1.7, .84, cx=x), -2.2, 3.9, GOLDP); m.prism(box(x - .85, x + .85, 0, 1.8), 2.2, 3.9, GOLDP); m.prism(box(x - 1, x + 1, 4.6, 11.8), 2.1, 4.1, GOLDP)
m.save("XT30PW_M")
m = Step(); m.prism(box(-1.95, 5.91, -4.8, 3.7), 0, 2.2, WHITE); m.prism(box(-1.95, 5.91, 2.5, 3.7), 2.2, 9.2, WHITE)
for x in (0, 3.96): m.prism(box(x - .57, x + .57, -.57, .57), -3.4, 9.0, TIN)
m.save("JST_VH2")
m = Step(); m.prism(box(-2.2, 2.2, -1.3, 1.3), .05, 2.65, WHITE); [m.prism(box(min(x * 2.2, x * 3.05), max(x * 2.2, x * 3.05), -1.35, 1.35), 0, 2.7, TIN) for x in (-1, 1)]; m.save("FUSE_2410")
