/**
 * REST, WebSocket and the files of Mirador. Every endpoint says which role it needs.
 * Two doors, and both listen on this machine. The usual one is for the site. The remote one is for a proxy that people outside go through:
 * whatever arrives there is remote, also if the proxy forgets to say who it is, and then it is refused.
 */
import { createReadStream, existsSync, statSync } from "node:fs";
import { randomBytes } from "node:crypto";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { extname, join, normalize, sep } from "node:path";
import { isIP } from "node:net";
import type { Duplex } from "node:stream";
import type { Live, OrderRequest, Role, Route, StepRequest, SimEvent } from "@oroneta/contract";
import { WebSocketServer, type WebSocket } from "ws";
import { z } from "zod";
import type { App } from "./app.ts";
import { Refused } from "./bandada.ts";
import type { Gateway } from "./gateway.ts";
import type { Nests } from "./nests.ts";
import { ONE_TIME_MS, oneTime, weak } from "./people.ts";
import { address, base32 } from "./second.ts";
import { type From, Limiter, type Session, type Store } from "./store.ts";

const RANK: Record<Role, number> = { viewer: 0, operator: 1, admin: 2 };
const MAX_BODY = 64 * 1024, MAX_BUFFER = 4 * 1024 * 1024;

const Pos = z.tuple([z.number().min(-90).max(90), z.number().min(-180).max(180)]);
const DroneId = z.string().min(1).max(40);
const Order = z.strictObject({
  op: z.enum(["GO", "HOLD", "RETURN", "LAND", "ORBIT", "ROUTE", "LOOK", "SIGNAL"]),
  to: z.union([z.strictObject({ all: z.literal(true) }), z.strictObject({ drones: z.array(DroneId).min(1).max(200) })]),
  pos: Pos.optional(), alt: z.number().min(1).max(120).optional(), speed: z.number().min(0).max(30).optional(), radius: z.number().min(0).max(500).optional(), turns: z.number().int().min(0).max(255).optional(),
  routeId: z.string().max(40).optional(), light: z.boolean().optional(), speaker: z.boolean().optional(), messageId: z.number().int().min(0).max(255).optional(), ttlS: z.number().int().min(1).max(3600).optional(),
});
const Size = z.union([z.literal(5), z.literal(10), z.literal(25)]), Degrees = z.union([z.literal(15), z.literal(45)]);
const Step = z.strictObject({ move: z.enum(["forward", "back", "left", "right", "up", "down", "turn_left", "turn_right"]), size: Size.optional(), degrees: Degrees.optional() });
const RouteBody = z.strictObject({
  name: z.string().trim().min(1).max(60), points: z.array(z.strictObject({ pos: Pos, alt: z.number().min(1).max(120), holdS: z.number().min(0).max(255) })).min(1).max(96),
  loop: z.boolean(), drones: z.array(DroneId).max(200), everyMin: z.number().min(5).max(1440).optional(), unpredictable: z.boolean().optional(), models: z.array(z.enum(["QN020", "QN035", "QN060", "QN100", "QN210"])).max(5).optional(),
});
const Login = z.strictObject({ email: z.string().min(3).max(200), password: z.string().min(1).max(200), code: z.string().max(40).optional() });
const Role_ = z.enum(["viewer", "operator", "admin"]), Pass = z.string().min(1).max(200);
const Renewal = z.strictObject({ password: Pass, code: z.string().max(40).optional() });
const NewPerson = z.strictObject({ email: z.string().trim().toLowerCase().max(200).pipe(z.email()), name: z.string().trim().min(1).max(80), role: Role_, password: Pass }), NewRole = z.strictObject({ role: Role_, password: Pass }), NewPassword = z.strictObject({ old: Pass, password: Pass });
const Password = z.strictObject({ password: z.string().min(1).max(200) }), Code = z.strictObject({ code: z.string().min(1).max(40) });
/** One line: what happened. */
const Closing = z.strictObject({ note: z.string().trim().min(1).max(200) });
const Decision = z.strictObject({ state: z.enum(["confirmed", "dismissed"]), note: z.string().trim().max(500).optional() });
const Sim = z.strictObject({ event: z.enum(["intruder", "fire", "vessel_dark", "man_overboard", "sentinel_down", "internet_down", "site_link_down", "gnss_jam", "low_battery", "strong_wind", "reset"]) });

