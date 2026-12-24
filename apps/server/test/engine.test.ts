/** The engine for browsers: nothing of Node in it, and the same messages as the server. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import type { Live } from "@oroneta/contract";
import { Engine, Refused, crowd, sha256 } from "@oroneta/server/engine";
import { AirspaceBook } from "../src/airspace.ts";
import { fleet, portFile, portWorld } from "../src/node.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";
import { T0, bench } from "./helpers.ts";

const OURS: Record<string, string> = { "@oroneta/trino": "../../../packages/trino/src/index.ts", "@oroneta/contract": "../../../packages/contract/src/index.ts" };
/** Every import that can be reached from a file, with the way to it. Types do not count: they are gone when it runs. */
function reach(file: URL, seen = new Map<string, string[]>(), way: string[] = []): { from: string[]; what: string }[] {
  const path = fileURLToPath(file), here = [...way, path.split("/").at(-1)!];
  if (seen.has(path)) return [];
  seen.set(path, here);
  const text = readFileSync(file, "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const found = [...text.matchAll(/(?:^|\n)\s*(?:import|export)\s+(?!type\b)(?:[^"';]*?\sfrom\s*)?["']([^"']+)["']|\bimport\s*\(\s*["']([^"']+)["']/g)].map((m) => (m[1] ?? m[2])!);
  const own = [...text.matchAll(/\b(process|Buffer|require|__dirname)\s*[.(]/g)].map((m) => ({ from: here, what: `global ${m[1]}` }));
  return [...own, ...found.flatMap((what) => (what.startsWith(".") ? reach(new URL(what, file), seen, here) : OURS[what] ? reach(new URL(OURS[what], import.meta.url), seen, here) : [{ from: here, what }]))];
}
test("nothing of Node can be reached from the engine, and no other package", () => {
  assert.deepEqual(reach(new URL("../src/engine.ts", import.meta.url)).map((x) => `${x.from.join(" -> ")} -> ${x.what}`), []);
  assert.ok(reach(new URL("../src/serve.ts", import.meta.url)).some((x) => x.what.startsWith("node:")), "the check does see Node where it is");
});
test("its SHA-256 is SHA-256", () => { for (const t of ["", "abc", "ñ€😀".repeat(30), ..."x".repeat(130).split("").map((_, i, a) => a.slice(0, i).join(""))]) assert.equal(sha256(t), createHash("sha256").update(t).digest("hex")); });

test("orders, rehearsals, decisions and events, with the messages of the server", async () => {
  const got: Live[] = [], e = await Engine.create({ site: portFile(), models: fleet(), seed: 5, now: T0, push: (m) => got.push(structuredClone(m)) });
  try {
    const b = await bench();
    assert.deepEqual(Object.keys(e.snapshot()).sort(), Object.keys(b.app.bandada.snapshot(1)).sort());
    b.app.close();
    await e.advance(120_000); e.tick();
    assert.equal(e.snapshot().now, T0 + 120_000);
    const go = { op: "GO" as const, to: { drones: ["micro-5"] }, pos: e.app.world.frame.toLatLon({ x: -620, y: -560 }) };
    assert.equal(e.rehearse(go).ok, true);
    const o = e.order(go); assert.equal(o.by, "visitor");
    for (let i = 0; i < 200 && o.status !== "done"; i++) await e.advance(1000);
    assert.equal(o.status, "done");
    assert.throws(() => e.order({ ...go, to: { drones: ["nobody"] } }), (x) => x instanceof Refused && x.status === 404);
    e.trigger("intruder");
    const open = () => e.snapshot().incidents.find((i) => i.state === "verifying" || i.state === "new");
    for (let i = 0; i < 120 && !open(); i++) await e.advance(1000);
    e.verify(open()!.id); assert.equal(e.decide(open()!.id, "dismissed", "A test").decidedBy, "visitor");
    const r = e.addRoute({ name: "Mine", loop: true, drones: ["micro-3"], points: [{ pos: go.pos, alt: 48, holdS: 0 }, { pos: e.app.world.frame.toLatLon({ x: -950, y: -430 }), alt: 48, holdS: 0 }] });
    e.removeRoute(r.id); e.trigger("reset");
    for (const t of ["tick", "order", "incident", "route", "log", "hops", "coverage", "events", "snapshot"] as const) assert.ok(got.some((m) => m.t === t), t);
    const log = e.log(); for (let i = 1; i < log.length; i++) assert.equal(log[i]!.prev, log[i - 1]!.hash);
  } finally { e.close(); }
});

test("the port with 60 drones: every nest and route can be flown, and they work without coming close", async () => {
  const site = crowd(portFile(), 60), w = portWorld(site), book = new AirspaceBook(w);
  assert.equal(site.drones.length, 60); assert.equal(new Set(site.drones.map((d) => d.shortId)).size, 60); assert.equal(new Set(site.drones.map((d) => d.id)).size, 60);
  for (const d of site.drones) if (d.model !== "QN020") { const a = book.get(d); assert.equal(a.blocked(a.gate), null, `${d.id}: gate`); assert.ok(a.leave({ x: -620, y: -560 }), `${d.id}: way out`); }
  const b = await bench({ site });
  try {
    let most = 0;
    for (let i = 0; i < 20; i++) { await b.run(60); most = Math.max(most, b.app.bandada.drones().filter((d) => d.mode !== "nest").length); }
    assert.ok(most >= 15, `${most} in the air at most`);
    assert.ok(b.worst.sep >= TOO_CLOSE_M, `${b.worst.sep} m: ${b.worst.pair}`); assert.ok(b.worst.battery > 5);
  } finally { b.app.close(); }
});
