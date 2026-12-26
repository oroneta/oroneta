/** Moving a drone by steps. A step is an order with the same checks as any other. */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { StepRequest } from "@oroneta/contract";
import type { Bandada } from "../src/bandada.ts";
import { Refused } from "../src/bandada.ts";
import { dist, type P } from "../src/geo.ts";
import { portFile } from "../src/node.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";
import { ahead } from "../src/steps.ts";
import { bench, sim, stray, type Bench } from "./helpers.ts";

const ME = "operator@test.example", ID = "mini-5";
const ll = (b: Bench, p: P) => b.app.world.frame.toLatLon(p), of = (b: Bench, id = ID) => b.app.bandada.drones().find((d) => d.id === id)!;
/** Patrols wait, the air is free, and this drone holds at a place. */
async function at(b: Bench, p: P, id = ID): Promise<void> {
  const go = b.app.bandada.order({ op: "GO", to: { drones: [id] }, pos: ll(b, p), ttlS: 120 }, ME);
  assert.ok(await b.until(() => go.status === "done", 300), `${go.status} ${JSON.stringify(go.replies)}`); await b.run(6);
}
async function quiet(o: Parameters<typeof bench>[0] = {}): Promise<Bench> { const b = await bench(o); await b.run(60); b.app.bandada.order({ op: "RETURN", to: { all: true } }, "t"); await b.run(200); return b; }
async function done(b: Bench, r: StepRequest, id = ID): Promise<void> {
  const o = b.app.bandada.step(id, r, ME); assert.ok(o.step?.move === r.move);
  assert.ok(await b.until(() => o.status === "done", 60), `${r.move}: ${o.status} ${JSON.stringify(o.replies)}`); await b.run(7);
}
const refused = (f: () => unknown, why: RegExp, status = 409): Refused => { try { f(); } catch (e) { assert.ok(e instanceof Refused, String(e)); assert.match(e.message, why); assert.equal(e.status, status); return e; } return assert.fail(`not refused: ${why}`); };
const FREE = { x: -900, y: -300 };

