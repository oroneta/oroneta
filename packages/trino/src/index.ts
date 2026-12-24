/** Trino v1: Oroneta messages inside ARIS typed messages. Contract: spec/TRINO.md. Payloads exclude the two type bytes. */

/** Experimental ARIS range. A product on sale needs its own block: change it here only. */
export const TRINO_BASE = 0xff10;
export const TYPE = { state: 0x0001, order: TRINO_BASE, reply: TRINO_BASE + 1, alert: TRINO_BASE + 2, route: TRINO_BASE + 3, beacon: TRINO_BASE + 4 } as const;
export const VERSION = 1;
export const MAX_POINTS_PER_PART = 12;
export const MAX_PARTS = 8;
/** Position error of an alert whose distance is not known. */
export const DIRECTION_ONLY = 0xffff;

export const MODES = ["nest", "takeoff", "route", "hold", "observe", "return", "landing", "lost", "fault"] as const;
export const OPS = ["GO", "HOLD", "RETURN", "LAND", "ORBIT", "ROUTE", "LOOK", "SIGNAL"] as const;
export const CLASSES = ["person", "vehicle", "vessel", "fire", "smoke", "intrusion", "object_in_water", "hotspot", "tamper", "interference"] as const;
export const SENSORS = ["camera", "thermal", "camera360", "radio", "other"] as const;
export type TrinoMode = (typeof MODES)[number];
export type TrinoOp = (typeof OPS)[number];
export type TrinoClass = (typeof CLASSES)[number];
export type TrinoSensor = (typeof SENSORS)[number];

export const RESULT = { accepted: 0, done: 1, expired: 2, repeated: 3, outOfBounds: 4, lowBattery: 5, unsupported: 6, noTime: 7, malformed: 8, noRoute: 9 } as const;

export interface State { shortId: number; mode: TrinoMode; battery: number; lat?: number; lon?: number; alt: number; speed: number; direction: number; lastOrder?: number;
  /** Version of the no-fly zones on board. Only said in the nest; missing there: it has none. */ noFly?: number }
export interface OrderHead { id: number; issuedAt: number; ttlS: number; dest: "all" | "one" | "group"; target: number }
export type OrderBody =
  | { op: "GO"; lat: number; lon: number; alt: number; speed: number }
  | { op: "HOLD" | "RETURN" | "LAND" }
  | { op: "ORBIT"; lat: number; lon: number; alt: number; radius: number; turns: number }
  | { op: "ROUTE"; routeId: number; turns: number }
  | { op: "LOOK"; lat: number; lon: number }
  | { op: "SIGNAL"; light: boolean; speaker: boolean; messageId: number };
export type TrinoOrder = OrderHead & OrderBody;
export interface Reply { shortId: number; orderId: number; result: number; data: number }
export interface Alert { shortId: number; id: number; class: TrinoClass; confidence: number; lat: number; lon: number; time: number; sensor: TrinoSensor; /** Metres, or DIRECTION_ONLY: the place is just a point on the line of sight. */ errorM: number }
export interface RoutePoint { lat: number; lon: number; alt: number; holdS: number }
export interface RoutePart { routeId: number; part: number; parts: number; points: RoutePoint[] }

/** Every Centinela says this every 10 s. A drone that hears none for 30 s has lost its link. */
export interface Beacon { time: number; internet: boolean }

/** `result` is the reply code a receiver owes; `head` is present when the order was long enough to know who sent what. */
export class TrinoError extends Error {
  result: number;
  head: OrderHead | undefined;
  constructor(message: string, result: number = RESULT.malformed, head?: OrderHead) { super(message); this.name = "TrinoError"; this.result = result; this.head = head; }
}

const HEAD = 15;
const ARGS: Record<TrinoOp, number> = { GO: 12, HOLD: 0, RETURN: 0, LAND: 0, ORBIT: 13, ROUTE: 3, LOOK: 8, SIGNAL: 2 };
const DESTS = ["all", "one", "group"] as const;
const E7 = 1e7;

