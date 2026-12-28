"""Board builder shared by the family: placement, antenna line, planes, logo, stitching. Runs with the Python of KiCad 8."""
# Copied from the ARIS hardware tools (https://github.com/aris-radio/hardware) and adapted by Oroneta, 2026-12-24. CERN-OHL-S-2.0.
import json, math, os, re, sys
import pcbnew
from .ksym import parse, get
from .router import route

HERE = os.path.dirname(os.path.abspath(__file__)); SHARED = os.path.dirname(os.path.dirname(HERE)) + "/shared"; ROOT = os.environ["ORO"]
X0, Y0 = 100.0, 60.0
RF_W, RF_GAP = 0.38, 0.2          # 50 ohm grounded coplanar over 0.21 mm of prepreg (JLC04161H-7628)
mm, F, B = pcbnew.FromMM, pcbnew.F_Cu, pcbnew.B_Cu
P = lambda x, y: pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))
V2 = lambda w, h: pcbnew.VECTOR2I(mm(w), mm(h))
BIRD = json.load(open(SHARED + "/oroneta-swallow.json"))["polys"]
WORDS = json.load(open(SHARED + "/lettering.json"))


class Board:
    def __init__(self, d):
        self.d, self.W, self.H, self.R, self.name = d, d.W, d.H, d.R, d.NAME
        self.dir = ROOT; self.work = ROOT + "/work"; os.makedirs(self.work, exist_ok=True)
        self.pcb, self.pro, self.net = ("%s/%s.%s" % (self.dir, d.NAME, e) for e in ("kicad_pcb", "kicad_pro", "net"))
        self.net = self.work + "/board.net"

    # ---- project -------------------------------------------------------------
    def project(self):
        w = getattr(self.d, "TRACK", .15); c = getattr(self.d, "RULE", getattr(self.d, "CLEAR", .13))              # RULE: what KiCad checks, a little under what the router keeps
        cls = lambda name, w, c, v=.45, d=.25: {"name": name, "track_width": w, "clearance": c, "via_diameter": v, "via_drill": d, "microvia_diameter": .3, "microvia_drill": .1, "diff_pair_width": .2, "diff_pair_gap": .15, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "diff_pair_via_gap": .25}
        pats = [{"netclass": "Power", "pattern": p} for p in getattr(self.d, "WIDE", ())] + [{"netclass": "RF", "pattern": "/ANT"}]
        rules = {"min_text_height": .7, "min_clearance": .127, "min_track_width": .127, "min_via_diameter": .45, "min_through_hole_diameter": .25, "min_via_annular_width": .1, "min_hole_to_hole": .25, "min_hole_clearance": .19, "min_copper_edge_clearance": .3, "min_resolved_spokes": 1, "solder_mask_to_copper_clearance": 0.0}
        json.dump({"board": {"design_settings": {"rules": rules, "rule_severities": {k: "warning" for k in ("footprint_type_mismatch", "missing_courtyard", "npth_inside_courtyard", "pth_inside_courtyard")}}}   # KiCad ignores these four unless told
                  , "meta": {"filename": self.name + ".kicad_pro", "version": 1},
                   "net_settings": {"classes": [cls("Default", w, c), cls("Power", getattr(self.d, "POWER", .4), c), cls("RF", RF_W, RF_GAP)], "meta": {"version": 3}, "netclass_patterns": pats}}, open(self.pro, "w"), indent=2)

    # ---- drawing helpers -------------------------------------------------------
    def shape(self, kind, layer, width=0, fill=False):
        if isinstance(layer, str): layer = {"F.SilkS": pcbnew.F_SilkS, "B.SilkS": pcbnew.B_SilkS}[layer]
        s = pcbnew.PCB_SHAPE(self.b, kind); s.SetLayer(layer); s.SetWidth(mm(width)); s.SetFilled(fill); self.b.Add(s); return s

    def line(self, pts, layer=pcbnew.F_SilkS, w=.15):
        for p, q in zip(pts, pts[1:]):
            if math.dist(p, q) < .01: continue
            s = self.shape(pcbnew.SHAPE_T_SEGMENT, layer, w); s.SetStart(P(*p)); s.SetEnd(P(*q))

    def arc(self, cx, cy, r, a0, a1, layer=pcbnew.F_SilkS, w=.15):
        q = lambda a: P(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
        s = self.shape(pcbnew.SHAPE_T_ARC, layer, w); s.SetArcGeometry(q(a0), q((a0 + a1) / 2), q(a1))

    def circle(self, cx, cy, r, layer=pcbnew.F_SilkS, w=.15, fill=False):
        s = self.shape(pcbnew.SHAPE_T_CIRCLE, layer, w, fill); s.SetCenter(P(cx, cy)); s.SetEnd(P(cx + r, cy))

    def poly(self, outlines, layer, w=0):
        """Filled polygon; the outlines after the first one are holes."""
        ps = pcbnew.SHAPE_POLY_SET()
        for i, o in enumerate(outlines):
            if i == 0: ps.NewOutline()
            else: ps.NewHole()
            for x, y in o: ps.Append(mm(X0 + x), mm(Y0 + y), -1, -1 if i == 0 else i - 1)
        if len(outlines) > 1: ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
        s = self.shape(pcbnew.SHAPE_T_POLY, layer, w, True); s.SetPolyShape(ps); return s

    def rrect(self, x, y, w, h, r, layer, width):
        self.line([(x + r, y), (x + w - r, y)], layer, width); self.line([(x + r, y + h), (x + w - r, y + h)], layer, width)
        self.line([(x, y + r), (x, y + h - r)], layer, width); self.line([(x + w, y + r), (x + w, y + h - r)], layer, width)
        for cx, cy, a in ((x + r, y + r, 180), (x + w - r, y + r, 270), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90)): self.arc(cx, cy, r, a, a + 90, layer, width)

    def text(self, s, x, y, size=.8, layer=pcbnew.F_SilkS, a=0, just=0):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetLayer(layer); t.SetTextSize(V2(size, size)); t.SetTextThickness(mm(max(.15, size * .16))); t.SetTextAngleDegrees(a)
        t.SetHorizJustify({0: pcbnew.GR_TEXT_H_ALIGN_CENTER, -1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
        if layer == pcbnew.B_SilkS: t.SetMirrored(True)
        t.SetPosition(P(x, y)); self.b.Add(t)

    def mark(self, polys, side, cx, cy, h):
        """A logo in white ink. polys: (outline, holes...) in mm of its own drawing, y down; h is its height on the board."""
        xs, ys = [p[0] for o in polys for p in o[0]], [p[1] for o in polys for p in o[0]]; k = h / (max(ys) - min(ys)); m = -1 if side == "B" else 1
        T = lambda o: [(cx + m * (x - (min(xs) + max(xs)) / 2) * k, cy + (y - (min(ys) + max(ys)) / 2) * k) for x, y in o]
        for o in polys: self.poly([T(r) for r in o], side + ".SilkS")

    def rule_area(self, layers, pour=False):
        z = pcbnew.ZONE(self.b); z.SetIsRuleArea(True); ls = pcbnew.LSET()
        for l in layers: ls.AddLayer(l)
        z.SetLayerSet(ls); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetDoNotAllowCopperPour(pour); return z

    def zone(self, layers, net, prio, clearance=.2, name="", inset=.4):
        z = pcbnew.ZONE(self.b); ls = pcbnew.LSET()
        for l in layers: ls.AddLayer(l)
        z.SetLayerSet(ls); z.SetNet(self.b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(name)
        o = z.Outline(); o.NewOutline(); r = max(self.R - inset, .1)
        for cx, cy, a in ((self.W - inset - r, inset + r, 270), (self.W - inset - r, self.H - inset - r, 0), (inset + r, self.H - inset - r, 90), (inset + r, inset + r, 180)):
            for i in range(7): t = math.radians(a + 15 * i); o.Append(mm(X0 + cx + r * math.cos(t)), mm(Y0 + cy + r * math.sin(t)))
        z.SetLocalClearance(mm(clearance)); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.3)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z)

    def pour(self, net, layers, pts):
        """Heavy copper: a polygon that goes before the ground, with its pads joined without spokes."""
        z = pcbnew.ZONE(self.b); ls = pcbnew.LSET(); [ls.AddLayer(l) for l in layers]; z.SetLayerSet(ls); z.SetNet(self.b.FindNet(net)); z.SetAssignedPriority(5); z.SetZoneName(net.strip("/"))
        o = z.Outline(); o.NewOutline(); [o.Append(mm(X0 + x), mm(Y0 + y)) for x, y in pts]
        z.SetLocalClearance(mm(.25)); z.SetMinThickness(mm(.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); self.b.Add(z)

    # ---- antenna line -----------------------------------------------------------
    def rf_tracks(self):
        net = self.b.FindNet("/ANT")
        for t in [t for t in self.b.GetTracks() if t.GetNetname() == "/ANT"]: self.b.Delete(t)
        for p, q in zip(getattr(self.d, "RF", ()), getattr(self.d, "RF", ())[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(P(*p)); t.SetEnd(P(*q)); t.SetWidth(mm(RF_W)); t.SetLayer(F); t.SetNet(net); t.SetLocked(True); self.b.Add(t)

    # ---- vias ----------------------------------------------------------------------
    def scan(self):
        self.items, self.pads, self.blocks = list(self.b.GetTracks()), list(self.b.GetPads()), []
        self.marks = [z.Outline() for z in self.b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]   # the logos: no vias there, on any layer
        for f in self.b.GetFootprints():                       # keep-outs that come with a footprint (U.FL, SHT40)
            for z in f.Zones():
                if z.GetIsRuleArea(): self.blocks.append(z.Outline())

    def clear(self, shape, net, need, layers=(F, B)):
        if len(layers) > 1 and getattr(self.d, "INNER", 0): layers = (*layers, pcbnew.In2_Cu)
        if any(r.Collide(shape, mm(.01)) for r in self.blocks + (self.marks if len(layers) > 1 else [])): return False
        for l in layers:
            for t in self.items:
                if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T: continue
                if (t.Type() == pcbnew.PCB_VIA_T or t.IsOnLayer(l)) and t.GetEffectiveShape(l).Collide(shape, mm(need)): return False
            for q in self.pads:
                if q.GetNetname() == net and len(layers) == 1: continue
                if (q.IsOnLayer(l) or q.GetDrillSize().x) and q.GetEffectiveShape(l).Collide(shape, mm(need)): return False
        return True

    def inside(self, x, y, m):
        if not (m < x < self.W - m and m < y < self.H - m): return False
        cx, cy = min(max(x, self.R), self.W - self.R), min(max(y, self.R), self.H - self.R)
        if math.dist((x, y), (cx, cy)) > max(self.R - m, 0) and (x != cx and y != cy): return False
        if any(ax - m < x < ax + w + m and ay - m < y < ay + h + m for ax, ay, w, h in self.areas): return False
        return True

    def via(self, x, y, net, need=.21, force=False, d=.45):
        if not force and not (self.inside(x, y, .75) and self.clear(pcbnew.SHAPE_CIRCLE(P(x, y), mm(d / 2)), net, need)): return False
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(d - .2)); v.SetNet(self.b.FindNet(net)); v.SetLocked(True); self.b.Add(v); self.items.append(v); return True

    def fanout(self):
        """Every surface pad on GND or +3V3 gets its own via to the plane."""
        self.scan(); rails = getattr(self.d, "RAILS", ("GND",))
        for ref, e in getattr(self.d, "EPAD", ()):                                           # vias in an exposed pad
            x, y = self.place[ref][:2]
            for i in (-1, 0, 1):
                for j in (-1, 0, 1): self.via(x + i * e, y + j * e, "GND", force=True)
        for net, x, y in getattr(self.d, "FORCED", ()): self.via(x, y, net, force=True, d=.5)
        failed = []; clear = getattr(self.d, "CLEAR", .13) + .01
        for p in sorted(self.pads, key=lambda p: (p.GetParentFootprint().GetReference()[0] == "C", p.GetSize().x * p.GetSize().y)):
            net, ref = p.GetNetname(), p.GetParentFootprint().GetReference()
            if ref in getattr(self.d, "NOFAN", ()) or net not in rails or p.GetDrillSize().x or p.GetSize().x > mm(4) or not p.GetNumber(): continue
            if ref in [e[0] for e in getattr(self.d, "EPAD", ())] and net == "GND": continue                                       # joined to the exposed pad by the pour
            side = F if p.IsOnLayer(F) else B
            cx, cy = p.GetPosition().x / 1e6 - X0, p.GetPosition().y / 1e6 - Y0; done = False
            big = max(p.GetSize().x, p.GetSize().y) / 2e6
            for d in [v + max(0, big - .45) for v in (.6, .7, .8, .95, 1.1, 1.3, 1.5, 1.8, 2.2)]:
                for k in range(16):
                    a = k * math.pi / 8; x, y = cx + d * math.cos(a), cy + d * math.sin(a)
                    if not self.inside(x, y, .75): continue
                    if not self.clear(pcbnew.SHAPE_SEGMENT(P(cx, cy), P(x, y), mm(.25)), net, clear, (side,)): continue
                    if self.via(x, y, net, clear):
                        t = pcbnew.PCB_TRACK(self.b); t.SetStart(P(cx, cy)); t.SetEnd(P(x, y)); t.SetWidth(mm(.25)); t.SetLayer(side); t.SetNet(self.b.FindNet(net)); t.SetLocked(True)
                        self.b.Add(t); self.items.append(t); done = True; break
                if done: break
            if not done: failed.append("%s.%s %s" % (ref, p.GetNumber(), net))
        if failed: print("no room for a via at:", failed)

    # ---- stages -----------------------------------------------------------------------
    def silk(self, fp, ref, r):
        """Only the marks that avoid a mounting mistake: a dot at pin 1, a bar at the cathode."""
        pads = {}
        for p in fp.Pads(): pads.setdefault(p.GetNumber(), p)
        box = lambda p: p.GetBoundingBox(); x, y = (lambda q: (q.x / 1e6 - X0, q.y / 1e6 - Y0))(fp.GetPosition())
        if ref[0] == "U" or ref in getattr(self.d, "DOTS", ()):
            L = B if fp.IsFlipped() else F; S_ = pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS; p = pads["1"]; c = p.GetPosition(); px, py = c.x / 1e6 - X0, c.y / 1e6 - Y0
            w, h = box(p).GetWidth() / 2e6, box(p).GetHeight() / 2e6; out = []
            others = [q for q in self.b.GetPads() if q is not p and q.IsOnLayer(L)]
            for d in (.33, .5, .75):
                for ux, uy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                    qx, qy = px + ux * (w + d), py + uy * (h + d)
                    s = pcbnew.SHAPE_CIRCLE(P(qx, qy), mm(.15))
                    if all(not q.GetEffectiveShape(L).Collide(s, mm(.17)) for q in others) and self.inside(qx, qy, .5): out.append((-math.dist((qx, qy), (x, y)) + d * 6, qx, qy))
            if out: _, qx, qy = min(out); self.circle(qx, qy, .075, S_, w=.15, fill=True)
        if ref[0] == "D" and len(pads) == 2 and "LED" not in fp.GetFPID().GetLibItemName().c_str():                # bar on the cathode side
            p = pads["1"].GetPosition(); dx, dy = p.x / 1e6 - X0 - x, p.y / 1e6 - Y0 - y; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; e = L + getattr(self.d, "BAR", 1.0)
            self.line([(x + ux * e - uy * .6, y + uy * e + ux * .6), (x + ux * e + uy * .6, y + uy * e - ux * .6)], pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS)

    def legal(self, fps):
        """Passives go to the free place nearest to the one asked for. Everything else stays where the design says."""
        GAP_ = getattr(self.d, "GAP", .12); taken = {True: [], False: []}; small = []
        def size(fp):
            bb = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd).BBox(); return bb.GetWidth() / 2e6, bb.GetHeight() / 2e6, bb.GetCenter().x / 1e6 - X0, bb.GetCenter().y / 1e6 - Y0
        for x0, y0, x1, y1, *side in getattr(self.d, "NOPLACE", ()):
            for f in ((side[0] == "B",) if side else (True, False)): taken[f].append((x0, y0, x1, y1))
        for net, pts, *more in getattr(self.d, "STUBS", ()):
            for (ax, ay), (bx, by) in zip(pts, pts[1:]): taken[bool(more) and more[0] == B].append((min(ax, bx) - .2, min(ay, by) - .2, max(ax, bx) + .2, max(ay, by) + .2))
        for net, x, y in list(getattr(self.d, "FORCED", ())) + list(getattr(self.d, "VIAS", ())): [taken[f].append((x - .3, y - .3, x + .3, y + .3)) for f in (True, False)]
        for fp, ref, r in fps:
            if len(list(fp.Pads())) == 2 and ref[0] in "RC" and ref not in getattr(self.d, "FIXED", ()): small.append((fp, ref)); continue
            w, h, cx, cy = size(fp); sides = (True, False) if ref[0] in "PH" else (fp.IsFlipped(),)
            for f in sides: taken[f].append((cx - w, cy - h, cx + w, cy + h))
        small.sort(key=lambda q: -size(q[0])[0] * size(q[0])[1]); lost = []
        for fp, ref in small:
            x, y = self.place[ref][:2]; f = fp.IsFlipped(); best = None
            for gap in (GAP_, GAP_ / 2, .06):
                if best: break
                for turn in (0, 90):
                    w, h = size(fp)[:2]; w, h = (h, w) if turn else (w, h); w += gap / 2; h += gap / 2
                    for i in range(-60, 61):
                        for j in range(-60, 61):
                            px, py = x + i * .1, y + j * .1; d = math.hypot(i, j) + (4 if turn else 0)
                            if best and d >= best[0]: continue
                            if px - w < .45 or py - h < .45 or px + w > self.W - .45 or py + h > self.H - .45 or not self.inside(px, py, .75): continue
                            if all(px + w <= a or px - w >= c or py + h <= b_ or py - h >= e for a, b_, c, e in taken[f]): best = (d, px, py, turn, w, h)
            if not best: lost.append(ref); continue
            d, px, py, turn, w, h = best; fp.SetPosition(P(px, py)); fp.SetOrientationDegrees(fp.GetOrientationDegrees() + turn); taken[f].append((px - w, py - h, px + w, py + h))
            self.place[ref] = (px, py) + tuple(self.place[ref][2:])
        if lost: print("NO ROOM FOR", lost)

    def place_all(self):
        d = self.d; self.project()
        if os.path.exists(self.pcb): os.remove(self.pcb)
        b = self.b = pcbnew.NewBoard(self.pcb); b.SetCopperLayerCount(4); b.GetDesignSettings().SetBoardThickness(mm(getattr(d, "THICK", 1.0))); self.areas = []
        for l, nm in ((pcbnew.In1_Cu, "GND.Cu"), (pcbnew.In2_Cu, "PWR.Cu")): b.SetLayerName(l, nm); b.SetLayerType(l, pcbnew.LT_POWER)
        root = parse(open(self.net, encoding="utf-8").read()); q = lambda s: s.strip('"'); nets = {}
        for n in get(root, "nets")[1:]:
            ni = pcbnew.NETINFO_ITEM(b, q(get(n, "name")[1])); b.Add(ni)
            for x in n:
                if x[0] == "node": nets[q(get(x, "ref")[1]), q(get(x, "pin")[1])] = ni
        self.place = dict(d.PLACE); fps = []
        comps = {q(get(c, "ref")[1]): c for c in get(root, "components")[1:]}
        if set(comps) != set(self.place): sys.exit("placement and schematic differ: %s" % sorted(set(comps) ^ set(self.place)))
        for ref, c in comps.items():
            val = q(get(c, "value")[1]); lib, name = q(get(c, "footprint")[1]).split(":")
            fp = pcbnew.FootprintLoad(ROOT + "/lib/oro.pretty", name)
            if ref in getattr(d, "MODELS", {}):
                name3d, off = d.MODELS[ref]; m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/lib/3d/%s.step" % name3d; m.m_Offset = pcbnew.VECTOR3D(*off)
                fp.Models().clear(); fp.Models().push_back(m)
            fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(ref); fp.SetValue(val); fp.SetPath(pcbnew.KIID_PATH("/" + q(get(c, "tstamps")[1])))
            props = [q(get(p, "name")[1]) for p in c if isinstance(p, list) and p[0] == "property"]; a = fp.GetAttributes()
            if "dnp" in props: a |= pcbnew.FP_DNP
            if "exclude_from_bom" in props: a |= pcbnew.FP_EXCLUDE_FROM_BOM
            fp.SetAttributes(a)
            for fld in (get(c, "fields") or [])[1:]:
                k = q(get(fld, "name")[1])
                if k not in ("Footprint", "Datasheet", "Description"): fp.SetField(k, q(fld[-1]) if not isinstance(fld[-1], list) else ""); fl = fp.GetFieldByName(k); fl.SetVisible(False); fl.SetLayer(pcbnew.F_Fab)
            x, y, r = self.place[ref][:3]; b.Add(fp); fp.SetOrientationDegrees(r); fp.SetPosition(P(0, 0))
            if len(self.place[ref]) > 3:                       # on the underside: turned over like a page, so it reads left to right from below
                fp.SetPosition(P(x, y)); fp.Flip(P(x, y), True)
            fp.SetPosition(P(x, y))
            for p in fp.Pads():
                if (ref, p.GetNumber()) in nets: p.SetNet(nets[ref, p.GetNumber()])
                if (ref, p.GetNumber()) in getattr(d, "SOLID", ()) or (ref, "*") in getattr(d, "SOLID", ()): p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            fp.Value().SetVisible(False); t = fp.Reference(); t.SetTextSize(V2(.6, .6)); t.SetTextThickness(mm(.1)); t.SetLayer(pcbnew.F_Fab); fps.append((fp, ref, r))
        self.legal(fps)
        # outline and cut-outs
        self.rrect(0, 0, self.W, self.H, self.R, pcbnew.Edge_Cuts, .1)
        if hasattr(d, "CUTS"): d.CUTS(self)
        for l, net, nm in ((F, "GND", "GND top"), (pcbnew.In1_Cu, "GND", "GND plane"), (pcbnew.In2_Cu, getattr(d, "PLANE", "GND"), "second plane"), (B, "GND", "GND bottom")): self.zone([l], net, 0, name=nm)
        for net, layers, pts in getattr(d, "POURS", ()): self.pour(net, layers, pts)
        for a in getattr(d, "AREAS", ()): self.areas.append(a)
        [self.mark([(o,) for o in BIRD], *l) for l in d.SWALLOW]; [self.mark(WORDS[l[0]], *l[1:]) for l in d.WORDS]
        for x0, y0, x1, y1 in getattr(d, "QUIET", ()):
            z = self.rule_area([F]); z.SetDoNotAllowVias(False); z.SetZoneName("no tracks under the radio"); o = z.Outline(); o.NewOutline()
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(mm(X0 + x), mm(Y0 + y))
            b.Add(z)
        for fp, ref, r in fps: self.silk(fp, ref, r)
        d.ART(self); self.rf_tracks(); self.stubs(); self.fanout()
        json.dump(self.areas, open(self.work + "/areas.json", "w"))
        pcbnew.SaveBoard(self.pcb, b)

    def stubs(self):
        """Short tracks drawn by hand: the crystal, or a pad the router cannot leave (keep-outs of a footprint)."""
        for net, pts, *more in getattr(self.d, "STUBS", ()):
            for p, q in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(self.b); t.SetStart(P(*p)); t.SetEnd(P(*q)); t.SetWidth(mm(more[1] if len(more) > 1 else .15)); t.SetLayer(more[0] if more else F); t.SetNet(self.b.FindNet(net)); t.SetLocked(True); self.b.Add(t)
        self.items, self.pads, self.blocks, self.marks = [], [], [], []
        for net, x, y in getattr(self.d, "VIAS", ()): self.via(x, y, net, force=True)

    def finish(self):
        b = self.b = pcbnew.LoadBoard(self.pcb); self.areas = json.load(open(self.work + "/areas.json"))
        route(self, X0, Y0, getattr(self.d, "GRID", .05)); self.complete()

    def complete(self):
        """What comes after the tracks: fence, stitching, fills."""
        b = self.b; k = 0; extra = []
        for net, layer, w, p, q in getattr(self.d, "PATCH", ()): t = pcbnew.PCB_TRACK(b); t.SetStart(P(*p)); t.SetEnd(P(*q)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)       # fills a thin notch that the check of KiCad finds
        self.scan()
        for (x1, y1), (x2, y2) in zip(getattr(self.d, "RF", ()), getattr(self.d, "RF", ())[1:]):           # fence along the antenna line, below lambda/20 at the 3rd harmonic
            L = math.dist((x1, y1), (x2, y2)); m = int(L / .5) + 1
            for i in range(m + 1):
                x, y = x1 + (x2 - x1) * i / m, y1 + (y2 - y1) * i / m; nx, ny = -(y2 - y1) / L, (x2 - x1) / L
                for s in (1, -1):
                    for o in (.75, .9, 1.1, 1.4, 1.8):
                        if self.via(x + nx * o * s, y + ny * o * s, "GND"): k += 1; break
        st = getattr(self.d, "STITCH", 2.5)
        for i in range(int(self.W / st) + 1):
            for j in range(int(self.H / st) + 1): k += not any(x0 < st / 2 + st * i < x1 and y0 < st / 2 + st * j < y1 for x0, y0, x1, y1 in getattr(self.d, "NOSTITCH", ())) and self.via(st / 2 + st * i, st / 2 + st * j, "GND", .25)
        for net, layers, (x0, y0, x1, y1), step in getattr(self.d, "FILLS", ()):                          # copper of a supply after the tracks, with its own vias: joins what the tracks cut in its plane
            self.pour(net, layers, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); z = b.Zones()[len(b.Zones()) - 1]; z.SetAssignedPriority(3); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetLocalClearance(mm(.2)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.3)); m = 0
            for i in range(int((x1 - x0) / step)):
                for j in range(int((y1 - y0) / step)):
                    if self.via(x0 + step * (i + .5), y0 + step * (j + .5), net, .2): m += 1; extra.append(self.items[-1])
            print(net, "vias", m)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        for _ in range(4 if extra else 0):                                                               # a via of a fill that joins less than two layers does nothing
            idle = [v for v in extra if sum(any(z.IsOnLayer(l) and z.GetNetname() == v.GetNetname() and z.HitTestFilledArea(l, v.GetPosition()) for z in b.Zones()) for l in (F, pcbnew.In1_Cu, pcbnew.In2_Cu, B)) < 2]
            if not idle: break
            print("idle vias out", len(idle)); extra = [v for v in extra if v not in idle]; [b.Delete(v) for v in idle]; pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(self.pcb, b); print(self.name, "stitching vias", k)

