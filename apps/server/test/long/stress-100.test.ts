import assert from "node:assert/strict";
import { test } from "node:test";
import { stress } from "../../scripts/stress.ts";
import { TOO_CLOSE_M } from "../../src/separation.ts";

test("100 drones in the air at once over 24 km2: nobody comes close", async (t) => {
  const r = await stress(100, 10, "model", 6000, 4000, 7);
  t.diagnostic(JSON.stringify(r));
  assert.ok(r.inTheAir.mean > 95, `${r.inTheAir.mean} in the air`);
  assert.ok(r.closestM >= TOO_CLOSE_M, `${r.closestM} m: ${r.pair}`);
  assert.equal(r.away, 0);
  assert.ok(r.lowestBattery > 5);
});
