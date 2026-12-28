/** After "False alarm": what stays quiet, for how long, and what never does. */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { AlertClass } from "@oroneta/contract";
import { TYPE, encodeAlert, type TrinoSensor } from "@oroneta/trino";
import { bench, open, type Bench } from "./helpers.ts";

const PLACE = { x: -300, y: 420 };
/** Alerts as a device sends them, with nothing really there. */
function voice(b: Bench) {
  let id = 5000;
  const w = b.app.world, towers = w.sentinels;
  return (tower: number, cls: AlertClass, confidence = 60, o: { at?: number; sensor?: TrinoSensor; dx?: number } = {}) => {
    const by = towers[tower]!, [lat, lon] = w.frame.toLatLon({ x: PLACE.x + (o.dx ?? 0), y: PLACE.y });
    b.app.field.events.uplink({ sentinel: by.id, type: TYPE.alert, bytes: encodeAlert({ shortId: by.shortId, id: ++id, class: cls, confidence, lat, lon, time: Math.floor((o.at ?? b.app.now) / 1000), sensor: o.sensor ?? "camera360", errorM: 9 }), hops: 0, snr: 0, layer: "bandada", at: b.app.now, latencyMs: 0 });
  };
}
const quiet = (b: Bench) => b.log.filter((e) => e.action === "Alerts kept quiet");
async function run(f: (b: Bench, say: ReturnType<typeof voice>) => Promise<void>) { const b = await bench(); try { await b.run(60); await f(b, voice(b)); } finally { b.app.close(); } }

test("a person: the same eyes stay quiet for 10 minutes, and that is logged once", () => run(async (b, say) => {
  const k = b.app.bandada;
  say(0, "person"); const [i] = open(b); k.decide(i!.id, "dismissed", undefined, "ana");
  assert.equal(i!.quietUntil, b.app.now + 600_000);
  for (let n = 0; n < 9; n++) { await b.run(60); say(0, "person"); }
  assert.equal(open(b).length, 0); assert.equal(quiet(b).length, 1); assert.equal(quiet(b)[0]!.detail.incident, i!.id);
  await b.run(70); say(0, "person"); assert.equal(open(b).length, 1, "after the 10 minutes it opens");
}));
test("a person: another device, or one that is clearly surer, breaks the silence", () => run(async (b, say) => {
  const k = b.app.bandada, judge = () => k.decide(open(b)[0]!.id, "dismissed", undefined, "ana");
  say(0, "person", 60); judge(); await b.run(5);
  say(0, "person", 74); assert.equal(open(b).length, 0, "a little surer is not enough");
  say(0, "person", 75); assert.equal(open(b).length, 1); judge(); await b.run(5);
  say(0, "person", 80); assert.equal(open(b).length, 0);
  say(1, "person", 40); assert.equal(open(b).length, 1, "somebody else sees it");
}));
test("fire is never silenced: the same camera opens it again after 2 minutes, another device at once", () => run(async (b, say) => {
  const k = b.app.bandada, judge = () => k.decide(open(b)[0]!.id, "dismissed", undefined, "ana");
  say(0, "smoke", 60); judge();
  let opened = 0; const from = b.app.now;
  while (!opened && b.app.now - from < 600_000) { await b.run(10); say(0, "fire", 60); if (open(b).length) opened = b.app.now; }
  assert.ok(opened && opened - from >= 120_000 && opened - from <= 135_000, `after ${(opened - from) / 1000} s`); assert.equal(quiet(b).length, 1);
  await b.run(125); judge(); await b.run(2);
  say(1, "smoke", 40); assert.equal(open(b).length, 1, "another device, more than 2 minutes after it opened");
}));
test("fire: many devices together open one incident every 2 minutes at most", () => run(async (b, say) => {
  const k = b.app.bandada, times: number[] = [];
  for (let s = 0; s < 900; s += 5) { for (let t = 0; t < 4; t++) say(t, "fire", 70); for (const i of open(b)) { times.push(b.app.now); k.decide(i.id, "dismissed", undefined, "ana"); } await b.run(5); }
  assert.ok(times.length >= 6, `${times.length}`); assert.ok(times.every((t, n) => !n || t - times[n - 1]! >= 120_000), times.join());
}));
test("a late copy of what was already judged opens nothing", () => run(async (b, say) => {
  say(0, "fire"); const seen = b.app.now; await b.run(20); b.app.bandada.decide(open(b)[0]!.id, "dismissed", undefined, "ana");
  await b.run(5); say(0, "fire", 90, { at: seen + 5000 }); assert.equal(open(b).length, 0);
}));
test("clearing the faults of the simulator silences nothing", () => run(async (b, say) => {
  say(0, "person"); say(0, "fire", 60, { dx: 400 }); assert.equal(open(b).length, 2); await b.run(3); b.app.bandada.closeAll("ana", "Simulator reset"); assert.equal(open(b).length, 0);
  assert.ok(b.app.bandada.incidents.every((i) => i.quietUntil === undefined));
  await b.run(2); say(0, "person"); say(0, "fire", 60, { dx: 400 }); assert.equal(open(b).length, 2); assert.equal(quiet(b).length, 0);
}));
test("a real fire that was marked as a false alarm comes back by itself", async () => {
  const b = await bench();
  try {
    await b.run(120); b.app.cielo!.trigger("fire"); assert.ok(await b.until(() => open(b).length > 0, 240));
    const i = open(b)[0]!; b.app.bandada.decide(i.id, "dismissed", undefined, "ana");
    assert.ok(await b.until(() => open(b).length > 0, 200), "it still burns, and it is said again");
  } finally { b.app.close(); }
});
test("open again: who and when stay written, and a drone goes to look", () => run(async (b, say) => {
  const k = b.app.bandada; say(0, "person", 70); const i = open(b)[0]!;
  assert.throws(() => k.reopen(i.id, "ana"), /already open/);
  k.decide(i.id, "dismissed", "A cat", "ana"); const when = b.app.now; await b.run(30); k.reopen(i.id, "luis");
  assert.ok(open(b).includes(i)); assert.deepEqual([i.decidedBy, i.decidedAt, i.note, i.quietUntil], [undefined, undefined, undefined, undefined]);
  assert.deepEqual(i.history, [{ at: when, by: "ana", what: "dismissed", note: "A cat" }, { at: b.app.now, by: "luis", what: "reopened" }]);
  const e = b.log.find((x) => x.action === "Incident opened again")!; assert.equal(e.actor, "luis"); assert.equal(e.detail.incident, i.id);
  assert.ok(await b.until(() => i.assigned.length > 0, 120)); assert.ok(i.arrives && i.arrives.at > b.app.now - 5000);
  assert.ok(await b.until(() => !i.arrives, 300), "gone when it is there");
  k.decide(i.id, "confirmed", undefined, "ana"); assert.throws(() => k.reopen(i.id, "ana"), /was confirmed/); assert.throws(() => k.reopen("I-9999", "ana"), /does not exist/);
}));
