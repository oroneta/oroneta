#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""spec/home-vectors.json as C tables for test_way.c."""
import json, sys

d = json.load(open(sys.argv[1]))
P = lambda p: "{%d,%d}" % tuple(p)
print("/* Written by homes_to_c.py */")
print("typedef struct { const uint8_t *p; int n; } bytes_t;")
print("typedef struct { int leg; ave_place_t at; const ave_place_t *home; int n; } asked_t;")
print("typedef struct { const char *name; int short_id, way_id, alt; ave_place_t nest; int op; bool repeats; const ave_place_t *points; int n_points; ave_place_t centre; int radius; const bytes_t *parts; int n_parts; const asked_t *asked; int n_asked; const ave_place_t *lines; int n_lines; } flight_t;")
print("static const ave_place_t FENCE[] = {%s};" % ",".join(map(P, d["fence"])))
print("static const ave_place_t NO_FLY[] = {%s};" % ",".join(P(p) for z in d["noFly"] for p in z))
end, ends = 0, []
for z in d["noFly"]:
    end += len(z)
    ends.append(end)
print("static const uint8_t NO_FLY_END[] = {%s};" % ",".join(map(str, ends)))
OP = {"GO": 1, "ORBIT": 5, "ROUTE": 6}


def table(prefix, rows):
    out = []
    for i, c in enumerate(rows):
        t = f"{prefix}{i}"
        print("static const ave_place_t %s_p[] = {%s};" % (t, ",".join(map(P, c["points"]))))
        for k, h in enumerate(c["parts"]):
            print("static const uint8_t %s_h%d[] = {%s};" % (t, k, ",".join(map(str, bytes.fromhex(h)))))
        print("static const bytes_t %s_h[] = {%s};" % (t, ",".join("{%s_h%d,%d}" % (t, k, len(h) // 2) for k, h in enumerate(c["parts"]))))
        asked, lines = c.get("asked", []), [p for l in c.get("lines", []) for p in l]
        for k, a in enumerate(asked):
            print("static const ave_place_t %s_a%d[] = {%s};" % (t, k, ",".join(map(P, a["home"]))))
        print("static const asked_t %s_a[] = {%s};" % (t, ",".join("{%d,%s,%s_a%d,%d}" % (a["leg"], P(a["at"]), t, k, len(a["home"])) for k, a in enumerate(asked)) or "{0}"))
        print("static const ave_place_t %s_l[] = {%s};" % (t, ",".join(map(P, lines)) or "{0}"))
        out.append('{%s,%d,%d,%d,%s,%d,%d,%s_p,%d,%s,%d,%s_h,%d,%s_a,%d,%s_l,%d}' % (json.dumps(c["name"]), c["shortId"], c["wayId"], c["alt"], P(c["nest"]), OP[c.get("op", "ROUTE")], c.get("repeats", False), t,
              len(c["points"]), P(c.get("centre", [0, 0])), c.get("radius", 0), t, len(c["parts"]), t, len(asked), t, len(lines) // 2))
    print("static const flight_t %s[] = {%s};" % (prefix, ",\n".join(out)))


table("CASES", d["cases"])
table("FLEET", d["fleet"])