const view = (b: Uint8Array) => new DataView(b.buffer, b.byteOffset, b.byteLength);
function int(value: number, min: number, max: number, what: string): number {
  const v = Math.round(value);
  if (!Number.isFinite(v) || v < min || v > max) throw new TrinoError(`${what} out of range: ${value}`);
  return v;
}
const putPos = (v: DataView, at: number, lat: number, lon: number) => { v.setInt32(at, int(lat * E7, -9e8, 9e8, "latitude")); v.setInt32(at + 4, int(lon * E7, -18e8, 18e8, "longitude")); };
function getPos(v: DataView, at: number, head?: OrderHead): { lat: number; lon: number } {
  const lat = v.getInt32(at), lon = v.getInt32(at + 4);
  if (Math.abs(lat) > 9e8 || Math.abs(lon) > 18e8) throw new TrinoError("impossible position", RESULT.malformed, head);
  return { lat: lat / E7, lon: lon / E7 };
}

export const toHex = (b: Uint8Array): string => Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
export function fromHex(s: string): Uint8Array {
  if (s.length % 2 || !/^[0-9a-f]*$/i.test(s)) throw new TrinoError("bad hexadecimal");
  return Uint8Array.from({ length: s.length / 2 }, (_, i) => parseInt(s.slice(2 * i, 2 * i + 2), 16));
}

/* ---- State: ARIS Data ---- */

function minimal(value: number): number[] {
  let n = 1;
  while (n < 6 && (value < -(2 ** (8 * n - 1)) || value > 2 ** (8 * n - 1) - 1)) n++;
  return sized(value, n);
}
function sized(value: number, n: number): number[] {
  let big = BigInt.asUintN(8 * n, BigInt(value));
  const out: number[] = [];
  for (let i = 0; i < n; i++) { out.unshift(Number(big & 0xffn)); big >>= 8n; }
  return out;
}
const Q = { battery: 4, speed: 15, direction: 16, position: 48, altitude: 49, mode: 192, shortId: 193, lastOrder: 194, noFly: 195 } as const;

export function encodeState(s: State): Uint8Array {
  const out: number[] = [];
  const put = (code: number, bytes: number[]) => out.push(code, (bytes.length - 1) << 5, ...bytes);
  if (s.lat !== undefined && s.lon !== undefined)
    put(Q.position, [...sized(int(s.lat * E7, -9e8, 9e8, "latitude"), 4), ...sized(int(s.lon * E7, -18e8, 18e8, "longitude"), 4)]);
  put(Q.altitude, minimal(int(s.alt * 100, -2e9, 2e9, "altitude")));
  put(Q.speed, minimal(int(s.speed * 100, 0, 2e9, "speed")));
  put(Q.direction, minimal(int(s.direction * 10, 0, 3600, "direction") % 3600));
  put(Q.battery, minimal(int(s.battery, 0, 100, "battery")));
  put(Q.mode, [MODES.indexOf(s.mode)]);
  put(Q.shortId, minimal(int(s.shortId, 1, 65534, "short id")));
  if (s.lastOrder !== undefined) put(Q.lastOrder, sized(int(s.lastOrder, 0, 0xffffffff, "order"), 4));
  if (s.noFly !== undefined) put(Q.noFly, minimal(int(s.noFly, 1, 65535, "no-fly version")));
  return Uint8Array.from(out);
}

export function decodeState(b: Uint8Array): State {
  const v = view(b);
  const got = new Map<number, number>();
  let pos: { lat: number; lon: number } | undefined;
  for (let i = 0; i < b.length;) {
    if (i + 2 > b.length) throw new TrinoError("truncated state");
    const code = b[i]!, meta = b[i + 1]!, n = (meta >> 5) + 1, channel = meta & 31;
    i += 2;
    if (i + n > b.length) throw new TrinoError("truncated state");
    if (channel === 0) {
      if (code === Q.position) { if (n !== 8) throw new TrinoError("position of the wrong size"); pos = getPos(v, i); }
      else {
        let x = 0n;
        for (let k = 0; k < n; k++) x = (x << 8n) | BigInt(b[i + k]!);
        got.set(code, Number(code === Q.lastOrder ? BigInt.asUintN(32, x) : BigInt.asIntN(8 * n, x)));
      }
    }
    i += n;
  }
  const shortId = got.get(Q.shortId), mode = got.get(Q.mode), battery = got.get(Q.battery);
  if (shortId === undefined || shortId < 1 || shortId > 65534) throw new TrinoError("short_id is missing");
  const name = MODES[mode ?? -1];
  if (!name) throw new TrinoError("unknown mode");
  if (battery === undefined || battery < 0 || battery > 100) throw new TrinoError("battery is missing");
  const lastOrder = got.get(Q.lastOrder), noFly = got.get(Q.noFly);
  if (noFly !== undefined && (noFly < 1 || noFly > 65535)) throw new TrinoError("impossible no-fly version");
  return {
    shortId, mode: name, battery, alt: (got.get(Q.altitude) ?? 0) / 100, speed: (got.get(Q.speed) ?? 0) / 100, direction: (got.get(Q.direction) ?? 0) / 10,
    ...(pos ?? {}), ...(lastOrder === undefined ? {} : { lastOrder }), ...(noFly === undefined ? {} : { noFly }),
  };
}