test("the eight steps go where the arrows say, and the nose stays where the person left it", async () => {
  const b = await quiet();
  try {
    await at(b, FREE); const d = sim(b, ID), nose = d.heading;
    for (const [move, turn] of [["forward", 0], ["right", 90], ["back", 180], ["left", 270]] as const) {
      const from = d.at, want = ahead(10, nose + turn); await done(b, { move });
      assert.ok(dist(d.at, { x: from.x + want.x, y: from.y + want.y }) < 3, `${move}: ${JSON.stringify(d.at)}`);
      await b.run(8); assert.ok(Math.abs(((d.heading - nose + 540) % 360) - 180) < 9, `${move}: nose ${d.heading}, was ${nose}`);
    }
    const h = d.alt; await done(b, { move: "up", size: 25 }); assert.ok(Math.abs(d.alt - h - 5) < 1.1); await done(b, { move: "down" }); assert.ok(Math.abs(d.alt - h) < 1.1);
    await done(b, { move: "turn_right", degrees: 45 }); await b.run(3); assert.ok(Math.abs(((d.heading - nose - 45 + 900) % 360) - 180) < 3, `${d.heading} ${nose}`);
    const from = d.at, want = ahead(25, nose + 45); await done(b, { move: "forward", size: 25 }); assert.ok(dist(d.at, { x: from.x + want.x, y: from.y + want.y }) < 3);
    const m = of(b).manual!; assert.equal(m.by, ME); assert.equal(m.busy, false); assert.ok(stray(b).m < 2.5);
    assert.equal(b.log.filter((e) => e.actor === ME && e.action === "Order given").length, 9);
  } finally { b.app.close(); }
});
test("a map order after looking at something still works: Ave says that it observes when it holds", async () => {
  const b = await quiet();
  try { await at(b, FREE); b.app.bandada.order({ op: "LOOK", to: { drones: [ID] }, pos: ll(b, { x: -900, y: -200 }) }, ME); await b.run(8); await at(b, { x: -860, y: -300 }); assert.ok(dist(sim(b, ID).at, { x: -860, y: -300 }) < 5); } finally { b.app.close(); }
});
test("a step that does not fit says why, and which one does", async () => {
  const b = await quiet();
  try {
    /* As near as it can to the edge of the flight limit. */
    const e = sim(b, ID).air; let x = -900; while (!e.blocked({ x: x - 1, y: -300 })) x--;
    await at(b, { x: x + 14, y: -300 }); const k = b.app.bandada;
    k.order({ op: "LOOK", to: { drones: [ID] }, pos: ll(b, { x: x + 6, y: -300 }) }, ME); await b.run(8);
    const s = k.steps(ID, ME, 25); assert.equal(s.forward.ok, false); assert.equal(s.forward.fits, 10); assert.match(s.forward.reason!, /\.$/); assert.equal(s.back.ok, true); assert.equal(s.back.fits, undefined);
    assert.equal(refused(() => k.step(ID, { move: "forward", size: 25 }, ME), /./).fits, 10);
    assert.equal(of(b).manual, undefined, "a refused step does not take the control"); assert.ok(b.log.some((l) => l.actor === ME && l.action === "Step refused"));
    await done(b, { move: "forward", size: 10 });
    assert.equal(refused(() => k.step(ID, { move: "forward", size: 5 }, ME), /./).fits, undefined);
    refused(() => k.step("mini-99", { move: "up" }, ME), /no drone called/, 404);
    refused(() => k.step("plus-1", { move: "up" }, ME), /not in the air/);
  } finally { b.app.close(); }
});
test("no-fly zones, obstacles, battery, height and an old report", async () => {
  const b = await quiet();
  try {
    const k = b.app.bandada, w = b.app.world, d = sim(b, ID), known = k.known.get(ID)!;
    await at(b, FREE);
    const real = { xy: known.xy, at: known.at, battery: known.state!.battery, alt: known.state!.alt };
    for (const z of w.zones.filter((q) => q.kind === "no_fly" || (q.kind === "building" && (q.heightM ?? 0) + 8 > known.layer))) {
      /* Just outside, looking at it: some step in must be refused. */
      const c = z.poly.reduce((s, p) => ({ x: s.x + p.x / z.poly.length, y: s.y + p.y / z.poly.length }), { x: 0, y: 0 });
      for (let r = 400; r > 0; r--) { const p = { x: c.x + r, y: c.y }; if (d.air.blocked({ x: p.x - 4, y: p.y }) && !d.air.blocked(p)) { known.xy = p; known.state!.direction = 270; const s = k.steps(ID, ME, 5); assert.equal(s.forward.ok, false, z.name); assert.ok(s.forward.reason); break; } }
    }
    known.xy = real.xy;
    known.state!.battery = 16; assert.match(k.steps(ID, ME).forward.reason!, /battery/i); known.state!.battery = real.battery;
    known.state!.alt = 114; known.layer = 114; assert.match(k.steps(ID, ME).up.reason!, /highest/); known.state!.alt = 24; known.layer = 24; assert.match(k.steps(ID, ME).down.reason!, /lowest/); known.state!.alt = real.alt!; known.layer = Math.round(real.alt!);
    known.at = k.now - 9000; const s = k.steps(ID, ME); assert.ok(Object.values(s).every((x) => !x.ok && /report is 9 s old/.test(x.reason!)));
    refused(() => k.step(ID, { move: "forward" }, ME), /9 s old/); known.at = real.at;
  } finally { b.app.close(); }
});
test("one at a time, one person at a time. Hold and Return always pass", async () => {
  const b = await quiet();
  try {
    await at(b, FREE); const k = b.app.bandada, d = sim(b, ID);
    k.step(ID, { move: "forward", size: 25 }, ME); assert.equal(of(b).manual!.busy, true);
    refused(() => k.step(ID, { move: "back" }, ME), /One step at a time/);
    refused(() => k.step(ID, { move: "back" }, "other@test.example"), /operator@test.example is moving it/);
    await b.run(3); const hold = k.order({ op: "HOLD", to: { drones: [ID] } }, "other@test.example"); assert.ok(await b.until(() => hold.status === "done", 10)); await b.run(6);
    assert.ok(d.speed < 0.5); assert.equal(of(b).manual!.by, ME); assert.equal(of(b).manual!.busy, false);
    await done(b, { move: "back", size: 5 });
    k.order({ op: "RETURN", to: { drones: [ID] } }, ME); assert.equal(of(b).manual, undefined); assert.equal(of(b).manualEnded, undefined);
    assert.ok(await b.until(() => !d.flying, 300));
  } finally { b.app.close(); }
});
test("the first step takes it out of its patrol, another one covers it, and giving it back ends it", async () => {
  const b = await bench();
  try {
    const k = b.app.bandada, crew = () => k.dutyCrew("RT-03").find((x) => k.known.get(x)!.job?.phase === "on" && sim(b, x).mode === "route");
    assert.ok(await b.until(() => crew() !== undefined, 400)); const id = crew()!, d = sim(b, id);
    let o: ReturnType<Bandada["step"]> | undefined; assert.ok(await b.until(() => { try { o = k.step(id, { move: "forward", size: 5 }, ME); return true; } catch (e) { assert.ok(e instanceof Refused); return false; } }, 60));
    assert.ok(!k.dutyCrew("RT-03").includes(id)); assert.ok(await b.until(() => o!.status === "done", 60), `${o!.status} ${JSON.stringify(o!.replies)}`);
    assert.ok(await b.until(() => k.dutyCrew("RT-03").length > 0, 60), "another one goes"); assert.ok(!k.dutyCrew("RT-03").includes(id));
    for (let s = 0; s < 100; s++) { await b.run(1); assert.ok(of(b, id).manual && !k.dutyCrew("RT-03").includes(id)); }
    k.giveBack(id, ME); assert.equal(of(b, id).manual, undefined); assert.equal(of(b, id).manualEnded, undefined);
    assert.ok(await b.until(() => k.known.get(id)!.job !== null || !d.flying || d.mode === "return", 120), "a patrol or home");
    assert.ok(b.log.some((l) => l.actor === ME && l.action === "Gives the drone back"));
  } finally { b.app.close(); }
});
test("without steps Oroneta takes it back, after the time of the site, and says so", async () => {
  for (const s of [undefined, 40]) {
    const site = portFile(); if (s) site.stepTimeoutS = s;
    const b = await quiet({ site });
    try {
      await at(b, FREE); await done(b, { move: "forward", size: 5 }); const until = of(b).manual!.until;
      assert.ok(await b.until(() => !of(b).manual, 200)); assert.ok(Math.abs(b.app.now - until) < 2000);
      assert.match(of(b).manualEnded!.why, s ? /No step for 40 seconds/ : /No step for 3 minutes/); assert.ok(await b.until(() => !sim(b, ID).flying, 300), "and it goes home");
    } finally { b.app.close(); }
  }
});
test("two drones nudged towards each other: the second one is refused before they are near", async () => {
  const b = await quiet();
  try {
    const k = b.app.bandada, one = sim(b, "mini-5"), two = sim(b, "mini-4");
    await at(b, { x: -900, y: -300 }, "mini-5"); const alt = one.alt; await at(b, { x: -900, y: -240 }, "mini-4");
    /* The same height, or the test shows nothing: up and down until they are. */
    let no = 0;
    for (let n = 0; n < 30; n++) for (const [id, other] of [["mini-5", two], ["mini-4", one]] as const) {
      const d = sim(b, id), to = other.at, turn = ((Math.atan2(to.x - d.at.x, to.y - d.at.y) * 180) / Math.PI + 360) % 360, h = of(b, id).manual?.heading ?? d.heading, off = ((turn - h + 540) % 360) - 180;
      const r: StepRequest = Math.abs(d.alt - other.alt) > 3 ? { move: d.alt < other.alt ? "up" : "down" } : Math.abs(off) > 23 ? { move: off > 0 ? "turn_right" : "turn_left", degrees: 45 } : { move: "forward", size: 5 };
      const c = k.steps(id, ME, 5)[r.move]; if (!c.ok) { no++; assert.match(c.reason!, /has the lines it needs|other|nest|too close/i, c.reason); continue; }
      const o = k.step(id, r, ME); assert.ok(await b.until(() => ["done", "rejected", "expired"].includes(o.status), 60)); await b.run(6); assert.ok(stray(b).m < 2.5);
    }
    assert.ok(no > 5, `${no} refused, from ${alt} m`); assert.ok(b.worst.sep >= TOO_CLOSE_M, `${b.worst.sep.toFixed(1)} m`);
    assert.ok(Math.hypot(dist(one.at, two.at), 0) > 14 || Math.abs(one.alt - two.alt) > 10, `${dist(one.at, two.at).toFixed(1)} m, ${Math.abs(one.alt - two.alt).toFixed(1)} up`);
  } finally { b.app.close(); }
});
test("the radio goes in the middle of a step, also of one up: they come home on their lines", async () => {
  for (const move of ["forward", "up"] as const) {
    const b = await quiet({ seed: 9 });
    try {
      await at(b, FREE); b.app.bandada.step(ID, { move, size: 25 }, ME); await b.run(3); assert.ok(sim(b, ID).lastOrder);
      const c = b.app.cielo as unknown as { power(t: unknown, on: boolean): void; towers: unknown[] }; for (const t of c.towers) c.power(t, false);
      let worst = 0; for (let s = 0; s < 600 && sim(b, ID).flying; s++) { await b.run(1); worst = Math.max(worst, stray(b).m); }
      assert.ok(!sim(b, ID).flying, "home"); assert.ok(worst < 2.5, `${worst}`); assert.ok(await b.until(() => !of(b).manual, 200)); assert.ok(of(b).manualEnded || b.log.some((l) => l.action === "Takes the drone back"));
    } finally { b.app.close(); }
  }
});

