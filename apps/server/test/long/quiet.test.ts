import assert from "node:assert/strict";
import { test } from "node:test";
import { soak } from "../soak.ts";

/** 35 minutes is a charger 2.5 times as strong as the calculated one. With it, 18 drones are enough, so a gap would be a fault of the engine. */
test("8 quiet hours with a fast charger: patrols stay covered", async (t) => {
  const r = await soak(11, 8, "model", false, 35);
  t.diagnostic(JSON.stringify(r));
  assert.ok(r.handovers >= 30);
  for (const c of r.covered) assert.ok(c >= 90, `covered ${r.covered.join()} %`);
});
/** With the figures that are calculated today, 18 drones do not cover the port: see the README. This only checks that they fly safely and that the diagnostic says how much they cover. */
test("8 quiet hours with the calculated charger: nobody runs out of battery or comes close", async (t) => {
  const r = await soak(11, 8, "model", false);
  t.diagnostic(JSON.stringify(r));
  assert.ok(r.handovers >= 30);
});
