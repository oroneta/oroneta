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