const MIME: Record<string, string> = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json", ".woff2": "font/woff2", ".woff": "font/woff", ".ico": "image/x-icon", ".webp": "image/webp", ".avif": "image/avif", ".glb": "model/gltf-binary", ".wasm": "application/wasm" };

/** Private and loopback addresses: the network of the site. */
export function isLocal(ip: string): boolean {
  const a = ip.replace(/^::ffff:/i, "");
  return a === "::1" || /^(127|10)\./.test(a) || /^192\.168\./.test(a) || /^172\.(1[6-9]|2\d|3[01])\./.test(a) || /^169\.254\./.test(a) || /^f[cd][0-9a-f]{2}:/i.test(a) || /^fe80:/i.test(a);
}

export interface Remote { sessionHours: number; idleMin: number }
export interface HttpOptions { app: App; store: Store; speed: number; sessionHours: number; remote: Remote; origins: string[]; dist: string; gateway?: Gateway; nests?: Nests; log(actor: string, action: string, detail: Record<string, unknown>): void }
class Bad extends Error { readonly status: number; readonly more: Record<string, unknown>; constructor(status: number, message: string, more: Record<string, unknown> = {}) { super(message); this.status = status; this.more = more; } }
/** Requests that the panel makes by itself. They do not mean that somebody is there. */
const BY_ITSELF = /^(GET \/api\/(snapshot|session|drones\/[^/]+\/steps)|POST \/api\/live-ticket)$/;
const TICKET_MS = 10_000, WAIT = "Too many attempts. Wait 15 minutes and try again.";

export class Http {
  readonly server: Server;
  /** The door for people outside. It does nothing until somebody makes it listen. */
  readonly outside: Server;
  private readonly live = new Map<WebSocket, { session: Session; from: From }>();
  private readonly tickets = new Map<string, { session: string; until: number }>();
  private sweptAt = 0; private closing = false;
  private readonly o: HttpOptions;
  private readonly perAccount = new Limiter(5, 15 * 60_000);
  private readonly perAddress = new Limiter(30, 15 * 60_000);
  /** Only from outside, over all addresses. The control room has its own count, so nobody outside can lock it out. */
  private readonly perAccountRemote = new Limiter(10, 15 * 60_000);
  private readonly requests = new Limiter(600, 60_000);
  private readonly wss = new WebSocketServer({ noServer: true, maxPayload: 16 * 1024 });

  constructor(o: HttpOptions) {
    this.o = o;
    const door = (remote: boolean): Server => {
      const d = createServer((req, res) => { this.handle(req, res, remote).catch((e) => { console.error(e); if (!res.headersSent) this.json(res, 500, { error: "Something failed here. It has been noted." }); else res.end(); }); });
      d.requestTimeout = 15_000;
      if (remote) d.maxConnections = 200;
      /* Nothing that somebody sends may stop the server. */
      d.on("upgrade", (req, socket, head) => { socket.on("error", () => {}); try { this.upgrade(req, socket, head, remote); } catch (e) { console.error(e); socket.destroy(); } });
      return d;
    };
    this.server = door(false); this.outside = door(true);
  }

