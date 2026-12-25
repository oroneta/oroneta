import assert from "node:assert/strict";
import { test } from "node:test";
import { Airspace, AirspaceBook, FENCE_MARGIN, columnR } from "../src/airspace.ts";
import { distToSegment, edgeDist, inside, segmentHits, type P } from "../src/geo.ts";
import { Rng } from "../src/rng.ts";
import { Corridors, Lease, track } from "../src/corridors.ts";
import { SENSOR, SEP_H, SEP_V, layers } from "../src/separation.ts";
import { portWorld } from "../src/node.ts";

const w = portWorld(), book = new AirspaceBook(w);
const noFly = w.zones.filter((z) => z.kind === "no_fly");

test("the flight limit is convex: the planner relies on it", () => {
  const f = w.fence, n = f.length;
  const turns = f.map((_, i) => { const a = f[i]!, b = f[(i + 1) % n]!, c = f[(i + 2) % n]!; return Math.sign((b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x)); });
  assert.equal(new Set(turns).size, 1);
});

test("distances come from the error of the sensors, and the heights fit under the limit", () => {
  assert.ok(SEP_H >= 2 * (4 * SENSOR.gnssM + SENSOR.gustM) && SEP_V >= 2 * (4 * SENSOR.baroM + SENSOR.heightHoldM));
  const h = layers(w.maxAltM);
  assert.ok(h.length >= 6 && h.at(-1)! + 4 * SENSOR.baroM < w.maxAltM);
  for (let i = 1; i < h.length; i++) assert.ok(h[i]! - h[i - 1]! >= SEP_V);
  for (const d of w.drones) if (d.model !== "QN020") assert.ok(h.includes(d.layerM), d.id);
});

test("two flights never share air: random reservations at one height keep their distance, ways home included", () => {
  const rng = new Rng(8), c = new Corridors(), out = w.drones.filter((d) => d.model !== "QN020"), free = (a: Airspace): P => { for (;;) { const p = { x: rng.range(-1200, 1200), y: rng.range(-720, 760) }; if (!a.blocked(p)) return p; } };
  const got: Lease[] = [];
  let refused = 0;
  for (let k = 0; k < 400; k++) {
    const d = rng.pick(out), a = book.get(d, 60), t = track(a, a.pad, [free(a), free(a)], false)!, l = new Lease(`${d.id}/${k}`, 60, false, t, 0);
    if (got.some((g) => g.drone.split("/")[0] === d.id) || c.conflict(l.drone, 60, false, l.lines)) { refused++; continue; }
    c.take(l); got.push(l);
  }
  assert.ok(got.length >= 2 && refused > 0, `${got.length} flights at one height`);
  for (const x of got) for (const y of got) if (x !== y) for (const m of x.lines) for (let f = 0; f <= 1; f += 0.1) assert.ok(y.off({ x: m.a.x + (m.b.x - m.a.x) * f, y: m.a.y + (m.b.y - m.a.y) * f }) >= SEP_H - 0.2);
});

test("a drone that turns round anywhere on its line goes home on reserved lines", () => {
  const rng = new Rng(9);
  for (const d of w.drones.filter((x) => x.model !== "QN020")) {
    const a = book.get(d);
    for (let k = 0; k < 10; k++) {
      const p = { x: rng.range(-1100, 1100), y: rng.range(-650, 700) };
      if (a.blocked(p)) continue;
      const l = new Lease(d.id, d.layerM, false, track(a, a.pad, [p], false)!, 0), way = [a.pad, ...a.leave(p)!];
      for (let i = 1; i < way.length; i++) for (let f = 0; f <= 1; f += 0.07) {
        let at: P = { x: way[i - 1]!.x + (way[i]!.x - way[i - 1]!.x) * f, y: way[i - 1]!.y + (way[i]!.y - way[i - 1]!.y) * f };
        for (const q of a.homeFromLeg(at, way[i - 1]!, way[i]!)) { for (let g = 0; g <= 1; g += 0.1) assert.ok(l.off({ x: at.x + (q.x - at.x) * g, y: at.y + (q.y - at.y) * g }) < 0.5, d.id); at = q; }
      }
    }
  }
});

