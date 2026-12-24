/** A round that was counted went to every point of its line: that is what a customer is promised. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { dist } from "../src/geo.ts";
import { portFile } from "../src/node.ts";
import { bench } from "./helpers.ts";

test("18 drones: the perimeters every 20 minutes, the high watch every 30, and each round complete", async (t) => {
  const site = portFile(), every: Record<string, number> = { "RT-01": 20, "RT-02": 20, "RT-05": 30 };
  for (const r of site.routes) if (every[r.id]) r.everyMin = every[r.id]!;
  const b = await bench({ site, seed: 11 });
  try {
    const rounds = b.app.bandada.routes.filter((r) => r.everyMin && r.id !== "RT-06"), seen = new Map(rounds.map((r) => [r.id, new Set<number>()])), counted = new Map(rounds.map((r) => [r.id, 0]));
    for (let s = 0; s < 2 * 3600; s++) {
      await b.run(1);
      for (const r of rounds) {
        const crew = b.app.cielo!.drones.filter((d) => b.app.bandada.dutyCrew(r.id).includes(d.spec.id)), set = seen.get(r.id)!;
        r.points.forEach((p, i) => { const free = crew[0]?.air.nearestFree(b.app.world.frame.toXY(p.pos)); if (free && crew.some((d) => dist(d.at, free) < 12)) set.add(i); });
        const done = b.app.bandada.patrols().find((w) => w.routeId === r.id)!.done!;
        if (done > counted.get(r.id)!) { assert.equal(set.size, r.points.length, `${r.name}, round ${done}: ${[...set].join()}`); counted.set(r.id, done); set.clear(); }
      }
    }
    t.diagnostic(JSON.stringify(b.app.bandada.patrols()));
    for (const r of rounds) assert.ok(counted.get(r.id)! >= 120 / r.everyMin! - 1, `${r.name}: ${counted.get(r.id)} rounds`);
  } finally { b.app.close(); }
});
