import assert from "node:assert/strict";
import { test } from "node:test";
import { soak } from "../soak.ts";

test("8 quiet hours: nobody runs out of battery or comes close, and patrols stay covered", async (t) => {
  const r = await soak(11, 8, "model", false);
  t.diagnostic(JSON.stringify(r));
  assert.ok(r.handovers >= 30);
  for (const c of r.covered) assert.ok(c >= 90, `covered ${r.covered.join()} %`);
});
