/** Second factor: codes by time (RFC 6238, SHA-1, 6 digits, 30 s) and recovery codes. Only node:crypto. */
import { createCipheriv, createDecipheriv, createHmac, hkdfSync, randomBytes, timingSafeEqual } from "node:crypto";

const STEP_MS = 30_000, ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
export const base32 = (b: Uint8Array): string => { let out = "", acc = 0, n = 0; for (const x of b) { acc = (acc << 8) | x; n += 8; while (n >= 5) { n -= 5; out += ABC[(acc >> n) & 31]; } acc &= (1 << n) - 1; } return n ? out + ABC[(acc << (5 - n)) & 31] : out; };
export const newSecret = (): Buffer => randomBytes(20);
/** What an app for codes reads, as a QR code. */
export const address = (email: string, site: string, secret: Uint8Array): string => `otpauth://totp/${encodeURIComponent(`Oroneta ${site}:${email}`)}?secret=${base32(secret)}&issuer=${encodeURIComponent(`Oroneta ${site}`)}&algorithm=SHA1&digits=6&period=30`;

export function codeAt(secret: Uint8Array, counter: number): string {
  const m = Buffer.alloc(8); m.writeBigUInt64BE(BigInt(counter));
  const h = createHmac("sha1", secret).update(m).digest(), at = h[19]! & 15;
  return String((h.readUInt32BE(at) & 0x7fffffff) % 1_000_000).padStart(6, "0");
}
export const counterAt = (now: number): number => Math.floor(now / STEP_MS);
/** The counter of a right code, or null. One step early or late, for clocks that differ. `last`: codes up to there have been used. */
export function match(secret: Uint8Array, code: string, last: number, now: number): number | null {
  const c = counterAt(now), got = Buffer.from(code.padEnd(6).slice(0, 6));
  let found: number | null = null;
  for (const n of [c - 1, c, c + 1]) if (timingSafeEqual(Buffer.from(codeAt(secret, n)), got) && n > last && code.length === 6) found ??= n;
  return found;
}

/** Locks what is written in the database with a key that is not there. The email goes in too: a secret cannot be moved to another account. */
export class Box {
  private readonly key: Buffer; private readonly mac: Buffer;
  constructor(key: string) { this.key = Buffer.from(hkdfSync("sha256", key, "", "oroneta second factor", 32)); this.mac = Buffer.from(hkdfSync("sha256", key, "", "oroneta recovery codes", 32)); }
  close(email: string, secret: Uint8Array): Buffer {
    const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", this.key, iv).setAAD(Buffer.from(email));
    return Buffer.concat([iv, c.update(secret), c.final(), c.getAuthTag()]);
  }
  /** null: another key, or somebody changed it. */
  open(email: string, b: Uint8Array): Buffer | null {
    const x = Buffer.from(b);
    try { const d = createDecipheriv("aes-256-gcm", this.key, x.subarray(0, 12), { authTagLength: 16 }).setAAD(Buffer.from(email)).setAuthTag(x.subarray(-16)); return Buffer.concat([d.update(x.subarray(12, -16)), d.final()]); } catch { return null; }
  }
  recovery(email: string, code: string): string { return createHmac("sha256", this.mac).update(`${email}:${code}`).digest("hex"); }
}
/** 10 codes of 50 bits, for a lost phone. */
export const recoveryCodes = (): string[] => Array.from({ length: 10 }, () => { const s = base32(randomBytes(7)).slice(0, 10); return `${s.slice(0, 5)}-${s.slice(5)}`; });
/** As people type them: spaces, dashes and small letters do not matter. */
export const clean = (code: string): string => code.replace(/[\s-]/g, "").toUpperCase();
