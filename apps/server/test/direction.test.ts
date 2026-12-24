/** An alert that knows only a direction is not a place: no drone goes there and no zone is decided with it. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { DIRECTION_ONLY, TYPE, encodeAlert } from "@oroneta/trino";
import { bearing, type P } from "../src/geo.ts";
import { bench } from "./helpers.ts";

test("direction only: it waits without a drone until somebody sees the place", async () => {
  const b = await bench({ radio: "model" });
  try {
    await b.run(60);
    const w = b.app.world, tower = w.sentinels.find((s) => s.id === "CN-06") ?? w.sentinels[0]!, other = w.sentinels.find((s) => s !== tower)!;
    let id = 0;
    const thing: P = { x: -620, y: -560 }, on = (k: number): P => ({ x: tower.xy.x + (thing.x - tower.xy.x) * k, y: tower.xy.y + (thing.y - tower.xy.y) * k });
    const say = (by: typeof tower, p: P, errorM: number) => { const [lat, lon] = w.frame.toLatLon(p); b.app.field.events.uplink({ sentinel: by.id, type: TYPE.alert, bytes: encodeAlert({ shortId: by.shortId, id: ++id, class: "person", confidence: 70, lat, lon, time: Math.floor(b.app.now / 1000), sensor: errorM === DIRECTION_ONLY ? "camera360" : "thermal", errorM }), hops: 0, snr: 0, layer: "bandada", at: b.app.now, latencyMs: 0 }); };
    const all = b.app.bandada.incidents;
    say(tower, on(0.3), DIRECTION_ONLY);
    const i = all.at(-1)!, n = all.length;
    assert.equal(i.directionOnly, true); assert.ok(Math.abs(i.bearing! - bearing(tower.xy, thing)) <= 1); assert.equal(i.errorM, undefined); assert.equal(i.zone, undefined);
    assert.deepEqual(i.pos.map((x) => x.toFixed(5)), tower.pos.map((x) => x.toFixed(5)), "the place is that of the reporter");
    assert.match(i.summary, /degrees from .*distance not known/);
    say(tower, on(0.7), DIRECTION_ONLY); assert.equal(all.length, n, "the same line of sight is the same incident");
    await b.run(60);
    assert.equal(i.assigned.length, 0); assert.equal(i.state, "new");
    assert.throws(() => b.app.bandada.verify(i.id, "test"), /Only its direction is known/);
    say(other, thing, 11);
    assert.equal(all.length, n); assert.equal(i.directionOnly, undefined); assert.equal(i.bearing, undefined); assert.equal(i.errorM, 11);
    assert.ok(await b.until(() => i.assigned.length > 0, 30), "now a drone goes to look");
  } finally { b.app.close(); }
});
