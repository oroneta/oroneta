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


for n in (3, 5):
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
