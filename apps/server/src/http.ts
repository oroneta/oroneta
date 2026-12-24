/** REST, WebSocket and the files of Mirador. Every endpoint says which role it needs. */
import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { extname, join, normalize, sep } from "node:path";
import type { Duplex } from "node:stream";
import type { Live, OrderRequest, Role, Route, StepRequest, SimEvent } from "@oroneta/contract";
import { WebSocketServer, type WebSocket } from "ws";
import { z } from "zod";
import type { App } from "./app.ts";
import { Refused } from "./bandada.ts";
import type { Gateway } from "./gateway.ts";
import { Limiter, type Store, type User } from "./store.ts";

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
  loop: z.boolean(), drones: z.array(DroneId).max(200), everyMin: z.number().min(5).max(1440).optional(), unpredictable: z.boolean().optional(), models: z.array(z.enum(["QN020", "QN035", "QN050", "QN100", "QN210"])).max(5).optional(),
});
const Login = z.strictObject({ email: z.string().min(3).max(200), password: z.string().min(1).max(200) });
const Decision = z.strictObject({ state: z.enum(["confirmed", "dismissed"]), note: z.string().trim().max(500).optional() });
const Sim = z.strictObject({ event: z.enum(["intruder", "fire", "vessel_dark", "man_overboard", "sentinel_down", "internet_down", "site_link_down", "gnss_jam", "low_battery", "strong_wind", "reset"]) });

const MIME: Record<string, string> = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json", ".woff2": "font/woff2", ".woff": "font/woff", ".ico": "image/x-icon", ".webp": "image/webp", ".glb": "model/gltf-binary", ".wasm": "application/wasm" };

/** Private and loopback addresses: the network of the site. */
export function isLocal(ip: string): boolean {
  const a = ip.replace(/^::ffff:/i, "");
  return a === "::1" || /^(127|10)\./.test(a) || /^192\.168\./.test(a) || /^172\.(1[6-9]|2\d|3[01])\./.test(a) || /^169\.254\./.test(a) || /^f[cd][0-9a-f]{2}:/i.test(a) || /^fe80:/i.test(a);
}

export interface HttpOptions { app: App; store: Store; speed: number; sessionHours: number; origins: string[]; dist: string; gateway?: Gateway; log(actor: string, action: string, detail: Record<string, unknown>): void }
class Bad extends Error { readonly status: number; constructor(status: number, message: string) { super(message); this.status = status; } }

export class Http {
  readonly server: Server;
  private readonly live = new Map<WebSocket, { user: User; expires: number; local: boolean }>();
  private readonly o: HttpOptions;
  private readonly perAccount = new Limiter(5, 15 * 60_000);
  private readonly perAddress = new Limiter(30, 15 * 60_000);
  private readonly wss = new WebSocketServer({ noServer: true, maxPayload: 16 * 1024 });

  constructor(o: HttpOptions) {
    this.o = o;
    this.server = createServer((req, res) => { this.handle(req, res).catch((e) => { console.error(e); if (!res.headersSent) this.json(res, 500, { error: "Something failed here. It has been noted." }); else res.end(); }); });
    this.server.requestTimeout = 15_000;
    this.server.on("upgrade", (req, socket, head) => this.upgrade(req, socket, head));
  }

  private json(res: ServerResponse, status: number, body?: unknown): void {
    res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" });
    res.end(body === undefined ? undefined : JSON.stringify(body));
  }
  private bearer(req: IncomingMessage): string { const h = req.headers.authorization ?? ""; return h.startsWith("Bearer ") ? h.slice(7).trim() : ""; }
  private need(req: IncomingMessage, role: Role): User {
    const token = this.bearer(req), user = token ? this.o.store.session(token) : null;
    if (!user) throw new Bad(401, "Sign in to continue.");
    if (RANK[user.role] < RANK[role]) throw new Bad(403, "Your account can look, but not give orders.");
    return user;
  }
  private reachable(req: IncomingMessage): boolean { return isLocal(req.socket.remoteAddress ?? "") || (this.o.app.field.remoteAccess?.() ?? true); }
  private async body<T>(req: IncomingMessage, shape: z.ZodType<T>): Promise<T> {
    if (!/^application\/json\b/i.test(req.headers["content-type"] ?? "")) throw new Bad(415, "Send the data as JSON.");
    const parts: Buffer[] = [];
    let size = 0;
    for await (const c of req) { size += (c as Buffer).length; if (size > MAX_BODY) throw new Bad(413, "That is too much data."); parts.push(c as Buffer); }
    let v: unknown;
    try { v = JSON.parse(Buffer.concat(parts).toString("utf8")); } catch { throw new Bad(400, "The data is not valid JSON."); }
    const r = shape.safeParse(v);
    if (!r.success) { const i = r.error.issues[0]; throw new Bad(400, `Check ${i?.path.join(".") || "the data"}: ${i?.message ?? "not valid"}.`); }
    return r.data;
  }

