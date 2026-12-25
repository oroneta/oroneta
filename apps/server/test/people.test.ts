/** Adding people, roles, passwords and disabling: who may, from where, and that the site always has an administrator. */
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { request } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { WebSocket } from "ws";
import { weak } from "../src/people.ts";
import { codeAt, counterAt } from "../src/second.ts";
import { serve, type Running } from "../src/serve.ts";

const BOSS = "boss@test.example", OPE = "ope@test.example", bossPw = randomBytes(12).toString("hex"), opePw = randomBytes(12).toString("hex"), dir = mkdtempSync(join(tmpdir(), "oroneta-"));
let r: Running, boss = "", ope = "";
const call = (method: string, path: string, o: { token?: string; body?: unknown; ip?: string } = {}): Promise<{ status: number; json: any }> => new Promise((resolve, reject) => {
  const data = o.body === undefined ? undefined : JSON.stringify(o.body), q = request({ host: "127.0.0.1", port: o.ip ? r.remotePort : r.port, method, path, headers: { ...(o.ip ? { "x-oroneta-remote": o.ip } : {}), ...(o.token ? { authorization: `Bearer ${o.token}` } : {}), ...(data ? { "content-type": "application/json", "content-length": Buffer.byteLength(data) } : {}) } }, (res) => { let t = ""; res.on("data", (c) => (t += c)); res.on("end", () => { let json: any = t; try { json = JSON.parse(t); } catch { /* text */ } resolve({ status: res.statusCode!, json }); }); });
  q.on("error", reject); q.end(data);
});
const signIn = (email: string, password: string) => call("POST", "/api/session", { body: { email, password } }), on = (email: string, what: string) => `/api/users/${encodeURIComponent(email)}/${what}`;
const manage = (email: string, what: string, body: object = {}, token = boss) => call("POST", on(email, what), { token, body: { password: bossPw, ...body } });
const log = (action: string) => r.store.log(0, 10_000).filter((e) => e.action === action);
/** Added, and with a password of their own. */
async function person(email: string, role: string, password = randomBytes(12).toString("hex")): Promise<{ token: string; password: string; first: string }> {
  const a = await call("POST", "/api/users", { token: boss, body: { email, name: "N", role, password: bossPw } }); assert.equal(a.status, 200, JSON.stringify(a.json));
  const token = (await signIn(email, a.json.oneTimePassword)).json.token; assert.equal((await call("POST", "/api/session/password", { token, body: { old: a.json.oneTimePassword, password } })).status, 204);
  return { token, password, first: a.json.oneTimePassword };
}
before(async () => {
  r = await serve({ host: "127.0.0.1", port: 0, remotePort: 0, db: join(dir, "p.db"), sealKey: "k".repeat(32), totpKey: "t".repeat(32), speed: 1, seed: 3, radio: "model", sessionHours: 1, origins: [], dist: dir, auto: false, users: [{ email: BOSS, name: "B", role: "admin", password: bossPw }, { email: OPE, name: "O", role: "operator", password: opePw }] });
  boss = (await signIn(BOSS, bossPw)).json.token; ope = (await signIn(OPE, opePw)).json.token; await r.app.advance(60_000);
});
after(async () => { await r.stop(); rmSync(dir, { recursive: true, force: true }); });