test("a person takes a drone in the middle of its round: it obeys in 3 s, nobody else gives it work, and the first step works", async (t) => {
  const got: number[] = [], still: number[] = [], moved: number[] = [];
  for (const seed of [1, 2, 3, 4, 5, 6]) {
    const b = await bench({ seed });
    try {
      const k = b.app.bandada, flies = () => b.app.cielo!.drones.find((d) => d.mode === "route" && d.speed > 8 && d.model.radios === 2 && !d.air.indoor);
      await b.run(400 + seed * 97);
      assert.ok(await b.until(() => flies() !== undefined, 900));
      const d = flies()!, id = d.spec.id, from = b.app.now, s = () => (b.app.now - from) / 1000;
      const o = k.take(id, ME);
      assert.ok(await b.until(() => d.mode === "hold", 10)); got.push(s());
      assert.ok(await b.until(() => d.speed < 0.3 && Object.values(k.steps(id, ME, 5)).some((x) => x.ok), 30)); still.push(s());
      assert.throws(() => k.take(id, "other@port"), /is moving it/);
      const at = d.at, go = (["forward", "back", "left", "right", "up", "down"] as const).find((move) => k.steps(id, ME, 5)[move].ok);
      if (!go) continue; // it stopped over somebody else's nest
      k.step(id, { move: go, size: 5 }, ME);
      assert.ok(await b.until(() => Math.hypot(d.at.x - at.x, d.at.y - at.y) > 0.5 || d.speed > 0.3, 15)); moved.push(s());
      assert.equal(o.status, "done");
      assert.match(k.drones().find((x) => x.id === id)!.duty!, /Moved by/);
      k.giveBack(id, ME);
    } finally { b.app.close(); }
  }
  t.diagnostic(JSON.stringify({ got, still, moved }));
  assert.ok(Math.max(...got) <= 3 && moved.length >= 4, JSON.stringify([got, moved]));
});

