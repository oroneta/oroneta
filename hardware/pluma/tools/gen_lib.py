#!/usr/bin/env python3
"""Writes the footprint and the 3D model that KiCad does not bring. Adapted from tools/gen_lib.py of the ARIS hardware (CERN-OHL-S-2.0).
lib/3d/RFM95W.step is the one of ARIS."""
import math
from pluma.sch import ROOT

n = 5; o = ['(footprint "Pads_1x05_P2.54mm" (version 20240108) (generator "pluma") (generator_version "8.0") (layer "F.Cu")',
     '(descr "Row of 5 bare pads of 1.6 mm, 2.54 mm apart, for pogo pins or wires") (tags "swd pads") (attr smd exclude_from_pos_files exclude_from_bom)',
     '(property "Reference" "REF**" (at 0 -2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
     '(property "Value" "Pads_1x05_P2.54mm" (at 0 2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
     '(fp_rect (start -6.2 -1.05) (end 6.2 1.05) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
o += ['(pad "%d" smd %s (at %g 0) (size 1.6 1.6) (layers "F.Cu" "F.Mask"))' % (i + 1, "circle" if i else "rect", -5.08 + 2.54 * i) for i in range(n)]
open(ROOT + "/lib/pluma.pretty/Pads_1x05_P2.54mm.kicad_mod", "w").write("\n  ".join(o) + "\n)\n")

open(ROOT + "/lib/pluma.pretty/MountingHole_2.2mm_M2_Head4mm.kicad_mod", "w").write('''(footprint "MountingHole_2.2mm_M2_Head4mm" (version 20240108) (generator "pluma") (generator_version "8.0") (layer "F.Cu")
  (descr "2.2 mm hole for M2, not plated. Room for a screw head or collar of 4 mm") (attr exclude_from_pos_files exclude_from_bom)
  (property "Reference" "REF**" (at 0 -3 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "M2" (at 0 3 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (fp_circle (center 0 0) (end 2.1 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_circle (center 0 0) (end 2.1 0) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd"))
  (pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask"))
  (zone (net 0) (net_name "") (layers "*.Cu") (hatch edge 0.5) (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))
    (polygon (pts %s))))
''' % " ".join("(xy %.3f %.3f)" % (2.05 * math.cos(math.radians(a)), 2.05 * math.sin(math.radians(a))) for a in range(0, 360, 10)))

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
        with open("%s/lib/3d/%s.step" % (ROOT, name), "w") as fh:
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


m = Step(); shell(m, -4.0, 4.0, 1.675, -2.575, 2.95, .5, .45, [i - 2.5 for i in range(6)], .25, 1.3, 2.5)
for x in (-1, 1): m.prism([(x * 3.8 - .35, -2.4), (x * 3.8 + .35, -2.4), (x * 3.8 + .35, -1.2), (x * 3.8 - .35, -1.2)], 0, .25, STEEL)
m.save("JST_SH6")
