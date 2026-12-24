/** SQLite: users, sessions, incidents, routes and the black box. */
import { createHash, createHmac, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import { canonical, entryText } from "./chain.ts";
import { DatabaseSync } from "node:sqlite";
import type { SavedLease } from "./corridors.ts";
import type { SavedOrder } from "./dispatch.ts";
import type { Incident, LogEntry, Role, Route } from "@oroneta/contract";

/** removed: a route of the site file that somebody has deleted. leases: the lines that each drone has in the air. */
export interface Docs { incident: Incident; route: Route; removed: { id: string }; order: SavedOrder; leases: { id: string; list: SavedLease[] } }
export interface User { email: string; name: string; role: Role }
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
  constructor(path: string, sealKey: string) {
    this.db = new DatabaseSync(path);
    this.sealKey = sealKey;
    this.db.exec(`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
      CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, salt BLOB NOT NULL, hash BLOB NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, email TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE, expires INTEGER NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS docs(kind TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(kind,id)) STRICT;
      CREATE TABLE IF NOT EXISTS log(seq INTEGER PRIMARY KEY, at INTEGER NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS seal(one INTEGER PRIMARY KEY CHECK(one=1), seq INTEGER NOT NULL, mac TEXT NOT NULL) STRICT;
      CREATE TRIGGER IF NOT EXISTS log_no_update BEFORE UPDATE ON log BEGIN SELECT RAISE(ABORT,'the log is append-only'); END;
      CREATE TRIGGER IF NOT EXISTS log_no_delete BEFORE DELETE ON log BEGIN SELECT RAISE(ABORT,'the log is append-only'); END;`);
    const last = this.db.prepare("SELECT seq, hash FROM log ORDER BY seq DESC LIMIT 1").get() as { seq: number; hash: string } | undefined;
    this.head = last ? { seq: last.seq, hash: last.hash } : { seq: 0, hash: ZERO };
  }
  close(): void { this.db.close(); }

  /* ---- users and sessions ---- */

  hasUsers(): boolean { return this.db.prepare("SELECT 1 FROM users LIMIT 1").get() !== undefined; }
  addUser(u: User, password: string): void {
    const salt = randomBytes(16);
    this.db.prepare("INSERT INTO users(email,name,role,salt,hash) VALUES(?,?,?,?,?)").run(u.email.toLowerCase(), u.name, u.role, salt, hashPassword(password, salt));
  }
  /** Takes the same time whether the user exists or not. */
  login(email: string, password: string, ttlMs: number, now = Date.now()): { token: string; user: User } | null {
    const row = this.db.prepare("SELECT email,name,role,salt,hash FROM users WHERE email=?").get(email.toLowerCase()) as (User & { salt: Uint8Array; hash: Uint8Array }) | undefined;
    const got = hashPassword(password, row ? Buffer.from(row.salt) : this.dummySalt);
    if (!row || !timingSafeEqual(got, Buffer.from(row.hash))) return null;
    const token = randomBytes(32).toString("base64url");
    this.db.prepare("DELETE FROM sessions WHERE expires<?").run(now);
    this.db.prepare("INSERT INTO sessions(token,email,expires) VALUES(?,?,?)").run(sha(token), row.email, Math.round(now + ttlMs));
    return { token, user: { email: row.email, name: row.name, role: row.role } };
  }
  session(token: string, now = Date.now()): (User & { expires: number }) | null {
    const row = this.db.prepare("SELECT u.email,u.name,u.role,s.expires FROM sessions s JOIN users u ON u.email=s.email WHERE s.token=? AND s.expires>?").get(sha(token), now) as (User & { expires: number }) | undefined;
    return row ? { email: row.email, name: row.name, role: row.role, expires: row.expires } : null;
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
