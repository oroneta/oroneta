import assert from "node:assert/strict";
import { test } from "node:test";
import type { LatLon } from "@oroneta/contract";
import { bench, open, sim, type Bench } from "./helpers.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";

const at = (b: Bench, x: number, y: number): LatLon => b.app.world.frame.toLatLon({ x, y });

test("a manual order travels as bytes, is rehearsed first and is done when the drone says so", async () => {
  const b = await bench();
  await b.run(60);
  const req = { op: "GO" as const, to: { drones: ["mini-5"] }, pos: at(b, -620, -560) }, r = b.app.bandada.rehearse(req);
  assert.equal(r.ok, true, JSON.stringify(r));
  assert.ok(r.perDrone[0]!.path.length >= 2 && r.perDrone[0]!.etaS > 20);
  const o = b.app.bandada.order(req, "test");
  assert.equal(sim(b, "mini-5").mode, "nest", "nothing happens until the radio delivers");
  assert.ok(await b.until(() => o.status === "accepted", 10));
  assert.ok(o.replies[0]!.latencyMs > 0 && o.replies[0]!.hops >= 1);
  assert.ok(await b.until(() => o.status === "done", 180));
  const d = b.app.bandada.drones().find((x) => x.id === "mini-5")!;
  assert.equal(d.duty, "Under direct order");
  await b.run(120);
  assert.equal(sim(b, "mini-5").mode, "hold", "the engine leaves alone a drone under direct order");
});

test("rehearsal says why not", async () => {
  const b = await bench();
  await b.run(60);
  const why = (drones: string[], x: number, y: number) => b.app.bandada.rehearse({ op: "GO", to: { drones }, pos: at(b, x, y) }).perDrone[0]!.reasons.join();
  assert.match(why(["mini-5"], -360, -465), /No-fly zone: Fuel tanks/);
  assert.match(why(["mini-5"], 1290, 780), /Outside the flight limit/);
  assert.match(why(["nano-1"], 0, 450), /Outside its warehouse/);
  sim(b, "mini-5").battery = 22; await b.run(65);
  assert.match(why(["mini-5"], 700, 480), /Not enough battery/);
  assert.throws(() => b.app.bandada.order({ op: "GO", to: { drones: ["mini-5"] }, pos: at(b, -360, -465) }, "t"), /No-fly zone/);
  assert.throws(() => b.app.bandada.order({ op: "GO", to: { drones: ["nobody"] }, pos: at(b, 0, 0) }, "t"), /no drone called/);
  assert.throws(() => b.app.bandada.order({ op: "GO", to: { all: true }, pos: at(b, 0, 0) }, "t"), /everyone at once/);
});

test("the limit of drones per pilot holds for orders and says so", async () => {
  const b = await bench(), limit = b.app.world.file.maxDronesPerPilot;
  await b.run(150);
  const nests = b.app.bandada.drones().filter((d) => d.mode === "nest" && d.model !== "QN020").map((d) => d.id), up = b.app.cielo!.drones.filter((d) => d.flying && !d.air.indoor).length;
  const req = { op: "ORBIT" as const, to: { drones: nests }, pos: at(b, -100, 465), radius: 60 }, r = b.app.bandada.rehearse(req);
  assert.equal(r.ok, false);
  assert.ok(r.perDrone.some((d) => d.reasons.some((x) => x === "10 drones in the air is the limit for one pilot")));
  const o = b.app.bandada.order(req, "test");
  assert.ok(o.replies.some((x) => /limit for one pilot/.test(x.result)));
  const sent = nests.length - o.replies.filter((x) => x.result.startsWith("Not sent")).length;
  assert.ok(sent > 0 && sent <= limit - up, `${sent} sent with ${up} in the air`);
  let most = 0;
  for (let i = 0; i < 300; i++) { await b.run(1); most = Math.max(most, b.app.cielo!.drones.filter((d) => d.flying && !d.air.indoor).length); }
  assert.ok(most > up && most <= limit, `${most} in the air`);
  assert.ok(b.worst.sep >= TOO_CLOSE_M);
});

