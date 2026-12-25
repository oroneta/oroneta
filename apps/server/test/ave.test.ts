import assert from "node:assert/strict";
import { test } from "node:test";
import { TYPE, decodeReply, encodeOrder, encodeRoute, type OrderBody } from "@oroneta/trino";
import { AirspaceBook } from "../src/airspace.ts";
import { LINK_LOST_MS, SimDrone } from "../src/ave.ts";
import { dist } from "../src/geo.ts";
import { track } from "../src/corridors.ts";
import { Rng } from "../src/rng.ts";
import { portWorld } from "../src/node.ts";
import { T0 } from "./helpers.ts";

const world = portWorld(), book = new AirspaceBook(world);
/** One drone alone on the bench: no radio, bytes straight in and out. */
function rig(id = "mini-1") {
  const d = new SimDrone(world, book, world.byId.get(id)!, new Rng(1), T0), s = { now: T0, linked: true, wind: { x: 0, y: 0 }, replies: [] as [number, number, number][] };
  let n = 100;
  const drain = () => { for (const o of d.out.splice(0)) if (o.type === TYPE.reply) { const r = decodeReply(o.bytes); s.replies.push([r.orderId, r.result, r.data]); } };
  const run = (sec: number) => { for (let i = 0; i < sec * 5; i++) { s.now += 200; if (s.linked) d.lastHeard = s.now; d.step(0.2, s.now, s.wind); } drain(); };
  const give = (body: OrderBody, o: { id?: number; age?: number; ttlS?: number; target?: number; all?: boolean; auth?: boolean } = {}) => {
    const id = o.id ?? ++n;
    d.receive(TYPE.order, encodeOrder({ ...body, id, issuedAt: Math.floor(s.now / 1000) - (o.age ?? 0), ttlS: o.ttlS ?? 60, dest: o.all ? "all" : "one", target: o.target ?? d.spec.shortId }), o.auth ?? true, s.now, 0);
    drain();
    return id;
  };
  const go = (x: number, y: number): OrderBody => { const [lat, lon] = world.frame.toLatLon({ x, y }); return { op: "GO", lat, lon, alt: d.spec.layerM, speed: 0 }; };
  /** What the server does when there is something in between: a route with the corners. */
  const round = (x: number, y: number) => {
    const points = track(book.get(d.spec), d.at, [{ x, y }], false)!.way.map((w) => { const [lat, lon] = world.frame.toLatLon(w.p); return { lat, lon, alt: d.spec.layerM, holdS: 0 }; });
    for (const b of encodeRoute(77, points)) d.receive(TYPE.route, b, true, s.now, 0);
    return give({ op: "ROUTE", routeId: 77, turns: 1 });
  };
  return { d, s, run, give, go, round };
}
const until = (r: ReturnType<typeof rig>, what: () => boolean, s: number) => { for (let i = 0; i < s && !what(); i++) r.run(1); return what(); };
const last = (r: ReturnType<typeof rig>) => r.s.replies.at(-1)!;

test("goes, holds, comes back and lands on its own place", () => {
  const r = rig();
  r.give(r.go(-300, 440));
  assert.deepEqual(last(r).slice(1), [0, 0]);
  r.run(5); assert.equal(r.d.mode, "takeoff");
  r.run(60); assert.equal(r.d.mode, "hold");
  assert.ok(dist(r.d.at, { x: -300, y: 440 }) < 1);
  assert.equal(last(r)[1], 1, "says it is done");
  assert.equal(Math.round(r.d.alt), r.d.spec.layerM);
  r.give({ op: "RETURN" });
  r.run(120);
  assert.equal(r.d.mode, "nest");
  assert.ok(dist(r.d.at, r.d.pad) < 0.1);
});

