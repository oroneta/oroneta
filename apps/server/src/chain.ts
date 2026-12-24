/** The hash of the black box, without node:crypto, so that the browser makes the same entries as the server. */
import type { LogEntry } from "@oroneta/contract";

const K: number[] = [], H: number[] = [];
for (let n = 2; K.length < 64; n++) {
  let prime = true;
  for (let i = 2; i * i <= n; i++) if (n % i === 0) { prime = false; break; }
  if (!prime) continue;
  const part = (x: number) => Math.floor((x - Math.floor(x)) * 2 ** 32);
  if (H.length < 8) H.push(part(Math.sqrt(n)));
  K.push(part(Math.cbrt(n)));
}
/** SHA-256 of a text, in hexadecimal. */
export function sha256(text: string): string {
  const data = new TextEncoder().encode(text), full = new Uint8Array(((data.length + 72) >> 6) << 6), v = new DataView(full.buffer), w = new Uint32Array(64), h = Uint32Array.from(H);
  full.set(data); full[data.length] = 0x80;
  v.setUint32(full.length - 8, Math.floor(data.length / 2 ** 29)); v.setUint32(full.length - 4, (data.length << 3) >>> 0);
  const r = (x: number, n: number) => (x >>> n) | (x << (32 - n));
  for (let at = 0; at < full.length; at += 64) {
    for (let i = 0; i < 16; i++) w[i] = v.getUint32(at + i * 4);
    for (let i = 16; i < 64; i++) { const a = w[i - 15]!, b = w[i - 2]!; w[i] = w[i - 16]! + (r(a, 7) ^ r(a, 18) ^ (a >>> 3)) + w[i - 7]! + (r(b, 17) ^ r(b, 19) ^ (b >>> 10)); }
    let [a, b, c, d, e, f, g, x] = h as unknown as [number, number, number, number, number, number, number, number];
    for (let i = 0; i < 64; i++) {
      const p = (x + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + K[i]! + w[i]!) | 0, q = ((r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      x = g; g = f; f = e; e = (d + p) >>> 0; d = c; c = b; b = a; a = (p + q) >>> 0;
    }
    [a, b, c, d, e, f, g, x].forEach((n, i) => { h[i] = h[i]! + n; });
  }
  return [...h].map((n) => n.toString(16).padStart(8, "0")).join("");
}
/** Same text for the same content, whatever the order of the keys. */
export const canonical = (v: unknown): string =>
  Array.isArray(v) ? `[${v.map(canonical).join()}]` : v && typeof v === "object" ? `{${Object.entries(v).filter(([, x]) => x !== undefined).sort(([a], [b]) => (a < b ? -1 : 1)).map(([k, x]) => `${JSON.stringify(k)}:${canonical(x)}`).join()}}` : JSON.stringify(v) ?? "null";
export const ZERO_HASH = "0".repeat(64);
/** The text of an entry that is hashed. `detail` is already canonical. */
export const entryText = (e: Omit<LogEntry, "hash" | "detail">, detail: string): string => `${e.prev}\n${e.seq}\n${e.at}\n${canonical(e.actor)}\n${canonical(e.action)}\n${detail}`;