test("return for everyone: broadcast, all answer, and patrols wait ten minutes", async () => {
  const b = await bench();
  await b.run(180);
  const o = b.app.bandada.order({ op: "RETURN", to: { all: true } }, "test");
  assert.ok(await b.until(() => o.status === "done", 300), o.status);
  assert.equal(o.replies.length, 36, "accepted and done, from 18 drones");
  assert.ok(b.app.cielo!.drones.every((d) => !d.flying));
  await b.run(120);
  assert.ok(b.app.cielo!.drones.every((d) => !d.flying));
  await b.run(10 * 60);
  assert.ok(b.app.cielo!.drones.some((d) => d.flying), "patrols are back");
});

test("handover: the fresh one arrives before the other leaves", async () => {
  const b = await bench();
  assert.ok(await b.until(() => b.app.bandada.handovers.length > 0, 1800));
  const h = b.app.bandada.handovers[0]!, from = sim(b, h.from), to = sim(b, h.to);
  assert.ok(["route", "hold"].includes(to.mode), to.mode);
  assert.ok(["route", "hold"].includes(from.mode), `${from.mode}: it was still there`);
  assert.ok(await b.until(() => from.mode === "nest", 240));
  assert.ok(from.landedWith! > 12);
});

test("patrols are not the same twice, and look where nobody has looked", async () => {
  const b = await bench(), seen: string[] = [];
  let last = 0;
  await b.run(60);
  for (let i = 0; i < 900; i++) { await b.run(1); for (const d of b.app.bandada.drones()) if (d.routeId === "RT-03" && d.target) { const t = d.target.join(); if (seen.at(-1) !== t) seen.push(t); } last = b.app.bandada.coverage.oldestS(b.app.now); }
  assert.ok(new Set(seen).size >= 4, `${new Set(seen).size} first points`);
  assert.ok(b.app.bandada.coverage.cells.filter((c) => c.seenAt).length > b.app.bandada.coverage.cells.length * 0.7);
  assert.ok(last > 0);
});

test("if the second look sees nothing, it proposes to dismiss", async () => {
  const b = await bench();
  await b.run(120);
  b.app.cielo!.trigger("intruder");
  assert.ok(await b.until(() => open(b).length > 0, 90));
  b.app.cielo!.things.length = 0;
  const i = open(b)[0]!;
  assert.ok(await b.until(() => i.proposal === "dismiss", 400), i.summary);
  assert.match(i.summary, /sees nothing/);
});

test("internet_down: nobody outside, and everything at the port goes on", async () => {
  const b = await bench();
  await b.run(120);
  b.app.cielo!.trigger("internet_down");
  await b.run(2);
  assert.equal(b.app.bandada.site().remoteAccess, false);
  assert.ok(b.app.bandada.sentinelList().every((s) => s.internet));
  const o = b.app.bandada.order({ op: "GO", to: { drones: ["mini-5"] }, pos: at(b, -620, -560) }, "test");
  assert.ok(await b.until(() => o.status === "accepted", 10));
  await b.run(300);
  assert.equal(b.app.bandada.site().remoteAccess, true);
});

test("site_link_down: one Centinela sends its alerts round by the backbone", async () => {
  const b = await bench();
  await b.run(120);
  b.app.cielo!.trigger("site_link_down"); await b.run(1);
  assert.deepEqual(b.app.bandada.sentinelList().filter((s) => !s.internet).map((s) => s.id), ["CN-02"]);
  const lost = b.app.cielo!.towers.find((t) => t.id === "CN-02")!;
  let relayed = false;
  const hops = b.app.field.events.hops;
  b.app.field.events.hops = (h) => { relayed ||= h.some((x) => x.from === "CN-02" && x.to.startsWith("CN-") && x.layer === "troncal" && x.kind === "alert" && x.ok); hops(h); };
  b.app.cielo!.things.push({ id: 99, kind: "person", at: { x: -100, y: 590 }, track: [], speed: 0, since: b.app.now, until: b.app.now + 600_000 });
  assert.ok(await b.until(() => open(b).some((i) => i.sources.some((s) => s.by === "CN-02")), 90));
  assert.ok(relayed); assert.equal(lost.internet, false);
  assert.ok(await b.until(() => b.app.bandada.sentinelList().every((s) => s.internet), 300));
});