test("speeds and battery follow the model", () => {
  const r = rig("plus-1"), before = r.d.battery;
  r.give({ ...r.go(1000, 400) });
  const top0 = r.d.spec.layerM;
  r.run(top0 / r.d.model.climbMs - 1); assert.ok(r.d.alt < top0 && r.d.alt > top0 - 9);
  let top = 0;
  for (let i = 0; i < 60; i++) { r.run(1); top = Math.max(top, r.d.speed); }
  assert.ok(Math.abs(top - r.d.model.cruise_ms) < 0.1);
  const used = before - r.d.battery;
  assert.ok(used > 2 && used < 6, `used ${used}`);
  const calm = rig("plus-1"), windy = rig("plus-1");
  windy.s.wind = { x: 9, y: 0 };
  for (const x of [calm, windy]) { x.give(x.go(1000, 400)); x.run(120); }
  assert.ok(windy.d.battery < calm.d.battery - 0.5, "wind costs battery");
  const low = rig(), c = low.d.model.charge; low.d.battery = 20; low.run(600);
  assert.ok(Math.abs(low.d.battery - 20 - 70 * (10 / c.to90)) < 0.5, "charges in the nest");
  low.d.battery = 90; low.run(600);
  assert.ok(Math.abs(low.d.battery - 90 - 9 * (10 / (c.to99 - c.to90))) < 0.5, "and slowly at the end");
});

test("order rules: expiry, future, repeats, other drones and no authentication", () => {
  const r = rig();
  r.give({ op: "HOLD" }, { age: 61 }); assert.equal(last(r)[1], 2);
  r.give({ op: "HOLD" }, { age: -20 }); assert.equal(last(r)[1], 0, "its clock is slow, but stopping is always safe");
  const early = r.give(r.go(-300, 440), { age: -20 }); assert.deepEqual(last(r), [early, 7, 0]);
  r.give(r.go(-300, 440), { id: early, age: 61 }); assert.equal(last(r)[1], 2, "that number was not used up");
  const n = r.s.replies.length;
  r.give(r.go(-300, 440), { target: 999 }); r.give(r.go(-300, 440), { auth: false });
  assert.equal(r.s.replies.length, n, "silence"); assert.equal(r.d.mode, "nest");
  const id = r.give(r.go(-300, 440));
  assert.equal(last(r)[1], 0);
  r.run(40);
  r.give({ op: "RETURN" }, { id });
  assert.deepEqual(last(r), [id, 3, 0], "a used id is not obeyed again, and tells its first answer");
  assert.notEqual(r.d.mode, "return");
  const all = r.give({ op: "RETURN" }, { all: true }), m = r.s.replies.length;
  r.give({ op: "RETURN" }, { id: all, all: true });
  assert.equal(r.s.replies.length, m, "a repeated broadcast gets no answer");
  assert.equal(r.d.mode, "return");
});

test("limits are checked on board too", () => {
  const r = rig();
  r.give(r.go(-360, -465)); assert.equal(last(r)[1], 4, "no-fly zone");
  r.give(r.go(1240, 700)); assert.equal(last(r)[1], 4, "outside the limit");
  r.give({ op: "GO", ...(() => { const [lat, lon] = world.frame.toLatLon({ x: -300, y: 440 }); return { lat, lon }; })(), alt: 200, speed: 0 }); assert.equal(last(r)[1], 4, "too high");
  r.give({ op: "ROUTE", routeId: 9, turns: 1 }); assert.equal(last(r)[1], 9, "route missing");
  r.d.battery = 25; r.give(r.go(900, 400)); assert.equal(last(r)[1], 5);
  assert.equal(r.d.mode, "nest");
  const micro = rig("micro-1"); micro.give({ op: "SIGNAL", light: true, speaker: false, messageId: 0 }); assert.equal(last(micro)[1], 6, "it has no light");
});

