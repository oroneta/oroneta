#!/usr/bin/env python3
"""seal.py <alliance-seal.svg>   Writes lib/alliance-seal.json: the seal of the ARIS Alliance as filled outlines, unchanged in shape. Needs fonttools and shapely.
The seal may be printed only on a model that the ARIS Alliance has verified: see ARIS-COMPLIANCE.md"""
import json, os, re, sys
import xml.etree.ElementTree as ET
import numpy as np
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

T = lambda s: [(k, [float(x) for x in re.findall(r"-?[\d.]+(?:e-?\d+)?", v)]) for k, v in re.findall(r"(\w+)\(([^)]*)\)", s or "")]


def matrix(s):
    m = np.eye(3)
    for k, v in T(s):
        if k == "translate": q = np.array([[1, 0, v[0]], [0, 1, v[1] if len(v) > 1 else 0], [0, 0, 1]])
        elif k == "scale": q = np.diag([v[0], v[-1], 1])
        elif k == "rotate": a = np.radians(v[0]); q = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        else: sys.exit("unknown transform " + k)
        m = m @ q
    return m


def lines(d):
    pen, out = RecordingPen(), []; parse_path(d, pen)
    for op, a in pen.value:
        if op == "moveTo": out.append([a[0]])
        elif op == "lineTo": out[-1].append(a[0])
        elif op == "closePath": out[-1].append(out[-1][0])
        elif op in ("qCurveTo", "curveTo"):
            p = [np.array(x, float) for x in (out[-1][-1],) + a]; n = len(p) - 1; assert n in (2, 3)
            for t in np.linspace(0, 1, 17)[1:]:
                q = p
                while len(q) > 1: q = [(1 - t) * u + t * v for u, v in zip(q, q[1:])]
                out[-1].append(tuple(q[0]))
    return out


found = []


def walk(e, m, style):
    m = m @ matrix(e.get("transform")); style = {**style, **{k: e.get(k) for k in ("fill", "stroke", "stroke-width") if e.get(k)}}; tag = e.tag.split("}")[-1]
    if tag in ("circle", "path"):
        s = float(style.get("stroke-width", 0)); drawn = style.get("stroke", "none") != "none"; put = lambda g: found.append(Polygon([(m @ (*p, 1))[:2] for p in g.exterior.coords], [[(m @ (*p, 1))[:2] for p in h.coords] for h in g.interiors]))
        if tag == "circle": shapes = [Point(float(e.get("cx")), float(e.get("cy"))).buffer(float(e.get("r")) + s / 2, 48).difference(Point(float(e.get("cx")), float(e.get("cy"))).buffer(float(e.get("r")) - s / 2, 48))]
        elif drawn: shapes = [LineString(l).buffer(s / 2, 6, cap_style="flat", join_style="round") for l in lines(e.get("d"))]
        else:
            g = Polygon()
            for l in lines(e.get("d")): g = g.symmetric_difference(Polygon(l).buffer(0))              # evenodd
            shapes = list(getattr(g, "geoms", [g]))
        for g in shapes: put(g)
    for c in e: walk(c, m, style)


walk(ET.parse(sys.argv[1]).getroot(), np.eye(3), {}); u = unary_union(found); r = lambda ring: [[round(x, 3), round(y, 3)] for x, y in ring.coords[:-1]]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
json.dump({"about": "Seal of the ARIS Alliance, y down. Mark of the ARIS Alliance: not covered by CERN-OHL-S. Only for a verified model", "polys": [[r(g.exterior)] + [r(h) for h in g.interiors] for g in u.geoms]}, open(root + "/lib/alliance-seal.json", "w"))
print(len(u.geoms), "shapes, box", [round(v, 2) for v in u.bounds])