  /** Who it is, or a text that says why this request does not come in. */
  private from(req: IncomingMessage, remote: boolean): From | string {
    const h = req.headers, said = h["x-oroneta-remote"], socket = req.socket.remoteAddress ?? "";
    if (remote) return typeof said === "string" && isIP(said) ? { ip: said, remote: true } : "The proxy did not say who this is.";
    /* A proxy for people outside that points here by mistake has to fail where everybody sees it. */
    if (said !== undefined || h["x-forwarded-for"] !== undefined || h.forwarded !== undefined) return "This door is only for the site.";
    return { ip: socket, remote: !isLocal(socket) };
  }
  private url(req: IncomingMessage): URL | null { try { return new URL(req.url ?? "/", "http://local"); } catch { return null; } }
  private json(res: ServerResponse, status: number, body?: unknown): void {
    res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" });
    res.end(body === undefined ? undefined : JSON.stringify(body));
  }
  private bearer(req: IncomingMessage): string { const h = req.headers.authorization ?? ""; return h.startsWith("Bearer ") ? h.slice(7).trim() : ""; }
  /** A session works only where it was opened: on site, or from outside at the same address. */
  private fits(s: Session | null, from: From): s is Session { return s !== null && s.remote === from.remote && (!from.remote || s.ip === from.ip); }
  private need(req: IncomingMessage, role: Role, from: From, oneTimeToo = false): Session {
    const token = this.bearer(req), user = token ? this.o.store.session(token) : null;
    if (!this.fits(user, from)) throw new Bad(401, "Sign in to continue.");
    if (user.changePassword && !oneTimeToo) throw new Bad(403, "Choose your own password first.", { changePassword: true });
    if (RANK[user.role] < RANK[role]) throw new Bad(403, role === "admin" ? "Only an administrator can do this." : "Your account can look, but not give orders.");
    if (user.remote && !BY_ITSELF.test(`${req.method} ${(this.url(req)?.pathname ?? "")}`)) this.o.store.active(user.id);
    return user;
  }
  private onSite(from: From): void { if (from.remote) throw new Bad(403, "This can only be done at the site."); }
  /** Counts tries of a password or a code. */
  /** With the names of the people, so that a decision says who took it and not only an address. */
  private snapshot() { return { ...this.o.app.bandada.snapshot(this.o.speed), staff: Object.fromEntries(this.o.store.people().map((p) => [p.email, p.name])) }; }
  private guard(from: From, email: string): { fail(): void; good(): void } {
    const who = email.toLowerCase(), ip = `${from.remote ? "remote" : "site"}|${from.ip}`, account = `${ip}|${who}`;
    if (this.perAccount.blocked(account) || this.perAddress.blocked(ip) || (from.remote && this.perAccountRemote.blocked(who))) throw new Bad(429, WAIT, from.remote ? { code: true } : {});
    return { fail: () => { this.perAccount.hit(account); this.perAddress.hit(ip); if (from.remote) this.perAccountRemote.hit(who); }, good: () => { this.perAccount.clear(account); } };
  }
  private reachable(from: From): boolean { return !from.remote || (this.o.app.field.remoteAccess?.() ?? true); }
  private async body<T>(req: IncomingMessage, shape: z.ZodType<T>): Promise<T> {
    if (!/^application\/json\b/i.test(req.headers["content-type"] ?? "")) throw new Bad(415, "Send the data as JSON.");
    const parts: Buffer[] = [];
    let size = 0;
    for await (const c of req) { size += (c as Buffer).length; if (size > MAX_BODY) throw new Bad(413, "That is too much data."); parts.push(c as Buffer); }
    let v: unknown;
    try { v = JSON.parse(Buffer.concat(parts).toString("utf8")); } catch { throw new Bad(400, "The data is not valid JSON."); }
    /* Somebody can lose the account while the data is still coming. */
    const token = this.bearer(req);
    if (token && !this.o.store.session(token)) throw new Bad(401, "Sign in to continue.");
    const r = shape.safeParse(v);
    if (!r.success) { const i = r.error.issues[0]; throw new Bad(400, `Check ${i?.path.join(".") || "the data"}: ${i?.message ?? "not valid"}.`); }
    return r.data;
  }

