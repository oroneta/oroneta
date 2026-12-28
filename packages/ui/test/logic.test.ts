import type { Drone, Incident, Live, Order, RadioHop, Snapshot } from "@oroneta/contract";
import { describe, expect, it } from "vitest";
import { ago, confidence, duration, latency, metres, pct } from "../src/lib/format";
import { bearing, dist, fit, inPolygon, project, toLatLon, toXY, turn, unproject, zoomAt } from "../src/lib/geo";
import { health } from "../src/lib/health";
import { LEG_MS, LINGER_MS, schedule, trail } from "../src/lib/hops";
import { brokenLink, detailText, happenings } from "../src/lib/log";
import { openEdges } from "../src/lib/site";
import { agreed, airLimit, applyLive, kept, isOpen, missing, queue, remoteAccess, statusOf, stepPhase } from "../src/lib/state";

const centre: [number, number] = [39.748, -0.17], size = { w: 1000, h: 600 };
const hop = (from: string, to: string, at: number, extra: Partial<RadioHop> = {}): RadioHop => ({ from, to, at, layer: "troncal", ok: true, kind: "order", ...extra });
const drone = (d: Partial<Drone> = {}): Drone => ({ id: "mini-1", shortId: 1, dic: "", name: "Mini 1", model: "QN060", mode: "route", pos: centre, alt: 50, heading: 0, speed: 5, battery: 80, spareMin: 9, homeNest: "", link: { via: "CN-01", hops: 1, snr: 5, lastHeard: 1, layer: "bandada" }, video: true, ...d });
const incident = (id: string, at: number, state: Incident["state"] = "new"): Incident => ({ id, at, state, class: "person", confidence: 0.8, pos: centre, sources: [], assigned: [], summary: "" });
const snapshot = (s: Partial<Snapshot> = {}): Snapshot => ({ now: 0, simulated: true, speed: 1, windMs: 3, models: [], drones: [], vessels: [], routes: [], incidents: [], orders: [], radio: { engine: "model", delivered: 0, lost: 0, p50Ms: 0, p95Ms: 0, airtimePct: { bandada: 0, troncal: 0 } }, site: { id: "", name: "", fictional: true, centre, zones: [], sentinels: [], nests: [], maxAltM: 120 }, ...s });

