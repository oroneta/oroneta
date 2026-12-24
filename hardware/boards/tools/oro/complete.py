"""Joins what the router left open, usually one or two connections: shortest path on a fine grid over the two outer layers.
When there is no way through, it goes across the tracks of another net, removes that net and lays it again (up to a limit)."""
# Copied from the ARIS hardware tools (https://github.com/aris-radio/hardware) and adapted by Oroneta, 2026-12-24. CERN-OHL-S-2.0.
import heapq, math, sys
import numpy as np
import pcbnew



def complete(B, X0, Y0, clearance):
    PLANES = tuple(getattr(B.d, "RAILS", ("GND",))) + tuple(p[0] for p in getattr(B.d, "POURS", ())) + ("/ANT",); POWER = getattr(B.d, "WIDE", ()); THIN = getattr(B.d, "TRACK", .15)
    G = .05 if B.W * B.H < 1500 else .1; LIMIT = getattr(B.d, "RIPS", 8)
    b, F, K = B.b, pcbnew.F_Cu, pcbnew.B_Cu; mm = pcbnew.FromMM; layers = (F, K); nx, ny = int(B.W / G) + 1, int(B.H / G) + 1
    pt = lambda i, j: pcbnew.VECTOR2I(mm(float(X0 + i * G)), mm(float(Y0 + j * G))); done = 0; B.scan()
    on = lambda it, l: it.Type() == pcbnew.PCB_VIA_T or it.IsOnLayer(l) or (it.Type() == pcbnew.PCB_PAD_T and it.GetDrillSize().x > 0)

    cache = {}

    def near(it, l, d):
        if it.Type() != pcbnew.PCB_PAD_T: return cells(it, l, d)
        k = it.GetParentFootprint().GetReference(), it.GetNumber(), it.GetPosition().x, it.GetPosition().y, l, round(d, 4)
        if k not in cache: cache[k] = cells(it, l, d)
        return cache[k]

    def cells(it, l, d):
        """Cells of the grid closer than d to the copper of an item."""
        bb = it.GetBoundingBox(); c = lambda v, o: v / 1e6 - o
        i0, i1 = max(0, int((c(bb.GetLeft(), X0) - d) / G)), min(nx - 1, int((c(bb.GetRight(), X0) + d) / G) + 1); j0, j1 = max(0, int((c(bb.GetTop(), Y0) - d) / G)), min(ny - 1, int((c(bb.GetBottom(), Y0) + d) / G) + 1)
        if i1 < i0 or j1 < j0: return (np.array([], int), np.array([], int))
        I, J = np.mgrid[i0:i1 + 1, j0:j1 + 1]
        if it.Type() == pcbnew.PCB_TRACE_T:
            (ax, ay), (bx, by) = [(c(p.x, X0), c(p.y, Y0)) for p in (it.GetStart(), it.GetEnd())]; dx, dy = bx - ax, by - ay
            t = np.clip(((I * G - ax) * dx + (J * G - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1); m = np.hypot(I * G - ax - t * dx, J * G - ay - t * dy) < d + it.GetWidth() / 2e6
        else:
            s = it.GetEffectiveShape(l); m = np.array([[s.Collide(pt(i, j), mm(d)) for j in range(j0, j1 + 1)] for i in range(i0, i1 + 1)])
        return I[m], J[m]

    def groups(net):
        its = [t for t in b.GetTracks() if t.GetNetname() == net] + [p for p in b.GetPads() if p.GetNetname() == net]; out = []
        for it in its:
            hit = [g for g in out if any(any(on(it, l) and on(o, l) and it.GetEffectiveShape(l).Collide(o.GetEffectiveShape(l), 0) for l in layers) for o in g)]
            out = [g for g in out if g not in hit] + [[it] + [o for g in hit for o in g]]
        return out

    queue = [n for n in sorted({p.GetNetname() for p in b.GetPads()}) if n and n not in PLANES and not n.startswith("unconnected")]
    history = np.zeros((2, nx, ny)); rips = 0; edges = {}; areas = {}
    while queue:
        net = queue.pop(0)
        for _ in range(12):
            gs = groups(net)
            if len(gs) < 2: break
            w = getattr(B.d, "POWER", .3) if net in POWER else THIN; soft = np.zeros((2, nx, ny), bool); vsoft = np.zeros((nx, ny), bool); block = np.zeros((2, nx, ny), bool); vblock = np.zeros((nx, ny), bool)
            for m in (.3 + w / 2, .6):
                if m not in edges: edges[m] = np.array([[not B.inside(i * G, j * G, m) for j in range(ny)] for i in range(nx)])
            block |= edges[.3 + w / 2]; vblock |= edges[.6]
            for it in list(b.GetTracks()) + list(b.GetPads()):
                same = it.GetNetname() == net; c = (.2 if it.GetNetname() == "/ANT" else clearance) + .005
                loose = it.Type() != pcbnew.PCB_PAD_T and not it.IsLocked() and it.GetNetname() not in PLANES and not same
                hole = it.Type() == pcbnew.PCB_VIA_T or (it.Type() == pcbnew.PCB_PAD_T and it.GetDrillSize().x > 0); c = max(c, .2) if hole else c
                for k, l in enumerate(layers):
                    if not on(it, l): continue
                    if loose: soft[(k, *near(it, l, c + w / 2))] = True; vsoft[near(it, l, c + .25)] = True; continue
                    if not same: block[(k, *near(it, l, c + w / 2))] = True
                    if not same or hole or it.Type() == pcbnew.PCB_PAD_T: vblock[near(it, l, c + .25)] = True
            if w not in areas:
                areas[w] = np.zeros_like(block), np.zeros_like(vblock)
                for z in [z for z in b.Zones() if z.GetIsRuleArea()] + [z for f in b.GetFootprints() for z in f.Zones() if z.GetIsRuleArea()]:
                    bb = z.GetBoundingBox()
                    for i in range(max(0, int((bb.GetLeft() / 1e6 - X0 - .4) / G)), min(nx, int((bb.GetRight() / 1e6 - X0 + .4) / G) + 1)):
                        for j in range(max(0, int((bb.GetTop() / 1e6 - Y0 - .4) / G)), min(ny, int((bb.GetBottom() / 1e6 - Y0 + .4) / G) + 1)):
                            if z.Outline().Collide(pt(i, j), mm(.26)): areas[w][1][i, j] = True
                            if z.Outline().Collide(pt(i, j), mm(w / 2 + .01)):
                                for k, l in enumerate(layers):
                                    if z.IsOnLayer(l): areas[w][0][k, i, j] = True
            block |= areas[w][0]; vblock |= areas[w][1]
            gs.sort(key=len); src, dst = set(), set()
            for g, s in [(gs[0], src)] + [(g, dst) for g in gs[1:]]:
                for it in g:
                    for k, l in enumerate(layers):
                        if on(it, l): s.update((k, i, j) for i, j in zip(*near(it, l, -.03 if it.Type() == pcbnew.PCB_TRACE_T else 0)) if not block[k, i, j])
            for cross in (False, True):
                heap = [(0, s, None) for s in src]; prev = {}; cost = {s: 0 for s in src}; end = None; heapq.heapify(heap)
                while heap:
                    d, u, p = heapq.heappop(heap)
                    if u in prev: continue
                    prev[u] = p
                    if u in dst: end = u; break
                    k, i, j = u; nxt = [(1 - k, i, j, 1.5 / G + (40 if vsoft[i, j] else 0))] if not vblock[i, j] and (cross or not vsoft[i, j]) else []
                    nxt += [(k, i + a, j + e, math.hypot(a, e)) for a in (-1, 0, 1) for e in (-1, 0, 1) if a or e]
                    for k2, i2, j2, c in nxt:
                        if not (0 <= i2 < nx and 0 <= j2 < ny) or block[k2, i2, j2] or (soft[k2, i2, j2] and not cross): continue
                        c += (12 if soft[k2, i2, j2] else 0) + history[k2, i2, j2]
                        if d + c < cost.get((k2, i2, j2), 1e9): cost[k2, i2, j2] = d + c; heapq.heappush(heap, (d + c, (k2, i2, j2), u))
                if end is not None or rips >= LIMIT: break
            if end is None: print("no path for", net); break
            path = [end]
            while prev[path[-1]] is not None: path.append(prev[path[-1]])
            if "-v" in sys.argv: print(net, "across" if cross else "ok", rips, flush=True)
            if cross:                                                    # out of the way, and to the end of the queue
                hit = set()
                for a, e in zip(path, path[1:] + path[-1:]):
                    for t in b.GetTracks():
                        n2 = t.GetNetname()
                        if n2 == net or n2 in PLANES or n2 in hit or t.IsLocked(): continue
                        for l in (layers if a[0] != e[0] else (layers[a[0]],)):
                            if on(t, l) and t.GetEffectiveShape(l).Collide(pt(*a[1:]), mm((.25 if a[0] != e[0] else w / 2) + max(clearance, .2 if t.Type() == pcbnew.PCB_VIA_T else 0) + .005)): hit.add(n2); break
                for k, i, j in path: history[k, max(0, i - 2):i + 3, max(0, j - 2):j + 3] += 1.5 * soft[k, max(0, i - 2):i + 3, max(0, j - 2):j + 3]
                for t in [t for t in b.GetTracks() if t.GetNetname() in hit and not t.IsLocked()]: b.Delete(t)
                queue += sorted(hit - set(queue)); rips += len(hit)
            q = [path[0]]                                             # corners only
            for a, m, e in zip(path, path[1:], path[2:]):
                if tuple(np.subtract(m, a)) != tuple(np.subtract(e, m)): q.append(m)
            q.append(path[-1]); N = b.FindNet(net)
            for a, e in zip(q, q[1:]):
                if a == e: continue
                if a[0] != e[0]: v = pcbnew.PCB_VIA(b); v.SetPosition(pt(*a[1:])); v.SetWidth(mm(.5)); v.SetDrill(mm(.3)); v.SetNet(N); b.Add(v); continue
                t = pcbnew.PCB_TRACK(b); t.SetStart(pt(*a[1:])); t.SetEnd(pt(*e[1:])); t.SetWidth(mm(w)); t.SetLayer(layers[a[0]]); t.SetNet(N); b.Add(t)
            done += 1
    if done: print(B.name, "connections completed on the grid:", done, "nets moved:", rips)
