// SPDX-License-Identifier: MIT
/**
 * Writes spec/home-vectors.json: flights of the port with the lines that the real server reserves for them, as HOME messages, and the way home expected from many places.
 * It only reads the server. The encoder here is another one than trino.c, and what is expected comes from the server's own track, not from the message.
 *   node ave/test/homes.mts
 */
import { writeFileSync } from "node:fs";
import { AirspaceBook, type Airspace } from "../../../apps/server/src/airspace.ts";
import { onBoard, orbitRing } from "../../../apps/server/src/ave.ts";
import { Corridors, Lease, track, type Track } from "../../../apps/server/src/corridors.ts";
import { dist, lerp, pathLength, type P } from "../../../apps/server/src/geo.ts";
import { portWorld } from "../../../apps/server/src/node.ts";
import { Rng } from "../../../apps/server/src/rng.ts";
import { SEP_H, SEP_V, layers } from "../../../apps/server/src/separation.ts";
import type { DroneSpec } from "../../../apps/server/src/site.ts";

const w = portWorld(), book = new AirspaceBook(w), rng = new Rng(2601), NEST = 255, PART = 22, MOST = 176;
const e7 = (p: P): [number, number] => w.frame.toLatLon(p).map((v) => Math.round(v * 1e7)) as [number, number];

/** The points after a corner on its way home. */
const after = (t: Track, i: number): P[] => t.homes[i]!.map((l) => l.b);

interface Way { corners: P[]; loop: number; nodes: { p: P; next: number }[] }
/** Corners from..to of a track, as a tree. `loop`: counted from `from`, or 255. */
function tree(t: Track, from: number, to: number, loop: number): Way {
  const corners = t.corners.slice(from, to + 1), nodes: { p: P; next: number }[] = corners.map((p) => ({ p, next: NEST })), known = new Map<string, number>();
  corners.forEach((_, c) => {
    let next = NEST;
    for (const p of after(t, from + c).reverse()) {
      const key = `${p.x},${p.y},${next}`;
      if (!known.has(key)) { known.set(key, nodes.length); nodes.push({ p, next }); }
      next = known.get(key)!;
    }
    nodes[c]!.next = next;
  });
  return { corners, loop, nodes };
}
function crc16(b: Buffer): number { let c = 0xffff; for (const x of b) { c ^= x << 8; for (let i = 0; i < 8; i++) c = c & 0x8000 ? ((c << 1) ^ 0x1021) & 0xffff : (c << 1) & 0xffff; } return c; }
function encode(way: Way, shortId: number, id: number): string[] {
  const base = e7(way.nodes[0]!.p), body = way.nodes.map((n) => { const b = Buffer.alloc(7), q = e7(n.p); b.writeIntBE(q[0] - base[0], 0, 3); b.writeIntBE(q[1] - base[1], 3, 3); b[6] = n.next; return b; });
  const sum = Buffer.alloc(10); sum[0] = way.corners.length; sum[1] = way.loop; sum.writeInt32BE(base[0], 2); sum.writeInt32BE(base[1], 6);
  const crc = crc16(Buffer.concat([sum, ...body])), parts = Math.ceil(body.length / PART);
  return Array.from({ length: parts }, (_, k) => {
    const mine = body.slice(k * PART, (k + 1) * PART), h = Buffer.alloc(20);
    h[0] = 1; h.writeUInt16BE(shortId, 1); h.writeUInt16BE(id, 3); h.writeUInt16BE(crc, 5); h[7] = k; h[8] = parts; h[9] = way.corners.length; h[10] = way.loop; h[11] = mine.length; h.writeInt32BE(base[0], 12); h.writeInt32BE(base[1], 16);
    return Buffer.concat([h, ...mine]).toString("hex");
  });
}

/** From places along a leg: by the end of the leg from where home is closer. Where both cost the same, either is right, so it is not asked. */
function asked(t: Track, from: number, to: number, howMany: number) {
  const out: { leg: number; at: [number, number]; home: [number, number][] }[] = [];
  for (let k = 0; k < howMany * 4 && out.length < howMany; k++) {
    const i = Math.floor(rng.range(from, to)), a = t.corners[i]!, b = t.corners[i + 1]!, len = dist(a, b);
    if (len < 9) continue;
    const at = lerp(a, b, rng.range(4, len - 4) / len), ways = [[a, ...after(t, i)], [b, ...after(t, i + 1)]], cost = ways.map((x) => pathLength([at, ...x]));
    if (Math.abs(cost[0]! - cost[1]!) < 1) continue;
    out.push({ leg: i - from, at: e7(at), home: ways[cost[0]! < cost[1]! ? 0 : 1]!.map(e7) });
  }
  return out;
}

const heights = layers(w.maxAltM), out = w.drones.filter((d) => d.model !== "QN020");
const free = (a: Airspace): P => { for (;;) { const p = { x: rng.range(-1200, 1200), y: rng.range(-720, 760) }; if (!a.blocked(p)) return p; } };
const told = (t: Track, from: number, to: number) => t.way.slice(from, to).map((x) => e7(x.p));

