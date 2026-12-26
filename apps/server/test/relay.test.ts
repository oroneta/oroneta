/** What happens to the radio when a Centinela is cut off or gone. With the real ARIS code when it is built. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { TYPE, decodeState } from "@oroneta/trino";
import { arisAvailable } from "../src/node.ts";
import { dist } from "../src/geo.ts";
import { bench, open, sim, type Bench } from "./helpers.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";

const radio = arisAvailable() ? "aris" : "model";
const at = (b: Bench, x: number, y: number) => b.app.world.frame.toLatLon({ x, y });
const PLACE = { x: 1180, y: 280 };
/** A Micro, with one radio, waits outside the north breakwater, near CN-03 and 1.3 km from the others: they hear it once in a while, if at all. */
async function scene(): Promise<{ b: Bench; heard: { far: number } }> {
  const b = await bench({ radio });
  try {
    await b.run(150);
    /* This is about the radio. With its real battery a Micro can wait only about a minute 1.5 km from its nest, and then it goes home for that, with a good link. */
    Object.defineProperty(sim(b, "micro-3"), "battery", { get: () => 95, set() {} });
    const go = b.app.bandada.order({ op: "GO", to: { drones: ["micro-3"] }, pos: at(b, PLACE.x, PLACE.y), ttlS: 60 }, "test");
    assert.ok(await b.until(() => go.status === "done", 300), go.status);
  } catch (e) { b.app.close(); throw e; }
  const heard = { far: 0 }, up = b.app.field.events.uplink;
  b.app.field.events.uplink = (u) => { if (u.type === TYPE.state && u.layer === "troncal" && decodeState(u.bytes).shortId === sim(b, "micro-3").spec.shortId) { heard.far++; assert.ok(u.hops >= 2); } up(u); };
  return { b, heard };
}

test(`a Centinela goes down: a Plus or a Pro takes its place, and a drone in the shadow still obeys (${radio})`, async () => {
  const { b, heard } = await scene();
  try {
    const m = sim(b, "micro-3"), k = b.app.bandada.known.get("micro-3")!, relay = () => b.app.bandada.drones().find((d) => d.relay === "CN-03");
    b.app.cielo!.trigger("sentinel_down"); await b.run(1);
    assert.deepEqual(b.app.bandada.sentinelList().filter((s) => !s.online).map((s) => s.id), ["CN-03"]);
    assert.ok(await b.until(() => relay() !== undefined, 20), "nobody was sent");
    assert.match(b.app.world.byId.get(relay()!.id)!.model, /QN100|QN210/);
    assert.ok(await b.until(() => b.log.some((e) => e.action === "Radio relay in place"), 240), "it did not arrive");
    await b.run(60);
    assert.ok(m.mode === "hold" && dist(m.at, PLACE) < 5, `${m.mode}: its link is back before it gives up and goes home`);
    assert.ok(heard.far >= 2 && b.app.now - k.link.lastHeard < 40_000, `heard ${heard.far} times through the relay`);
    const back = b.app.bandada.order({ op: "RETURN", to: { drones: ["micro-3"] }, ttlS: 120 }, "test");
    assert.ok(await b.until(() => back.status === "accepted" || back.status === "done", 60), `${back.status}: the order did not get there`);
    assert.ok(await b.until(() => m.mode === "nest", 400));
    b.app.cielo!.trigger("reset");
    assert.ok(await b.until(() => relay() === undefined, 60), "with the Centinela back, the relay is free");
    assert.ok(b.worst.sep >= TOO_CLOSE_M && b.worst.battery > 5);
  } finally { b.app.close(); }
});

test(`a Centinela without the site network says again nearby what it hears on the backbone (${radio})`, async () => {
  const { b, heard } = await scene();
  try {
    const cn = b.app.cielo!.towers.find((t) => t.id === "CN-03")!, m = sim(b, "micro-3"), k = b.app.bandada.known.get("micro-3")!;
    cn.internet = false; b.app.field.events.sentinel("CN-03", { internet: false });
    await b.run(100);
    assert.equal(m.mode, "hold", "it still hears its Centinela");
    assert.ok(heard.far >= 3 && b.app.now - k.link.lastHeard < 40_000, "and we still know where it is");
    /* The others reach it now and then. Here they never do, so everything has to go through CN-03. */
    const tx = b.app.field.tx.bind(b.app.field);
    b.app.field.tx = (t) => { if (t.layer !== "bandada" || t.to !== m.spec.shortId) return tx(t); b.app.field.events.txDone(t.tag, false); return true; };
    const near = b.app.bandada.order({ op: "GO", to: { drones: ["micro-3"] }, pos: at(b, PLACE.x - 60, PLACE.y), ttlS: 120 }, "test");
    assert.ok(await b.until(() => near.status === "done", 110), `${near.status}: a flight, with its reserved way home before the order`);
    assert.ok(dist(m.at, { x: PLACE.x - 60, y: PLACE.y }) < 5);
    const back = b.app.bandada.order({ op: "RETURN", to: { drones: ["micro-3"] }, ttlS: 120 }, "test");
    assert.ok(await b.until(() => back.status === "accepted", 60), back.status);
    assert.ok(cn.said.size > 0, "through CN-03");
    assert.equal(b.app.bandada.drones().some((d) => d.relay), false, "no drone is needed for this");
    assert.equal(open(b).length, 0);
  } finally { b.app.close(); }
});