test("nests, gates and route points can be reached", () => {
  for (const d of w.drones) {
    const a = book.get(d);
    assert.equal(a.blocked(a.gate), null, `${d.id}: gate`);
    for (const r of w.file.routes.filter((x) => x.models?.includes(d.model))) for (const [i, p] of r.points.entries()) {
      const q = w.frame.toXY(p.pos);
      assert.equal(a.blocked(q), null, `${d.id}, ${r.name}, point ${i + 1}`);
      assert.ok(a.leave(q), `${d.id}, ${r.name}, point ${i + 1}`);
    }
  }
});

test("no path crosses a no-fly zone, an obstacle or the limit", () => {
  const rng = new Rng(3);
  let paths = 0;
  for (const d of w.drones.filter((x) => x.model !== "QN020")) {
    const a = book.get(d), tall = w.zones.filter((z) => z.kind === "building" && z.heightM! + 8 > d.layerM);
    for (let k = 0; k < 60; k++) {
      const from: P = { x: rng.range(-1200, 1200), y: rng.range(-720, 760) }, to: P = { x: rng.range(-1200, 1200), y: rng.range(-720, 760) };
      if (a.blocked(from) || a.blocked(to)) continue;
      for (const way of [a.path(from, to), a.home(from).slice(0, -1)]) {
        assert.ok(way);
        paths++;
        let p = from;
        for (const q of way) {
          for (const z of [...noFly, ...tall]) assert.ok(!segmentHits(p, q, z.poly), `${d.id} crosses ${z.name}`);
          assert.ok(inside(q, w.fence) && edgeDist(q, w.fence) >= FENCE_MARGIN - 1e-6);
          p = q;
        }
      }
    }
  }
  assert.ok(paths > 800);
});

test("a target inside a no-fly zone has no path, and says why", () => {
  const a = book.get(w.byId.get("mini-1")!), c = { x: -360, y: -465 };
  assert.match(a.blocked(c)!, /Fuel tanks/);
  assert.equal(a.path(a.gate, c), null);
  assert.ok(a.nearestFree(c));
  assert.ok(a instanceof Airspace);
});

test("a line that goes in by one corner and out by another one touches the inside", () => {
  const square = [{ x: 0, y: 0 }, { x: 10, y: 0 }, { x: 10, y: 10 }, { x: 0, y: 10 }], hits = (ax: number, ay: number, bx: number, by: number) => segmentHits({ x: ax, y: ay }, { x: bx, y: by }, square);
  assert.ok(hits(-20, -20, 15, 15), "through two corners, and its middle is outside");
  assert.ok(hits(-20, -20, 10, 10)); assert.ok(hits(0, 0, 40, 40)); assert.ok(hits(0, 0, 10, 10));
  assert.ok(!hits(-5, 5, 8, -8), "it only touches a corner"); assert.ok(!hits(10, 10, 40, 40), "from a corner, away");
});
test("no patrol passes over the nest of somebody else, at any height", () => {
  let lines = 0;
  for (const d of w.drones) for (const alt of [24, 48, 96]) {
    const air = book.get(d, alt);
    if (air.indoor) continue;
    for (const r of w.file.routes) {
      const pts = r.points.map((x) => w.frame.toXY(x.pos)).filter((p) => !air.blocked(p)), t = pts.length ? track(air, air.pad, pts, true) : null;
      if (!t) continue;
      const all = [...t.corners.slice(1).map((q, i) => ({ a: t.corners[i]!, b: q })), ...t.homes.flat()];
      for (const n of w.nests.values()) if (n.id !== d.nest && n.size !== "XS") for (const l of all) { lines++; const m = distToSegment(n.xy, l.a, l.b); assert.ok(m > columnR(n.bays) - 0.5, `${d.id} on ${r.name} at ${alt} m: ${m.toFixed(1)} m from ${n.name}`); }
      /* Its own nest has other places: over them only with its way out and home. */
      const own = w.nests.get(d.nest)!;
      for (let i = 2; i < t.corners.length; i++) assert.ok(distToSegment(own.xy, t.corners[i - 1]!, t.corners[i]!) > columnR(own.bays) - 0.5, `${d.id} on ${r.name} flies over its own nest`);
    }
  }
  assert.ok(lines > 10_000, String(lines));
});
