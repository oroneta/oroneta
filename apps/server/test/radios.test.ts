/** Drones with two radios: what each one says by which, and what happens when one of them is lost. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { TYPE, decodeOrder, decodeReply, encodeAlert, encodeState } from "@oroneta/trino";
import type { Layer } from "../src/field.ts";
import type { Send } from "../src/radio.ts";
import { bench, open, sim, type Bench } from "./helpers.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";

const at = (b: Bench, x: number, y: number) => b.app.world.frame.toLatLon({ x, y });
/** What goes on the air, and which layers of which drone are broken: `down` from the port to it, `up` from it. */
function tap(b: Bench) {
  const cut = { up: new Set<Layer>(), down: new Set<Layer>(), node: "" }, sent: (Send & { at: number })[] = [];
  const radio = (b.app.cielo as unknown as { radioEngine: { send(m: Send): void; events: { done(r: object): void; delivered(d: { to: string; layer: Layer; from: string }): void } } }).radioEngine, send = radio.send.bind(radio), { events } = radio;
  radio.send = (m) => {
    sent.push({ ...m, at: b.app.now });
    if ((m.from === cut.node && cut.up.has(m.layer)) || (m.to === cut.node && cut.down.has(m.layer))) { if (m.reliable) events.done({ from: m.from, to: m.to, tag: m.tag, layer: m.layer, ok: false }); return; }
    send(m);
  };
  const got = events.delivered; events.delivered = (d) => { if (d.to === cut.node && cut.down.has(d.layer)) return; got(d); };
  return { cut, sent };
}
const drone = (b: Bench, id: string) => b.app.bandada.drones().find((d) => d.id === id)!;
async function out(id: string): Promise<{ b: Bench } & ReturnType<typeof tap>> {
  const b = await bench();
  await b.run(60);
  const t = tap(b); t.cut.node = sim(b, id).nodeId;
  const o = b.app.bandada.order({ op: "GO", to: { drones: [id] }, pos: at(b, 200, 60), ttlS: 120 }, "test");
  assert.ok(await b.until(() => o.status === "done", 400), o.status);
  return { b, ...t };
}
const states = (sent: (Send & { at: number })[], node: string, layer: Layer) => sent.filter((m) => m.from === node && m.type === TYPE.state && m.layer === layer && m.tag === "d");

test("a Mini shows each five minutes that its backbone works, and a Micro has none", async () => {
  const b = await bench();
  try {
    const { sent } = tap(b);
    await b.run(640);
    const mini = drone(b, "mini-1"), micro = drone(b, "micro-1"), node = sim(b, "mini-1").nodeId;
    assert.ok(mini.link.ways!.bandada && mini.link.ways!.troncal, JSON.stringify(mini.link));
    assert.equal(micro.link.ways!.troncal, null);
    assert.equal(mini.link.warning, undefined);
    const n = states(sent, node, "troncal").length;
    assert.ok(n === 2 || n === 3, `${n} states by the backbone in 640 s`);
    assert.equal(states(sent, sim(b, "micro-1").nodeId, "troncal").length, 0);
    assert.equal(b.log.filter((e) => /backbone|Both radios/.test(e.action)).length, 0, "nothing to warn of");
    assert.ok(!sent.some((m) => m.from === node && m.tag === "r"), "it does not repeat what others say");
  } finally { b.app.close(); }
});

test("nothing works on the flock: it goes on by the backbone, people are told, and orders get there", async () => {
  const { b, cut, sent } = await out("mini-2");
  try {
    cut.up.add("bandada"); cut.down.add("bandada");
    const from = b.app.now;
    assert.ok(await b.until(() => drone(b, "mini-2").link.warning === "Flock lost, on the backbone", 60), JSON.stringify(drone(b, "mini-2").link));
    await b.run(120);
    assert.equal(sim(b, "mini-2").mode, "hold", "the backbone is a link too: it does not go home");
    const far = states(sent, cut.node, "troncal").filter((m) => m.at > from);
    assert.ok(far.length >= 5, `${far.length}`);
    for (let i = 1; i < far.length; i++) assert.ok(far[i]!.at - far[i - 1]!.at >= 4800);
    assert.ok(far.length <= 9, `${far.length}`);
    assert.ok(b.app.now - drone(b, "mini-2").link.lastHeard < 25_000);
    const first = sent.length, go = b.app.bandada.order({ op: "GO", to: { drones: ["mini-2"] }, pos: at(b, 160, 60), ttlS: 120 }, "test");
    assert.ok(await b.until(() => go.status === "done", 200), go.status);
    const mine = sent.slice(first).filter((m) => m.to === cut.node);
    assert.ok(mine.length && mine[0]!.layer === "troncal", "it begins by the radio that works");
    cut.up.clear(); cut.down.clear();
    assert.ok(await b.until(() => drone(b, "mini-2").link.warning === undefined, 30));
    assert.deepEqual(b.log.filter((e) => e.actor === "Mini 2" && /backbone|Both/.test(e.action)).map((e) => e.action), ["Flock lost, on the backbone", "Both radios are heard"]);
    assert.ok(b.worst.sep >= TOO_CLOSE_M);
  } finally { b.app.close(); }
});

