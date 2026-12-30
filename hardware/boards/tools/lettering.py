#!/usr/bin/env python3
"""lettering.py <font.woff>   Writes lib/lettering.json: the brand words as outlines, in Plus Jakarta Sans (SIL Open Font License). Needs fonttools."""
import json, os, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

f = TTFont(sys.argv[1]); gs, cm, cap = f.getGlyphSet(), f.getBestCmap(), f["OS/2"].sCapHeight; N = 6
area = lambda o: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1])) / 2


def word(s, space):
    x, out = 0, []
    for ch in s:
        if ch == " ": x += gs[cm[32]].width + space * cap; continue
        g = gs[cm[ord(ch)]]; pen = DecomposingRecordingPen(gs); g.draw(pen); cs = []
        for op, a in pen.value:
            if op == "moveTo": cs.append([a[0]])
            elif op == "lineTo": cs[-1].append(a[0])
            elif op == "qCurveTo":
                p, pts = cs[-1][-1], list(a)
                for i, c in enumerate(pts[:-1]):
                    e = pts[-1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                    cs[-1] += [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * c[k] + t * t * e[k] for k in (0, 1)) for t in (j / N for j in range(1, N + 1))]; p = e
            elif op == "curveTo":
                p = cs[-1][-1]; c, d, e = a
                cs[-1] += [tuple((1 - t) ** 3 * p[k] + 3 * t * (1 - t) ** 2 * c[k] + 3 * t * t * (1 - t) * d[k] + t ** 3 * e[k] for k in (0, 1)) for t in (j / N for j in range(1, N + 1))]
        cs = [[(round((x + p[0]) / cap, 4), round(-p[1] / cap, 4)) for p in c] for c in cs]; big = max(cs, key=lambda c: abs(area(c)))
        solid = [c for c in cs if area(c) * area(big) > 0]; holes = [c for c in cs if c not in solid]
        assert len(solid) == 1 or not holes
        out += [[big] + holes] if len(solid) == 1 else [[c] for c in solid]; x += g.width + space * cap
    return out


root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
json.dump({"about": "Outlines with capital height 1, y down. Font: Plus Jakarta Sans SemiBold, SIL OFL 1.1", **{w: word(w, .06) for w in ("HALT rev A", "SWITCH MINI rev A", "CHARGE 6S rev A", "NEST STRIPS rev A", "NEST CONTROLLER rev A", "NEST SHELL rev A")}, "ORONETA": word("ORONETA", .5)}, open(root + "/shared/lettering.json", "w"))
