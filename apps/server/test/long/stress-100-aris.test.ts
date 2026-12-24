import assert from "node:assert/strict";
import { test } from "node:test";
import { stress } from "../../scripts/stress.ts";
import { arisAvailable } from "../../src/node.ts";
import { TOO_CLOSE_M } from "../../src/separation.ts";

/** Seed 1 is the run where a drone was once 13 m off its lines: a replaced "return" was obeyed, and the route came 36 s later. test/late.test.ts has it in small. */
test("100 drones over the real ARIS code: nobody leaves its lines", { skip: arisAvailable() ? false : "radio/build/aris-air is not built" }, async (t) => {
  const r = await stress(100, 10, "aris", 6000, 4000, 1);
  t.diagnostic(JSON.stringify(r));
  assert.ok(r.inTheAir.mean > 90, `${r.inTheAir.mean} in the air`);
  assert.equal(r.away, 0);
  assert.ok(r.closestM >= TOO_CLOSE_M, `${r.closestM} m: ${r.pair}`);
});