test("site_link_down twice: Centinelas alone keep patrols alive, and stored alerts arrive later", async () => {
  const b = await bench();
  await b.run(200);
  b.app.cielo!.trigger("site_link_down"); b.app.cielo!.trigger("site_link_down"); await b.run(1);
  assert.ok(b.app.bandada.sentinelList().every((s) => !s.internet));
  b.app.cielo!.trigger("intruder");
  await b.run(200);
  assert.equal(b.app.bandada.incidents.length, 0, "nothing reaches the server");
  assert.ok(b.app.cielo!.towers.some((t) => t.buffer.length > 0));
  assert.ok(b.app.cielo!.drones.filter((d) => d.mode === "route").length >= 3, "patrols go on");
  assert.ok(await b.until(() => b.app.bandada.incidents.length > 0, 90));
  assert.ok(b.app.now - b.app.bandada.incidents[0]!.at > 30_000, "with the time when it happened");
  await b.run(300);
  assert.ok(b.worst.sep >= TOO_CLOSE_M);
});

test("low_battery: it comes back by itself and another takes its place", async () => {
  const b = await bench();
  await b.run(200);
  const before = new Map(b.app.cielo!.drones.map((d) => [d, d.battery]));
  b.app.cielo!.trigger("low_battery");
  const d = b.app.cielo!.drones.find((x) => before.get(x)! - x.battery > 5)!, route = b.app.bandada.drones().find((x) => x.id === d.spec.id)!.routeId!;
  assert.ok(route);
  assert.ok(await b.until(() => d.mode === "nest", 1200));
  assert.ok(d.landedWith! > 10);
  assert.ok(await b.until(() => b.app.bandada.dutyCrew(route).some((x) => x !== d.spec.id), 120));
});

test("strong_wind: the light ones come home, the heavy ones stay", async () => {
  const b = await bench();
  await b.run(200);
  b.app.cielo!.trigger("strong_wind");
  await b.run(400);
  const up = b.app.cielo!.drones.filter((d) => d.flying && !d.air.indoor);
  assert.ok(up.length > 0 && up.every((d) => d.model.wind_ms >= 12), up.map((d) => d.spec.id).join());
  const r = b.app.bandada.rehearse({ op: "GO", to: { drones: ["micro-1"] }, pos: at(b, -300, 440) });
  assert.match(r.perDrone[0]!.reasons.join(), new RegExp(`over its limit of ${sim(b, "micro-1").model.wind_ms} m/s`));
});

test("a route of the user is flown, and one with bad points is refused", async () => {
  const b = await bench();
  await b.run(60);
  const p = (x: number, y: number) => ({ pos: at(b, x, y), alt: 50, holdS: 0 });
  assert.throws(() => b.app.bandada.addRoute({ name: "Bad", loop: true, drones: [], points: [p(-360, -465)] }, "t"), /Point 1: No-fly zone/);
  const r = b.app.bandada.addRoute({ name: "Shipyard round", loop: true, drones: ["mini-3", "mini-4"], points: [p(-1050, -560), p(-950, -430), p(-820, -500)] }, "t");
  assert.ok(await b.until(() => b.app.bandada.dutyCrew(r.id).length > 0, 30));
  assert.ok(await b.until(() => ["route", "hold"].includes(sim(b, b.app.bandada.dutyCrew(r.id)[0]!).mode), 90));
  b.app.bandada.removeRoute(r.id, "t");
  assert.equal(b.app.bandada.dutyCrew(r.id).length, 0);
});

test("same seed, same day", async () => {
  const day = async () => { const b = await bench({ seed: 9 }); await b.run(300); b.app.cielo!.trigger("fire"); await b.run(300); return JSON.stringify(b.app.bandada.snapshot(1)); };
  assert.equal(await day(), await day());
});
