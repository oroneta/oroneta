/** Splits an ARIS v3 chunk into its fields. Written from the ARIS specification, apart from the C code, so that one checks the other. */
export type FieldKind = "network" | "control" | "address" | "check" | "counter" | "secret" | "tag" | "filler";
export interface Field { name: string; kind: FieldKind; start: number; end: number; value: string; what: string }
export interface Dissected { fields: Field[]; opt: number; id: number; ttl: number; attempt: number; origin: string; dest: string; wantsAck: boolean; ok: boolean; payload: [start: number, end: number] }

export const OPT = ["data", "acknowledgement", "hello", "courier", "sync", "admin", "typed message"];
export const hex = (b: Uint8Array, sep = "") => Array.from(b, (v) => v.toString(16).padStart(2, "0")).join(sep);
export function crc16(b: Uint8Array): number {
  let c = 0xffff;
  for (const v of b) { c ^= v << 8; for (let i = 0; i < 8; i++) c = c & 0x8000 ? ((c << 1) ^ 0x1021) & 0xffff : (c << 1) & 0xffff; }
  return c;
}
/** Kind and destination, without the rest. Broadcast is null; otherwise the number that the simulator gave to the node. */
export function envelope(raw: Uint8Array): { opt: number; dest: number | null } {
  const c = new DataView(raw.buffer, raw.byteOffset, raw.length).getUint32(8), d = raw.subarray(18, 24);
  return { opt: (c >>> 17) & 7, dest: d.every((v) => v === 255) ? null : (d[4]! << 8) | d[5]! };
}

/** Null if the bytes are not a whole v3 chunk. */
export function dissect(raw: Uint8Array): Dissected | null {
  if (raw.length < 36) return null;
  const dv = new DataView(raw.buffer, raw.byteOffset, raw.length), fields: Field[] = [];
  let at = 0;
  const take = (name: string, kind: FieldKind, n: number, value: string, what: string) => { fields.push({ name, kind, start: at, end: at + n, value, what }); at += n; };
  const c1 = dv.getUint32(8), extra = (c1 >>> 20) & 255, opt = (c1 >>> 17) & 7, relayed = (c1 >>> 16) & 1, wantsAck = !!((c1 >>> 9) & 1), id = (c1 >>> 1) & 127;
  if (c1 >>> 28 !== 3) return null;
  const head = 24 + 6 * extra + (relayed ? 6 : 0);
  if (raw.length < head + 12) return null;
  const c2 = dv.getUint32(head), len = (c2 >>> 24) * 8, secure = ((c2 >>> 18) & 7) !== 0, ttl = (c2 >>> 14) & 15, attempt = (c2 >>> 11) & 7, next = (c2 >>> 9) & 1, pad = (c2 >>> 6) & 7;
  if (raw.length !== head + 4 + 2 + len + 2 + 4) return null;
  const mac = (o: number) => hex(raw.subarray(o, o + 6), ":"), text = String.fromCharCode(...raw.subarray(0, 4));
  take("ID", "network", 4, `"${text}"`, "Name of the network. Radios of other networks stop reading here.");
  take("ARIS", "network", 4, hex(raw.subarray(4, 8)), "The word ARIS, shifted by a number that comes from the key. A quick filter, not a lock.");
  take("CTRL", "control", 4, `version 3, ${OPT[opt] ?? opt}, message ${id}${wantsAck ? ", wants an answer" : ""}`, "What kind of chunk this is and which message it belongs to.");
  const origin = mac(at); take("O", "address", 6, origin, "Origin: who wrote it.");
  const dest = mac(at); take("D", "address", 6, dest === "ff:ff:ff:ff:ff:ff" ? "everyone" : dest, "Destination: who it is for.");
  for (let i = 0; i < extra; i++) take(`X${i + 1}`, "address", 6, mac(at), "Another destination.");
  if (relayed) take("R", "address", 6, mac(at), "Relay that says it again.");
  take("CTRL2", "control", 4, `${len} bytes follow, ${secure ? "AES-128-GCM" : "no encryption"}, attempt ${attempt + 1}`, "Length, lock, hops left and attempt.");
  const headOk = crc16(raw.subarray(0, at)) === dv.getUint16(at);
  take("CRCH", "check", 2, headOk ? "correct" : "WRONG", "Finds errors in the header.");
  const data = at;
  if (next) take("NEXT", "address", 6, mac(at), "Only this neighbour passes it on.");
  take("CTR", "counter", 4, dv.getUint32(at).toLocaleString("en-GB"), "Counter. It never repeats, so a recorded order cannot be played again.");
  const n = len - (at - data) - (secure ? 8 : 0) - pad;
  if (n < 0) return null;
  const payload: [number, number] = [at, at + n];
  if (n) take("PAYLOAD", "secret", n, `${n} bytes${secure ? ", encrypted" : ""}`, "The message. With the key, this is the Trino order below.");
  if (secure) take("TAG", "tag", 8, hex(raw.subarray(at, at + 8)), "Signature of all the above. Change one bit and the chunk is thrown away.");
  if (pad) take("PAD", "filler", pad, "zeros", "Fills up to a multiple of 8.");
  const dataOk = crc16(raw.subarray(data, data + len)) === dv.getUint16(at);
  take("CRCD", "check", 2, dataOk ? "correct" : "WRONG", "Finds errors in the data.");
  take("ID", "network", 4, `"${text}"`, "End mark.");
  return { fields, opt, id, ttl, attempt, origin, dest, wantsAck, ok: headOk && dataOk, payload };
}