/* ---- Order ---- */

export function encodeOrder(o: TrinoOrder): Uint8Array {
  const b = new Uint8Array(HEAD + ARGS[o.op]), v = view(b);
  b[0] = VERSION;
  b[1] = OPS.indexOf(o.op) + 1;
  v.setUint32(2, int(o.id, 0, 0xffffffff, "order id"));
  v.setUint32(6, int(o.issuedAt, 0, 0xffffffff, "time"));
  v.setUint16(10, int(o.ttlS, 1, 3600, "validity"));
  b[12] = DESTS.indexOf(o.dest);
  v.setUint16(13, o.dest === "all" ? 0 : int(o.target, 1, 65534, "target"));
  const a = HEAD;
  switch (o.op) {
    case "GO": putPos(v, a, o.lat, o.lon); v.setUint16(a + 8, int(o.alt, 0, 65535, "altitude")); v.setUint16(a + 10, int(o.speed * 10, 0, 65535, "speed")); break;
    case "ORBIT": putPos(v, a, o.lat, o.lon); v.setUint16(a + 8, int(o.alt, 0, 65535, "altitude")); v.setUint16(a + 10, int(o.radius, 0, 65535, "radius")); b[a + 12] = int(o.turns, 0, 255, "turns"); break;
    case "ROUTE": v.setUint16(a, int(o.routeId, 0, 65535, "route")); b[a + 2] = int(o.turns, 0, 255, "turns"); break;
    case "LOOK": putPos(v, a, o.lat, o.lon); break;
    case "SIGNAL": b[a] = (o.light ? 1 : 0) | (o.speaker ? 2 : 0); b[a + 1] = int(o.messageId, 0, 255, "message"); break;
  }
  return b;
}

/** Throws TrinoError. With head undefined the receiver stays silent. */
export function decodeOrder(b: Uint8Array): TrinoOrder {
  if (b.length < 1 || b[0] !== VERSION) throw new TrinoError("unknown version");
  if (b.length < HEAD) throw new TrinoError("truncated order");
  const v = view(b);
  const dest = DESTS[b[12]!];
  if (!dest) throw new TrinoError("unknown target kind");
  const head: OrderHead = { id: v.getUint32(2), issuedAt: v.getUint32(6), ttlS: v.getUint16(10), dest, target: v.getUint16(13) };
  const op = OPS[b[1]! - 1];
  if (!op) throw new TrinoError("unknown operation", RESULT.unsupported, head);
  if (head.ttlS < 1 || head.ttlS > 3600) throw new TrinoError("validity outside 1-3600", RESULT.malformed, head);
  if (b.length !== HEAD + ARGS[op]) throw new TrinoError("arguments of the wrong size", RESULT.malformed, head);
  const a = HEAD;
  switch (op) {
    case "GO": return { ...head, op, ...getPos(v, a, head), alt: v.getUint16(a + 8), speed: v.getUint16(a + 10) / 10 };
    case "ORBIT": return { ...head, op, ...getPos(v, a, head), alt: v.getUint16(a + 8), radius: v.getUint16(a + 10), turns: b[a + 12]! };
    case "ROUTE": return { ...head, op, routeId: v.getUint16(a), turns: b[a + 2]! };
    case "LOOK": return { ...head, op, ...getPos(v, a, head) };
    case "SIGNAL": return { ...head, op, light: (b[a]! & 1) > 0, speaker: (b[a]! & 2) > 0, messageId: b[a + 1]! };
    default: return { ...head, op };
  }
}

/* ---- Reply, alert, route ---- */