describe("projection", () => {
  it("goes to metres and back", () => {
    const p = toLatLon({ x: 512, y: -340 }, centre), q = toXY(p, centre);
    expect(q.x).toBeCloseTo(512, 6); expect(q.y).toBeCloseTo(-340, 6);
    expect(dist(centre, p)).toBeCloseTo(Math.hypot(512, 340), 1);
  });
  it("puts north up and undoes itself", () => {
    const cam = { cx: 100, cy: 50, k: 0.5 }, s = project({ x: 100, y: 150 }, cam, size);
    expect(s).toEqual({ x: 500, y: 250 }); expect(unproject(s, cam, size)).toEqual({ x: 100, y: 150 });
  });
  it("zooms around the cursor", () => {
    const cam = { cx: 0, cy: 0, k: 1 }, at = { x: 200, y: 100 }, before = unproject(at, cam, size), after = unproject(at, zoomAt(cam, size, at, 2), size);
    expect(after.x).toBeCloseTo(before.x); expect(after.y).toBeCloseTo(before.y);
  });
  it("fits points inside what panels leave free", () => {
    const pad = { top: 20, right: 300, bottom: 40, left: 10 }, pts = [{ x: -500, y: -200 }, { x: 700, y: 300 }], cam = fit(pts, size, pad);
    for (const p of pts) { const s = project(p, cam, size); expect(s.x).toBeGreaterThanOrEqual(9.9); expect(s.x).toBeLessThanOrEqual(700.1); expect(s.y).toBeGreaterThanOrEqual(19.9); expect(s.y).toBeLessThanOrEqual(560.1); }
  });
  it("turns the short way and reads a compass", () => {
    expect(turn(350, 10)).toBe(20); expect(turn(10, 350)).toBe(-20);
    expect(bearing(centre, toLatLon({ x: -10, y: 0 }, centre))).toBeCloseTo(270);
  });
  it("opens only the straight cut of the site file", () => {
    const poly = [{ x: -100, y: -50 }, { x: 100, y: -50 }, { x: 100, y: 50 }, { x: 20, y: 10 }].map((p) => toLatLon(p, centre));
    const out = openEdges([{ id: "a", name: "", kind: "land", polygon: poly }], centre).get("a")!;
    expect(out[0]!.x).toBeLessThan(-10_000); expect(out[3]!.x).toBeCloseTo(20); expect(inPolygon({ x: 0, y: -60 }, out)).toBe(true);
  });
});
describe("formatting", () => {
  it("uses metric units and plain words", () => {
    expect(metres(840)).toBe("840 m"); expect(metres(1240)).toBe("1.2 km"); expect(duration(75)).toBe("1 min 15 s"); expect(duration(3600)).toBe("1 h");
    expect(pct(12.34, 1)).toBe("12.3%"); expect(latency(1500)).toBe("1.5 s"); expect(ago(0, 500)).toBe("just now"); expect(confidence(0.87)).toBe("87%"); expect(confidence(87)).toBe("87%");
  });
  it("describes a log entry without coordinates", () => {
    expect(detailText({ op: "GO", drones: ["mini-1"], pos: [1, 2], ok: true }, (id) => (id === "mini-1" ? "Mini 1" : id))).toBe("Go · Mini 1 · ok yes");
    expect(detailText({ remote: true }, String)).toBe("from outside"); expect(detailText({ incident: "I-0007", order: "O-1", note: "Put out" }, String)).toBe("Put out");
  });
});
describe("live state", () => {
  it("ignores changes before the snapshot, then applies them", () => {
    const m: Live = { t: "incident", data: incident("a", 1) };
    expect(applyLive(null, m)).toBeNull();
    const s = applyLive(applyLive(null, { t: "snapshot", data: snapshot() }), m)!;
    expect(s.incidents).toHaveLength(1);
    expect(applyLive(s, { t: "incident", data: incident("a", 1, "confirmed") })!.incidents).toEqual([incident("a", 1, "confirmed")]);
    expect(applyLive(s, { t: "hops", data: [] })).toBe(s);
  });
  it("puts unattended incidents first and leaves closed ones out", () => {
    expect(queue([incident("old", 1), incident("closed", 9, "dismissed"), incident("checking", 8, "verifying"), incident("new", 5)]).map((i) => i.id)).toEqual(["new", "old", "checking"]);
  });
  it("keeps a confirmed incident open until a person closes it", () => {
    const going: Incident = { ...incident("going", 9, "confirmed"), inProgress: true }, over: Incident = { ...incident("over", 9, "confirmed"), closedBy: "ana", closedAt: 10, outcome: "Put out" };
    expect(queue([over, going, incident("checking", 2, "verifying"), incident("new", 1)]).map((i) => i.id)).toEqual(["new", "checking", "going"]);
    expect([isOpen(going), isOpen(over)]).toEqual([true, false]);
    expect(statusOf(going)).toEqual({ text: "Confirmed, in progress", tone: "bad" }); expect(statusOf(over)).toEqual({ text: "Closed", tone: "ok" });
  });
  it("says what an order still needs", () => {
    expect(missing("GO", [], true)).toMatch(/drones/); expect(missing("GO", ["a"], false)).toMatch(/map/); expect(missing("HOLD", ["a"], false)).toBeNull();
  });
  it("counts only outdoor drones against the limit", () => {
    const models = [{ code: "QN060", sensors: ["gnss"] }, { code: "QN020", sensors: ["tof"] }] as unknown as Snapshot["models"];
    const s = snapshot({ models, drones: [drone(), drone({ id: "b", mode: "nest" }), drone({ id: "n", model: "QN020" })] });
    expect(airLimit(s)).toBeNull();
    expect(airLimit({ ...s, site: { ...s.site, maxDronesPerPilot: 5, pilotsOnDuty: 2 } })).toBe("In the air: 1 of 10 allowed");
  });
  it("knows an internet outage from a site problem", () => { expect(remoteAccess(snapshot())).toBe(true); expect(remoteAccess(snapshot({ events: ["internet_down"] }))).toBe(false); expect(remoteAccess(snapshot({ events: ["site_link_down"] }))).toBe(true); });
  it("reads health from what the drone reports", () => {
    expect(health(drone(), 1000).tone).toBe("ok"); expect(health(drone(), 20_000).tone).toBe("warn"); expect(health(drone({ mode: "fault" }), 0).tone).toBe("bad"); expect(health(drone({ battery: 12 }), 0).tone).toBe("warn");
  });
});
describe("patrols", () => {
  const min = 60_000, now = 500 * min;
  it("says how much of the time somebody was there, and since when nobody is", () => {
    expect(kept({ routeId: "R", kind: "continuous", pct: 79, windowMin: 240, emptySince: now - 6.5 * min }, now)).toEqual({ text: "79% of the last 4 h", more: "Nobody there for 6 min", low: true });
    expect(kept({ routeId: "R", kind: "continuous", pct: 95, windowMin: 20 }, now)).toEqual({ text: "95% of the last 20 min", low: false });
    // The first drone is still on its way: a share of two minutes says nothing. Somebody missing is said all the same.
    expect(kept({ routeId: "R", kind: "continuous", pct: 53, windowMin: 2 }, now)).toEqual({ text: "Just started", low: false });
    expect(kept({ routeId: "R", kind: "continuous", pct: 53, windowMin: 8, emptySince: now - 4 * min, warning: { since: now, late: true, text: "Quays: Nobody watching for 4 min." } }, now)).toMatchObject({ low: true, why: "Nobody watching for 4 min." });
    expect(kept({ routeId: "R", kind: "continuous", pct: 0, windowMin: 0, emptySince: now }, now)).toEqual({ text: "Just started", more: "Nobody there right now", low: false });
  });
  it("counts rounds", () => {
    const w = kept({ routeId: "R", kind: "rounds", pct: 91, windowMin: 240, done: 11, due: 12, lastAt: now }, now);
    expect(w.text).toBe("11 of 12 rounds"); expect(w.more).toMatch(/^last at \d\d:\d\d$/); expect(w.low).toBe(true);
    expect(kept({ routeId: "R", kind: "rounds", pct: 100, windowMin: 2, done: 0, due: 0 }, now)).toEqual({ text: "No round due yet", low: false });
  });
  it("follows the ticks, and keeps the last ones when a tick has none", () => {
    const tick = { t: "tick", now: 1, drones: [], vessels: [], radio: snapshot().radio, windMs: 0 } as Live, patrols = [{ routeId: "R", kind: "rounds" as const, pct: 100, windowMin: 1 }];
    const s = applyLive(snapshot(), { ...tick, patrols } as Live);
    expect(s!.patrols).toEqual(patrols); expect(applyLive(s, tick)!.patrols).toEqual(patrols);
  });
});
describe("proposals", () => {
  it("calls it clear only when two kinds of sensor agree", () => {
    const i = (confidence: number, ...sensors: string[]) => ({ confidence, sources: sensors.map((sensor) => ({ by: "x", sensor, confidence, at: 0 })) }) as unknown as Incident;
    expect([agreed(i(90, "camera360", "thermal")), agreed(i(90, "camera", "camera")), agreed(i(70, "camera", "thermal"))]).toEqual([true, false, false]);
  });
});
describe("steps", () => {
  it("knows how far a step has got", () => {
    const o = (status: Order["status"]) => ({ status }) as Order;
    expect([stepPhase(undefined, 0), stepPhase(o("sent"), 0), stepPhase(o("accepted"), 0), stepPhase(o("accepted"), 2), stepPhase(o("done"), 2), stepPhase(o("rejected"), 0), stepPhase(o("expired"), 0)])
      .toEqual(["sent", "sent", "accepted", "moving", "there", "failed", "failed"]);
  });
});
describe("radio hops", () => {
  it("draws a chain one hop after another", () => {
    const legs = schedule([], [hop("A", "B", 1), hop("B", "d", 2)], 1000);
    expect(legs.map((l) => l.start)).toEqual([1000, 1000 + LEG_MS]);
    expect(schedule(legs, [hop("d", "e", 3)], 1100).at(-1)!.start).toBe(1000 + 2 * LEG_MS);
  });
  it("does not chain through a lost hop, nor mix answers with orders", () => {
    const legs = schedule([], [hop("A", "B", 1, { ok: false }), hop("B", "d", 2), hop("d", "B", 3, { kind: "reply" })], 0);
    expect(legs.map((l) => l.start)).toEqual([0, 0, 0]);
  });
  it("forgets old legs", () => { expect(schedule(schedule([], [hop("A", "B", 1)], 0), [], LEG_MS + LINGER_MS + 1)).toEqual([]); });
  it("names the path, or says nothing", () => {
    expect(trail([hop("A", "B", 1), hop("B", "d", 2)], "d")).toEqual(["A", "B", "d"]); expect(trail([hop("A", "B", 1)], "d")).toEqual([]);
    expect(trail([hop("A", "d", 1, { ok: false })], "d")).toEqual([]);
  });
});
describe("log chain", () => {
  it("finds the first entry that does not fit", () => {
    const e = (seq: number, prev: string, hash: string) => ({ seq, prev, hash });
    expect(brokenLink([e(1, "", "a"), e(2, "a", "b"), e(3, "b", "c")])).toBeNull(); expect(brokenLink([e(1, "", "a"), e(2, "x", "b")])).toBe(2); expect(brokenLink([e(1, "", "a"), e(5, "x", "b")])).toBeNull();
  });
});