  private async handle(req: IncomingMessage, res: ServerResponse, remote: boolean): Promise<void> {
    const url = this.url(req), from = this.from(req, remote);
    if (!url) return this.json(res, 400, { error: "Address not valid." });
    if (typeof from === "string") return this.json(res, 400, { error: from });
    const path = url.pathname;
    if (from.remote) { if (this.requests.blocked(from.ip)) return this.json(res, 429, { error: "Too many requests. Wait a minute." }); this.requests.hit(from.ip); }
    if (!this.reachable(from)) return this.json(res, 503, { error: "The site has no internet. It works on its own network." });
    if (path !== "/api" && !path.startsWith("/api/")) { this.file(req, res, path); return; }
    try { await this.api(req, res, url, path, from); } catch (e) {
      if (e instanceof Bad || e instanceof Refused) this.json(res, e.status, { error: e.message, ...(e instanceof Bad ? e.more : e.fits ? { fits: e.fits } : {}) }); else throw e;
    }
  }
  private async api(req: IncomingMessage, res: ServerResponse, url: URL, path: string, from: From): Promise<void> {
    const { app, store } = this.o, b = app.bandada, key = `${req.method} ${path}`;
    if (key === "GET /api/health") return this.json(res, 200, { ok: true, radio: app.field.radio().engine, remote: from.remote });
    if (key === "POST /api/session") {
      const { email, password, code } = await this.body(req, Login), guard = this.guard(from, email), hours = from.remote ? this.o.remote.sessionHours : this.o.sessionHours;
      const s = store.login(email, password, hours * 3600_000, Date.now(), from, code);
      if ("refused" in s) {
        guard.fail();
        const account = store.known(email);
        this.o.log("server", "Sign-in refused", { ...from, why: s.refused, ...(account ? { account } : {}) });
        /* From outside there is one answer for everything, so nobody can find out which part was right. */
        if (!from.remote && s.refused === "one-time password expired") throw new Bad(401, "That one-time password is too old. Ask an administrator for a new one.");
        throw from.remote ? new Bad(401, "The email, the password or the code is not right.", { code: true }) : new Bad(401, "The email or the password is not right.");
      }
      guard.good();
      this.o.log(s.user.email, "Signed in", { ...from, ...(s.recoveryLeft === undefined ? {} : { recoveryCodesLeft: s.recoveryLeft }) });
      return this.json(res, 200, { ...s, remote: from.remote, ...(from.remote ? { idleMin: this.o.remote.idleMin } : {}) });
    }
    if (key === "GET /api/session") {
      const u = this.need(req, "viewer", from, true), p = store.people().find((x) => x.email === u.email)!;
      return this.json(res, 200, { user: { email: u.email, name: u.name, role: u.role }, expires: u.expires, leftMs: Math.max(0, u.expires - Date.now()), remote: u.remote, secondFactor: p.secondFactor, recoveryLeft: p.recoveryLeft, ...(u.changePassword ? { changePassword: true } : {}), ...(u.remote ? { idleMin: this.o.remote.idleMin } : {}) });
    }
    /* Nothing makes a session longer by itself: the person proves again who they are. */
    if (key === "POST /api/session/renew") {
      const u = this.need(req, "viewer", from), { password, code } = await this.body(req, Renewal), guard = this.guard(from, u.email);
      const needs = from.remote || store.people().find((x) => x.email === u.email)?.secondFactor === true;
      const no = !store.checkPassword(u.email, password) ? "password" : needs ? store.checkCode(u.email, code ?? "") : null;
      if (no) { guard.fail(); this.o.log("server", "Session not renewed", { ...from, why: no, account: u.email }); throw new Bad(403, needs ? "The password or the code is not right." : "The password is not right."); }
      guard.good();
      const expires = store.renew(u.id, (from.remote ? this.o.remote.sessionHours : this.o.sessionHours) * 3600_000);
      for (const x of this.live.values()) if (x.session.id === u.id) x.session.expires = expires;
      this.o.log(u.email, "Session renewed", { ...from });
      return this.json(res, 200, { expires, leftMs: expires - Date.now() });
    }
    if (key === "POST /api/session/password") {
      const u = this.need(req, "viewer", from, true), { old, password } = await this.body(req, NewPassword), guard = this.guard(from, u.email);
      if (!store.checkPassword(u.email, old)) { guard.fail(); this.o.log("server", "Password refused", { ...from, account: u.email }); throw new Bad(403, "The old password is not right."); }
      guard.good();
      const why = old.normalize("NFKC") === password.normalize("NFKC") ? "The new password has to be another one." : weak(password, u.email);
      if (why) throw new Bad(400, why);
      store.setPassword(u.email, password); store.endOthers(u.email, u.id); this.dropEnded();
      this.o.log(u.email, "Password changed", { ...from });
      return this.json(res, 204);
    }
    if (key === "DELETE /api/session") { const u = this.need(req, "viewer", from, true); store.end(u.id); this.o.log(u.email, "Signed out", { ...from }); this.dropEnded(); return this.json(res, 204); }
    if (key === "POST /api/session/active") { this.need(req, "viewer", from, true); return this.json(res, 204); }
    if (key === "POST /api/live-ticket") {
      const u = this.need(req, "viewer", from), ticket = randomBytes(24).toString("base64url"), now = Date.now();
      for (const [t, x] of this.tickets) if (x.until < now) this.tickets.delete(t);
      this.tickets.set(ticket, { session: u.id, until: now + TICKET_MS });
      return this.json(res, 200, { ticket });
    }
    if (key === "POST /api/totp") {
      const u = this.need(req, "viewer", from); this.onSite(from);
      if (!store.canEnrol) throw new Bad(409, "This server has no key for the second factor.");
      await this.again(req, u, from);
      const secret = store.enrol(u.email);
      if (!secret) throw new Bad(409, "You already have a second factor. An administrator can reset it.");
      return this.json(res, 200, { secret: base32(secret), uri: address(u.email, app.bandada.site().name, secret) });
    }
    if (key === "POST /api/totp/confirm") {
      const u = this.need(req, "viewer", from); this.onSite(from);
      const { code } = await this.body(req, Code), guard = this.guard(from, u.email), recovery = store.confirm(u.email, code);
      if (!recovery) { guard.fail(); throw new Bad(400, "That code is not right. Check that the clock of the phone is right and try the next one."); }
      guard.good();
      this.o.log(u.email, "Second factor ready", { ...from });
      return this.json(res, 200, { recovery });
    }
    if (key === "GET /api/users") { this.need(req, "admin", from); return this.json(res, 200, store.people()); }
    if (key === "POST /api/users") {
      const u = this.need(req, "admin", from); this.onSite(from);
      const p = await this.again(req, u, from, NewPerson), first = oneTime();
      if (store.known(p.email)) throw new Bad(409, "There is already an account with that email.");
      store.addUser({ email: p.email, name: p.name, role: p.role }, first, Date.now() + ONE_TIME_MS);
      this.o.log(u.email, "Person added", { ...from, account: p.email, role: p.role });
      return this.json(res, 200, { person: store.people().find((x) => x.email === p.email), oneTimePassword: first, hours: ONE_TIME_MS / 3600_000 });
    }
    const manage = /^POST \/api\/users\/([^/]{1,300})\/(role|password|disable|enable)$/.exec(key);
    if (manage) {
      const u = this.need(req, "admin", from), what = manage[2]!;
      let named: string;
      try { named = decodeURIComponent(manage[1]!); } catch { throw new Bad(400, "Address not valid."); }
      /* To disable somebody is urgent and only takes away: from anywhere, and without the password. */
      if (what !== "disable") this.onSite(from);
      const role = what === "role" ? (await this.again(req, u, from, NewRole)).role : null;
      if (what === "password" || what === "enable") await this.again(req, u, from);
      const email = store.known(named), last = "The site needs one administrator who can sign in. Add another one first.";
      if (!email) throw new Bad(404, "There is no account with that email.");
      const was = store.people().find((x) => x.email === email)!, reply: Record<string, unknown> = {};
      if (role) {
        if (role !== was.role) {
          if (!store.setRole(email, role)) throw new Bad(409, last);
          if (role === "viewer") b.release(email);
          this.o.log(u.email, "Role changed", { ...from, account: email, from: was.role, to: role });
        }
      } else if (what === "password") {
        if (email === u.email) throw new Bad(409, "Change your own password with the old one.");
        const first = oneTime();
        store.setPassword(email, first, Date.now() + ONE_TIME_MS); store.endAll(email);
        this.o.log(u.email, "Password reset", { ...from, account: email });
        Object.assign(reply, { oneTimePassword: first, hours: ONE_TIME_MS / 3600_000 });
      } else if (was.active !== (what === "enable")) {
        if (!store.setActive(email, what === "enable")) throw new Bad(409, last);
        if (what === "disable") b.release(email);
        this.o.log(u.email, what === "enable" ? "Person enabled" : "Person disabled", { ...from, account: email });
      }
      this.dropEnded();
      return this.json(res, 200, { person: store.people().find((x) => x.email === email), ...reply });
    }
    const person = /^DELETE \/api\/users\/([^/]{1,300})\/(totp|sessions)$/.exec(key);
    if (person) {
      const u = this.need(req, "admin", from);
      let named: string;
      try { named = decodeURIComponent(person[1]!); } catch { throw new Bad(400, "Address not valid."); }
      if (person[2] === "totp") { this.onSite(from); await this.again(req, u, from); }
      const email = store.known(named);
      if (!email) throw new Bad(404, "There is no account with that email.");
      if (person[2] === "totp") { store.reset(email); this.o.log(u.email, "Second factor reset", { ...from, account: email }); }
      else this.o.log(u.email, "Sessions ended", { ...from, account: email, sessions: store.endAll(email) });
      this.dropEnded();
      return this.json(res, 204);
    }
    if (key === "GET /api/snapshot") { this.need(req, "viewer", from); return this.json(res, 200, this.snapshot()); }
    if (key === "POST /api/rehearse") { this.need(req, "viewer", from); return this.json(res, 200, b.rehearse((await this.body(req, Order)) as OrderRequest)); }
    if (key === "POST /api/orders") { const u = this.need(req, "operator", from); return this.json(res, 200, b.order((await this.body(req, Order)) as OrderRequest, u.email)); }
    const move = /^(GET|POST) \/api\/drones\/([\w-]{1,40})\/(steps|step|take|give-back)$/.exec(key), did = move && `${move[1]} ${move[3]}`;
    if (did === "GET steps") {
      const u = this.need(req, "operator", from), n = (k: string, or: number) => Number(url.searchParams.get(k) ?? or), size = Size.safeParse(n("size", 10)), degrees = Degrees.safeParse(n("degrees", 45));
      if (!size.success) throw new Bad(400, "Check size: 5, 10 or 25.");
      if (!degrees.success) throw new Bad(400, "Check degrees: 15 or 45.");
      return this.json(res, 200, b.steps(move![2]!, u.email, size.data, degrees.data));
    }
    if (did === "POST step") { const u = this.need(req, "operator", from); return this.json(res, 200, b.step(move![2]!, (await this.body(req, Step)) as StepRequest, u.email)); }
    if (did === "POST take") { const u = this.need(req, "operator", from); return this.json(res, 200, b.take(move![2]!, u.email)); }
    if (did === "POST give-back") { const u = this.need(req, "operator", from); b.giveBack(move![2]!, u.email); return this.json(res, 200, {}); }
    if (key === "POST /api/routes") {
      const u = this.need(req, "operator", from), r = b.addRoute((await this.body(req, RouteBody)) as Omit<Route, "id">, u.email);
      store.put("route", r);
      /* With it, which parts of the patrols have no picture. */
      this.push({ t: "snapshot", data: this.snapshot() });
      return this.json(res, 200, r);
    }
    const route = /^DELETE \/api\/routes\/([\w-]{1,40})$/.exec(key);
    if (route) { const u = this.need(req, "operator", from); b.removeRoute(route[1]!, u.email); store.remove("route", route[1]!); store.put("removed", { id: route[1]! }); this.push({ t: "snapshot", data: this.snapshot() }); return this.json(res, 204); }
    const incident = /^POST \/api\/incidents\/([\w-]{1,40})\/(decision|verify|close|reopen)$/.exec(key);
    if (incident) {
      const u = this.need(req, "operator", from);
      if (incident[2] === "verify") return this.json(res, 200, b.verify(incident[1]!, u.email));
      if (incident[2] === "reopen") return this.json(res, 200, b.reopen(incident[1]!, u.email));
      if (incident[2] === "close") return this.json(res, 200, b.close(incident[1]!, (await this.body(req, Closing)).note, u.email));
      const d = await this.body(req, Decision);
      return this.json(res, 200, b.decide(incident[1]!, d.state, d.note, u.email));
    }
    if (key === "GET /api/log") {
      this.need(req, "viewer", from);
      const n = (k: string, or: number, max: number) => { const v = url.searchParams.get(k); if (v === null) return or; const x = Number(v); if (!Number.isInteger(x) || x < 0) throw new Bad(400, `Check ${k}: it must be a whole number.`); return Math.min(x, max); };
      return this.json(res, 200, store.log(n("after", 0, Number.MAX_SAFE_INTEGER), Math.max(1, n("limit", 200, 1000))));
    }
    if (key === "GET /api/log/verify") { this.need(req, "viewer", from); return this.json(res, 200, store.verifyLog()); }
    if (key === "POST /api/sim" && !from.remote) {
      const u = this.need(req, "operator", from), { event } = await this.body(req, Sim);
      if (!app.field.trigger) throw new Bad(409, "These are real drones: there is nothing to simulate.");
      this.o.log(u.email, "Simulator event", { event });
      if (event === "reset") b.closeAll(u.email, "Simulator reset");
      app.field.trigger(event as SimEvent);
      return this.json(res, 204);
    }
    throw new Bad(404, "There is nothing at this address.");
  }