test("its flock hears but is not heard: the server calls it by the backbone, and that changes nothing in its flight", async () => {
  const { b, cut } = await out("mini-2");
  try {
    cut.up.add("bandada");
    const d = sim(b, "mini-2"), last = d.lastOrder, where = { ...d.at };
    assert.ok(await b.until(() => drone(b, "mini-2").link.warning === "Flock lost, on the backbone", 60), JSON.stringify(drone(b, "mini-2").link));
    let old = 0;
    await b.until(() => { old = Math.max(old, b.app.now - drone(b, "mini-2").link.lastHeard); return false; }, 180);
    assert.ok(old < 30_000, `${old} ms without a word`);
    assert.deepEqual([d.mode, d.lastOrder, d.at], ["hold", last, where]);
  } finally { b.app.close(); }
});

test("hold and return go by both radios at once, with one number, and are obeyed once", async () => {
  const { b, sent, cut } = await out("mini-2");
  try {
    const first = sent.length, back = b.app.bandada.order({ op: "RETURN", to: { drones: ["mini-2"] }, ttlS: 120 }, "test");
    assert.ok(await b.until(() => back.status === "done", 300), back.status);
    const mine = sent.slice(first).filter((m) => m.to === cut.node && m.type === TYPE.order).map((m) => ({ layer: m.layer, o: decodeOrder(m.bytes) })).filter((x) => x.o.op === "RETURN");
    assert.deepEqual(mine.map((x) => x.layer).sort(), ["bandada", "troncal"]);
    assert.equal(new Set(mine.map((x) => x.o.id)).size, 1);
    const said = sent.slice(first).filter((m) => m.from === cut.node && m.type === TYPE.reply).map((m) => ({ layer: m.layer, ...decodeReply(m.bytes) })).filter((r) => r.orderId === mine[0]!.o.id);
    assert.deepEqual(said.slice(0, 2).map((r) => [r.result, r.data]), [[0, 0], [3, 0]], "accepted, and then: repeated, I said accepted");
    assert.notEqual(said[0]!.layer, said[1]!.layer, "each by the radio it came by");
    assert.equal(back.replies.filter((r) => r.result === "Accepted").length, 1);
  } finally { b.app.close(); }
});

test("one radio of the two fails on the way down: the other copy is enough, and nothing is sent again", async () => {
  const { b, sent, cut } = await out("mini-2");
  try {
    cut.down.add("bandada");
    const first = sent.length, back = b.app.bandada.order({ op: "RETURN", to: { drones: ["mini-2"] }, ttlS: 120 }, "test");
    assert.ok(await b.until(() => back.status === "accepted", 6), back.status);
    await b.run(20);
    assert.equal(sent.slice(first).filter((m) => m.to === cut.node && m.type === TYPE.order && decodeOrder(m.bytes).op === "RETURN").length, 2);
  } finally { b.app.close(); }
});

test("the answer that nobody confirms goes by the other radio, and so does an alert", async () => {
  const { b, sent, cut } = await out("mini-2");
  try {
    cut.up.add("bandada");
    const look = b.app.bandada.order({ op: "LOOK", to: { drones: ["mini-2"] }, pos: at(b, 220, 80), ttlS: 60 }, "test");
    assert.ok(await b.until(() => look.status === "done", 5), look.status);
    const first = sent.length, [lat, lon] = at(b, 220, 80), n = b.app.bandada.incidents.length;
    const bytes = encodeAlert({ shortId: sim(b, "mini-2").spec.shortId, id: 77, class: "fire", confidence: 80, lat, lon, time: Math.floor(b.app.now / 1000), sensor: "thermal", errorM: 5 });
    const say = () => (b.app.cielo as unknown as { fromDrone(d: unknown, type: number, bytes: Uint8Array): void }).fromDrone(sim(b, "mini-2"), TYPE.alert, bytes);
    say(); await b.run(5);
    assert.equal(b.app.bandada.incidents.length, n + 1);
    assert.ok(sent.slice(first).some((m) => m.from === cut.node && m.type === TYPE.alert && m.layer === "troncal"));
    const i = b.app.bandada.incidents.at(-1)!;
    i.state = "confirmed"; i.decidedAt = b.app.now - 25 * 60_000;
    say(); await b.run(5);
    assert.equal(b.app.bandada.incidents.length, n + 1, "a late copy of the same alert opens nothing");
    assert.equal(open(b).filter((x) => x.class === "fire").length, 0);
  } finally { b.app.close(); }
});