describe("the event list", () => {
  const e = (seq: number, actor: string, action: string, detail: Record<string, unknown>) => ({ seq, at: seq, actor, action, detail, prev: "", hash: "" }), name = (x: string) => ({ "micro-1": "Micro 1", "micro-2": "Micro 2" })[x] ?? x;
  it("tells an order once, with how it ended", () => {
    const all = [e(1, "ana", "Order given", { order: "O-1", op: "RETURN", to: ["micro-1", "micro-2"] }), e(2, "Micro 1", "Order accepted", { order: "O-1" })];
    expect(happenings(all, name)).toMatchObject([{ kind: "orders", title: "Return", text: "Micro 1, Micro 2", result: { text: "1 of 2 accepted", tone: "info" } }]);
    all.push(e(3, "Micro 2", "Order accepted", { order: "O-1" }));
    expect(happenings(all, name)[0]!.result!.text).toBe("Accepted");
    all.push(e(4, "Micro 1", "Order not carried out", { order: "O-1", reason: "Low battery" }));
    expect(happenings(all, name)).toMatchObject([{ text: "Micro 1, Micro 2 · Low battery", result: { text: "1 of 2 accepted", tone: "bad" } }]);
  });
  it("says when an incident was closed", () => {
    const all = [e(1, "CN-01", "Incident opened", { incident: "I-1", class: "fire", confidence: 90, where: "Yard" }), e(2, "ana", "Incident confirmed", { incident: "I-1" })];
    expect(happenings(all, name)[0]!.result!.tone).toBe("bad");
    all.push(e(3, "ana", "Incident closed", { incident: "I-1", note: "Put out" }));
    expect(happenings(all, name)).toMatchObject([{ title: "Fire", result: { tone: "ok" } }]); expect(happenings(all, name)[0]!.result!.text).toMatch(/closed/i);
  });
  it("tells an incident once, with the last look and the decision", () => {
    const all = [e(1, "CN-01", "Incident opened", { incident: "I-1", class: "person", confidence: 55, where: "near Yard" }), e(2, "Plus 1", "Alert added to incident", { incident: "I-1", confidence: 90 }), e(3, "Bandada", "Second look agrees", { incident: "I-1" })];
    expect(happenings(all, name)).toMatchObject([{ kind: "alerts", title: "Person", text: "near Yard · 90%", result: { text: "Second look agrees" }, incident: "I-1" }]);
  });
  it("puts what stops the watch among the alerts, and good news not", () => {
    const kinds = ["Cameras do not see", "Link lost", "Patrol not kept", "Cameras see again", "Patrol kept again"].map((a, i) => happenings([e(i, "x", a, {})], name)[0]!.kind);
    expect(kinds).toEqual(["alerts", "alerts", "alerts", "other", "other"]);
  });
});
describe("a drone that does not see", () => {
  it("is not in good health, also with a full battery and a good link", () => {
    expect(health(drone({ notSeeing: { since: 1, text: "Fog" } }), 2)).toEqual({ tone: "warn", text: "Its cameras do not see" });
    expect(health(drone(), 2).tone).toBe("ok");
  });
  it("makes its patrol say why", () => {
    const k = kept({ routeId: "r", kind: "continuous", pct: 95, windowMin: 60, emptySince: 0, warning: { since: 0, late: true, text: "Quays: Nobody watching for 2 min. Mini 1 is there, but its cameras do not see." } }, 120_000);
    expect(k).toEqual({ text: expect.any(String) as string, low: true, why: "Nobody watching for 2 min. Mini 1 is there, but its cameras do not see." });
  });
});