/** The fields of a Trino ORDER as they lie in the opened message, the two type bytes included. spec/TRINO.md. */
export function orderFields(plain: Uint8Array): Field[] | null {
  if (plain.length < 17 || plain[0] !== 0xff || plain[1] !== 0x10) return null;
  const dv = new DataView(plain.buffer, plain.byteOffset, plain.length), out: Field[] = [];
  let at = 0;
  const take = (name: string, n: number, value: string, what: string, kind: FieldKind = "control") => { if (at + n <= plain.length) out.push({ name, kind, start: at, end: at + n, value, what }); at += n; };
  const u16 = () => dv.getUint16(at), u32 = () => dv.getUint32(at), deg = () => (dv.getInt32(at) / 1e7).toFixed(7) + "°";
  const OPS = ["", "GO", "HOLD", "RETURN", "LAND", "ORBIT", "ROUTE", "LOOK", "SIGNAL"], op = plain[3]!;
  take("type", 2, "0xFF10, ORDER", "Which Trino message it is.", "network");
  take("version", 1, String(plain[at]), "Version of Trino.");
  take("operation", 1, `${op}, ${OPS[op] ?? "unknown"}`, "What to do.");
  take("order id", 4, String(u32()), "One of a kind. A drone obeys it once.", "counter");
  take("issued", 4, `${new Date(u32() * 1000).toISOString().slice(11, 19)} UTC`, "When it was given.", "counter");
  take("valid for", 2, `${u16()} s`, "After that the drone refuses it.", "counter");
  take("addressed to", 1, ["everyone", "one drone", "a group"][plain[at]!] ?? "?", "Who must obey.", "address");
  take("drone", 2, String(u16()), "Its short number.", "address");
  const place = () => { take("latitude", 4, deg(), "Where to go.", "secret"); take("longitude", 4, deg(), "Where to go.", "secret"); };
  if (op === 1 || op === 5) { place(); take("altitude", 2, `${u16()} m`, "Above the take-off point.", "secret"); }
  if (op === 1) take("speed", 2, u16() ? `${u16() / 10} m/s` : "cruise", "0 is its cruise speed.", "secret");
  if (op === 5) { take("radius", 2, `${u16()} m`, "Of the circle.", "secret"); take("turns", 1, plain[at] ? String(plain[at]) : "until told", "0 has no end.", "secret"); }
  if (op === 6) { take("route", 2, String(u16()), "Sent before, point by point.", "secret"); take("laps", 1, plain[at] ? String(plain[at]) : "until told", "0 has no end.", "secret"); }
  if (op === 7) place();
  if (op === 8) { take("signals", 1, String(plain[at]), "Bit 0 light, bit 1 speaker.", "secret"); take("message", 1, String(plain[at]), "Which recording.", "secret"); }
  return out;
}
