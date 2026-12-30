import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import * as T from "../src/index.ts";

type F = Record<string, any>;
interface Vec { name: string; msg: string; type: number; hex: string; fields: F }
const all = JSON.parse(readFileSync(new URL("../../../spec/trino-vectors.json", import.meta.url), "utf8")) as { good: Vec[]; bad: Vec[]; lenient: Vec[] };
const e7 = (x: number) => Math.round(x * 1e7);
const dest = ["all", "one", "group"];

/** Our objects in the raw units of the vectors. */
const read: Record<string, (b: Uint8Array) => F> = {
  state: (b) => { const s = T.decodeState(b); return { lat_e7: s.lat === undefined ? undefined : e7(s.lat), lon_e7: s.lon === undefined ? undefined : e7(s.lon), alt_cm: Math.round(s.alt * 100), speed_cms: Math.round(s.speed * 100), dir_ddeg: Math.round(s.direction * 10), battery: s.battery, mode: T.MODES.indexOf(s.mode), short_id: s.shortId, last_order: s.lastOrder, no_fly: s.noFly, charge: s.charge === undefined ? undefined : T.CHARGES[s.charge], charge_pct: s.chargePct, time: s.time, pilot: s.pilot && 1, off_mm: s.offMm, eyes: s.eyes === undefined ? undefined : T.EYES.indexOf(s.eyes) }; },
  order: (b) => {
    const o = T.decodeOrder(b) as F;
    return { op: T.OPS.indexOf(o.op) + 1, order_id: o.id, dest: dest.indexOf(o.dest), target: o.target, issued_at: o.issuedAt, ttl_s: o.ttlS,
      lat_e7: o.lat === undefined ? undefined : e7(o.lat), lon_e7: o.lon === undefined ? undefined : e7(o.lon), alt_m: o.alt, speed_dms: o.speed === undefined ? undefined : Math.round(o.speed * 10),
      radius_m: o.radius, turns: o.turns, route_id: o.routeId, bits: o.op === "SIGNAL" ? Number(o.light) + 2 * Number(o.speaker) : undefined, message_id: o.messageId };
  },
  reply: (b) => { const r = T.decodeReply(b); return { short_id: r.shortId, order_id: r.orderId, result: r.result, data: r.data }; },
  alert: (b) => { const a = T.decodeAlert(b); return { short_id: a.shortId, alert_id: a.id, class: T.CLASSES.indexOf(a.class) + 1, confidence: a.confidence, lat_e7: e7(a.lat), lon_e7: e7(a.lon), time: a.time, sensor: T.SENSORS.indexOf(a.sensor), error_m: a.errorM }; },
  beacon: (b) => { const x = T.decodeBeacon(b); return { time: x.time, flags: (x.internet ? 1 : 0) + (x.deaf ? 2 : 0) }; },
  route: (b) => { const r = T.decodeRoutePart(b); return { route_id: r.routeId, part: r.part, parts: r.parts, points: r.points.map((p) => ({ lat_e7: e7(p.lat), lon_e7: e7(p.lon), alt_m: p.alt, wait_s: p.holdS })) }; },
};
const again: Record<string, (b: Uint8Array) => Uint8Array> = {
  state: (b) => T.encodeState(T.decodeState(b)), order: (b) => T.encodeOrder(T.decodeOrder(b)), reply: (b) => T.encodeReply(T.decodeReply(b)),
  alert: (b) => T.encodeAlert(T.decodeAlert(b)), beacon: (b) => T.encodeBeacon(T.decodeBeacon(b)), route: (b) => T.encodeRoutePart(T.decodeRoutePart(b)),
};
const clean = (o: F) => JSON.parse(JSON.stringify(o)) as F;

for (const v of all.good) test(`good: ${v.name}`, () => {
  assert.equal(T.TYPE[v.msg as keyof typeof T.TYPE], v.type);
  assert.deepEqual(clean(read[v.msg]!(T.fromHex(v.hex))), v.fields);
  assert.equal(T.toHex(again[v.msg]!(T.fromHex(v.hex))), v.hex);
});
for (const v of all.bad) test(`bad: ${v.name}`, () => { assert.throws(() => read[v.msg]!(T.fromHex(v.hex)), T.TrinoError); });
for (const v of all.lenient) test(`lenient: ${v.name}`, () => {
  const got = clean(read[v.msg]!(T.fromHex(v.hex)));
  for (const [k, x] of Object.entries(v.fields)) assert.deepEqual(got[k], x, k);
});
test("a long route is split into parts of 12", () => {
  const pts = Array.from({ length: 30 }, (_, i) => ({ lat: 39 + i / 1000, lon: 0, alt: 30, holdS: i }));
  const parts = T.encodeRoute(9, pts).map(T.decodeRoutePart);
  assert.deepEqual(parts.map((p) => p.points.length), [12, 12, 6]);
  assert.throws(() => T.encodeRoute(9, Array.from({ length: 97 }, () => pts[0]!)), T.TrinoError);
});

test("eyes: another value is malformed", () => {
  const b = T.encodeState({ shortId: 7, mode: "hold", battery: 50, alt: 0, speed: 0, direction: 0, eyes: "off" });
  assert.equal(T.decodeState(b).eyes, "off"); b[b.length - 1] = 4; assert.throws(() => T.decodeState(b), /eyes/); b[b.length - 1] = 255; assert.throws(() => T.decodeState(b), /eyes/);
});

test("charge: the numbers of the board, and another value is malformed", () => {
  const base = { shortId: 9, mode: "nest", battery: 50, alt: 0, speed: 0, direction: 0 } as const;
  for (const [name, n] of Object.entries(T.CHARGES)) {
    const b = T.encodeState({ ...base, charge: name as T.TrinoCharge, chargePct: 100 }), s = T.decodeState(b);
    assert.deepEqual([s.charge, s.chargePct, b[b.length - 4]], [name, 100, n]);
  }
  const b = T.encodeState({ ...base, charge: "hot", chargePct: 0 });
  for (const x of [5, 10, 16, 255]) { b[b.length - 4] = x; assert.throws(() => T.decodeState(b), /charge/); }
  b[b.length - 4] = 2;
  for (const x of [101, 200]) { b[b.length - 1] = x; assert.throws(() => T.decodeState(b), /charge/); }
  assert.equal(T.decodeState(T.encodeState(base)).charge, undefined);
});
test("beacon: a Centinela that hears nobody says so in bit 1", () => {
  assert.equal(T.encodeBeacon({ time: 1, internet: true, deaf: true })[5], 3);
  assert.deepEqual(T.decodeBeacon(T.encodeBeacon({ time: 1, internet: false, deaf: true })), { time: 1, internet: false, deaf: true });
});
