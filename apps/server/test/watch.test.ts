import assert from "node:assert/strict";
import { test } from "node:test";
import type { Route } from "@oroneta/contract";
import { PatrolLog } from "../src/watch.ts";
import { bench } from "./helpers.ts";

const line = { id: "RT-01" } as Route, round = { id: "RT-04", everyMin: 20 } as Route, T = 1_800_000_000_000, MIN = 60_000;

test("the share of the time with somebody there, and since when there is nobody", () => {
  const w = new PatrolLog(); w.see("RT-01", false, T);
  for (let s = 1; s <= 3600; s++) w.see("RT-01", s <= 2700, T + s * 1000);
  assert.deepEqual(w.list([line], T + 60 * MIN), [{ routeId: "RT-01", kind: "continuous", windowMin: 60, pct: 75, emptySince: T + 2701_000 }]);
  for (let s = 3601; s <= 10 * 3600; s++) w.see("RT-01", true, T + s * 1000);
  const [x] = w.list([line], T + 600 * MIN); assert.equal(x!.windowMin, 240); assert.ok(x!.pct >= 99); assert.equal(x!.emptySince, undefined);
});
test("rounds: how many were due and how many were flown", () => {
  const w = new PatrolLog(); w.see("RT-04", false, T); w.round("RT-04", T + 15 * MIN); w.round("RT-04", T + 38 * MIN);
  assert.deepEqual(w.list([round], T + 85 * MIN), [{ routeId: "RT-04", kind: "rounds", windowMin: 85, pct: 50, done: 2, due: 4, lastAt: T + 38 * MIN }]);
});
test("a drone on its way to a patrol does not count, and Mirador gets the figures", async () => {
  const b = await bench();
  try {
    const of = () => b.app.bandada.snapshot(1).patrols!;
    await b.run(5); assert.ok(of().filter((w) => w.kind === "continuous").every((w) => w.emptySince && w.pct === 0));
    assert.equal(of().length, b.app.bandada.routes.length);
    assert.ok(await b.until(() => of().some((w) => w.kind === "continuous" && !w.emptySince), 300));
    const on = of().find((w) => w.kind === "continuous" && !w.emptySince)!, crew = b.app.bandada.dutyCrew(on.routeId);
    assert.ok(crew.some((id) => ["route", "hold"].includes(b.app.bandada.known.get(id)!.state!.mode)));
    b.app.bandada.order({ op: "RETURN", to: { all: true } }, "t"); await b.run(60);
    assert.ok(of().filter((w) => w.kind === "continuous").every((w) => w.emptySince), "sent home: nobody is there");
  } finally { b.app.close(); }
});
test("a round that is late gives a warning, and it goes an hour after the last miss", () => {
  const w = new PatrolLog(), go = (a: number, b: number) => { for (let m = a; m <= b; m++) w.see("RT-04", false, T + m * MIN, 20); };
  go(0, 30); assert.equal(w.behind("RT-04", T + 30 * MIN), null);
  go(31, 31); assert.deepEqual(w.behind("RT-04", T + 31 * MIN), { since: T + 31 * MIN, late: true });
  for (let r = 40; r <= 120; r += 20) { w.round("RT-04", T + r * MIN); go(r, r + 19); if (r === 40) assert.deepEqual(w.behind("RT-04", T + 59 * MIN), { since: T + 31 * MIN, late: false }); }
  assert.equal(w.behind("RT-04", T + 139 * MIN), null);
  const q = new PatrolLog(); for (let s = 0; s <= 300; s++) q.see("RT-03", s > 60, T + s * 1000); assert.equal(q.behind("RT-03", T + 300_000), null);
  for (let s = 301; s <= 500; s++) q.see("RT-03", false, T + s * 1000); assert.equal(q.behind("RT-03", T + 500_000)!.late, true);
});
test("what was late is said with its minutes, also when it is over", () => {
  const w = new PatrolLog(); for (let m = 0; m <= 52; m++) w.see("RT-04", false, T + m * MIN, 20);
  w.round("RT-04", T + 52 * MIN, 20); assert.deepEqual(w.slips("RT-04", T + 53 * MIN), [32]);
  w.round("RT-04", T + 75 * MIN, 20); assert.deepEqual(w.slips("RT-04", T + 76 * MIN), [32], "three minutes more is not late"); assert.deepEqual(w.slips("RT-04", T + 113 * MIN), []);
  const q = new PatrolLog(); for (let s = 0; s <= 900; s++) q.see("RT-03", s < 200 || s > 500, T + s * 1000); assert.deepEqual(q.slips("RT-03", T + 900_000), [5]);
});
test("when the drones of a patrol cannot fly, the operator reads which one, since when and why; the others are not mentioned", async () => {
  const b = await bench();
  try {
    const k = b.app.bandada, warned = () => k.patrols().filter((w) => w.warning);
    await b.run(2400); assert.deepEqual(warned(), [], "on a quiet day there is none");
    for (const x of k.known.values()) if (x.model.code === "QN210") x.restUntil = Infinity;
    assert.ok(await b.until(() => warned().length > 0, 3600));
    assert.deepEqual(warned().map((w) => w.routeId), ["RT-05"]); assert.match(warned()[0]!.warning!.text, /^High watch: Rounds every 30 min cannot be kept now\. Last round 4\d min ago\./);
    assert.ok(b.log.some((e) => e.action === "Patrol not kept")); assert.ok(k.snapshot(1).patrols!.some((w) => w.warning));
    for (const x of k.known.values()) x.restUntil = 0;
    assert.ok(await b.until(() => warned().length === 0, 3 * 3600)); assert.ok(b.log.some((e) => e.action === "Patrol kept again"));
  } finally { b.app.close(); }
});