  private file(req: IncomingMessage, res: ServerResponse, path: string): void {
    const headers = { "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "x-frame-options": "DENY", "content-security-policy": "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; connect-src 'self' ws: wss: blob:; frame-ancestors 'none'; base-uri 'none'" };
    const text = (s: number, m: string) => { res.writeHead(s, { ...headers, "content-type": "text/plain; charset=utf-8" }); res.end(m); };
    if (req.method !== "GET" && req.method !== "HEAD") return text(405, "Only reading is possible here.");
    let name: string;
    try { name = normalize(decodeURIComponent(path)); } catch { return text(400, "Address not valid."); }
    const root = normalize(this.o.dist), index = join(root, "index.html");
    let f = join(root, name);
    if (name.includes("\0") || (f !== root && !f.startsWith(root.endsWith(sep) ? root : root + sep))) return text(404, "Not found.");
    if (!existsSync(index)) return text(404, "Mirador is not built yet. Run: pnpm --filter @oroneta/mirador build");
    if (!existsSync(f) || !statSync(f).isFile()) { if (extname(name)) return text(404, "Not found."); f = index; }
    res.writeHead(200, { ...headers, "content-type": MIME[extname(f)] ?? "application/octet-stream", "content-length": statSync(f).size, "cache-control": name.startsWith("/assets/") ? "public, max-age=31536000, immutable" : "no-cache" });
    if (req.method === "HEAD") { res.end(); return; }
    createReadStream(f).pipe(res);
  }

  /* ---- live ---- */

  /** Browsers always send Origin. It must be our own address, one from the settings, or this same machine when we only listen here. */
  private originOk(req: IncomingMessage, from: From): boolean {
    const origin = req.headers.origin;
    if (!origin || this.o.origins.includes(origin)) return true;
    let u: URL;
    try { u = new URL(origin); } catch { return false; }
    if (u.host === req.headers.host) return true;
    const at = this.server.address();
    return !from.remote && typeof at === "object" && at !== null && ["127.0.0.1", "::1"].includes(at.address) && ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname);
  }
  private upgrade(req: IncomingMessage, socket: Duplex, head: Buffer, remote: boolean): void {
    const refuse = (s: string) => { socket.end(`HTTP/1.1 ${s}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`); };
    const url = this.url(req), from = this.from(req, remote), store = this.o.store;
    if (!url || typeof from === "string") return refuse("400 Bad Request");
    if (from.remote) { if (this.requests.blocked(from.ip)) return refuse("429 Too Many Requests"); this.requests.hit(from.ip); }
    if (!this.reachable(from)) return refuse("503 Service Unavailable");
    if (url.pathname === "/api/centinela" && !remote) {
      const g = this.o.gateway, id = g?.who(this.bearer(req));
      if (!g) return refuse("404 Not Found");
      if (!id) return refuse("401 Unauthorized");
      this.wss.handleUpgrade(req, socket, head, (ws) => { ws.on("error", () => {}); this.o.log(id, "Centinela connected", {}); g.attach(id, ws); });
      return;
    }
    if (url.pathname === "/api/nest" && !remote) {
      const n = this.o.nests, id = n?.who(this.bearer(req));
      if (!n) return refuse("404 Not Found");
      if (!id) return refuse("401 Unauthorized");
      this.wss.handleUpgrade(req, socket, head, (ws) => { ws.on("error", () => {}); const [nest = "", bay] = id.split("/"); this.o.log(nest, "Nest connected", { place: Number(bay) + 1 }); n.attach(id, ws, () => this.o.app.now); });
      return;
    }
    if (url.pathname !== "/api/live") return refuse("404 Not Found");
    if (!this.originOk(req, from)) return refuse("403 Forbidden");
    /* A ticket works once, for a few seconds. The token in the address is only for the site: addresses end up in logs. */
    const given = url.searchParams.get("ticket"), ticket = given ? this.tickets.get(given) : undefined;
    if (given) this.tickets.delete(given);
    const session = ticket ? (ticket.until >= Date.now() ? store.sessionById(ticket.session) : null) : from.remote ? null : store.session(url.searchParams.get("token") ?? "");
    if (!this.fits(session, from) || session.changePassword) return refuse("401 Unauthorized");
    if (from.remote && [...this.live.values()].filter((x) => x.from.remote && x.from.ip === from.ip).length >= 10) return refuse("429 Too Many Requests");
    this.wss.handleUpgrade(req, socket, head, (ws) => {
      ws.on("error", () => {});
      ws.on("close", () => { this.live.delete(ws); if (!this.closing) this.o.log(session.email, "Live view closed", { ...from }); });
      ws.send(JSON.stringify({ t: "snapshot", data: this.snapshot() } satisfies Live));
      this.live.set(ws, { session, from });
      this.o.log(session.email, "Live view opened", { ...from });
    });
  }
  /** The password once more, before something that an open screen must not be enough for. */
  private async again(req: IncomingMessage, u: Session, from: From): Promise<{ password: string }>;
  private async again<T extends { password: string }>(req: IncomingMessage, u: Session, from: From, shape: z.ZodType<T>): Promise<T>;
  private async again(req: IncomingMessage, u: Session, from: From, shape: z.ZodType<{ password: string }> = Password): Promise<{ password: string }> {
    const data = await this.body(req, shape), { password } = data, guard = this.guard(from, u.email);
    if (!this.o.store.checkPassword(u.email, password)) { guard.fail(); this.o.log("server", "Password refused", { ...from, account: u.email }); throw new Bad(403, "Your password is not right."); }
    guard.good();
    return data;
  }
  /** Closes the live views whose session is no longer there. */
  private dropEnded(now = Date.now()): void { for (const [ws, x] of this.live) if (!this.o.store.sessionById(x.session.id, now)) ws.close(4401, "The session has ended"); }
  /** Ends sessions by time and by disuse, and says so. */
  sweep(now = Date.now()): void {
    this.sweptAt = now;
    const over = this.o.store.sweep(this.o.remote.idleMin * 60_000, now);
    for (const e of over) this.o.log(e.email, "Session ended", { ip: e.ip, remote: e.remote, why: e.why });
    this.dropEnded(now);
  }
  push(m: Live): void {
    if (!this.live.size) return;
    const text = JSON.stringify(m), outside = this.o.app.field.remoteAccess?.() ?? true, now = Date.now();
    for (const [ws, s] of this.live) {
      if (s.session.expires < now) { ws.close(4401, "The session has ended"); continue; }
      if (ws.bufferedAmount > MAX_BUFFER || (!outside && s.from.remote)) { ws.terminate(); continue; }
      if (ws.readyState === 1) ws.send(text);
    }
  }
  tick(): void { if (Date.now() - this.sweptAt > 5000) this.sweep(); const a = this.o.app, b = a.bandada; if (this.live.size) this.push({ t: "tick", now: a.now, drones: b.drones(), vessels: a.field.vessels(), radio: a.field.radio(), windMs: a.field.windMs(), patrols: b.patrols() }); }
  async close(): Promise<void> {
    this.closing = true;
    for (const ws of this.wss.clients) ws.terminate();
    for (const d of [this.server, this.outside]) { d.closeAllConnections(); if (d.listening) await new Promise<void>((r) => d.close(() => r())); }
  }
}
