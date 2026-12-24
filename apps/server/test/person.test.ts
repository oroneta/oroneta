/** The order of a person wins over the patrols of the server. */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { SimDrone } from "../src/ave.ts";
import { dist } from "../src/geo.ts";
import { bench, sim } from "./helpers.ts";

/** Ave needs seconds to start its motors. A stop in that time leaves it in its nest (firmware/ave/core/ave.c). The simulated drone takes off at once, so here it is told to do the same. */
function slowMotors(d: SimDrone): () => boolean {
  const x = d as unknown as { mode: string; alt: number; setMode(m: string, now: number): void }, set = x.setMode.bind(d);
  let stayed = false;
  x.setMode = (m, now) => { if (m === "hold" && x.mode === "takeoff") { stayed = true; x.alt = 0; set("nest", now); } else set(m, now); };
  return () => stayed;
}
/** Found by `make -C firmware chain`: the stop that goes before the new order leaves the drone in its nest, and the server took that for the end of the order. */
for (const wait of [0, 1, 2, 3, 4, 6]) test(`GO to a drone that the server called for a patrol ${wait} s before`, async (t) => {
  const b = await bench();
  try {
    const called = () => b.app.bandada.dispatch.orders.flatMap((o) => o.op === "ROUTE" && "drones" in o.to ? o.to.drones : []).find((x) => sim(b, x).mode === "nest" && !sim(b, x).air.indoor);
    assert.ok(await b.until(() => called() !== undefined, 120), "the server calls one");
    const id = called()!, d = sim(b, id), stayed = slowMotors(d); await b.run(wait);
    const pos = b.app.world.frame.toLatLon({ x: d.at.x + 60, y: d.at.y + 60 }), at = b.app.now;
    const goal = b.app.world.frame.toXY(pos), go = b.app.bandada.order({ op: "GO", to: { drones: [id] }, pos, ttlS: 90 }, "operator@test.example");
    let near = Infinity;
    assert.ok(await b.until(() => { near = Math.min(near, dist(d.at, goal)); return go.replies.some((r) => r.result === "Done"); }, 180), `${go.status}: ${JSON.stringify(go.replies)}`);
    assert.ok(near < 5, `${near.toFixed(0)} m from the place`);
    const others = b.app.bandada.dispatch.orders.filter((o) => o.by === "Bandada" && ["ROUTE", "GO", "ORBIT"].includes(o.op) && o.at > at && o.at < go.replies.find((r) => r.result === "Done")!.at && "drones" in o.to && o.to.drones.includes(id));
    assert.deepEqual(others.map((o) => o.id), [], "the server does not call it again");
    t.diagnostic(stayed() ? "it stayed in its nest first" : "no stop during the take-off");
  } finally { b.app.close(); }
});
