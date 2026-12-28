/** SQLite: users, sessions, incidents, routes and the black box. */
import { createHash, createHmac, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import { canonical, entryText } from "./chain.ts";
import { Box, clean, match, newSecret, recoveryCodes } from "./second.ts";
import { DatabaseSync } from "node:sqlite";
import type { SavedLease } from "./corridors.ts";
import type { SavedOrder } from "./dispatch.ts";
import type { Incident, LogEntry, Role, Route } from "@oroneta/contract";

/** removed: a route of the site file that somebody has deleted. leases: the lines that each drone has in the air. */
export interface Docs { incident: Incident; route: Route; removed: { id: string }; order: SavedOrder; leases: { id: string; list: SavedLease[] } }
export interface User { email: string; name: string; role: Role }
/** Where a request comes from. remote: through the door for people outside. */
export interface From { ip: string; remote: boolean }
/** id: the hash of its token. */
export interface Session extends User, From { id: string; expires: number; /** It came in with a one-time password: it can only change it. */ changePassword: boolean }
export interface Ended extends From { id: string; email: string; why: "time" | "idle" }
export type Refusal = "password" | "code" | "not enrolled" | "disabled" | "one-time password expired";
export interface PersonRow extends User { active: boolean; changePassword: boolean; secondFactor: boolean; recoveryLeft: number; sessions: number }
const ZERO = "0".repeat(64);
const SCRYPT = { N: 16384, r: 8, p: 1 } as const;
const sha = (s: string) => createHash("sha256").update(s).digest("hex");
const hashPassword = (password: string, salt: Buffer) => scryptSync(password.normalize("NFKC"), salt, 32, SCRYPT);
export { canonical };
interface Row { seq: number; at: number; actor: string; action: string; detail: string; prev: string; hash: string }

export class Store {
  readonly db: DatabaseSync;
  private readonly sealKey: string;
  private readonly dummySalt = randomBytes(16);
  private head: { seq: number; hash: string };

  /** sealKey signs the last entry, so that cutting the end of the log shows too. */
  private readonly box: Box | null;
  constructor(path: string, sealKey: string, totpKey?: string) {
    this.db = new DatabaseSync(path);
    this.sealKey = sealKey;
    this.box = totpKey ? new Box(totpKey) : null;
    this.db.exec(`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
      CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, salt BLOB NOT NULL, hash BLOB NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, email TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE, expires INTEGER NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS second(email TEXT PRIMARY KEY REFERENCES users(email) ON DELETE CASCADE, secret BLOB NOT NULL, ready INTEGER NOT NULL, last INTEGER NOT NULL, recovery TEXT NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS docs(kind TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(kind,id)) STRICT;
      CREATE TABLE IF NOT EXISTS log(seq INTEGER PRIMARY KEY, at INTEGER NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS seal(one INTEGER PRIMARY KEY CHECK(one=1), seq INTEGER NOT NULL, mac TEXT NOT NULL) STRICT;
      CREATE TRIGGER IF NOT EXISTS log_no_update BEFORE UPDATE ON log BEGIN SELECT RAISE(ABORT,'the log is append-only'); END;
      CREATE TRIGGER IF NOT EXISTS log_no_delete BEFORE DELETE ON log BEGIN SELECT RAISE(ABORT,'the log is append-only'); END;`);
    /* Databases from before the remote access. */
    const has = new Set((this.db.prepare("PRAGMA table_info(sessions)").all() as { name: string }[]).map((c) => c.name));
    for (const [c, type] of [["remote", "INTEGER NOT NULL DEFAULT 0"], ["ip", "TEXT NOT NULL DEFAULT ''"], ["seen", "INTEGER NOT NULL DEFAULT 0"]] as const) if (!has.has(c)) this.db.exec(`ALTER TABLE sessions ADD COLUMN ${c} ${type}`);
    /* oneTime: until when the password from an administrator works. 0: the person has chosen it. */
    const had = new Set((this.db.prepare("PRAGMA table_info(users)").all() as { name: string }[]).map((c) => c.name));
    for (const [c, type] of [["active", "INTEGER NOT NULL DEFAULT 1"], ["oneTime", "INTEGER NOT NULL DEFAULT 0"]] as const) if (!had.has(c)) this.db.exec(`ALTER TABLE users ADD COLUMN ${c} ${type}`);
    const last = this.db.prepare("SELECT seq, hash FROM log ORDER BY seq DESC LIMIT 1").get() as { seq: number; hash: string } | undefined;
    this.head = last ? { seq: last.seq, hash: last.hash } : { seq: 0, hash: ZERO };
  }
  close(): void { this.db.close(); }

  /* ---- users and sessions ---- */

  hasUsers(): boolean { return this.db.prepare("SELECT 1 FROM users LIMIT 1").get() !== undefined; }
  addUser(u: User, password: string, oneTimeUntil = 0): void {
    const salt = randomBytes(16);
    this.db.prepare("INSERT INTO users(email,name,role,salt,hash,oneTime) VALUES(?,?,?,?,?,?)").run(u.email.toLowerCase(), u.name, u.role, salt, hashPassword(password, salt), oneTimeUntil);
  }
  setPassword(email: string, password: string, oneTimeUntil = 0): void { const salt = randomBytes(16); this.db.prepare("UPDATE users SET salt=?,hash=?,oneTime=? WHERE email=?").run(salt, hashPassword(password, salt), oneTimeUntil, email); }
  /** Can somebody else still run the site? An administrator who has not used the one-time password yet does not count: it may never happen. */
  private otherAdmin(email: string): boolean { return this.db.prepare("SELECT 1 FROM users WHERE role='admin' AND active=1 AND oneTime=0 AND email<>? LIMIT 1").get(email) !== undefined; }
  /** false: it would leave the site without an administrator. Ends the sessions of that person. */
  setRole(email: string, role: Role): boolean { if (role !== "admin" && !this.otherAdmin(email)) return false; this.db.prepare("UPDATE users SET role=? WHERE email=?").run(role, email); this.endAll(email); return true; }
  setActive(email: string, active: boolean): boolean { if (!active && !this.otherAdmin(email)) return false; this.db.prepare("UPDATE users SET active=? WHERE email=?").run(Number(active), email); this.endAll(email); return true; }
  endOthers(email: string, keep: string): void { this.db.prepare("DELETE FROM sessions WHERE email=? AND token<>?").run(email, keep); }
  /** Takes the same time whether the user exists or not. */
  private right(email: string, password: string): (User & { active: number; oneTime: number }) | null {
    const row = this.db.prepare("SELECT email,name,role,active,oneTime,salt,hash FROM users WHERE email=?").get(email.toLowerCase()) as (User & { active: number; oneTime: number; salt: Uint8Array; hash: Uint8Array }) | undefined;
    const got = hashPassword(password, row ? Buffer.from(row.salt) : this.dummySalt);
    return row && timingSafeEqual(got, Buffer.from(row.hash)) ? { email: row.email, name: row.name, role: row.role, active: row.active, oneTime: row.oneTime } : null;
  }
  known(email: string): string | null { return (this.db.prepare("SELECT email FROM users WHERE email=?").get(email.toLowerCase()) as { email: string } | undefined)?.email ?? null; }
  checkPassword(email: string, password: string): boolean { return this.right(email, password) !== null; }
  /** From outside it also needs a code, and says why not only to the black box. recoveryLeft: a recovery code was used. */
  login(email: string, password: string, ttlMs: number, now = Date.now(), from: From = { ip: "", remote: false }, code = ""): { token: string; user: User; expires: number; changePassword?: true; recoveryLeft?: number } | { refused: Refusal } {
    const row = this.right(email, password);
    if (!row) return { refused: "password" };
    if (!row.active) return { refused: "disabled" };
    if (row.oneTime && row.oneTime < now) return { refused: "one-time password expired" };
    const user: User = { email: row.email, name: row.name, role: row.role };
    let recoveryLeft: number | undefined;
    if (from.remote) { const r = this.useCode(user.email, code, now); if (typeof r === "string") return { refused: r }; recoveryLeft = r.recoveryLeft; }
    const token = randomBytes(32).toString("base64url"), expires = Math.round(now + ttlMs);
    this.db.prepare("INSERT INTO sessions(token,email,expires,remote,ip,seen) VALUES(?,?,?,?,?,?)").run(sha(token), user.email, expires, Number(from.remote), from.ip, now);
    return { token, user, expires, ...(row.oneTime ? { changePassword: true as const } : {}), ...(recoveryLeft === undefined ? {} : { recoveryLeft }) };
  }
  session(token: string, now = Date.now()): Session | null { return this.sessionById(sha(token), now); }
  sessionById(id: string, now = Date.now()): Session | null {
    const row = this.db.prepare("SELECT u.email,u.name,u.role,u.oneTime,s.expires,s.remote,s.ip FROM sessions s JOIN users u ON u.email=s.email WHERE s.token=? AND s.expires>? AND u.active=1").get(id, now) as (User & { oneTime: number; expires: number; remote: number; ip: string }) | undefined;
    return row ? { id, email: row.email, name: row.name, role: row.role, expires: row.expires, remote: row.remote === 1, ip: row.ip, changePassword: row.oneTime > 0 } : null;
  }
  /** Somebody did something with it. */
  active(id: string, now = Date.now()): void { this.db.prepare("UPDATE sessions SET seen=? WHERE token=?").run(now, id); }
  /** The same session, from now. */
  renew(id: string, ttlMs: number, now = Date.now()): number { const expires = Math.round(now + ttlMs); this.db.prepare("UPDATE sessions SET expires=MAX(expires,?),seen=? WHERE token=?").run(expires, now, id); return this.sessionById(id, now)?.expires ?? expires; }
  end(id: string): void { this.db.prepare("DELETE FROM sessions WHERE token=?").run(id); }
  endAll(email: string): number { return Number(this.db.prepare("DELETE FROM sessions WHERE email=?").run(email).changes); }
  /** Ends the sessions that are over, and the ones from outside that nobody uses. */
  sweep(idleMs: number, now = Date.now()): Ended[] {
    const over = this.db.prepare("SELECT token AS id,email,ip,remote,expires FROM sessions WHERE expires<=? OR (remote=1 AND seen<=?)").all(now, now - idleMs) as { id: string; email: string; ip: string; remote: number; expires: number }[];
    for (const s of over) this.end(s.id);
    return over.map((s) => ({ id: s.id, email: s.email, ip: s.ip, remote: s.remote === 1, why: s.expires <= now ? "time" : "idle" }));
  }

  /* ---- second factor ---- */

  get canEnrol(): boolean { return this.box !== null; }
  private second(email: string) { return this.db.prepare("SELECT secret,ready,last,recovery FROM second WHERE email=?").get(email) as { secret: Uint8Array; ready: number; last: number; recovery: string } | undefined; }
  /** A new secret, that counts only after confirm(). null: this person has one already, and an administrator has to reset it. */
  enrol(email: string): Buffer | null {
    if (!this.box) throw new Error("There is no key for the second factor");
    if (this.second(email)?.ready) return null;
    const secret = newSecret();
    this.db.prepare("INSERT INTO second(email,secret,ready,last,recovery) VALUES(?,?,0,0,'[]') ON CONFLICT(email) DO UPDATE SET secret=excluded.secret").run(email, this.box.close(email, secret));
    return secret;
  }
  /** The first code proves that the app has the secret. Gives the recovery codes: here they are kept only as hashes. */
  confirm(email: string, code: string, now = Date.now()): string[] | null {
    const s = this.second(email), secret = s && !s.ready && this.box ? this.box.open(email, s.secret) : null, used = secret ? match(secret, clean(code), 0, now) : null;
    if (used === null) return null;
    const codes = recoveryCodes();
    this.db.prepare("UPDATE second SET ready=1,last=?,recovery=? WHERE email=?").run(used, JSON.stringify(codes.map((c) => this.box!.recovery(email, clean(c)))), email);
    return codes;
  }
  private useCode(email: string, typed: string, now: number): { recoveryLeft?: number } | Refusal {
    const s = this.second(email), code = clean(typed), secret = s?.ready && this.box ? this.box.open(email, s.secret) : null;
    if (!s || !secret) return "not enrolled";
    const used = match(secret, code, s.last, now);
    if (used !== null) { this.db.prepare("UPDATE second SET last=? WHERE email=?").run(used, email); return {}; }
    const left = JSON.parse(s.recovery) as string[], n = code.length === 10 ? left.indexOf(this.box!.recovery(email, code)) : -1;
    if (n < 0) return "code";
    left.splice(n, 1);
    this.db.prepare("UPDATE second SET recovery=? WHERE email=?").run(JSON.stringify(left), email);
    return { recoveryLeft: left.length };
  }
  /** null: the code is right, and is used up. */
  checkCode(email: string, code: string, now = Date.now()): Refusal | null { const r = this.useCode(email, code, now); return typeof r === "string" ? r : null; }
  /** Takes the second factor away and ends every session of that person. */
  reset(email: string): boolean { const had = this.db.prepare("DELETE FROM second WHERE email=?").run(email).changes > 0; this.endAll(email); return had; }
  people(now = Date.now()): PersonRow[] {
    return (this.db.prepare("SELECT u.email,u.name,u.role,u.active,u.oneTime,COALESCE(t.ready,0) AS ready,COALESCE(t.recovery,'[]') AS recovery,(SELECT COUNT(*) FROM sessions s WHERE s.email=u.email AND s.expires>?) AS sessions FROM users u LEFT JOIN second t ON t.email=u.email ORDER BY u.email").all(now) as unknown as (User & { active: number; oneTime: number; ready: number; recovery: string; sessions: number })[])
      .map((r) => ({ email: r.email, name: r.name, role: r.role, active: r.active === 1, changePassword: r.oneTime > 0, secondFactor: r.ready === 1, recoveryLeft: (JSON.parse(r.recovery) as string[]).length, sessions: r.sessions }));
  }

  /* ---- documents ---- */

  put<K extends keyof Docs>(kind: K, doc: Docs[K]): void { this.db.prepare("INSERT INTO docs(kind,id,body) VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET body=excluded.body").run(kind, doc.id, JSON.stringify(doc)); }
  remove(kind: keyof Docs, id: string): void { this.db.prepare("DELETE FROM docs WHERE kind=? AND id=?").run(kind, id); }
  all<K extends keyof Docs>(kind: K): Docs[K][] { return (this.db.prepare("SELECT body FROM docs WHERE kind=? ORDER BY id").all(kind) as { body: string }[]).map((r) => JSON.parse(r.body) as Docs[K]); }

  /* ---- black box ---- */

  private hash(e: Omit<LogEntry, "hash" | "detail">, detail: string): string { return sha(entryText(e, detail)); }
  private mac(seq: number, hash: string): string { return createHmac("sha256", this.sealKey).update(`${seq}:${hash}`).digest("hex"); }
  append(actor: string, action: string, detail: Record<string, unknown>, at: number): LogEntry {
    const body = canonical(detail), e = { seq: this.head.seq + 1, at: Math.round(at), actor, action, prev: this.head.hash }, hash = this.hash(e, body);
    this.db.exec("BEGIN");
    try {
      this.db.prepare("INSERT INTO log(seq,at,actor,action,detail,prev,hash) VALUES(?,?,?,?,?,?,?)").run(e.seq, e.at, actor, action, body, e.prev, hash);
      this.db.prepare("INSERT INTO seal(one,seq,mac) VALUES(1,?,?) ON CONFLICT(one) DO UPDATE SET seq=excluded.seq, mac=excluded.mac").run(e.seq, this.mac(e.seq, hash));
      this.db.exec("COMMIT");
    } catch (err) { this.db.exec("ROLLBACK"); throw err; }
    this.head = { seq: e.seq, hash };
    return { ...e, detail: JSON.parse(body) as Record<string, unknown>, hash };
  }
  log(after: number, limit: number): LogEntry[] {
    return (this.db.prepare("SELECT * FROM log WHERE seq>? ORDER BY seq LIMIT ?").all(after, limit) as unknown as Row[]).map((r) => ({ ...r, detail: JSON.parse(r.detail) as Record<string, unknown> }));
  }
  /** Recalculates the whole chain, and checks that its end is the one we sealed. */
  verifyLog(): { ok: boolean; entries: number; brokenAt?: number } {
    let prev = ZERO, seq = 0;
    for (const x of this.db.prepare("SELECT * FROM log ORDER BY seq").iterate()) {
      const r = x as unknown as Row;
      if (r.seq !== seq + 1 || r.prev !== prev || this.hash(r, r.detail) !== r.hash) return { ok: false, entries: seq, brokenAt: seq + 1 };
      prev = r.hash; seq = r.seq;
    }
    const seal = this.db.prepare("SELECT seq,mac FROM seal").get() as { seq: number; mac: string } | undefined;
    if (seal ? seal.seq !== seq || seal.mac !== this.mac(seq, prev) : seq > 0) return { ok: false, entries: seq, brokenAt: seq + 1 };
    return { ok: true, entries: seq };
  }
}

/** So many tries per key in a window; then it waits. */
export class Limiter {
  private readonly hits = new Map<string, number[]>();
  private readonly max: number; private readonly windowMs: number;
  constructor(max: number, windowMs: number) { this.max = max; this.windowMs = windowMs; }
  private recent(key: string, now: number): number[] { return (this.hits.get(key) ?? []).filter((t) => now - t < this.windowMs); }
  blocked(key: string, now = Date.now()): boolean { return this.recent(key, now).length >= this.max; }
  hit(key: string, now = Date.now()): void {
    if (this.hits.size > 5000) for (const [k, v] of this.hits) if (!v.some((t) => now - t < this.windowMs)) this.hits.delete(k);
    this.hits.set(key, [...this.recent(key, now), now]);
  }
  clear(key: string): void { this.hits.delete(key); }
}