test("what another drone says again by the backbone is not its own radio, and is old", async () => {
  const b = await bench();
  try {
    await b.run(60);
    const k = b.app.bandada.known.get("mini-1")!, up = b.app.field.events.uplink, bytes = encodeState({ ...k.state!, battery: 41 }), id = k.spec.shortId, said = k.said;
    k.ways.troncal = null; k.directAt = b.app.now - 60_000;
    const u = { sentinel: "CN-01", type: TYPE.state, bytes, hops: 2, snr: 0, layer: "troncal" as const, at: b.app.now, latencyMs: 100 };
    up(u); assert.equal(k.ways.troncal, null, "not known who said it");
    up({ ...u, at: u.at + 1, from: id + 1 }); assert.equal(k.ways.troncal, null, "another drone");
    assert.ok(k.said <= b.app.now - 10_000 || k.said === said);
    up({ ...u, at: u.at + 2, from: id }); assert.deepEqual(k.ways.troncal, { at: u.at + 2, via: "CN-01" });
    assert.equal(k.state!.battery, 41);
    assert.equal(k.said, u.at + 2 - 100, "said now");
  } finally { b.app.close(); }
});

test("a Centinela with nobody in the air near it does not make the nests speak by the backbone", async () => {
  const b = await bench();
  try {
    const d = sim(b, "mini-1");
    d.heardFlock(b.app.now, { tower: "CN-01", snr: 99, deaf: true });
    assert.equal(d.flockBad(b.app.now), false);
    d.mode = "hold"; assert.equal(d.flockBad(b.app.now), true, "in the air it does");
  } finally { b.app.close(); }
});

test("charge: what the board says is shown, and what stops it is written down once", async () => {
  const b = await bench();
  try {
    await b.run(60);
    const k = b.app.bandada.known.get("mini-1")!, up = b.app.field.events.uplink, say = (n: number) => up({ sentinel: "CN-01", type: TYPE.state, bytes: encodeState({ shortId: k.spec.shortId, mode: "nest", battery: 50, alt: 0, speed: 0, direction: 0, charge: "hot", chargePct: 0 }), hops: 1, snr: 50, layer: "bandada", at: b.app.now + n, latencyMs: 0, from: k.spec.shortId });
    say(1); say(2);
    assert.deepEqual(drone(b, "mini-1").charge, { state: "hot", pct: 0, fault: "The battery is too hot to charge" });
    assert.equal(b.log.filter((e) => e.action === "It does not charge").length, 1);
    await b.run(40);
    for (const d of b.app.bandada.drones()) {
      if (d.mode !== "nest") assert.equal(d.charge, undefined, "only in the nest");
      else { assert.ok(["charging", "full"].includes(d.charge!.state) && !d.charge!.fault, d.id); assert.equal(d.charge!.pct !== undefined, d.charge!.state === "charging"); }
    }
  } finally { b.app.close(); }
});

test("an old state never moves a drone back, and a clock that is put right does not silence it", async () => {
  const { b } = await out("mini-1");
  try {
    await b.run(20);
    const k = b.app.bandada.known.get("mini-1")!, now = () => Math.floor(b.app.now / 1000);
    const say = (time: number | undefined, layer: "bandada" | "troncal", lat = 39.75, more = {}) => { const { time: _, ...s } = k.state!; b.app.field.events.uplink({ sentinel: "CN-01", type: TYPE.state, bytes: encodeState({ ...s, lat, lon: -0.18, ...more, ...(time === undefined ? {} : { time: time & 0xffff }) }), hops: 1, snr: 30, layer, at: b.app.now + 1, latencyMs: 500, from: k.spec.shortId }); return Math.abs(k.state!.lat! - lat) < 1e-6; };
    for (const ago of [5, 12, 60, 600, 9000]) assert.equal(say(now() - ago, "troncal"), false, `${ago} s old`);
    assert.equal(say(now() - 600, "bandada"), false);
    assert.equal(b.log.some((e) => e.action === "Drone away from its lines"), false);
    assert.equal(say(undefined, "troncal", 39.75, { lastOrder: k.state!.lastOrder! - 100 }), false, "without a time, and it follows an older order than the flock says");
    k.clock = { time: (now() + 5000) & 0xffff, agrees: false };
    assert.equal(say(now(), "bandada", 39.751), true, "a wrong clock, now right");
    assert.equal(say(now() - 5000, "bandada", 39.752), false, "it jumps back: not at once");
    b.app.field.events.uplink = () => {};
    await b.run(61);
    b.app.field.events.uplink = (u) => (b.app.bandada as unknown as { uplink(x: typeof u): void }).uplink(u);
    assert.equal(say(now() - 5000, "troncal", 39.752), false, "the backbone could have kept it");
    assert.equal(say(now() - 5000, "bandada", 39.752), true, "but the flock not");
  } finally { b.app.close(); }
});