test("a pilot takes it with the hand controller: the server lets go of it at once, makes room around it, and has it again when they give it back", async () => {
  const b = await bench({ seed: 3 });
  try {
    const k = b.app.bandada, flies = () => b.app.cielo!.drones.find((d) => d.mode === "route" && d.speed > 5 && d.model.radios === 2 && !d.air.indoor && k.drones().find((x) => x.id === d.spec.id)!.routeId);
    assert.ok(await b.until(() => flies() !== undefined, 900));
    const d = flies()!, id = d.spec.id, view = () => k.drones().find((x) => x.id === id)!;
    d.sticks(true, b.app.now);
    assert.ok(await b.until(() => view().pilot !== undefined, 3), "known within 3 s");
    assert.equal(view().routeId, undefined);
    assert.match(view().duty!, /Flown by hand/);
    for (const op of ["HOLD", "RETURN"] as const) assert.throws(() => k.order({ op, to: { drones: [id] } }, ME), /pilot flies it by hand/);
    assert.throws(() => k.take(id, ME), /pilot/);
    await b.run(120);
    assert.equal(d.mode, "hold"); assert.ok(d.pilot, "nobody else has moved it");
    /* The others that are flying keep clear, or have stopped. */
    for (const o of b.app.cielo!.drones) if (o !== d && o.mode === "route" && !o.air.indoor && Math.abs(o.alt - d.alt) < 30) assert.ok(Math.hypot(o.at.x - d.at.x, o.at.y - d.at.y) > 40, o.spec.id);
    d.sticks(false, b.app.now);
    assert.ok(await b.until(() => view().pilot === undefined, 3));
    assert.ok(await b.until(() => view().routeId !== undefined || d.mode === "return" || d.mode === "nest", 120), "it has work again, or goes home");
  } finally { b.app.close(); }
});
