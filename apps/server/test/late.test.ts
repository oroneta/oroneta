/** Messages that arrive late, or in another order than they were sent. ARIS repeats a message until it gets its receipt, and keeps no order between two of them. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { TYPE, decodeOrder } from "@oroneta/trino";
import type { Radio, Send } from "../src/radio.ts";
import { dist } from "../src/geo.ts";
import { bench, sim, stray, type Bench } from "./helpers.ts";

/** Keeps the first order of this kind for a drone on the air some seconds more. */
function late(b: Bench, node: string, op: string, ms: number): () => boolean {
  const radio = (b.app.cielo as unknown as { radioEngine: Radio }).radioEngine, send = radio.send.bind(radio), due: { at: number; m: Send }[] = [], step = radio.step.bind(radio);
  let done = false;
  radio.send = (m) => { if (!done && m.to === node && m.type === TYPE.order && decodeOrder(m.bytes).op === op) { done = true; due.push({ at: b.app.now + ms, m }); } else send(m); };
  radio.step = (dt) => { for (const x of due.splice(0)) if (b.app.now >= x.at) send(x.m); else due.push(x); return step(dt); };
  return () => done && !due.length;
}
/** Found with 100 drones over the real ARIS code: a "return" that had been replaced arrived later than the order to stop, and the next flight began away from its lines. */
for (const [first, delay] of [["RETURN", 4000], ["RETURN", 9000], ["GO", 5000]] as const) test(`a replaced ${first} that arrives ${delay / 1000} s later does not take a drone off its lines`, async () => {
  const b = await bench();
  try {
    await b.run(60);
    /* Everybody home: the patrols wait ten minutes, and the air is free. */
    b.app.bandada.order({ op: "RETURN", to: { all: true } }, "t"); await b.run(180);
    const at = (x: number, y: number) => b.app.world.frame.toLatLon({ x, y }), d = sim(b, "micro-5"), to = { drones: ["micro-5"] };
    const go = b.app.bandada.order({ op: "GO", to, pos: at(-900, -300) }, "t");
    assert.ok(await b.until(() => go.status === "done", 240), go.status);
    await b.run(10);
    const arrived = late(b, d.nodeId, first, delay);
    b.app.bandada.order({ op: first, to, ...(first === "GO" ? { pos: at(-900, 100) } : {}), ttlS: 300 }, "t");
    const next = b.app.bandada.order({ op: "GO", to, pos: at(-1150, 0), ttlS: 90 }, "t");
    let worst = { m: 0, who: "" };
    for (let s = 0; s < 200 && next.status !== "done"; s++) { await b.run(1); const x = stray(b); if (x.m > worst.m) worst = x; }
    assert.ok(arrived(), "the first one did arrive");
    assert.equal(next.status, "done");
    assert.ok(dist(d.at, { x: -1150, y: 0 }) < 5);
    assert.ok(worst.m < 2.5, `${worst.m.toFixed(1)} m: ${worst.who}`);
    assert.equal(b.log.filter((e) => e.action.startsWith("Drone away")).length, 0);
  } finally { b.app.close(); }
});
