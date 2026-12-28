/** The door for people outside: who comes in, what they need, and what never works from there. */
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { mkdtempSync, rmSync, readFileSync, readdirSync } from "node:fs";
import { request } from "node:http";
import { connect } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Role } from "@oroneta/contract";
import { DatabaseSync } from "node:sqlite";
import { WebSocket } from "ws";
import { Box, base32, codeAt, counterAt, match } from "../src/second.ts";
import { serve, type Running, type Settings } from "../src/serve.ts";
import { Store } from "../src/store.ts";

const pass: Record<Role, string> = { viewer: randomBytes(12).toString("hex"), operator: randomBytes(12).toString("hex"), admin: randomBytes(12).toString("hex") }, mail = (r: Role) => `${r}@test.example`;
const users = (Object.keys(pass) as Role[]).map((role) => ({ email: mail(role), name: role, role, password: pass[role] }));
const dir = mkdtempSync(join(tmpdir(), "oroneta-")), totpKey = randomBytes(32).toString("base64url");
const settings = (o: Partial<Settings> = {}): Settings => ({ host: "127.0.0.1", port: 0, remotePort: 0, db: ":memory:", sealKey: "k".repeat(32), totpKey, speed: 1, seed: 3, radio: "model", sessionHours: 1, origins: [], dist: dir, users, auto: false, ...o });
interface O { token?: string | undefined; body?: unknown; ip?: string | null; headers?: Record<string, string>; on?: Running }
/** ip: through the remote door, from that device. Without it, at the site. */
const call = (method: string, path: string, o: O = {}): Promise<{ status: number; json: any }> => new Promise((resolve, reject) => {
  const on = o.on ?? r, data = o.body === undefined ? undefined : JSON.stringify(o.body);
  const q = request({ host: "127.0.0.1", port: o.ip === undefined ? on.port : on.remotePort, method, path, headers: { ...(o.ip ? { "x-oroneta-remote": o.ip } : {}), ...(o.token ? { authorization: `Bearer ${o.token}` } : {}), ...(data ? { "content-type": "application/json", "content-length": Buffer.byteLength(data) } : {}), ...o.headers } }, (res) => { let t = ""; res.on("data", (c) => (t += c)); res.on("end", () => { let json: any = t; try { json = JSON.parse(t); } catch { /* text */ } resolve({ status: res.statusCode!, json }); }); });
  q.on("error", reject); q.end(data);
});
const ws = (port: number, path: string, headers: Record<string, string> = {}): Promise<{ ws: WebSocket; closed: Promise<number> } | number> => new Promise((resolve) => {
  const w = new WebSocket(`ws://127.0.0.1:${port}${path}`, { headers }), closed = new Promise<number>((x) => w.on("close", x));
  w.on("open", () => resolve({ ws: w, closed })); w.on("unexpected-response", (_q, res) => { resolve(res.statusCode ?? 0); w.terminate(); }); w.on("error", () => {});
});
const unbase = (s: string): Buffer => { const abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", out: number[] = []; let acc = 0, n = 0; for (const c of s) { acc = (acc << 5) | abc.indexOf(c); n += 5; if (n >= 8) { n -= 8; out.push((acc >> n) & 255); acc &= (1 << n) - 1; } } return Buffer.from(out); };
const signIn = (role: Role, code?: string, ip = "10.77.0.2", on = r) => call("POST", "/api/session", { ip, on, body: { email: mail(role), password: pass[role], ...(code === undefined ? {} : { code }) } });
const site = async (role: Role, on = r): Promise<string> => (await call("POST", "/api/session", { on, body: { email: mail(role), password: pass[role] } })).json.token;
/** Each use needs a later code, and the clock of the test does not wait: what was used is forgotten. */
const next = (role: Role, on = r) => { on.store.db.prepare("UPDATE second SET last=0 WHERE email=?").run(mail(role)); return codeAt(secret[role], counterAt(Date.now())); };
const secret = {} as Record<Role, Buffer>, recovery = {} as Record<Role, string[]>;
async function enrol(role: Role, on = r): Promise<void> {
  const token = await site(role, on), a = await call("POST", "/api/totp", { on, token, body: { password: pass[role] } }); assert.equal(a.status, 200, JSON.stringify(a.json));
  secret[role] = unbase(a.json.secret); assert.match(a.json.uri, /^otpauth:\/\/totp\/.*secret=[A-Z2-7]{32}&/);
  const c = await call("POST", "/api/totp/confirm", { on, token, body: { code: codeAt(secret[role], counterAt(Date.now())) } }); assert.equal(c.status, 200, JSON.stringify(c.json)); recovery[role] = c.json.recovery;
}
const log = (on = r) => on.store.log(0, 10_000);
let r: Running;
before(async () => { r = await serve(settings()); });
after(async () => { await r.stop(); rmSync(dir, { recursive: true, force: true }); });

test("the codes are the ones of the standard, and each one works once", () => {
  const k = Buffer.from("12345678901234567890");
  for (const [s, code] of [[59, "287082"], [1111111109, "081804"], [1111111111, "050471"], [1234567890, "005924"], [2000000000, "279037"], [20000000000, "353130"]] as const) assert.equal(codeAt(k, Math.floor(s / 30)), code);
  assert.equal(base32(k), "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"); const now = 59_000, c = match(k, "287082", 0, now)!; assert.equal(c, 1);
  assert.equal(match(k, "287082", c, now), null, "used"); assert.equal(match(k, "287082", 0, now + 30_000), 1, "one step late"); assert.equal(match(k, "287082", 0, now + 90_000), null); assert.equal(match(k, "28708", 0, now), null); assert.equal(match(k, "2870820", 0, now), null);
  const b = new Box("a".repeat(20)), x = b.close("a@b", k); assert.deepEqual(b.open("a@b", x), k); assert.equal(b.open("c@d", x), null); assert.equal(new Box("b".repeat(20)).open("a@b", x), null); x[14]! ^= 1; assert.equal(b.open("a@b", x), null);
});
test("nobody outside gets in without a second factor, also to look, and the answer is always the same", async () => {
  const seen = [await signIn("viewer"), await signIn("viewer", "000000"), await call("POST", "/api/session", { ip: "10.77.0.2", body: { email: mail("viewer"), password: "wrong", code: "000000" } }), await call("POST", "/api/session", { ip: "10.77.0.3", body: { email: "nobody@test.example", password: "wrong" } })];
  for (const s of seen) { assert.equal(s.status, 401); assert.deepEqual(s.json, seen[0]!.json); } assert.equal(seen[0]!.json.code, true);
  const no = log().filter((e) => e.action === "Sign-in refused"); assert.deepEqual(no.map((e) => e.detail.why), ["not enrolled", "not enrolled", "password", "password"]); assert.ok(no.every((e) => e.detail.remote === true && String(e.detail.ip).startsWith("10.77.0.")));
  assert.equal(no[3]!.detail.account, undefined); assert.ok(!JSON.stringify(no).includes("nobody"), "an unknown email is not written");
});
test("it is set up at the site, with the password again, and then it works from outside", async () => {
  const token = await site("viewer");
  assert.equal((await call("POST", "/api/totp", { token, body: { password: "wrong" } })).status, 403);
  await enrol("viewer"); await enrol("operator"); await enrol("admin");
  assert.equal((await call("POST", "/api/totp", { token, body: { password: pass.viewer } })).status, 409, "a second one needs an administrator");
  assert.equal(recovery.viewer.length, 10); assert.equal(new Set(recovery.viewer).size, 10);
  const used = codeAt(secret.viewer, counterAt(Date.now())); r.store.db.prepare("UPDATE second SET last=? WHERE email=?").run(counterAt(Date.now()) + 1, mail("viewer")); assert.equal((await signIn("viewer", used)).status, 401, "a code that was used");
  const ok = await signIn("viewer", next("viewer")); assert.equal(ok.status, 200, JSON.stringify(ok.json)); assert.equal(ok.json.idleMin, 30); assert.ok(Math.abs(ok.json.expires - Date.now() - 8 * 3600_000) < 5000);
  assert.equal((await signIn("viewer", codeAt(secret.viewer, counterAt(Date.now())))).status, 401, "the same code again");
  assert.equal((await call("GET", "/api/snapshot", { ip: "10.77.0.2", token: ok.json.token })).status, 200);
  assert.equal((await call("POST", "/api/orders", { ip: "10.77.0.2", token: ok.json.token, body: {} })).status, 403, "the same role as on site");
  assert.ok(log().some((e) => e.action === "Signed in" && e.detail.remote === true && e.detail.ip === "10.77.0.2"));
});
test("a session works only where it was opened", async () => {
  const t = (await signIn("operator", next("operator"))).json.token, here = await site("operator");
  assert.equal((await call("GET", "/api/snapshot", { ip: "10.77.0.2", token: t })).status, 200);
  assert.equal((await call("GET", "/api/snapshot", { token: t })).status, 401, "not at the site"); assert.equal((await call("GET", "/api/snapshot", { ip: "10.77.0.9", token: t })).status, 401, "not another device"); assert.equal((await call("GET", "/api/snapshot", { ip: "10.77.0.2", token: here })).status, 401);
});
test("what never works from outside", async () => {
  const ip = "10.77.0.2", token = (await signIn("admin", next("admin"))).json.token;
  for (const [m, p, body] of [["POST", "/api/totp", { password: pass.admin }], ["POST", "/api/totp/confirm", { code: "123456" }], ["DELETE", `/api/users/${mail("viewer")}/totp`, { password: pass.admin }]] as const) assert.equal((await call(m, p, { ip, token, body })).status, 403, p);
  assert.equal((await call("POST", "/api/sim", { ip, token, body: { event: "fire" } })).status, 404);
  assert.equal(await ws(r.remotePort!, "/api/centinela", { "x-oroneta-remote": ip }), 404);
});
test("it fails closed: a proxy that does not say who it is, or that points to the wrong door", async () => {
  for (const headers of [{}, { "x-oroneta-remote": "" }, { "x-oroneta-remote": "somebody" }, { "x-oroneta-remote": "10.0.0.1, 10.0.0.2" }] as Record<string, string>[]) for (const p of ["/api/health", "/", "/api/snapshot"]) assert.equal((await call("GET", p, { ip: null, headers })).status, 400, JSON.stringify(headers));
  for (const h of ["x-oroneta-remote", "x-forwarded-for", "forwarded"]) assert.equal((await call("GET", "/api/health", { headers: { [h]: "127.0.0.1" } })).status, 400, h);
  assert.equal(await ws(r.remotePort!, "/api/live?ticket=x"), 400); assert.equal((await call("GET", "/api/health", { ip: "10.77.0.2" })).json.remote, true); assert.equal((await call("GET", "/api/health")).json.remote, false);
  const at = r.http.outside.address(); assert.ok(typeof at === "object" && at?.address === "127.0.0.1");
  const shut = await serve(settings({ remotePort: undefined as never })); assert.equal(shut.http.outside.listening, false); await shut.stop();
});
test("the live view: a ticket for one connection, and never the token from outside", async () => {
  const ip = "10.77.0.2", h = { "x-oroneta-remote": ip }, token = (await signIn("viewer", next("viewer"))).json.token, ticket = async () => (await call("POST", "/api/live-ticket", { ip, token })).json.ticket as string;
  assert.equal(await ws(r.remotePort!, `/api/live?token=${token}`, h), 401);
  const t = await ticket(), c = await ws(r.remotePort!, `/api/live?ticket=${t}`, h); assert.ok(typeof c === "object"); assert.equal(await ws(r.remotePort!, `/api/live?ticket=${t}`, h), 401, "once");
  assert.equal(await ws(r.remotePort!, `/api/live?ticket=${await ticket()}`, { "x-oroneta-remote": "10.77.0.9" }), 401, "not another device"); assert.equal(await ws(r.port, `/api/live?ticket=${await ticket()}`), 401); assert.equal(await ws(r.remotePort!, `/api/live?ticket=${await ticket()}`, { ...h, origin: "http://localhost:5174" }), 403);
  const late = await ticket(), real = Date.now; Date.now = () => real() + 11_000; try { assert.equal(await ws(r.remotePort!, `/api/live?ticket=${late}`, h), 401, "too late"); } finally { Date.now = real; }
  assert.equal((await call("DELETE", "/api/session", { ip, token })).status, 204); assert.equal(await c.closed, 4401); assert.equal((await call("GET", "/api/snapshot", { ip, token })).status, 401);
  const did = log().filter((e) => e.actor === mail("viewer")).map((e) => e.action); for (const a of ["Live view opened", "Live view closed", "Signed out"]) assert.ok(did.includes(a), a);
});
test("a session from outside ends without use, and after its hours. What the panel does by itself is not use", async () => {
  const ip = "10.77.0.2", token = (await signIn("viewer", next("viewer"))).json.token, here = await site("viewer"), real = Date.now, T = real(), get = (m: string, p: string) => call(m, p, { ip, token });
  try {
    Date.now = () => T + 20 * 60_000; assert.equal((await get("POST", "/api/session/active")).status, 204); r.http.sweep();
    Date.now = () => T + 45 * 60_000; r.http.sweep(); assert.equal((await get("GET", "/api/snapshot")).status, 200); assert.equal((await get("POST", "/api/live-ticket")).status, 200);
    Date.now = () => T + 51 * 60_000; r.http.sweep(); assert.equal((await get("GET", "/api/snapshot")).status, 401); assert.equal((await call("GET", "/api/snapshot", { token: here })).status, 200, "at the site it goes on");
    assert.ok(log().some((e) => e.action === "Session ended" && e.detail.why === "idle"));
  } finally { Date.now = real; }
  const again = (await signIn("viewer", next("viewer"))).json.token;
  try { for (let h = 0.4; h < 8; h += 0.4) { Date.now = () => T + h * 3600_000; await call("POST", "/api/session/active", { ip, token: again }); r.http.sweep(); } Date.now = () => T + 7.9 * 3600_000; assert.equal((await call("GET", "/api/snapshot", { ip, token: again })).status, 200); Date.now = () => T + 8.01 * 3600_000; assert.equal((await call("GET", "/api/snapshot", { ip, token: again })).status, 401); r.http.sweep(); assert.ok(log().some((e) => e.action === "Session ended" && e.detail.why === "time")); } finally { Date.now = real; }
});
test("a session goes on only when the person proves who they are again, with the second factor if they have it", async () => {
  const real = Date.now, T = real(), ip = "10.77.0.2", renew = (o: O, body: unknown) => call("POST", "/api/session/renew", { ...o, body }), ends = async (o: O) => (await call("GET", "/api/session", o)).json.expires as number;
  const on = await serve(settings()), plain = await site("admin", on), far = (await signIn("viewer", next("viewer"))).json.token, near = await site("viewer"), w = await ws(on.port, `/api/live?ticket=${(await call("POST", "/api/live-ticket", { token: plain, on })).json.ticket}`); assert.ok(typeof w === "object");
  const first = await ends({ token: plain, on });
  assert.equal((await renew({ on }, { password: pass.admin })).status, 401);
  try {
    Date.now = () => T + 50 * 60_000;
    for (const x of [{}, { password: "" }]) assert.equal((await renew({ token: plain, on }, x)).status, 400);
    const no = await renew({ token: plain, on }, { password: "wrong" }); assert.equal(no.status, 403); assert.equal(await ends({ token: plain, on }), first, "nothing changes it");
    const yes = await renew({ token: plain, on }, { password: pass.admin }); assert.equal(yes.status, 200); assert.ok(yes.json.expires >= T + 109 * 60_000);
    /* An account with a second factor needs it here too. */
    assert.equal((await renew({ token: near }, { password: pass.viewer })).status, 403); assert.equal((await renew({ token: near }, { password: pass.viewer, code: "000000" })).status, 403);
    assert.equal((await renew({ token: near }, { password: pass.viewer, code: next("viewer") })).status, 200);
    Date.now = () => T + 61 * 60_000; on.http.sweep(); assert.equal((await call("GET", "/api/snapshot", { token: plain, on })).status, 200); assert.equal(w.ws.readyState, 1, "the live view goes on");
    Date.now = () => T + 111 * 60_000; on.http.sweep(); assert.equal((await call("GET", "/api/snapshot", { token: plain, on })).status, 401); assert.equal(await w.closed, 4401);
  } finally { Date.now = real; }
  assert.equal((await renew({ ip, token: far }, { password: pass.viewer })).status, 403); assert.equal((await renew({ ip, token: far }, { password: pass.viewer, code: next("viewer") })).status, 200);
  assert.ok(log(on).some((e) => e.action === "Session renewed" && e.actor === mail("admin"))); assert.ok(log(on).some((e) => e.action === "Session not renewed" && e.detail.why === "password")); await on.stop();
});
test("a lost phone: a recovery code works once, and an administrator at the site resets it", async () => {
  const code = recovery.operator[3]!, a = await signIn("operator", code.toLowerCase().replace("-", " ")); assert.equal(a.status, 200); assert.equal(a.json.recoveryLeft, 9); assert.equal((await signIn("operator", code)).status, 401);
  assert.ok(log().some((e) => e.action === "Signed in" && e.detail.recoveryCodesLeft === 9));
  const admin = await site("admin"), path = `/api/users/${encodeURIComponent(mail("operator"))}/totp`;
  assert.equal((await call("DELETE", path, { token: await site("operator"), body: { password: pass.operator } })).status, 403); assert.equal((await call("DELETE", path, { token: admin, body: { password: "wrong" } })).status, 403);
  const people = (await call("GET", "/api/users", { token: admin })).json; assert.equal(people.find((p: any) => p.email === mail("operator")).recoveryLeft, 9); assert.ok(!JSON.stringify(people).includes("secret\""));
  assert.equal((await call("DELETE", path, { token: admin, body: { password: pass.admin } })).status, 204); assert.equal((await call("GET", "/api/snapshot", { ip: "10.77.0.2", token: a.json.token })).status, 401, "its sessions end"); assert.equal((await signIn("operator", next("operator"))).status, 401);
  assert.ok(log().some((e) => e.action === "Second factor reset" && e.actor === mail("admin") && e.detail.account === mail("operator")));
  await enrol("operator"); assert.equal((await signIn("operator", next("operator"))).status, 200);
});
test("tries are counted over all addresses, and nobody outside can lock the control room out", async () => {
  const on = await serve(settings());
  try {
    await enrol("operator", on); let n = 0;
    for (let i = 0; i < 12; i++) { const a = await signIn("operator", "000000", `10.77.1.${i}`, on); if (a.status === 429) { n++; assert.equal(a.json.code, true); } }
    assert.equal(n, 2); assert.equal((await signIn("operator", next("operator", on), "10.77.1.99", on)).status, 429, "also with the right code");
    assert.equal(typeof (await site("operator", on)), "string", "the control room signs in");
    let first = 0; for (let i = 0; i < 700 && !first; i++) if ((await call("GET", "/api/health", { on, ip: "10.77.2.1" })).status === 429) first = i; assert.equal(first, 600); assert.equal((await call("GET", "/api/health", { on, ip: "10.77.2.2" })).status, 200); assert.equal((await call("GET", "/api/health", { on })).status, 200);
  } finally { await on.stop(); }
});
test("no internet: outside waits, the site works", async () => {
  const token = await site("operator"); await call("POST", "/api/sim", { token, body: { event: "internet_down" } });
  assert.equal((await call("GET", "/api/health", { ip: "10.77.0.2" })).status, 503); assert.equal((await call("GET", "/api/health")).status, 200); await call("POST", "/api/sim", { token, body: { event: "reset" } });
});
test("an address that is not one does not stop the server", async () => {
  for (const port of [r.port, r.remotePort!]) for (const up of ["", "Connection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n"]) for (const path of ["//", "//:x", "/%", "*"])
    await new Promise<void>((done) => { const c = connect(port, "127.0.0.1", () => c.write(`GET ${path} HTTP/1.1\r\nHost: a\r\nX-Oroneta-Remote: 10.77.0.5\r\n${up || "Connection: close\r\n"}\r\n`)); c.on("data", () => {}); c.on("close", () => done()); c.on("error", () => {}); });
  assert.equal((await call("GET", "/api/health")).status, 200);
});
test("no secret, code, token or password is in the database or in the black box, and an old database still opens", async () => {
  const file = join(dir, "s.db"), on = await serve(settings({ db: file }));
  await enrol("viewer", on); const token = (await signIn("viewer", next("viewer", on), "10.77.0.2", on)).json.token; await on.stop();
  const all = Buffer.concat(readdirSync(dir).filter((f) => f.startsWith("s.db")).map((f) => readFileSync(join(dir, f))));
  for (const x of [secret.viewer, base32(secret.viewer), recovery.viewer[0]!, recovery.viewer[0]!.replace("-", ""), token, pass.viewer, totpKey]) assert.equal(all.includes(x), false);
  const old = join(dir, "old.db"), d = new DatabaseSync(old); d.exec("CREATE TABLE users(email TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, salt BLOB NOT NULL, hash BLOB NOT NULL) STRICT; CREATE TABLE sessions(token TEXT PRIMARY KEY, email TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE, expires INTEGER NOT NULL) STRICT;"); d.close();
  const s = new Store(old, "k", totpKey); s.addUser({ email: "a@b.example", name: "A", role: "viewer" }, "correct horse"); assert.ok("token" in s.login("a@b.example", "correct horse", 1000)); s.close(); new Store(old, "k").close();
});
