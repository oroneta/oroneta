import assert from "node:assert/strict";
import { test } from "node:test";
import { crowdedPort } from "../fleet.ts";
import { soak } from "../soak.ts";

/** With the calculated flight and charge times, 18 drones do not cover the port: see the README. These are the smallest fleets found that do. A gap here is a fault of the engine, or worse figures in spec/fleet.json. */
for (const [hot, extra] of [[false, { "NI-01": 1, "NI-03": 2, "NI-04": 1, "NI-05": 1 }], [true, { "NI-01": 1, "NI-02": 1, "NI-03": 3, "NI-04": 2, "NI-05": 2 }]] as const) {
  const site = crowdedPort(extra);
  test(`8 quiet hours at ${hot ? 35 : 20} C with ${site.drones.length} drones: patrols stay covered`, async (t) => {
    const r = await soak(11, 8, "model", false, { hot, site });
    t.diagnostic(JSON.stringify(r));
    assert.ok(r.handovers >= 30);
    for (const c of r.covered) assert.ok(c >= 95, `covered ${r.covered.join()} %`);
  });
}
test("8 quiet hours with the 18 drones of the port: safe, and it says how much is covered", async (t) => {
  const r = await soak(11, 8, "model", false);
  t.diagnostic(JSON.stringify(r));
  assert.ok(r.handovers >= 30);
});
