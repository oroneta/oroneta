/** The camera program on board stops: the drone flies as always, and nobody is told that a place was watched when it was not. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { bench, sim, type Bench } from "./helpers.ts";

const of = (b: Bench, id: string) => b.app.bandada.drones().find((d) => d.id === id)!, watch = (b: Bench, id: string) => b.app.bandada.patrols().find((w) => w.routeId === id)!, said = (b: Bench, a: string) => b.log.filter((e) => e.action === a);
const all = (b: Bench, eyes: "ok" | "blind" | "slow" | "off" | undefined) => { for (const d of b.app.cielo!.drones) d.eyes = eyes; };

test("on its patrol without seeing: a warning, the black box, and that time does not count. It flies on", async () => {
  const b = await bench();
  try {
    all(b, "ok"); const k = b.app.bandada, crew = () => k.dutyCrew("RT-03").find((x) => k.known.get(x)!.job?.phase === "on");
    assert.ok(await b.until(() => !watch(b, "RT-03").emptySince, 400)); await b.run(10); const id = crew()!, d = sim(b, id);
    d.eyes = "slow"; await b.run(6); assert.equal(of(b, id).eyes, "slow"); assert.equal(of(b, id).notSeeing, undefined); assert.equal(watch(b, "RT-03").emptySince, undefined, "slower is still seeing");
    d.eyes = "blind"; await b.run(6); assert.equal(of(b, id).eyes, "blind"); assert.match(of(b, id).notSeeing!.text, /cameras do not see.*nobody is watching/); assert.ok(watch(b, "RT-03").emptySince); assert.equal(crew(), id, "it is not taken away"); assert.equal(said(b, "Cameras do not see").length, 1);
    const cell = (sees: boolean) => k.coverage.cells.filter((c) => c.passedAt === b.app.now && (c.seenAt === b.app.now) === sees); assert.ok(cell(false).length > 0);
    d.eyes = "ok"; await b.run(6); d.eyes = "blind"; await b.run(6); d.eyes = "ok"; await b.run(8); assert.equal(said(b, "Cameras do not see").length, 1, "going on and off is one line, not many"); assert.equal(watch(b, "RT-03").emptySince, undefined);
    await b.run(70); assert.equal(of(b, id).notSeeing, undefined); assert.equal(said(b, "Cameras see again").length, 1);
  } finally { b.app.close(); }
});
test("everybody blind: the same flights as with cameras, no patrol kept, and the reason in the warning", async () => {
  const seen = await bench({ seed: 4 }), b = await bench({ seed: 4 });
  try {
    all(seen, "ok"); all(b, "blind"); await seen.run(3000); await b.run(3000);
    const flew = (x: Bench) => x.log.filter((e) => /Order given|Order accepted|Handover/.test(e.action)).map((e) => `${e.actor} ${e.action}`); assert.deepEqual(flew(b), flew(seen), "it changes no flight");
    assert.ok(seen.app.bandada.patrols().some((w) => (w.done ?? 0) > 0)); assert.ok(b.app.bandada.patrols().every((w) => !w.done && !(w.kind === "continuous" && w.pct > 0))); assert.ok(said(b, "Round flown without seeing").length > 0);
    assert.match(watch(b, "RT-03").warning!.text, /Nobody watching for \d+ min\. .* is there, but its cameras do not see/); assert.ok(b.app.bandada.coverage.cells.every((c) => c.seenAt === 0));
  } finally { seen.app.close(); b.app.close(); }
});
test("resting in its nest is normal, resting in the air is not; and a drone that says nothing counts as one that sees", async () => {
  const b = await bench();
  try {
    all(b, "off"); await b.run(40); assert.equal(said(b, "Cameras do not see").length, b.app.cielo!.drones.filter((d) => d.flying && d.mode !== "takeoff" && of(b, d.spec.id).notSeeing).length);
    assert.ok(b.app.bandada.drones().filter((d) => d.mode === "nest").every((d) => !d.notSeeing)); assert.ok(await b.until(() => b.app.bandada.drones().some((d) => d.mode === "route" && d.notSeeing), 200));
    all(b, undefined); assert.ok(await b.until(() => !watch(b, "RT-03").emptySince, 400)); await b.run(80); assert.ok(b.app.bandada.drones().every((d) => !d.notSeeing && !d.eyes));
  } finally { b.app.close(); }
});
test("a blind drone sent to an incident never makes it a false alarm", async () => {
  const b = await bench({ seed: 6 });
  try {
    all(b, "blind"); await b.run(240); const k = b.app.bandada;
    b.app.cielo!.trigger("intruder"); assert.ok(await b.until(() => k.incidents.length > 0, 90)); const i = k.incidents[0]!;
    for (let s = 0; s < 900 && !i.proposal; s++) await b.run(1);
    assert.ok(i.sources.every((x) => x.by.startsWith("CN")), "a blind drone finds nothing");
    assert.equal(i.proposal, "confirm"); assert.match(i.summary, /cameras do not see: nobody has checked it/); assert.ok(i.confidence < 80); assert.equal(i.state, "verifying");
  } finally { b.app.close(); }
});