export function encodeReply(r: Reply): Uint8Array {
  const b = new Uint8Array(9), v = view(b);
  b[0] = VERSION;
  v.setUint16(1, int(r.shortId, 1, 65534, "short id"));
  v.setUint32(3, int(r.orderId, 0, 0xffffffff, "order id"));
  b[7] = int(r.result, 0, 9, "result");
  b[8] = int(r.data, 0, 255, "data");
  return b;
}
function exact(b: Uint8Array, n: number): DataView {
  if (b.length !== n) throw new TrinoError("wrong size");
  if (b[0] !== VERSION) throw new TrinoError("unknown version");
  return view(b);
}
export function decodeReply(b: Uint8Array): Reply {
  const v = exact(b, 9);
  if (b[7]! > 9) throw new TrinoError("unknown result");
  return { shortId: v.getUint16(1), orderId: v.getUint32(3), result: b[7]!, data: b[8]! };
}

export function encodeAlert(x: Alert): Uint8Array {
  const b = new Uint8Array(24), v = view(b);
  b[0] = VERSION;
  v.setUint16(1, int(x.shortId, 1, 65534, "short id"));
  v.setUint32(3, int(x.id, 0, 0xffffffff, "alert id"));
  b[7] = CLASSES.indexOf(x.class) + 1;
  b[8] = int(x.confidence, 0, 100, "confidence");
  putPos(v, 9, x.lat, x.lon);
  v.setUint32(17, int(x.time, 0, 0xffffffff, "time"));
  b[21] = SENSORS.indexOf(x.sensor);
  v.setUint16(22, int(x.errorM, 0, DIRECTION_ONLY, "position error"));
  return b;
}
export function decodeAlert(b: Uint8Array): Alert {
  const v = exact(b, 24);
  const cls = CLASSES[b[7]! - 1], sensor = SENSORS[b[21]!];
  if (!cls) throw new TrinoError("unknown class");
  if (!sensor) throw new TrinoError("unknown sensor");
  if (b[8]! > 100) throw new TrinoError("confidence over 100");
  return { shortId: v.getUint16(1), id: v.getUint32(3), class: cls, confidence: b[8]!, ...getPos(v, 9), time: v.getUint32(17), sensor, errorM: v.getUint16(22) };
}

export function encodeBeacon(x: Beacon): Uint8Array {
  const b = new Uint8Array(6);
  b[0] = VERSION;
  view(b).setUint32(1, int(x.time, 0, 0xffffffff, "time"));
  b[5] = x.internet ? 1 : 0;
  return b;
}
export function decodeBeacon(b: Uint8Array): Beacon { const v = exact(b, 6); return { time: v.getUint32(1), internet: (b[5]! & 1) > 0 }; }

export function encodeRoutePart(r: RoutePart): Uint8Array {
  int(r.points.length, 1, MAX_POINTS_PER_PART, "number of points");
  int(r.parts, 1, MAX_PARTS, "parts");
  int(r.part, 0, r.parts - 1, "part");
  const b = new Uint8Array(6 + 11 * r.points.length), v = view(b);
  b[0] = VERSION;
  v.setUint16(1, int(r.routeId, 0, 65535, "route"));
  b[3] = r.part; b[4] = r.parts; b[5] = r.points.length;
  r.points.forEach((p, i) => {
    const at = 6 + 11 * i;
    putPos(v, at, p.lat, p.lon);
    v.setUint16(at + 8, int(p.alt, 0, 65535, "altitude"));
    b[at + 10] = int(p.holdS, 0, 255, "wait");
  });
  return b;
}
export function encodeRoute(routeId: number, points: RoutePoint[]): Uint8Array[] {
  const parts = Math.ceil(points.length / MAX_POINTS_PER_PART);
  int(parts, 1, MAX_PARTS, "parts");
  return Array.from({ length: parts }, (_, part) =>
    encodeRoutePart({ routeId, part, parts, points: points.slice(part * MAX_POINTS_PER_PART, (part + 1) * MAX_POINTS_PER_PART) }));
}
export function decodeRoutePart(b: Uint8Array): RoutePart {
  if (b.length < 6 || b[0] !== VERSION) throw new TrinoError("truncated route");
  const v = view(b), part = b[3]!, parts = b[4]!, n = b[5]!;
  if (n < 1 || n > MAX_POINTS_PER_PART) throw new TrinoError("wrong number of points");
  if (parts < 1 || parts > MAX_PARTS || part >= parts) throw new TrinoError("wrong part");
  if (b.length !== 6 + 11 * n) throw new TrinoError("truncated route");
  return {
    routeId: v.getUint16(1), part, parts,
    points: Array.from({ length: n }, (_, i) => ({ ...getPos(v, 6 + 11 * i), alt: v.getUint16(6 + 11 * i + 8), holdS: b[6 + 11 * i + 10]! })),
  };
}
