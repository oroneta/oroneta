import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { request } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Live, Role, Snapshot } from "@oroneta/contract";
import { TYPE, decodeHomePart, decodeOrder, decodeRoutePart, encodeReply, encodeState, fromHex, toHex } from "@oroneta/trino";
import { WebSocket } from "ws";
import { isLocal } from "../src/http.ts";
import { serve, type Running, type Settings } from "../src/serve.ts";
import { Store } from "../src/store.ts";

const pass: Record<Role, string> = { viewer: randomBytes(12).toString("hex"), operator: randomBytes(12).toString("hex"), admin: randomBytes(12).toString("hex") };
const users = (Object.keys(pass) as Role[]).map((role) => ({ email: `${role}@test.example`, name: role, role, password: pass[role] }));
const dir = mkdtempSync(join(tmpdir(), "oroneta-")), dist = join(dir, "dist");
mkdirSync(join(dist, "assets"), { recursive: true });
writeFileSync(join(dist, "index.html"), "<title>Mirador</title>"); writeFileSync(join(dist, "assets/a.js"), "1"); writeFileSync(join(dir, "secret.txt"), "no");
const settings = (o: Partial<Settings> = {}): Settings => ({ host: "127.0.0.1", port: 0, db: ":memory:", sealKey: "k".repeat(32), speed: 1, seed: 3, radio: "model", sessionHours: 1, origins: ["https://panel.example"], dist, users, auto: false, ...o });

let r: Running;
const token = {} as Record<Role, string>;
const call = async (method: string, path: string, o: { role?: Role; body?: unknown; token?: string; on?: Running } = {}) => {
  const t = o.token ?? (o.role ? token[o.role] : undefined);
  const res = await fetch(`http://127.0.0.1:${(o.on ?? r).port}${path}`, { method, headers: { ...(t ? { authorization: `Bearer ${t}` } : {}), ...(o.body === undefined ? {} : { "content-type": "application/json" }) }, ...(o.body === undefined ? {} : { body: JSON.stringify(o.body) }) });
  const text = await res.text();
  let json: any = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = text; }
  return { status: res.status, json, headers: res.headers };
};
const login = async (on: Running, role: Role): Promise<string> => (await call("POST", "/api/session", { on, body: { email: `${role}@test.example`, password: pass[role] } })).json.token;
before(async () => { r = await serve(settings()); for (const role of Object.keys(pass) as Role[]) token[role] = await login(r, role); await r.app.advance(60_000); });
after(async () => { await r.stop(); rmSync(dir, { recursive: true, force: true }); });

/** Opens a WebSocket; resolves with the socket and its messages, or with the HTTP status of the refusal. */
const ws = (port: number, path: string, headers: Record<string, string> = {}): Promise<{ ws: WebSocket; got: any[] } | number> => new Promise((resolve) => {
  const w = new WebSocket(`ws://127.0.0.1:${port}${path}`, { headers }), got: any[] = [];
  w.on("message", (m) => got.push(JSON.parse(String(m))));
  w.on("open", () => resolve({ ws: w, got }));
  w.on("unexpected-response", (_q, res) => { resolve(res.statusCode ?? 0); w.terminate(); });
  w.on("error", () => {});
});
const wait = async (what: () => boolean) => { for (let i = 0; i < 100 && !what(); i++) await new Promise((x) => setTimeout(x, 20)); return what(); };

test("health is public; everything else needs a session", async () => {
  assert.deepEqual((await call("GET", "/api/health")).json, { ok: true, radio: "model", remote: false });
  for (const [m, p] of [["GET", "/api/snapshot"], ["POST", "/api/rehearse"], ["POST", "/api/orders"], ["POST", "/api/routes"], ["DELETE", "/api/routes/RT-01"], ["POST", "/api/incidents/I-0001/decision"], ["POST", "/api/incidents/I-0001/close"], ["POST", "/api/incidents/I-0001/verify"], ["GET", "/api/log"], ["GET", "/api/log/verify"], ["POST", "/api/sim"]] as const) {
    const a = await call(m, p); assert.equal(a.status, 401, p); assert.equal(typeof a.json.error, "string");
    assert.equal((await call(m, p, { token: "x".repeat(43) })).status, 401, p);
  }
});

