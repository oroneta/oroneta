import assert from "node:assert/strict";
import { test } from "node:test";
import { bench } from "./helpers.ts";

test("a drone sees it too, but with the same kind of sensor: after three minutes a person decides, and the drones are free again", async () => {
  const b = await bench({ seed: 5 });
  try {
    await b.run(240); b.app.cielo!.trigger("intruder");
    const k = b.app.bandada; assert.ok(await b.until(() => k.incidents.length > 0, 90));
    const i = k.incidents[0]!, first = i.sources[0]!.sensor;
    /* Whatever another kind of sensor says is taken away. */
    const same = () => { i.sources = i.sources.filter((s) => s.sensor === first); if (i.proposal && i.confidence >= 80) { delete i.proposal; } i.confidence = Math.min(i.confidence, 66); };
    let from = 0;
    for (let s = 0; s < 900 && !(i.proposal && i.confidence < 80); s++) { await b.run(1); if (!i.sources.some((x) => !x.by.startsWith("CN"))) i.sources.push({ ...i.sources[0]!, by: "plus-1" }); if (!i.proposal || i.confidence >= 80) same(); if (!from && k.drones().some((d) => d.taskId === i.id && d.mode === "observe")) from = b.app.now; }
    assert.equal(i.proposal, "confirm"); assert.ok(i.confidence < 80, "it does not get surer by waiting"); assert.match(i.summary, /no other kind of sensor is sure/);
    assert.ok(b.app.now - from < 240_000, `${(b.app.now - from) / 1000} s`); assert.equal(i.state, "verifying", "a person decides");
    k.decide(i.id, "dismissed", undefined, "operator"); assert.ok(await b.until(() => i.assigned.length === 0, 400));
  } finally { b.app.close(); }
});