test("a route counts only when all its parts are there", () => {
  const r = rig(), pts = Array.from({ length: 14 }, (_, i) => { const [lat, lon] = world.frame.toLatLon({ x: -400 + i * 50, y: 465 }); return { lat, lon, alt: 54, holdS: 0 }; }), [a, b] = encodeRoute(5, pts);
  r.d.receive(TYPE.route, a!, true, r.s.now, 0); r.give({ op: "ROUTE", routeId: 5, turns: 1 }); assert.equal(last(r)[1], 9);
  r.d.receive(TYPE.route, b!, true, r.s.now, 0); r.give({ op: "ROUTE", routeId: 5, turns: 1 }); assert.equal(last(r)[1], 0);
  assert.ok(until(r, () => last(r)[1] === 1, 240)); assert.equal(r.d.mode, "hold");
  r.run(130); assert.equal(r.d.mode, "hold", "it waits for the server, like the firmware");
  assert.ok(until(r, () => r.d.mode === "nest", 1500)); assert.ok(r.d.landedWith! >= 12, "and its reserve brings it home if nobody calls");
});

test("battery reserve: it turns round by itself and lands with something left", () => {
  const r = rig("micro-1");
  r.give(r.go(800, 480)); until(r, () => r.d.mode === "hold", 300); assert.equal(r.d.mode, "hold");
  r.run(20 * 60);
  assert.equal(r.d.mode, "nest");
  assert.ok(r.d.landedWith! >= 12, `landed with ${r.d.landedWith}`);
});

test("without a link: waits, goes home round the no-fly zones and lands; if the link comes back in time it goes on", () => {
  const r = rig("mini-3");
  r.give(r.go(100, -600)); assert.equal(last(r)[1], 4, "straight across a no-fly zone");
  r.round(100, -600); r.run(150); assert.equal(r.d.mode, "hold");
  r.s.linked = false;
  r.run(LINK_LOST_MS / 1000 - 5); assert.equal(r.d.mode, "hold");
  r.run(10); assert.equal(r.d.mode, "lost");
  for (let i = 0; i < 200 && r.d.mode !== "nest"; i++) { r.run(1); if (r.d.mode === "lost") assert.equal(r.d.air.blocked(r.d.at)?.startsWith("No-fly") ?? false, false); }
  assert.equal(r.d.mode, "nest");
  const back = rig("mini-3");
  back.round(100, -600); back.run(150); back.s.linked = false; back.run(75); assert.equal(back.d.mode, "lost");
  back.s.linked = true; back.run(2); assert.equal(back.d.mode, "hold", "as before the cut");
});

test("told to stop at any moment before a corner, it stays within 2 m of its lines", () => {
  let worst = { m: 0, at: 0 };
  for (let k = 0; k < 60; k++) {
    const r = rig("mini-1"), a = { x: -300, y: 440 }, pad = r.d.pad;
    /* A long leg, and then back at a right angle. */
    const u = { x: (a.x - pad.x) / dist(a, pad), y: (a.y - pad.y) / dist(a, pad) }, end = { x: a.x - u.y * 40, y: a.y + u.x * 40 };
    const points = [a, end].map((p) => { const [lat, lon] = world.frame.toLatLon(p); return { lat, lon, alt: r.d.spec.layerM, holdS: 0 }; });
    for (const b of encodeRoute(77, points)) r.d.receive(TYPE.route, b, true, r.s.now, 0);
    r.give({ op: "ROUTE", routeId: 77, turns: 1 });
    assert.equal(last(r)[1], 0);
    for (let i = 0; i < 2000 && dist(r.d.at, a) > 30; i++) r.run(0.2);
    r.run(k * 0.2); r.give({ op: "HOLD" }); r.run(15);
    const seg = (p: typeof a, q: typeof a) => { const l = dist(p, q), t = Math.max(0, Math.min(1, ((r.d.at.x - p.x) * (q.x - p.x) + (r.d.at.y - p.y) * (q.y - p.y)) / l ** 2)); return dist(r.d.at, { x: p.x + (q.x - p.x) * t, y: p.y + (q.y - p.y) * t }); };
    const m = Math.min(seg(pad, a), seg(a, end));
    if (m > worst.m) worst = { m, at: k * 0.2 };
  }
  assert.ok(worst.m > 0.5, "the corner was never cut"); assert.ok(worst.m < 2, `${worst.m.toFixed(2)} m, told ${worst.at.toFixed(1)} s after it was 30 m away`);
});
