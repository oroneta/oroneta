/** The nests on a post, under a shell of two halves: spec/NEST.md. That nobody passes through a closed one is checked in every test: helpers.ts. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { SimShells } from "../src/shells.ts";
import { bench, sim } from "./helpers.ts";

const at = (b: Awaited<ReturnType<typeof bench>>, id: string) => { const d = sim(b, id); return { d, shell: () => b.app.cielo!.shells.of(d.spec.nest, d.spec.bay)!, shown: () => b.app.bandada.nests().find((n) => n.id === d.spec.nest)!.shells![d.spec.bay], view: () => b.app.bandada.drones().find((x) => x.id === id)!, near: b.app.world.frame.toLatLon(d.air.nearestFree({ x: d.pad.x + 60, y: d.pad.y - 60 })!) }; };

test("it opens, the drone leaves, it closes; and the same when it comes home", async () => {
  const b = await bench({ seed: 2 });
  try { await b.run(20);
    const { d, shell, shown, near } = at(b, "mini-1"), k = b.app.bandada;
    assert.equal(shell(), "closed"); assert.equal(shown(), "closed");
    const from = b.app.now, o = k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: near }, "t");
    assert.ok(await b.until(() => shell() === "opening", 3)); assert.equal(d.flying, false);
    assert.ok(await b.until(() => shell() === "open", 8)); assert.equal(d.flying, false);
    assert.ok(await b.until(() => d.flying, 6)); assert.ok(b.app.now - from < 14_000, `${b.app.now - from} ms`);
    assert.ok(await b.until(() => shell() === "closed", 110), "it closes behind it");
    assert.ok(await b.until(() => o.status === "done", 60));
    k.order({ op: "RETURN", to: { drones: ["mini-1"] } }, "t");
    assert.ok(await b.until(() => shell() === "open", 30)); assert.ok(d.flying);
    assert.ok(await b.until(() => !d.flying, 200)); assert.equal(d.beside, null); assert.equal(shell(), "open");
    await b.run(20); assert.equal(shell(), "open");
    assert.ok(await b.until(() => shell() === "closed", 30)); assert.ok(d.offMm! <= 45);
  } finally { b.app.close(); }
});

test("a shell that does not open: nobody goes, the operator reads why, and another drone is chosen", async () => {
  const b = await bench({ seed: 2 });
  try { await b.run(20);
    const { d, shell, near } = at(b, "mini-1"), k = b.app.bandada, shells = b.app.cielo!.shells;
    shells.jam(d.spec.nest, d.spec.bay, true, b.app.now);
    const o = k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: near }, "t");
    assert.ok(await b.until(() => shell() === "stuck", 20));
    assert.ok(await b.until(() => o.status === "expired", 70)); assert.equal(o.replies.at(-1)!.result, "The shell of its nest did not open in time"); assert.equal(d.flying, false);
    assert.throws(() => k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: near }, "t"), /The shell of its nest does not open/);
    shells.jam(d.spec.nest, d.spec.bay, false, b.app.now);
    assert.ok(await b.until(() => shell() === "open", 8));
    await b.run(2); k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: near }, "t");
    assert.ok(await b.until(() => d.flying, 20));
  } finally { b.app.close(); }
});

test("it comes home and the shell does not open: without landing lights it goes to its safe place, and somebody has to put it back", async () => {
  const b = await bench({ seed: 2 });
  try { await b.run(20);
    const { d, shell, view, near } = at(b, "mini-1"), k = b.app.bandada, shells = b.app.cielo!.shells;
    k.order({ op: "GO", to: { drones: ["mini-1"] }, pos: near }, "t");
    assert.ok(await b.until(() => d.flying, 20)); assert.ok(await b.until(() => shell() === "closed", 110));
    shells.jam(d.spec.nest, d.spec.bay, true, b.app.now);
    k.order({ op: "RETURN", to: { drones: ["mini-1"] } }, "t");
    assert.ok(await b.until(() => !d.flying, 300)); assert.equal(shell(), "stuck"); assert.ok(d.beside);
    assert.ok(await b.until(() => view().besideNest !== undefined, 30));
    const [x, y] = [d.pos.x - d.pad.x, d.pos.y - d.pad.y]; assert.ok(Math.hypot(x, y) > 5 && Math.hypot(x, y) < 31);
    const full = d.battery; await b.run(120); assert.equal(d.battery, full, "nothing charges it there");
    shells.jam(d.spec.nest, d.spec.bay, false, b.app.now); d.beside = null; d.offMm = 10;
    assert.ok(await b.until(() => view().besideNest === undefined, 60));
    assert.ok(await b.until(() => shell() === "closed", 60));
  } finally { b.app.close(); }
});

test("without the server every shell opens before the Centinelas send anybody", async () => {
  const b = await bench({ seed: 2 });
  try { await b.run(60);
    const c = b.app.cielo!, all = () => c.drones.map((d) => c.shells.of(d.spec.nest, d.spec.bay)).filter((x) => x !== undefined);
    assert.ok(all().includes("closed"));
    c.trigger("site_link_down"); c.trigger("site_link_down");
    await b.run(29); assert.ok(all().every((x) => x === "open"), all().join());
    await b.run(150); assert.ok(all().every((x) => x === "open"));
    assert.ok(await b.until(() => all().includes("closed"), 200), "and they close again when it is back");
  } finally { b.app.close(); }
});

test("over 20 m/s it does not begin to move; what moves already, finishes", async () => {
  const b = await bench();
  try {
    const w = b.app.world, s = new SimShells(w, 0), n = [...w.nests.values()].find((x) => x.post)!;
    let now = 0; const run = (sec: number, wind: number) => { for (let i = 0; i < sec * 5; i++) s.step(200, (now += 200), wind, [], true); };
    s.leave(n.id, 0, 1, now); run(20, 21); assert.equal(s.of(n.id, 0), "opening");
    run(3, 10); run(4, 25); assert.equal(s.of(n.id, 0), "open");
    run(120, 25); assert.equal(s.of(n.id, 0), "open"); run(8, 5); assert.equal(s.of(n.id, 0), "closed");
    assert.equal(s.of("NI-01", 0), undefined, "a nest without a post has no shell");
  } finally { b.app.close(); }
});