  private async handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
    const url = new URL(req.url ?? "/", "http://local"), path = url.pathname;
    if (!this.reachable(req)) return this.json(res, 503, { error: "The site has no internet. It works on its own network." });
    if (path !== "/api" && !path.startsWith("/api/")) { this.file(req, res, path); return; }
    try { await this.api(req, res, url, path); } catch (e) {
      if (e instanceof Bad || e instanceof Refused) this.json(res, e.status, { error: e.message, ...(e instanceof Refused && e.fits ? { fits: e.fits } : {}) }); else throw e;
    }
  }
  private async api(req: IncomingMessage, res: ServerResponse, url: URL, path: string): Promise<void> {
    const { app, store } = this.o, b = app.bandada, key = `${req.method} ${path}`;
    if (key === "GET /api/health") return this.json(res, 200, { ok: true, radio: app.field.radio().engine });
    if (key === "POST /api/session") {
      const { email, password } = await this.body(req, Login), ip = req.socket.remoteAddress ?? "?", account = `${ip}|${email.toLowerCase()}`;
      if (this.perAccount.blocked(account) || this.perAddress.blocked(ip)) throw new Bad(429, "Too many attempts. Wait 15 minutes and try again.");
      const s = store.login(email, password, this.o.sessionHours * 3600_000);
      if (!s) { this.perAccount.hit(account); this.perAddress.hit(ip); this.o.log("server", "Sign-in refused", { ip }); throw new Bad(401, "The email or the password is not right."); }
      this.perAccount.clear(account);
      this.o.log(s.user.email, "Signed in", { ip });
      return this.json(res, 200, s);
    }
    if (key === "GET /api/snapshot") { this.need(req, "viewer"); return this.json(res, 200, b.snapshot(this.o.speed)); }
    if (key === "POST /api/rehearse") { this.need(req, "viewer"); return this.json(res, 200, b.rehearse((await this.body(req, Order)) as OrderRequest)); }
    if (key === "POST /api/orders") { const u = this.need(req, "operator"); return this.json(res, 200, b.order((await this.body(req, Order)) as OrderRequest, u.email)); }
    const move = /^(GET|POST) \/api\/drones\/([\w-]{1,40})\/(steps|step|give-back)$/.exec(key), did = move && `${move[1]} ${move[3]}`;
    if (did === "GET steps") {
      const u = this.need(req, "operator"), n = (k: string, or: number) => Number(url.searchParams.get(k) ?? or), size = Size.safeParse(n("size", 10)), degrees = Degrees.safeParse(n("degrees", 45));
      if (!size.success) throw new Bad(400, "Check size: 5, 10 or 25.");
      if (!degrees.success) throw new Bad(400, "Check degrees: 15 or 45.");
      return this.json(res, 200, b.steps(move![2]!, u.email, size.data, degrees.data));
    }
    if (did === "POST step") { const u = this.need(req, "operator"); return this.json(res, 200, b.step(move![2]!, (await this.body(req, Step)) as StepRequest, u.email)); }
    if (did === "POST give-back") { const u = this.need(req, "operator"); b.giveBack(move![2]!, u.email); return this.json(res, 200, {}); }
    if (key === "POST /api/routes") {
      const u = this.need(req, "operator"), r = b.addRoute((await this.body(req, RouteBody)) as Omit<Route, "id">, u.email);
      store.put("route", r);
      return this.json(res, 200, r);
    }
    const route = /^DELETE \/api\/routes\/([\w-]{1,40})$/.exec(key);
    if (route) { const u = this.need(req, "operator"); b.removeRoute(route[1]!, u.email); store.remove("route", route[1]!); store.put("removed", { id: route[1]! }); this.push({ t: "snapshot", data: b.snapshot(this.o.speed) }); return this.json(res, 204); }
    const incident = /^POST \/api\/incidents\/([\w-]{1,40})\/(decision|verify)$/.exec(key);
    if (incident) {
      const u = this.need(req, "operator");
      if (incident[2] === "verify") return this.json(res, 200, b.verify(incident[1]!, u.email));
      const d = await this.body(req, Decision);
      return this.json(res, 200, b.decide(incident[1]!, d.state, d.note, u.email));
    }
    if (key === "GET /api/log") {
      this.need(req, "viewer");
      const n = (k: string, or: number, max: number) => { const v = url.searchParams.get(k); if (v === null) return or; const x = Number(v); if (!Number.isInteger(x) || x < 0) throw new Bad(400, `Check ${k}: it must be a whole number.`); return Math.min(x, max); };
      return this.json(res, 200, store.log(n("after", 0, Number.MAX_SAFE_INTEGER), Math.max(1, n("limit", 200, 1000))));
    }
    if (key === "GET /api/log/verify") { this.need(req, "viewer"); return this.json(res, 200, store.verifyLog()); }
    if (key === "POST /api/sim") {
      const u = this.need(req, "operator"), { event } = await this.body(req, Sim);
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
  private originOk(req: IncomingMessage): boolean {
    const origin = req.headers.origin;
    if (!origin || this.o.origins.includes(origin)) return true;
    let u: URL;
    try { u = new URL(origin); } catch { return false; }
    if (u.host === req.headers.host) return true;
    const at = this.server.address();
    return typeof at === "object" && at !== null && ["127.0.0.1", "::1"].includes(at.address) && ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname);
  }
  private upgrade(req: IncomingMessage, socket: Duplex, head: Buffer): void {
    const refuse = (s: string) => { socket.end(`HTTP/1.1 ${s}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`); };
    socket.on("error", () => {});
    if (!this.reachable(req)) return refuse("503 Service Unavailable");
    const url = new URL(req.url ?? "/", "http://local");
    if (url.pathname === "/api/centinela") {
      const g = this.o.gateway, id = g?.who(this.bearer(req));
      if (!g) return refuse("404 Not Found");
      if (!id) return refuse("401 Unauthorized");
      this.wss.handleUpgrade(req, socket, head, (ws) => { ws.on("error", () => {}); this.o.log(id, "Centinela connected", {}); g.attach(id, ws); });
      return;
    }
    if (url.pathname !== "/api/live") return refuse("404 Not Found");
    if (!this.originOk(req)) return refuse("403 Forbidden");
    const user = this.o.store.session(url.searchParams.get("token") ?? "");
    if (!user) return refuse("401 Unauthorized");
    this.wss.handleUpgrade(req, socket, head, (ws) => {
      ws.on("error", () => {});
      ws.on("close", () => this.live.delete(ws));
      ws.send(JSON.stringify({ t: "snapshot", data: this.o.app.bandada.snapshot(this.o.speed) } satisfies Live));
      this.live.set(ws, { user, expires: user.expires, local: isLocal(req.socket.remoteAddress ?? "") });
    });
  }
  push(m: Live): void {
    if (!this.live.size) return;
    const text = JSON.stringify(m), outside = this.o.app.field.remoteAccess?.() ?? true;
    for (const [ws, s] of this.live) {
      if (s.expires < Date.now()) { ws.close(4401, "The session has ended"); continue; }
      if (ws.bufferedAmount > MAX_BUFFER || (!outside && !s.local)) { ws.terminate(); continue; }
      if (ws.readyState === 1) ws.send(text);
    }
  }
  tick(): void { const a = this.o.app, b = a.bandada; if (this.live.size) this.push({ t: "tick", now: a.now, drones: b.drones(), vessels: a.field.vessels(), radio: a.field.radio(), windMs: a.field.windMs(), patrols: b.patrols() }); }
  close(): Promise<void> { for (const ws of this.wss.clients) ws.terminate(); this.server.closeAllConnections(); return new Promise((r) => this.server.close(() => r())); }
}
