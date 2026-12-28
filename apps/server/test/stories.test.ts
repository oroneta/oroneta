import assert from "node:assert/strict";
import { test } from "node:test";
import type { AlertClass, SimEvent } from "@oroneta/contract";
import { bench, open } from "./helpers.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";

const stories: [SimEvent, AlertClass[]][] = [["intruder", ["person", "intrusion"]], ["fire", ["smoke", "fire"]], ["vessel_dark", ["vessel"]], ["man_overboard", ["object_in_water"]], ["sentinel_down", ["tamper"]], ["gnss_jam", ["interference"]]];
for (const [event, classes] of stories) for (const seed of [5, 6, 7]) test(`${event} (seed ${seed}): one source, a second look by another sensor, and a person decides`, async () => {
  const b = await bench({ seed });
  await b.run(240);
  b.app.cielo!.trigger(event);
  /* No fixed camera knows a person in the water: a drone has to pass by. It took at most 9 s in 21 of 30 runs, and 14 minutes in the worst. */
  assert.ok(await b.until(() => open(b).length > 0, event === "man_overboard" ? 900 : 90), "nobody noticed");
  const i = open(b)[0]!;
  assert.ok(classes.includes(i.class), i.class);
  assert.equal(i.proposal, undefined, "one source is not enough");
  assert.ok(i.confidence <= 82);
  assert.ok(await b.until(() => i.assigned.length > 0, 60), "nobody went");
  assert.ok(await b.until(() => i.proposal === "confirm", 300), i.summary);
  assert.equal(i.state, "verifying", "Oroneta proposes, it does not decide");
  assert.ok(new Set(i.sources.map((s) => s.sensor)).size > 1);
  assert.ok(i.confidence >= 80);
  b.app.bandada.decide(i.id, "confirmed", "Patrol car on its way", "operator");
  assert.throws(() => b.app.bandada.decide(i.id, "dismissed", undefined, "other"), /operator already confirmed/);
  assert.ok(await b.until(() => i.assigned.length === 0, 400), "the drone is free again");
  assert.equal(i.inProgress, true, "it is not over because the drone went home");
  const drones = b.app.bandada.drones().map((d) => `${d.id} ${d.mode} ${d.duty}`);
  assert.throws(() => b.app.bandada.close(i.id, "  ", "operator"), /one line/);
  b.app.bandada.close(i.id, "Checked by the patrol car.\nNothing left to do", "operator");
  assert.deepEqual([i.state, i.inProgress, i.closedBy, i.outcome], ["confirmed", undefined, "operator", "Checked by the patrol car. Nothing left to do"]);
  assert.deepEqual(b.app.bandada.drones().map((d) => `${d.id} ${d.mode} ${d.duty}`), drones, "closing moves no drone");
  assert.throws(() => b.app.bandada.close(i.id, "Again", "other"), /operator already closed/);
  assert.throws(() => b.app.bandada.verify(i.id, "other"), /already closed/);
  assert.ok(b.worst.sep >= TOO_CLOSE_M && b.worst.battery > 5);
});
