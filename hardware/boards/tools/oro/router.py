"""Hands the placed board to tools/route.c and brings the tracks back."""
import math, os, re, subprocess
import pcbnew
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def route(B, X0, Y0, grid=.05):
    b, d, F, K = B.b, B.d, pcbnew.F_Cu, pcbnew.B_Cu; mm = pcbnew.FromMM; layers = (F, K, pcbnew.In2_Cu) if getattr(d, "INNER", 0) else (F, K); exe = B.work + "/route"
    subprocess.check_call(["cc", "-O2", "-o", exe, HERE + "/route.c", "-lm"])
    rails = tuple(getattr(d, "RAILS", ("GND",))); pours = {}; wide = getattr(d, "WIDE", ()); clear = getattr(d, "CLEAR", .13); names = sorted({p.GetNetname() for p in b.GetPads() if p.GetNetname() and not p.GetNetname().startswith("unconnected")}); num = {n: i + 1 for i, n in enumerate(names)}
    for net, ls, pts in getattr(d, "POURS", ()): pours.setdefault(net, []).append((ls, pts))
    on = lambda t, l: t.Type() == pcbnew.PCB_VIA_T or t.IsOnLayer(l); out = []; groups = {}
    xy = lambda c: [(c.CPoint(i).x / 1e6 - X0, c.CPoint(i).y / 1e6 - Y0) for i in range(c.PointCount())]

    def shape(t, l):
        """Outline a little outside the copper: a capsule for a track, 24 sides for a circle, the rectangle for a pad."""
        c = lambda v: (v.x / 1e6 - X0, v.y / 1e6 - Y0); ring = lambda x, y, r, a0, n: [(x + r * 1.01 * math.cos(a0 + math.pi * i / 12), y + r * 1.01 * math.sin(a0 + math.pi * i / 12)) for i in range(n)]
        if t.Type() == pcbnew.PCB_VIA_T: return ring(*c(t.GetPosition()), t.GetWidth() / 2e6, 0, 24)
        if t.Type() != pcbnew.PCB_PAD_T:
            (ax, ay), (bx, by) = c(t.GetStart()), c(t.GetEnd()); a = math.atan2(by - ay, bx - ax); r = t.GetWidth() / 2e6
            return ring(bx, by, r, a - math.pi / 2, 13) + ring(ax, ay, r, a + math.pi / 2, 13)
        if t.GetShape() in (pcbnew.PAD_SHAPE_CUSTOM, pcbnew.PAD_SHAPE_TRAPEZOID):
            q = t.GetBoundingBox(); x0, y0, x1, y1 = q.GetLeft() / 1e6 - X0, q.GetTop() / 1e6 - Y0, q.GetRight() / 1e6 - X0, q.GetBottom() / 1e6 - Y0; return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        w, h = t.GetSize().x / 2e6, t.GetSize().y / 2e6; o = t.ShapePos(); x, y = c(o); a = -math.radians(t.GetOrientationDegrees())
        if getattr(d, "ROUND", 0) and t.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL):                   # pins and rings: not their square
            r, u, v = min(w, h), max(w - h, 0), max(h - w, 0); X, Y_ = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a); n = math.atan2(Y_, X) if u or v else 0
            return ring(x + X, y + Y_, r, n - math.pi / 2, 13) + ring(x - X, y - Y_, r, n + math.pi / 2, 13)
        return [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in ((-w, -h), (w, -h), (w, h), (-w, h))]

    def write(net, mask, kind, group, extra, pts): out.append("%d %d %d %d %.3f %d %s" % (net, mask, kind, group, extra, len(pts), " ".join("%.4f %.4f" % p for p in pts)))

    def in_pour(t, net):
        p = t.GetPosition(); x, y = p.x / 1e6 - X0, p.y / 1e6 - Y0
        for ls, pts in pours.get(net, ()):
            c = False
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
            if c and any(on(t, l) for l in ls): return True
        return False

    for net in names:
        its = [t for t in list(b.GetTracks()) + list(b.GetPads()) if t.GetNetname() == net]; gs = []
        for t in its:
            hit = [g for g in gs if any(any(on(t, l) and on(o, l) and t.GetEffectiveShape(l).Collide(o.GetEffectiveShape(l), 0) for l in layers) for o in g)]; gs = [g for g in gs if g not in hit] + [[t] + [o for g in hit for o in g]]
        if net in rails: base = [g for g in gs if any(t.Type() == pcbnew.PCB_VIA_T for t in g)]
        else: base = [g for g in gs if any(in_pour(t, net) for t in g)]
        if base or net in rails: gs = [[t for g in base for t in g]] + [g for g in gs if g not in base]
        groups[net] = len(gs)
        for k, g in enumerate(gs):
            for t in g:
                via = t.Type() == pcbnew.PCB_VIA_T; m = sum(1 << i for i, l in enumerate(layers) if on(t, l))
                if m: write(num[net], m, 2 if via else 1 if t.Type() == pcbnew.PCB_PAD_T else 0, k, .2 if net == "/ANT" else 0, shape(t, F if m & 1 else K))
    for p in b.GetPads():
        m = sum(1 << i for i, l in enumerate(layers) if p.IsOnLayer(l))
        if p.GetNetname() not in num and m: write(0, m, 1, 0, 0, shape(p, F if m & 1 else K))
    for z in [z for z in b.Zones() if z.GetIsRuleArea()] + [z for f in b.GetFootprints() for z in f.Zones() if z.GetIsRuleArea()]:
        m = sum(1 << i for i, l in enumerate(layers) if z.IsOnLayer(l)); pts = xy(z.Outline().Outline(0))
        if z.GetDoNotAllowTracks() and m: write(0, m, 3, 0, 0, pts)
        if z.GetDoNotAllowVias(): write(0, 7, 4, 0, 0, pts)
    for net, ls, pts in getattr(d, "POURS", ()):
        m = sum(1 << i for i, l in enumerate(layers) if l in ls)
        if m: write(0, m, 5, 0, 0, pts)
    w0, w1 = getattr(d, "TRACK", .15), getattr(d, "POWER", .3); text = "%g %g %g %g %g %g %d %d\n" % (B.W, B.H, grid, clear, w0, w1, len(names), len(out)) + "".join("%d %d %d\n" % (net in wide, net in rails, 1 if net == "/ANT" else groups[net]) for net in names) + "\n".join(out) + "\n"
    open(B.work + "/route.in", "w").write(text)
    r = subprocess.run([exe, str(getattr(d, "TURNS", 500)), str(len(layers))], input=text, stdout=subprocess.PIPE, stderr=open(B.work + "/route.log", "w"), text=True)
    if r.returncode: raise SystemExit("router: %d" % r.returncode)
    path = []; runs = []
    for l in r.stdout.splitlines():
        if l[0] == "#": print(re.sub(r"net (\d+)", lambda m: names[int(m[1]) - 1], l[2:])); continue
        n, brk, k, x, y = l.split()
        if brk == "1": runs.append((int(n), []))
        runs[-1][1].append((int(k), float(x), float(y)))
    done = set()
    for n, pts in runs:
        N = b.FindNet(names[n - 1]); w = w1 if names[n - 1] in wide else w0; q = pts[:1]
        for a, m, e in zip(pts, pts[1:], pts[2:]):
            if a[0] != m[0] or m[0] != e[0] or abs((m[1] - a[1]) - (e[1] - m[1])) > 1e-6 or abs((m[2] - a[2]) - (e[2] - m[2])) > 1e-6: q.append(m)
        q += pts[-1:] if len(pts) > 1 else []
        P = lambda a: pcbnew.VECTOR2I(mm(X0 + a[1]), mm(Y0 + a[2]))
        for a, e in zip(q, q[1:]):
            if a[0] != e[0] and (n, a[1], a[2]) in done: continue
            if a[0] != e[0]: done.add((n, a[1], a[2])); v = pcbnew.PCB_VIA(b); v.SetPosition(P(a)); v.SetWidth(mm(.45)); v.SetDrill(mm(.25)); v.SetNet(N); b.Add(v); continue
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(mm(w)); t.SetLayer(layers[a[0]]); t.SetNet(N); b.Add(t)
