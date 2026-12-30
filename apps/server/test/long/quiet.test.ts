import assert from "node:assert/strict";
import { test } from "node:test";
import { crowdedPort } from "../fleet.ts";
import { soak } from "../soak.ts";

/** The option of four patrols without a pause, that 18 drones cannot keep: see the README. Chosen with 10 runs each (seeds 11 to 20). With 24 drones at 20 C the lowest of the 10 was 89 %, with or without the shells of the nests: too close. A gap here is a fault of the engine, or worse figures in spec/fleet.json. */
for (const [hot, extra] of [[false, { "NI-01": 1, "NI-03": 1, "NI-04": 2, "NI-05": 1, "NI-08": 2 }], [true, { "NI-01": 2, "NI-02": 1, "NI-03": 2, "NI-04": 1, "NI-05": 1, "NI-08": 3 }]] as const) {
  const site = crowdedPort(extra);
  test(`8 quiet hours at ${hot ? 35 : 20} C with ${site.drones.length} drones: patrols stay covered`, async (t) => {
    const r = await soak(11, 8, "model", false, { hot, site });
    t.diagnostic(JSON.stringify(r));
    assert.ok(r.handovers >= 30);
    for (const c of r.covered) assert.ok(c >= 95, `covered ${r.covered.join()} %`);
  });
}
