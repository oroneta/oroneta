/** What was open when the server stopped is there when it starts again. */
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { AirspaceBook } from "../src/airspace.ts";
import { Corridors, Lease, loadLease, saveLease, track } from "../src/corridors.ts";
import { serve, type Settings } from "../src/serve.ts";
import { portWorld } from "../src/node.ts";
import type { Incident } from "@oroneta/contract";

test("incidents without a decision, orders on their way and changes of routes survive a restart", async () => {
  const dir = mkdtempSync(join(tmpdir(), "oroneta-")), s: Settings = { host: "127.0.0.1", port: 0, db: join(dir, "t.db"), sealKey: "k".repeat(32), speed: 1, seed: 5, radio: "model", sessionHours: 1, origins: [], dist: dir, users: [], auto: false };
  try {
    let r = await serve(s);
    const b = r.app.bandada, ll = (x: number, y: number) => r.app.world.frame.toLatLon({ x, y });
    await r.app.advance(120_000);
    r.app.cielo!.trigger("intruder");
    for (let i = 0; i < 120 && !b.incidents.length; i++) await r.app.advance(1000);
    const first = b.incidents[0]!;
    const made = b.addRoute({ name: "Shipyard round", loop: true, drones: ["mini-3"], points: [ll(-1050, -560), ll(-950, -430)].map((pos) => ({ pos, alt: 48, holdS: 0 })) }, "test");
    r.store.put("route", made);
    b.removeRoute("RT-04", "test"); r.store.put("removed", { id: "RT-04" });
    const order = b.order({ op: "GO", to: { drones: ["mini-5"] }, pos: ll(-620, -560), ttlS: 600 }, "test");
    assert.equal(order.status, "sent", "it has not arrived yet");
    await r.stop();

    r = await serve(s);
    const c = r.app.bandada, again = c.incidents.find((i) => i.id === first.id)!;
    assert.ok(again && (again.state === "new" || again.state === "verifying"), "nobody had decided");
    assert.ok(c.routes.some((x) => x.id === made.id && x.name === "Shipyard round")); assert.ok(!c.routes.some((x) => x.id === "RT-04"));
    const o = c.snapshot(1).orders.find((x) => x.id === order.id)!;
    let went = false;
    for (let i = 0; i < 400 && (o.status !== "done" || !went); i++) { await r.app.advance(1000); went ||= again.assigned.length > 0; }
    assert.equal(o.status, "done", "it was sent again and carried out");
    assert.ok(went, "and somebody goes to look");
    c.decide(again.id, "dismissed", "Checked on foot", "test");
    await r.stop();
    r = await serve(s);
    assert.equal(r.app.bandada.incidents.find((i) => i.id === first.id)!.decidedBy, "test");
    assert.equal(r.store.verifyLog().ok, true);
    await r.stop();
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("what is confirmed stays open through restarts, old databases and a hundred newer incidents, until a person closes it", async () => {
  const dir = mkdtempSync(join(tmpdir(), "oroneta-")), s: Settings = { host: "127.0.0.1", port: 0, db: join(dir, "t.db"), sealKey: "k".repeat(32), speed: 1, seed: 5, radio: "model", sessionHours: 1, origins: [], dist: dir, users: [], auto: false };
  const kept = (id: string, o: Partial<Incident>): Incident => ({ id, class: "fire", confidence: 90, pos: [41, 2], at: Date.now(), state: "confirmed", sources: [], assigned: ["mini-1"], summary: "", decidedBy: "ana", ...o });
  try {
    let r = await serve(s);
    const hour = 3_600_000, now = Date.now();
    /* As the server wrote them before "in progress" existed. */
    r.store.put("incident", kept("I-0001", { decidedAt: now - 72 * hour }));
    r.store.put("incident", kept("I-0002", { decidedAt: now - hour }));
    for (let n = 3; n < 260; n++) r.store.put("incident", kept(`I-${String(n).padStart(4, "0")}`, { state: "dismissed", decidedAt: now, assigned: [] }));
    await r.stop();

    r = await serve(s);
    const at = (id: string) => r.app.bandada.snapshot(1).incidents.find((i) => i.id === id);
    assert.equal(at("I-0001"), undefined, "days old: closed when it was confirmed, as the rule was");
    assert.deepEqual([at("I-0002")?.inProgress, at("I-0002")?.assigned], [true, []], "an hour old: it may still be going on");
    r.app.bandada.close("I-0002", "Put out by the port fire brigade", "ana");
    await r.stop();
    r = await serve(s);
    assert.equal(at("I-0002"), undefined);
    assert.ok(!r.app.bandada.incidents.some((i) => i.inProgress), "closed is closed after a restart too");
    assert.equal(r.store.all("incident").find((i) => i.id === "I-0002")!.outcome, "Put out by the port fire brigade");
    assert.equal(r.store.verifyLog().ok, true);
    await r.stop();
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("the lines of a drone in the air survive too", () => {
  const w = portWorld(), d = w.byId.get("mini-5")!, a = new AirspaceBook(w).get(d), l = new Lease(d.id, 60, false, track(a, a.pad, [{ x: -620, y: -560 }], false)!, 5);
  l.ids.push(77); l.confirmedAt = 9;
  const back = loadLease(JSON.parse(JSON.stringify(saveLease(l)))), c = new Corridors();
  c.take(back);
  assert.equal(c.conflict("other", 60, false, l.lines), d.id);
  assert.deepEqual([back.ids, back.confirmedAt, back.lines.length], [[77], 9, l.lines.length]);
});