test("a viewer looks but does not order", async () => {
  for (const p of ["/api/snapshot", "/api/log", "/api/log/verify"]) assert.equal((await call("GET", p, { role: "viewer" })).status, 200);
  for (const [m, p] of [["POST", "/api/orders"], ["POST", "/api/routes"], ["DELETE", "/api/routes/RT-01"], ["POST", "/api/incidents/I-0001/decision"], ["POST", "/api/incidents/I-0001/close"], ["POST", "/api/incidents/I-0001/verify"], ["POST", "/api/sim"]] as const) assert.equal((await call(m, p, { role: "viewer", body: {} })).status, 403, p);
});

test("the snapshot has the whole port", async () => {
  const s = (await call("GET", "/api/snapshot", { role: "viewer" })).json as Snapshot;
  assert.equal(s.site.name, "Port de Llevant"); assert.equal(s.site.fictional, true); assert.equal(s.site.maxDronesPerPilot, 10); assert.match(s.site.maxDronesNote!, /assumes an authorisation/);
  assert.equal(s.drones.length, 18); assert.equal(s.site.sentinels.length, 6); assert.equal(s.site.nests.length, 10); assert.equal(s.models.length, 5);
  assert.ok(s.drones.some((d) => d.mode !== "nest")); assert.ok(s.coverage!.cells.length > 50); assert.ok(s.vessels.length > 5);
});

test("orders, routes and incidents through the API", async () => {
  const pos = r.app.world.frame.toLatLon({ x: -620, y: -560 }), body = { op: "GO", to: { drones: ["mini-5"] }, pos };
  const p = await call("POST", "/api/rehearse", { role: "viewer", body }); assert.equal(p.json.ok, true);
  const o = await call("POST", "/api/orders", { role: "operator", body }); assert.equal(o.status, 200); assert.equal(o.json.by, "operator@test.example");
  await r.app.advance(12_000);
  const seen = (await call("GET", "/api/snapshot", { role: "viewer" })).json as Snapshot; assert.equal(seen.orders.find((x) => x.id === o.json.id)!.status, "accepted");
  const bad = await call("POST", "/api/orders", { role: "operator", body: { ...body, pos: r.app.world.frame.toLatLon({ x: -360, y: -465 }) } });
  assert.equal(bad.status, 422); assert.match(bad.json.error, /No-fly zone: Fuel tanks/);
  for (const b of [{}, { op: "FLY", to: { all: true } }, { ...body, pos: [91, 0] }, { ...body, extra: 1 }, { op: "GO", to: { drones: [] } }, { ...body, ttlS: 99999 }, { ...body, pos: ["1", 2] }]) assert.equal((await call("POST", "/api/orders", { role: "operator", body: b })).status, 400);
  const route = await call("POST", "/api/routes", { role: "operator", body: { name: "Shipyard", loop: true, drones: [], models: ["QN060"], points: [{ pos: r.app.world.frame.toLatLon({ x: -1050, y: -560 }), alt: 50, holdS: 5 }] } });
  assert.equal(route.status, 200); assert.equal((await call("DELETE", `/api/routes/${route.json.id}`, { role: "operator" })).status, 204); assert.equal((await call("DELETE", `/api/routes/${route.json.id}`, { role: "operator" })).status, 404);
  assert.equal((await call("POST", "/api/sim", { role: "operator", body: { event: "intruder" } })).status, 204);
  for (let i = 0; i < 60 && !r.app.bandada.incidents.length; i++) await r.app.advance(2000);
  const id = r.app.bandada.incidents[0]!.id;
  assert.equal((await call("POST", `/api/incidents/${id}/decision`, { role: "operator", body: { state: "new" } })).status, 400);
  const d = await call("POST", `/api/incidents/${id}/decision`, { role: "operator", body: { state: "confirmed", note: "Patrol sent" } });
  assert.equal(d.status, 200); assert.equal(d.json.decidedBy, "operator@test.example");
  assert.equal((await call("POST", `/api/incidents/${id}/decision`, { role: "admin", body: { state: "dismissed" } })).status, 409);
  assert.equal(d.json.inProgress, true);
  const close = (role: Role, body: unknown) => call("POST", `/api/incidents/${id}/close`, { role, body });
  assert.equal((await close("viewer", { note: "Over" })).status, 403);
  for (const x of [{}, { note: " " }, { note: "a".repeat(201) }]) assert.equal((await close("operator", x)).status, 400);
  const end = await close("operator", { note: "A driver was lost" });
  assert.deepEqual([end.status, end.json.state, end.json.inProgress, end.json.closedBy, end.json.outcome], [200, "confirmed", undefined, "operator@test.example", "A driver was lost"]);
  assert.equal((await close("admin", { note: "Again" })).status, 409);
  assert.equal((await call("POST", "/api/incidents/I-9999/verify", { role: "operator" })).status, 404);
  assert.equal((await call("POST", `/api/incidents/${id}/reopen`, { role: "operator" })).status, 409, "it was confirmed");
  assert.equal((await call("POST", "/api/sim", { role: "operator", body: { event: "fire" } })).status, 204);
  const other = () => r.app.bandada.incidents.find((i) => i.id !== id);
  for (let i = 0; i < 60 && !other(); i++) await r.app.advance(2000);
  const second = other()!.id, off = await call("POST", `/api/incidents/${second}/decision`, { role: "operator", body: { state: "dismissed" } });
  assert.equal(off.status, 200); assert.ok(off.json.quietUntil > r.app.now);
  assert.equal((await call("POST", `/api/incidents/${second}/reopen`, { role: "viewer" })).status, 403);
  const again = await call("POST", `/api/incidents/${second}/reopen`, { role: "admin" }); assert.equal(again.status, 200); assert.notEqual(again.json.state, "dismissed"); assert.equal(again.json.history.at(-1).by, "admin@test.example");
  const log = (await call("GET", "/api/log?limit=1000", { role: "viewer" })).json as { action: string; actor: string }[];
  for (const a of ["Order given", "Order accepted", "Incident opened", "Incident confirmed", "Incident closed", "Incident dismissed", "Incident opened again", "Signed in", "Route created"]) assert.ok(log.some((e) => e.action === a), a);
  assert.equal((await call("GET", "/api/log/verify", { role: "viewer" })).json.ok, true);
});

