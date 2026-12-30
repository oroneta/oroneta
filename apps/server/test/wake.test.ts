/** Two answers of Ave that are not a yes or a no: a Micro that was asleep, and a drone that could not land on its nest. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { RESULT } from "@oroneta/trino";
import { bench } from "./helpers.ts";

test("a Micro that was asleep gets the same order again when it has woken up", async () => {
  const b = await bench();
  try { await b.run(20);
    const d = b.app.cielo!.drones.find((x) => x.spec.id === "micro-1")!, k = b.app.bandada, inner = d as unknown as { obey: (o: { id: number }, ...x: unknown[]) => [number, number]; seen: Map<number, number> };
    const obey = inner.obey.bind(d), asked: { id: number; at: number }[] = [], at = d.at;
    let up = Infinity;
    /* Ave does not remember that answer. */
    const set = inner.seen.set.bind(inner.seen);
    inner.seen.set = (id, result) => (result === RESULT.noTime ? inner.seen : set(id, result));
    inner.obey = (o, ...x) => { asked.push({ id: o.id, at: b.app.now }); if (up === Infinity) up = b.app.now + 40_000; if (b.app.now >= up) return obey(o, ...x); return [RESULT.noTime, 40]; };
    const o = k.order({ op: "GO", to: { drones: ["micro-1"] }, pos: b.app.world.frame.toLatLon(d.air.nearestFree({ x: at.x + 120, y: at.y - 60 })!) }, "t");
    assert.equal(o.ttlS, 120);
    /* The shell of its nest opens first. */
    assert.ok(await b.until(() => o.replies.some((r) => r.result === "It is waking up"), 12), JSON.stringify(o.replies));
    assert.ok(await b.until(() => d.flying, 60));
    assert.equal(asked.length, 2, "nobody asks while it wakes up");
    assert.equal(asked[0]!.id, asked[1]!.id);
    assert.ok(asked[1]!.at - asked[0]!.at >= 40_000);
  } finally { b.app.close(); }
});

test("a drone that landed beside its nest stays there until somebody puts it back", async () => {
  const b = await bench({ seed: 2 });
  try { await b.run(20);
    const k = b.app.bandada, d = b.app.cielo!.drones.find((x) => x.spec.id === "mini-1")!, view = () => k.drones().find((x) => x.id === "mini-1")!;
    const o = k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: b.app.world.frame.toLatLon(d.air.nearestFree({ x: d.at.x + 60, y: d.at.y - 60 })!) }, "t");
    assert.ok(await b.until(() => o.status === "accepted", 20));
    k.dispatch.reply({ shortId: d.spec.shortId, orderId: d.lastOrder!, result: RESULT.done, data: 1 }, 1, b.app.now);
    assert.equal(o.replies.at(-1)!.result, "It landed beside its nest");
    assert.ok(view().besideNest);
    assert.throws(() => k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: view().pos }, "t"), /beside its nest/);
    assert.ok(b.log.some((x) => x.action === "Landed beside its nest"));
    /* In the simulator it comes home by itself, and lands on its nest: that is what its state then says. */
    assert.ok(await b.until(() => view().besideNest === undefined, 600));
  } finally { b.app.close(); }
});
