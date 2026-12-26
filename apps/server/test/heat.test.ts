/** What the Micro does when its cells are hot: hardware/qn035/README.md, "Heat". Calculated there, nothing measured. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { bench, sim } from "./helpers.ts";

const spot = (b: Awaited<ReturnType<typeof bench>>) => b.app.world.frame.toLatLon({ x: 1000, y: 200 });

test("at 35 C a Micro comes home when its cells reach 43 C, and does not take off again while they are hot", async () => {
  const b = await bench({ radio: "model", hot: true });
  try {
    const m = sim(b, "micro-3"), go = (ttlS = 60) => b.app.bandada.order({ op: "GO", to: { drones: ["micro-3"] }, pos: spot(b), ttlS }, "test");
    await b.run(20);
    assert.equal(m.cellsC > 34 && m.cellsC < 37, true, `${m.cellsC}`);
    /* Only the cells may end this flight. */
    Object.defineProperty(m, "battery", { get: () => 95, set() {}, configurable: true });
    go(); assert.ok(await b.until(() => m.flying, 60));
    const from = b.app.now;
    assert.ok(await b.until(() => m.mode === "return", 900), "it comes home by itself");
    const min = (b.app.now - from) / 60_000;
    assert.ok(m.cellsC >= 43 && m.cellsC < 43.2 && min > 5.5 && min < 9, `${m.cellsC} C after ${min} minutes`);
    assert.ok(await b.until(() => m.mode === "nest", 200)); await b.run(10);
    const no = go(); assert.ok(await b.until(() => no.replies.length > 0, 30));
    assert.match(no.replies.at(-1)!.result, /too hot/); assert.equal(m.flying, false);
  } finally { b.app.close(); }
});
test("at 20 C its cells never stop it", async () => {
  const b = await bench({ radio: "model" });
  try {
    const m = sim(b, "micro-3"); let top = 0;
    for (let i = 0; i < 90; i++) { await b.run(60); top = Math.max(top, m.cellsC); }
    assert.ok(top < 40, `${top}`);
  } finally { b.app.close(); }
});