test("passwords: long enough and not a common one. No rules about capitals or signs", () => {
  for (const bad of ["short", "elevenchars", "aaaaaaaaaaaaaa", "123123123123", "123456789012", "Password1234", "oroneta-2026!", "me@port.example"]) assert.ok(weak(bad, "me@port.example"), bad);
  for (const good of ["the grey crane sleeps", "grúas y gaviotas", "kjhtrwqpzxmn", "my oroneta flies home"]) assert.equal(weak(good, "me@port.example"), null, good);
});
test("a new person gets a one-time password, and can do nothing before changing it", async () => {
  const a = await call("POST", "/api/users", { token: boss, body: { email: " New@Test.example ", name: "New", role: "operator", password: bossPw } });
  assert.equal(a.status, 200, JSON.stringify(a.json)); assert.match(a.json.oneTimePassword, /^([A-Z2-7]{4}-){3}[A-Z2-7]{4}$/); assert.equal(a.json.person.email, "new@test.example"); assert.equal(a.json.person.changePassword, true);
  const s = await signIn("new@test.example", a.json.oneTimePassword), token = s.json.token; assert.equal(s.json.changePassword, true);
  for (const [m, p] of [["GET", "/api/snapshot"], ["POST", "/api/orders"], ["GET", "/api/log"], ["POST", "/api/live-ticket"], ["POST", "/api/totp"], ["GET", "/api/users"]] as const) { const x = await call(m, p, { token, ...(m === "POST" ? { body: {} } : {}) }); assert.equal(x.status, 403, p); assert.equal(x.json.changePassword, true); }
  assert.equal(await new Promise((ok) => { const w = new WebSocket(`ws://127.0.0.1:${r.port}/api/live?token=${token}`); w.on("open", () => ok(200)); w.on("unexpected-response", (_q, x) => ok(x.statusCode)); w.on("error", () => {}); }), 401);
  assert.equal((await call("GET", "/api/session", { token })).json.changePassword, true);
  const change = (old: string, password: string) => call("POST", "/api/session/password", { token, body: { old, password } });
  assert.equal((await change("wrong", "the grey crane sleeps")).status, 403); assert.equal((await change(a.json.oneTimePassword, "short")).status, 400); assert.equal((await change(a.json.oneTimePassword, a.json.oneTimePassword)).status, 400);
  assert.equal((await change(a.json.oneTimePassword, "the grey crane sleeps")).status, 204); assert.equal((await call("GET", "/api/snapshot", { token })).status, 200);
  assert.equal((await signIn("new@test.example", a.json.oneTimePassword)).status, 401, "it no longer works"); assert.equal((await signIn("new@test.example", "the grey crane sleeps")).json.changePassword, undefined);
  assert.equal((await call("POST", "/api/users", { token: boss, body: { email: "NEW@test.example", name: "x", role: "viewer", password: bossPw } })).status, 409);
});
test("only an administrator, with their own password, and only at the site", async () => {
  const body = { email: "x@test.example", name: "x", role: "viewer", password: opePw };
  assert.equal((await call("POST", "/api/users", { token: ope, body })).status, 403); assert.equal((await call("POST", "/api/users", { body })).status, 401); assert.equal((await call("POST", "/api/users", { token: boss, body: { ...body, password: "wrong" } })).status, 403);
  for (const w of ["role", "password", "disable", "enable"]) assert.equal((await call("POST", on(BOSS, w), { token: ope, body: { password: opePw, role: "viewer" } })).status, 403, w);
  for (const bad of [{ email: "no" }, { role: "god" }, { name: " " }, { extra: 1 }]) assert.equal((await call("POST", "/api/users", { token: boss, body: { ...body, password: bossPw, ...bad } })).status, 400, JSON.stringify(bad));
  assert.equal((await manage("nobody@test.example", "disable")).status, 404); assert.equal(r.store.known("x@test.example"), null);
  /* The same administrator from outside. */
  const secret = r.store.enrol(BOSS)!; r.store.confirm(BOSS, codeAt(secret, counterAt(Date.now()))); r.store.db.prepare("UPDATE second SET last=0").run();
  const ip = "10.77.0.2", far = (await call("POST", "/api/session", { ip, body: { email: BOSS, password: bossPw, code: codeAt(secret, counterAt(Date.now())) } })).json.token;
  const p = await person("far@test.example", "viewer");
  assert.equal((await call("POST", "/api/users", { ip, token: far, body: { ...body, password: bossPw } })).status, 403);
  for (const w of ["role", "password", "enable"]) assert.equal((await call("POST", on("far@test.example", w), { ip, token: far, body: { password: bossPw, role: "admin" } })).status, 403, w);
  assert.equal((await call("POST", on("far@test.example", "disable"), { ip, token: far })).status, 200, "to disable is urgent: also from outside"); assert.equal((await call("GET", "/api/snapshot", { token: p.token })).status, 401);
});
test("the site always has an administrator who can sign in", async () => {
  assert.equal((await manage(BOSS, "disable")).status, 409); assert.equal((await manage(BOSS, "role", { role: "viewer" })).status, 409); assert.equal((await manage(BOSS, "password")).status, 409);
  /* One who has never signed in does not count. */
  const a = await call("POST", "/api/users", { token: boss, body: { email: "two@test.example", name: "2", role: "admin", password: bossPw } }); assert.equal((await manage(BOSS, "disable")).status, 409);
  const t = (await signIn("two@test.example", a.json.oneTimePassword)).json.token; await call("POST", "/api/session/password", { token: t, body: { old: a.json.oneTimePassword, password: "the grey crane sleeps" } });
  assert.equal((await manage(BOSS, "role", { role: "operator" })).status, 200); assert.equal((await call("GET", "/api/users", { token: boss })).status, 401, "the sessions end with the role");
  const back = await call("POST", on(BOSS, "role"), { token: t, body: { role: "admin", password: "the grey crane sleeps" } }); assert.equal(back.status, 200); boss = (await signIn(BOSS, bossPw)).json.token;
  assert.equal((await manage("two@test.example", "disable")).status, 200); assert.equal((await manage(BOSS, "disable")).status, 409, "a disabled one does not count");
  assert.equal((await manage(OPE, "role", { role: "operator" })).status, 200, "the same role: nothing happens"); assert.equal((await call("GET", "/api/snapshot", { token: ope })).status, 200);
});
test("a reset ends the sessions, and the one-time password ends after three days", async () => {
  const p = await person("lost@test.example", "operator"), a = await manage("lost@test.example", "password"); assert.equal(a.status, 200); assert.equal(a.json.hours, 72);
  assert.equal((await call("GET", "/api/snapshot", { token: p.token })).status, 401); assert.equal((await signIn("lost@test.example", p.password)).status, 401);
  const real = Date.now; Date.now = () => real() + 73 * 3600_000; try { const s = await signIn("lost@test.example", a.json.oneTimePassword); assert.equal(s.status, 401); assert.match(s.json.error, /too old/); } finally { Date.now = real; }
  assert.equal((await signIn("lost@test.example", a.json.oneTimePassword)).status, 200);
});
test("somebody disabled is out at once: session, live view, an order half sent, and the drone in their hands", async () => {
  const p = await person("hands@test.example", "operator"), k = r.app.bandada, at = () => k.drones().find((d) => d.id === "micro-5")!;
  await call("POST", "/api/orders", { token: p.token, body: { op: "GO", to: { drones: ["micro-5"] }, pos: r.app.world.frame.toLatLon({ x: -900, y: -300 }), ttlS: 300 } });
  for (let s = 0; s < 400 && !(at().mode === "hold" && at().speed < 0.5); s++) await r.app.advance(1000);
  const all = (await call("GET", "/api/drones/micro-5/steps", { token: p.token })).json, move = ["forward", "back", "left", "right"].find((m) => all[m].ok); assert.equal((await call("POST", "/api/drones/micro-5/step", { token: p.token, body: { move } })).status, 200); assert.equal(at().manual!.by, "hands@test.example");
  const w = new WebSocket(`ws://127.0.0.1:${r.port}/api/live?token=${p.token}`), closed = new Promise<number>((ok) => w.on("close", ok)); await new Promise((ok) => w.on("open", ok));
  const body = JSON.stringify({ op: "RETURN", to: { all: true } }), orders = k.snapshot(1).orders.length;
  const half = new Promise<number>((ok) => { const q = request({ host: "127.0.0.1", port: r.port, method: "POST", path: "/api/orders", headers: { authorization: `Bearer ${p.token}`, "content-type": "application/json", "content-length": body.length } }, (x) => { x.resume(); ok(x.statusCode!); }); q.write(body.slice(0, 5)); setTimeout(() => q.end(body.slice(5)), 400); });
  await new Promise((ok) => setTimeout(ok, 100)); assert.equal((await manage("hands@test.example", "disable")).status, 200);
  assert.equal(await closed, 4401); assert.equal(at().manual, undefined); assert.match(at().manualEnded!.why, /can no longer move it/); assert.equal(await half, 401); assert.equal(k.snapshot(1).orders.length, orders);
  const s = await signIn("hands@test.example", p.password); assert.equal(s.status, 401); assert.match(s.json.error, /email or the password/); assert.equal(log("Sign-in refused").at(-1)!.detail.why, "disabled");
  assert.equal((await manage("hands@test.example", "enable")).status, 200); assert.equal((await signIn("hands@test.example", p.password)).status, 200);
});
test("changing your own password ends your other sessions and not this one", async () => {
  const p = await person("own@test.example", "viewer"), other = (await signIn("own@test.example", p.password)).json.token;
  assert.equal((await call("POST", "/api/session/password", { token: p.token, body: { old: p.password, password: "gulls over the north quay" } })).status, 204);
  assert.equal((await call("GET", "/api/snapshot", { token: p.token })).status, 200); assert.equal((await call("GET", "/api/snapshot", { token: other })).status, 401);
  let n = 0; for (let i = 0; i < 6; i++) if ((await call("POST", "/api/session/password", { token: p.token, body: { old: "guess", password: "gulls over the south quay" } })).status === 429) n++; assert.equal(n, 1, "tries are counted");
});
test("the black box has every action and no secret", async () => {
  const p = await person("box@test.example", "operator"), q = await manage("box@test.example", "password"); await manage("box@test.example", "role", { role: "viewer" });
  for (const a of ["Person added", "Role changed", "Password reset", "Password changed", "Person disabled", "Person enabled", "Password refused"]) assert.ok(log(a).length > 0, a);
  assert.deepEqual(log("Role changed").at(-1)!.detail, { account: "box@test.example", from: "operator", ip: "127.0.0.1", remote: false, to: "viewer" });
  const all = Buffer.concat(readdirSync(dir).map((f) => readFileSync(join(dir, f)))); for (const x of [p.password, p.first, q.json.oneTimePassword, bossPw, "the grey crane sleeps"]) assert.equal(all.includes(x), false);
  assert.equal(r.store.verifyLog().ok, true);
});