const cases: object[] = [];
let id = 0, biggest = 0;
function add(name: string, d: DroneSpec, alt: number, op: string, t: Track, from: number, to: number, loop: number, points: [number, number][], extra: object = {}): boolean {
  const way = tree(t, from, to, loop);
  if (way.nodes.length > MOST || points.length > 96) return false;
  biggest = Math.max(biggest, way.nodes.length);
  cases.push({ name, shortId: d.shortId, wayId: ++id, alt, nest: e7(book.get(d, alt).pad), op, repeats: loop !== NEST, points, ...extra, parts: encode(way, d.shortId, id), asked: asked(t, from, to, 12) });
  return true;
}
/** What repeats goes in two orders on the same lines, as the server does. */
function both(name: string, d: DroneSpec, alt: number, op: string, t: Track, extra: object = {}): void {
  const n = t.way.findIndex((x) => x.work === 0), loopPts = told(t, n, t.way.length > n + 1 ? -1 : t.way.length);
  if (t.loop > 0) add(`${name}, the way there`, d, alt, "ROUTE", t, 0, t.loop, NEST, told(t, 0, n + 1));
  add(`${name}, what repeats`, d, alt, op, t, t.loop, t.corners.length - 1, 0, loopPts, extra);
}
for (let k = 0; k < 30; k++) {
  const d = rng.pick(out), alt = rng.pick(heights), a = book.get(d, alt);
  const go = track(a, a.pad, [free(a)], false);
  if (go) add(`${d.id} goes to a place from its nest`, d, alt, go.way.length === 1 ? "GO" : "ROUTE", go, 0, go.corners.length - 1, NEST, told(go, 0, go.way.length));
  const air = track(a, free(a), [free(a), free(a), free(a)], false);
  if (air) add(`${d.id}, already in the air, does three places`, d, alt, "ROUTE", air, 0, air.corners.length - 1, NEST, told(air, 0, air.way.length));
  const c = free(a), r = Math.round(rng.range(10, 60)), ring = orbitRing(c, r, a.pad);
  if (ring.every((p, i) => !a.blocked(p) && a.clear(p, ring[(i + 1) % ring.length]!))) { const t = track(a, a.pad, ring, true); if (t) both(`${d.id} goes round a place`, d, alt, "ORBIT", t, { centre: e7(c), radius: r }); }
}
for (const r of w.file.routes) {
  const d = out.find((x) => !r.models || r.models.includes(x.model));
  if (!d) continue;
  const alt = heights[4]!, a = book.get(d, alt), pts = r.points.map((x) => w.frame.toXY(x.pos)).filter((p) => !a.blocked(p)), t = pts.length > 1 ? track(a, a.pad, pts, true) : null;
  if (t) both(`patrol ${r.id}`, d, alt, "ROUTE", t);
}

/** Flights at the same time, on lines that the server gives together: as many as fit at each height. */
const c = new Corridors(), fleet: object[] = [], busy = new Set<string>();
for (const alt of heights.slice(0, 4)) for (let tries = 0, got = 0; tries < 600 && got < 5; tries++) {
  const d = rng.pick(out), a = book.get(d, alt);
  if (busy.has(d.id)) continue;
  const t = track(a, a.pad, [free(a), free(a), free(a)], false);
  if (!t || t.way.length > 96) continue;
  const l = new Lease(d.id, alt, false, t, 0), way = tree(t, 0, t.corners.length - 1, NEST);
  if (way.nodes.length > MOST || c.conflict(d.id, alt, false, l.lines)) continue;
  c.take(l); busy.add(d.id); got++;
  const metres = pathLength(t.corners);
  fleet.push({ name: d.id, shortId: d.shortId, wayId: 1, alt, metres: Math.round(metres), nest: e7(a.pad), points: told(t, 0, t.way.length), parts: encode(way, d.shortId, 1), lines: l.lines.map((x) => [e7(x.a), e7(x.b)]) });
}

writeFileSync(new URL("../../../spec/home-vectors.json", import.meta.url), JSON.stringify({
  _: "Ways home, written by firmware/ave/test/homes.mts from the reservations of apps/server. Do not edit by hand. The message: spec/HOME.md",
  how: { places: "[latitude, longitude] in 1e-7 degrees", parts: "the HOME message in hexadecimal, part by part", points: "the places of the order", asked: "a drone on that leg (corner leg to leg + 1), at that place, goes home by exactly those places. Up to 0.1 m of difference is rounding",
    fleet: `flights at the same time. Lines of two of them at the same height are ${SEP_H} m apart, and heights ${SEP_V} m` },
  fence: w.fence.map(e7), noFly: onBoard(w).map((z) => z.map(e7)), cases, fleet }, null, 0).replaceAll(/\},\{"name"/g, '},\n{"name"') + "\n");
console.log(`${cases.length} flights, ${cases.reduce<number>((n, x) => n + (x as { asked: unknown[] }).asked.length, 0)} places, ${fleet.length} at the same time, up to ${biggest} nodes, up to ${Math.max(...cases.map((x) => (x as { parts: string[] }).parts.length))} parts`);
