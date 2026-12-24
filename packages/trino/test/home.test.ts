import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import * as T from "../src/index.ts";

/** Written by the firmware, with another encoder: spec/HOME.md. */
const all = JSON.parse(readFileSync(new URL("../../../spec/home-vectors.json", import.meta.url), "utf8")) as { cases: { name: string; shortId: number; wayId: number; parts: string[] }[]; fleet: { name: string; shortId: number; wayId: number; parts: string[] }[] };
const whole = (parts: T.HomePart[]): T.HomeWay => ({ corners: parts[0]!.corners, loop: parts[0]!.loop, nodes: parts.flatMap((p) => p.nodes) });

test("every way home of the vectors is read, and written again byte for byte", () => {
  assert.ok(all.cases.length > 100);
  for (const c of [...all.cases, ...all.fleet]) {
    const parts = c.parts.map((h) => T.decodeHomePart(T.fromHex(h))), w = whole(parts);
    assert.ok(parts.every((p, i) => p.part === i && p.parts === parts.length && p.shortId === c.shortId && p.wayId === c.wayId), c.name);
    assert.equal(T.homeCrc(w, parts[0]!.lat, parts[0]!.lon), parts[0]!.crc, c.name);
    assert.ok(T.endsInNest(w.nodes), c.name);
    assert.deepEqual(T.encodeHome(c.shortId, c.wayId, w).map(T.toHex), c.parts, c.name);
  }
});
test("a damaged part is refused", () => {
  const good = T.fromHex(all.cases.find((c) => c.parts.length > 1)!.parts[0]!), change = (at: number, v: number) => { const b = good.slice(); b[at] = v; return b; };
  T.decodeHomePart(good);
  for (const [what, b] of [["version", change(0, 2)], ["part beyond the last", change(7, 8)], ["no parts", change(8, 0)], ["nine parts", change(8, 9)], ["one corner", change(9, 1)], ["loop with no leg", change(10, good[9]! - 1)], ["short part that is not the last", good.slice(0, 20 + 7 * 21)], ["next beyond", change(26, 200)], ["cut", good.slice(0, 15)], ["empty", new Uint8Array()]] as const) assert.throws(() => T.decodeHomePart(b), T.TrinoError, what);
});
test("a way that goes round for ever, or is too long, is not written", () => {
  const p = { lat: 39, lon: 0 }, w = (next: number[], corners = 2, loop: number = T.NO_LOOP) => ({ corners, loop, nodes: next.map((n) => ({ ...p, next: n })) });
  T.encodeHome(7, 1, w([255, 255]));
  assert.throws(() => T.encodeHome(7, 1, w([1, 0])), T.TrinoError);
  assert.throws(() => T.encodeHome(7, 1, w([5, 255])), T.TrinoError);
  assert.throws(() => T.encodeHome(7, 0, w([255, 255])), T.TrinoError);
  assert.throws(() => T.encodeHome(7, 1, w([255, 255], 2, 1)), T.TrinoError);
  T.encodeHome(7, 1, w(new Array<number>(176).fill(255)));
  assert.throws(() => T.encodeHome(7, 1, w(new Array<number>(177).fill(255))), T.TrinoError);
});
test("the way id is two bytes at the end of the three orders that fly, and without it nothing changes", () => {
  const head = { id: 1, issuedAt: 2, ttlS: 60, dest: "one", target: 7 } as const, p = { lat: 39.75, lon: -0.17 };
  for (const o of [{ ...head, op: "GO", ...p, alt: 48, speed: 0 }, { ...head, op: "ORBIT", ...p, alt: 48, radius: 40, turns: 0 }, { ...head, op: "ROUTE", routeId: 3, turns: 1 }] as T.TrinoOrder[]) {
    const without = T.encodeOrder(o), b = T.encodeOrder({ ...o, wayId: 0x1234 } as T.TrinoOrder);
    assert.equal(T.toHex(b), T.toHex(without) + "1234");
    assert.equal((T.decodeOrder(b) as { wayId?: number }).wayId, 0x1234);
    assert.ok(!("wayId" in T.decodeOrder(without)));
    assert.throws(() => T.decodeOrder(T.fromHex(T.toHex(without) + "0000")), T.TrinoError);
  }
  assert.throws(() => T.decodeOrder(T.fromHex(T.toHex(T.encodeOrder({ ...head, op: "HOLD" })) + "0001")), T.TrinoError);
});
