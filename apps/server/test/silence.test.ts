/** Everybody loses the radio at the same moment. Nobody can ask anybody: each one goes home by the lines that the server reserved for it and sent before it left (spec/HOME.md). */
import assert from "node:assert/strict";
import { test } from "node:test";
import { crowd } from "../src/crowd.ts";
import { portFile } from "../src/node.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";
import { bench, stray, type Bench } from "./helpers.ts";

const dark = (b: Bench) => { const c = b.app.cielo as unknown as { power(t: unknown, on: boolean): void; towers: unknown[] }; for (const t of c.towers) c.power(t, false); };
/** Orders that a drone has not answered yet, or that wait for it to stop. */
const changing = (b: Bench) => b.app.bandada.dispatch.orders.filter((o) => (o.status === "queued" || o.status === "sent") && ["GO", "ORBIT", "ROUTE"].includes(o.op)).length;

/** seed, and how many flights are being changed when the radio goes. */
for (const [seed, least] of [[3, 0], [4, 3], [9, 3], [7, 3], [8, 3], [10, 3]] as const) test(`a port with 60 drones goes silent${least ? ` with ${least} or more flights in the middle of a change` : ""}, seed ${seed}`, async (t) => {
  const b = await bench({ site: crowd(portFile(), 60), seed });
  try {
    await b.run(300 + 37 * seed);
    /* A person sends some of them somewhere else, and the radio goes a moment later. */
    if (least) {
      for (const d of b.app.cielo!.drones.filter((x) => x.mode === "route" && !x.air.indoor)) {
        const goal = d.air.nearestFree({ x: d.at.x + 90, y: d.at.y + 40 });
        if (goal) try { b.app.bandada.order({ op: "GO", to: { drones: [d.spec.id] }, pos: b.app.world.frame.toLatLon(goal), ttlS: 90 }, "t"); } catch { /* No free lines there. */ }
        if (changing(b) >= least + 3) break;
      }
      await b.run(Math.min(2, seed - 3));
      assert.ok(changing(b) >= least, `${changing(b)} changes at the same time`);
    }
    const up = b.app.cielo!.drones.filter((d) => d.flying && !d.air.indoor), n = up.length, busy = changing(b);
    assert.ok(n >= 12, `${n} in the air`);
    b.worst.sep = Infinity;
    dark(b);
    let worst = { m: 0, who: "" };
    for (let s = 0; s < 900 && up.some((d) => d.flying); s++) { await b.run(1); const x = stray(b); if (x.m > worst.m) worst = x; }
    t.diagnostic(`${n} in the air, ${busy} changes, closest ${b.worst.sep.toFixed(1)} m, off their lines ${worst.m.toFixed(1)} m`);
    assert.ok(up.every((d) => !d.flying), "all of them are home");
    assert.ok(worst.m < 2.5, `${worst.m.toFixed(1)} m away from its lines: ${worst.who}`);
    assert.ok(b.worst.sep >= TOO_CLOSE_M, `${b.worst.sep.toFixed(2)} m: ${b.worst.pair}`);
    assert.ok(b.worst.battery > 5);
  } finally { b.app.close(); }
});