test("sizes, types and unknown addresses", async () => {
  const send = (headers: Record<string, string>, body: string) => fetch(`http://127.0.0.1:${r.port}/api/session`, { method: "POST", headers, body }).then((x) => x.status);
  assert.equal(await send({ "content-type": "text/plain" }, "{}"), 415);
  assert.equal(await send({ "content-type": "application/json" }, "{"), 400);
  assert.equal(await send({ "content-type": "application/json" }, JSON.stringify({ email: "a".repeat(70_000), password: "x" })), 413);
  assert.equal((await call("GET", "/api/nothing", { role: "admin" })).status, 404);
  assert.equal((await call("GET", "/api/log?after=-1", { role: "admin" })).status, 400);
});

test("files of Mirador, and nothing outside its folder", async () => {
  assert.match((await call("GET", "/map/anything")).json, /Mirador/);
  assert.equal((await call("GET", "/assets/a.js")).headers.get("content-type"), "text/javascript; charset=utf-8");
  const raw = (path: string) => new Promise<number>((ok) => { request({ host: "127.0.0.1", port: r.port, path }, (x) => { x.resume(); ok(x.statusCode!); }).end(); });
  for (const p of ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/..%2f..%2fsecret.txt", "/%00"]) assert.notEqual(await raw(p), 200, p);
});

test("too many wrong passwords and it waits", async () => {
  const on = await serve(settings());
  try {
    const body = { email: "operator@test.example", password: "wrong-password" };
    for (let i = 0; i < 5; i++) assert.equal((await call("POST", "/api/session", { on, body })).status, 401);
    assert.equal((await call("POST", "/api/session", { on, body: { ...body, password: pass.operator } })).status, 429);
    assert.equal(typeof (await login(on, "viewer")), "string", "others still can");
    const a = await call("POST", "/api/session", { on, body: { email: "nobody@test.example", password: "wrong-password" } });
    assert.equal(a.json.error, "The email or the password is not right.");
  } finally { await on.stop(); }
});

test("sessions expire, and neither passwords nor tokens are stored as they are", () => {
  const s = new Store(":memory:", "k");
  s.addUser({ email: "A@b.example", name: "A", role: "viewer" }, "correct horse");
  const t = s.login("a@B.example", "correct horse", 1000, 5000); assert.ok("token" in t);
  assert.ok(s.session(t.token, 5999)); assert.equal(s.session(t.token, 6000), null);
  assert.deepEqual(s.login("a@b.example", "correct hors", 1000), { refused: "password" });
  const dump = JSON.stringify([s.db.prepare("SELECT * FROM users").all(), s.db.prepare("SELECT * FROM sessions").all()]);
  assert.ok(!dump.includes("correct horse") && !dump.includes(t.token));
  s.close();
});

test("live: token, origin, first a snapshot and then changes", async () => {
  assert.equal(await ws(r.port, "/api/live?token=no"), 401);
  assert.equal(await ws(r.port, `/api/live?token=${token.viewer}`, { origin: "https://evil.example" }), 403);
  assert.equal(await ws(r.port, `/api/live?token=${token.viewer}`, { origin: "null" }), 403);
  for (const origin of ["https://panel.example", `http://127.0.0.1:${r.port}`, "http://localhost:5174"]) { const c = await ws(r.port, `/api/live?token=${token.viewer}`, { origin }); assert.ok(typeof c !== "number", origin); c.ws.close(); }
  const c = await ws(r.port, `/api/live?token=${token.viewer}`);
  assert.ok(typeof c !== "number");
  assert.ok(await wait(() => c.got.length > 0)); assert.equal((c.got[0] as Live).t, "snapshot");
  c.ws.send(JSON.stringify({ op: "RETURN", to: { all: true } }));
  await r.app.advance(60_000); r.http.tick();
  const kinds = () => new Set((c.got as Live[]).map((m) => m.t));
  assert.ok(await wait(() => ["tick", "hops", "coverage"].every((k) => kinds().has(k as Live["t"]))), [...kinds()].join());
  c.ws.close();
});

test("only addresses of the site count as local", () => {
  for (const a of ["127.0.0.1", "::1", "::ffff:192.168.1.4", "10.0.0.8", "172.16.3.3", "fd12::1"]) assert.equal(isLocal(a), true, a);
  for (const a of ["8.8.8.8", "172.32.0.1", "::ffff:1.2.3.4", "2001:db8::1", ""]) assert.equal(isLocal(a), false, a);
});

test("black box: append-only, and any change shows", () => {
  const path = join(dir, "box.db"), s = new Store(path, "seal");
  for (let i = 0; i < 10; i++) s.append("operator", "Order given", { n: i, b: { z: 1, a: "ñ" } }, 1000 + i);
  assert.deepEqual(s.verifyLog(), { ok: true, entries: 10 });
  assert.throws(() => s.db.exec("UPDATE log SET actor='x' WHERE seq=3"), /append-only/);
  assert.throws(() => s.db.exec("DELETE FROM log WHERE seq=3"), /append-only/);
  s.close();
  const again = new Store(path, "seal");
  again.append("server", "Server started", {}, 2000); assert.deepEqual(again.verifyLog(), { ok: true, entries: 11 });
  /* Someone with the file in their hands removes the triggers. */
  const attack = (sql: string) => { again.db.exec("DROP TRIGGER IF EXISTS log_no_update; DROP TRIGGER IF EXISTS log_no_delete; SAVEPOINT a"); again.db.exec(sql); const v = again.verifyLog(); again.db.exec("ROLLBACK TO a; RELEASE a"); return v; };
  assert.deepEqual(attack("UPDATE log SET actor='other' WHERE seq=4"), { ok: false, entries: 3, brokenAt: 4 });
  assert.deepEqual(attack("UPDATE log SET detail='{}' WHERE seq=7"), { ok: false, entries: 6, brokenAt: 7 });
  assert.equal(attack("DELETE FROM log WHERE seq=5").brokenAt, 5);
  assert.equal(attack("DELETE FROM log WHERE seq>8").ok, false, "cutting the end");
  assert.equal(attack("DELETE FROM log").ok, false);
  assert.equal(again.verifyLog().ok, true);
  again.close();
});

test("gateway: a real Centinela signs in with its token, and orders and states go through it", async () => {
  const secret = randomBytes(24).toString("base64url"), nest = randomBytes(24).toString("base64url"), g = await serve(settings({ centinelas: { "CN-06": secret }, nests: { "NI-08/3": nest } })), t = await login(g, "operator");
  try {
    assert.equal(await ws(g.port, "/api/centinela", { authorization: "Bearer nope" }), 401);
    assert.equal(await ws(r.port, "/api/centinela", { authorization: `Bearer ${secret}` }), 404, "not with the simulator");
    const c = await ws(g.port, "/api/centinela", { authorization: `Bearer ${secret}` });
    assert.ok(typeof c !== "number");
    assert.ok(await wait(() => c.got.length > 0)); assert.equal(c.got[0].t, "standing");
    const d = g.app.world.byId.get("mini-5")!, [lat, lon] = g.app.world.frame.toLatLon(g.app.world.pad(d));
    const rx = (type: number, b: Uint8Array, auth = true) => c.ws.send(JSON.stringify({ t: "rx", type, hex: toHex(b), hops: 1, snr: 9, layer: "bandada", ms: 20, at: Date.now(), auth }));
    const state = encodeState({ shortId: d.shortId, mode: "nest", battery: 97, lat, lon, alt: 0, speed: 0, direction: 0, noFly: g.app.world.noFlyVersion }), old = encodeState({ shortId: d.shortId, mode: "nest", battery: 96, lat, lon, alt: 0, speed: 0, direction: 0 }), battery = () => g.app.bandada.drones().find((x) => x.id === "mini-5")!.battery;
    c.ws.send("rubbish"); rx(TYPE.state, state, false); await new Promise((x) => setTimeout(x, 100)); assert.equal(battery(), 0, "not authenticated: ignored");
    rx(TYPE.state, old); assert.ok(await wait(() => battery() === 96));
    const without = await call("POST", "/api/orders", { on: g, token: t, body: { op: "GO", to: { drones: ["mini-5"] }, pos: g.app.world.frame.toLatLon({ x: -620, y: -560 }) } });
    assert.ok(without.status >= 400); assert.match(without.json.error, /no no-fly zones on board/);
    rx(TYPE.state, state); assert.ok(await wait(() => battery() === 97));
    /* Its nest is on a post. Nobody says whether the shell is open: it does not go. */
    const go = () => call("POST", "/api/orders", { on: g, token: t, body: { op: "GO", to: { drones: ["mini-5"] }, pos: g.app.world.frame.toLatLon({ x: -620, y: -560 }) } });
    assert.match((await go()).json.error, /does not say whether its shell is open/);
    const ne = await ws(g.port, "/api/nest", { authorization: `Bearer ${nest}` }); assert.ok(typeof ne !== "number");
    const shell = (x: string) => ne.ws.send(JSON.stringify({ t: "nest", state: "full", reason: 0, shell: x })), shown = () => g.app.bandada.nests().find((n) => n.id === "NI-08")!;
    shell("ajar"); shell("stuck"); assert.ok(await wait(() => shown().shells?.[2] === "stuck")); assert.deepEqual(shown().shells, [null, null, "stuck"]); assert.ok(shown().places![0]!.fault); assert.match(shown().places![0]!.why!, /shell does not move/);
    assert.match((await go()).json.error, /does not open/);
    shell("closed"); assert.ok(await wait(() => shown().shells?.[2] === "closed"));
    c.got.length = 0;
    const o = await call("POST", "/api/orders", { on: g, token: t, body: { op: "GO", to: { drones: ["mini-5"] }, pos: g.app.world.frame.toLatLon({ x: -620, y: -560 }) } });
    assert.equal(o.status, 200, JSON.stringify(o.json));
    /* First its reserved way home, then the route, because the way out has corners. The order waits until its radio has everything: a drone never takes off without a way home. */
    const sentOf = (type: number) => c.got.filter((m) => m.t === "tx" && m.type === type), homes = async (from: number) => { for (let n = from; ; n++) { assert.ok(await wait(() => sentOf(TYPE.home).length > n)); const m = sentOf(TYPE.home)[n], h = decodeHomePart(fromHex(m.hex)); assert.equal(h.shortId, d.shortId); assert.equal(sentOf(TYPE.order).length, 0); c.ws.send(JSON.stringify({ t: "done", tag: m.tag, ok: true })); if (h.part + 1 === h.parts) return h.wayId; } };
    const wayId = await homes(0);
    assert.ok(await wait(() => c.got.some((m) => m.t === "tx" && m.type === TYPE.route)));
    const part = c.got.find((m) => m.t === "tx" && m.type === TYPE.route), sent = decodeRoutePart(fromHex(part.hex));
    assert.ok(sent.points.length > 1); assert.ok(!c.got.some((m) => m.t === "tx" && m.type === TYPE.order));
    c.ws.send(JSON.stringify({ t: "done", tag: part.tag, ok: true }));
    /* It asks for the shell at once, and the order waits until it is open. */
    assert.ok(await wait(() => ne.got.some((m) => m.t === "leave"))); assert.deepEqual(ne.got.find((m) => m.t === "leave"), { t: "leave", drone: d.shortId, s: 60 });
    shell("opening"); await new Promise((x) => setTimeout(x, 2500)); assert.ok(!c.got.some((m) => m.t === "tx" && m.type === TYPE.order), "no take-off under a shell that is not open");
    shell("open"); assert.ok(await wait(() => shown().shells?.[2] === "open")); await g.app.advance(1200);
    assert.ok(await wait(() => c.got.some((m) => m.t === "tx" && m.type === TYPE.order)));
    const order = decodeOrder(fromHex(c.got.find((m) => m.t === "tx" && m.type === TYPE.order).hex)); assert.ok(order.op === "ROUTE" && order.routeId === sent.routeId && order.wayId === wayId); assert.equal(order.target, d.shortId);
    /* It says that its way home is not complete: everything goes again, and the order with another number. */
    c.got.length = 0;
    rx(TYPE.reply, encodeReply({ shortId: d.shortId, orderId: order.id, result: 9, data: 0 }));
    assert.equal(await homes(0), wayId);
    assert.ok(await wait(() => sentOf(TYPE.route).length > 0)); c.ws.send(JSON.stringify({ t: "done", tag: sentOf(TYPE.route)[0].tag, ok: true }));
    assert.ok(await wait(() => sentOf(TYPE.order).length > 0));
    const second = decodeOrder(fromHex(sentOf(TYPE.order)[0].hex)); assert.ok(second.id > order.id);
    rx(TYPE.reply, encodeReply({ shortId: d.shortId, orderId: second.id, result: 0, data: 0 }));
    assert.ok(await wait(() => g.app.bandada.dispatch.orders.find((x) => x.id === o.json.id)?.status === "accepted"));
    assert.equal((await call("POST", "/api/sim", { on: g, token: t, body: { event: "fire" } })).status, 409);
    c.ws.close(); assert.ok(await wait(() => !g.app.bandada.sentinelList().find((s) => s.id === "CN-06")!.online));
  } finally { await g.stop(); }
});
test("a real nest signs in with its token, says how it is, and hears who is coming", async () => {
  const secret = randomBytes(24).toString("base64url"), tower = randomBytes(24).toString("base64url"), g = await serve(settings({ centinelas: { "CN-06": tower }, nests: { "NI-06/2": secret }, auto: true }));
  const nest = () => g.app.bandada.nests().find((n) => n.id === "NI-06")!, place = () => nest().places![0]!;
  try {
    assert.equal(await ws(g.port, "/api/nest", { authorization: "Bearer nope" }), 401);
    assert.equal(await ws(g.port, "/api/nest", { authorization: `Bearer ${tower}` }), 401, "the token of a tower is not that of a nest");
    assert.equal(await ws(r.port, "/api/nest", { authorization: `Bearer ${secret}` }), 404, "not with the simulator");
    assert.deepEqual([nest().online, place()], [false, { bay: 1, online: false, charging: false, fault: false }]);
    const c = await ws(g.port, "/api/nest", { authorization: `Bearer ${secret}` }); assert.ok(typeof c !== "number");
    const say = (m: object) => c.ws.send(JSON.stringify({ t: "nest", state: "charge", reason: 0, ...m }));
    c.ws.send("rubbish"); say({ state: "party" }); say({ amps: 900 }); await new Promise((x) => setTimeout(x, 100)); assert.equal(place().online, false, "rubbish is not a sign of life");
    say({ model: "QN060", drone: 7, volts: 24.1, amps: 7.4, contactMohm: 32, stripC: 31, boardC: 38 });
    assert.ok(await wait(() => place().charging)); assert.deepEqual(place(), { bay: 1, online: true, charging: true, fault: false, shortId: 7, amps: 7.4 }); assert.ok(nest().online && nest().charging);
    say({ state: "fault", reason: 20 }); assert.ok(await wait(() => place().fault)); assert.equal(place().why, "A strip switch is broken"); assert.equal(nest().charging, false);
    /* The drone of that place flies home: its landing light. The other places have nobody to tell. */
    const d = g.app.world.drones.find((x) => x.nest === "NI-06" && x.bay === 1)!, t = await ws(g.port, "/api/centinela", { authorization: `Bearer ${tower}` }), [lat, lon] = g.app.world.frame.toLatLon({ x: -300, y: 300 });
    assert.ok(typeof t !== "number");
    t.ws.send(JSON.stringify({ t: "rx", type: TYPE.state, hex: toHex(encodeState({ shortId: d.shortId, mode: "return", battery: 40, lat, lon, alt: 40, speed: 8, direction: 0 })), hops: 1, snr: 9, layer: "bandada", ms: 20, at: Date.now(), auth: true }));
    assert.ok(await wait(() => c.got.length > 0)); assert.deepEqual(c.got[0], { t: "expect", drone: d.shortId, s: 60 });
    c.ws.close(); assert.ok(await wait(() => !place().online));
    t.ws.close();
    await assert.rejects(serve(settings({ centinelas: { "CN-06": tower }, nests: { "NI-06/9": secret } })), /no landing place/);
  } finally { await g.stop(); }
});
test("moving by steps over HTTP: who may, what is checked, and what a refusal carries", async () => {
  const at = () => r.app.bandada.drones().find((d) => d.id === "mini-5")!, post = (p: string, body: unknown, role: Role = "operator") => call("POST", `/api/drones/mini-5/${p}`, { token: token[role], body });
  for (const [m, p] of [["GET", "steps"], ["POST", "step"], ["POST", "give-back"]] as const) { assert.equal((await call(m, `/api/drones/mini-5/${p}`)).status, 401); assert.equal((await call(m, `/api/drones/mini-5/${p}`, { token: token.viewer, ...(m === "POST" ? { body: { move: "up" } } : {}) })).status, 403); }
  assert.equal((await post("step", { move: "jump" })).status, 400); assert.equal((await post("step", { move: "up", size: 7 })).status, 400); assert.equal((await post("step", { move: "up", speed: 9 })).status, 400);
  assert.equal((await call("GET", "/api/drones/mini-5/steps?size=8", { token: token.operator })).status, 400);
  await call("POST", "/api/orders", { token: token.operator, body: { op: "GO", to: { drones: ["mini-5"] }, pos: r.app.world.frame.toLatLon({ x: -900, y: -300 }), ttlS: 300 } });
  for (let s = 0; s < 400 && !(at().mode === "hold" && at().speed < 0.5); s++) await r.app.advance(1000);
  const all = await call("GET", "/api/drones/mini-5/steps?size=10&degrees=15", { token: token.operator }); assert.equal(all.status, 200); assert.equal(Object.keys(all.json).length, 8); assert.equal(at().manual, undefined, "to ask changes nothing");
  const move = (["forward", "back", "left", "right"] as const).find((m) => all.json[m].ok)!, o = await post("step", { move, size: 10 }); assert.equal(o.status, 200, JSON.stringify(o.json)); assert.deepEqual(o.json.step, { move, size: 10 }); assert.equal(at().manual!.busy, true);
  const no = await post("step", { move }); assert.equal(no.status, 409); assert.match(no.json.error, /One step at a time/);
  assert.equal((await post("give-back", {})).status, 200); assert.equal(at().manual, undefined);
});
