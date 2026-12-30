/** Trino v1: Oroneta messages inside ARIS typed messages. Contract: spec/TRINO.md. Payloads exclude the two type bytes. */

/** Experimental ARIS range. A product on sale needs its own block: change it here only. */
export const TRINO_BASE = 0xff10;
export const TYPE = { state: 0x0001, order: TRINO_BASE, reply: TRINO_BASE + 1, alert: TRINO_BASE + 2, route: TRINO_BASE + 3, beacon: TRINO_BASE + 4, /** The reserved way home: spec/HOME.md */ home: TRINO_BASE + 5 } as const;
export const VERSION = 1;
export const MAX_POINTS_PER_PART = 12;
export const MAX_PARTS = 8;
export const NODES_PER_PART = 22;
export const MAX_NODES = MAX_PARTS * NODES_PER_PART;
/** `next` of the node that is the landing place. */
export const NEST = 255;
/** `loop` of a flight that is done once. */
export const NO_LOOP = 255;
/** Position error of an alert whose distance is not known. */
export const DIRECTION_ONLY = 0xffff;

export const MODES = ["nest", "takeoff", "route", "hold", "observe", "return", "landing", "lost", "fault"] as const;
export const OPS = ["GO", "HOLD", "RETURN", "LAND", "ORBIT", "ROUTE", "LOOK", "SIGNAL"] as const;
export const CLASSES = ["person", "vehicle", "vessel", "fire", "smoke", "intrusion", "object_in_water", "hotspot", "tamper", "interference"] as const;
export const SENSORS = ["camera", "thermal", "camera360", "radio", "other"] as const;
export const EYES = ["blind", "ok", "slow", "off"] as const;
/** The charge board, by its number on the air. off: not on the feet. opened: Ave opened the switch. battery, feet: something is wrong with them. cutoff: the board cut the current. */
export const CHARGES = { off: 0, waiting: 1, charging: 2, full: 3, opened: 4, cold: 11, hot: 12, battery: 13, feet: 14, cutoff: 15 } as const;
export type TrinoCharge = keyof typeof CHARGES;
export type TrinoEyes = (typeof EYES)[number];
export type TrinoMode = (typeof MODES)[number];
export type TrinoOp = (typeof OPS)[number];
export type TrinoClass = (typeof CLASSES)[number];
export type TrinoSensor = (typeof SENSORS)[number];

export const RESULT = { accepted: 0, done: 1, expired: 2, repeated: 3, outOfBounds: 4, lowBattery: 5, unsupported: 6, noTime: 7, malformed: 8, noRoute: 9 } as const;

export interface State { shortId: number; mode: TrinoMode; battery: number; lat?: number; lon?: number; alt: number; speed: number; direction: number; lastOrder?: number;
  /** Version of the no-fly zones on board. Only said in the nest; missing there: it has none. */ noFly?: number;
  /** What its camera program says. blind: it does not see. slow: it sees, but slower, because it is hot. off: not looking, starting or waiting. Missing: no camera program, or an older Ave. */ eyes?: TrinoEyes;
  /** Only in the nest and only with a charge board. */ charge?: TrinoCharge; /** Part of the full current that the battery accepts, percent. */ chargePct?: number;
  /** Low 16 bits of the Unix second when it was made. A full backbone can keep a state for minutes. Absent: the drone has no clock. */ time?: number;
  /** A person flies it with a hand controller. It refuses every order until they give it back. */ pilot?: true;
  /** Only in the nest: how far from the middle it stands, in mm, by its own landing sensor. The shell of a Nest on a post closes only with it. Absent: not known. */ offMm?: number }
export interface OrderHead { id: number; issuedAt: number; ttlS: number; dest: "all" | "one" | "group"; target: number }
/** GO, ORBIT and ROUTE: `wayId` names the HOME that goes with the order. Without it the message is that of Trino v1 before HOME. */
export type OrderBody =
  | { op: "GO"; lat: number; lon: number; alt: number; speed: number; wayId?: number }
  | { op: "HOLD" | "RETURN" | "LAND" }
  | { op: "ORBIT"; lat: number; lon: number; alt: number; radius: number; turns: number; wayId?: number }
  | { op: "ROUTE"; routeId: number; turns: number; wayId?: number }
  | { op: "LOOK"; lat: number; lon: number }
  | { op: "SIGNAL"; light: boolean; speaker: boolean; messageId: number };
export type TrinoOrder = OrderHead & OrderBody;
export interface Reply { shortId: number; orderId: number; result: number; data: number }
export interface Alert { shortId: number; id: number; class: TrinoClass; confidence: number; lat: number; lon: number; time: number; sensor: TrinoSensor; /** Metres, or DIRECTION_ONLY: the place is just a point on the line of sight. */ errorM: number }
export interface RoutePoint { lat: number; lon: number; alt: number; holdS: number }
export interface RoutePart { routeId: number; part: number; parts: number; points: RoutePoint[] }

/** A place, and which node follows on the way home (or NEST). */
export interface HomeNode { lat: number; lon: number; next: number }
/** The ways home of a flight. The first `corners` nodes are the flight in order; the rest, the turns of the ways home. `loop`: the corner where what repeats begins, or NO_LOOP. */
export interface HomeWay { corners: number; loop: number; nodes: HomeNode[] }
export interface HomePart { shortId: number; wayId: number; crc: number; part: number; parts: number; corners: number; loop: number; lat: number; lon: number; nodes: HomeNode[] }

/** Every Centinela says this every 10 s, and on the backbone every 20 s. A drone that hears none for 30 s has lost its link. deaf: this Centinela has heard no state on the flock layer for 30 s. */
export interface Beacon { time: number; internet: boolean; deaf?: boolean }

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
const Q = { battery: 4, speed: 15, direction: 16, position: 48, altitude: 49, mode: 192, shortId: 193, lastOrder: 194, noFly: 195, eyes: 196, charge: 197, chargePct: 198, time: 199, pilot: 200, off: 201 } as const;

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
  if (s.eyes !== undefined) put(Q.eyes, [EYES.indexOf(s.eyes)]);
  if (s.charge !== undefined) put(Q.charge, [CHARGES[s.charge]]);
  if (s.chargePct !== undefined) put(Q.chargePct, minimal(int(s.chargePct, 0, 100, "charge")));
  if (s.time !== undefined) put(Q.time, sized(int(s.time, 0, 65535, "time"), 2));
  if (s.pilot) put(Q.pilot, [1]);
  if (s.offMm !== undefined) put(Q.off, minimal(int(s.offMm, 0, 1000, "distance from the middle")));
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
        if (code === Q.time && n !== 2) throw new TrinoError("time of the wrong size");
        let x = 0n;
        for (let k = 0; k < n; k++) x = (x << 8n) | BigInt(b[i + k]!);
        if (code === Q.pilot && (n !== 1 || x !== 1n)) throw new TrinoError("pilot can only be 1");
        got.set(code, Number(code === Q.lastOrder || code === Q.time ? BigInt.asUintN(32, x) : BigInt.asIntN(8 * n, x)));
      }
    }
    i += n;
  }
  const shortId = got.get(Q.shortId), mode = got.get(Q.mode), battery = got.get(Q.battery);
  if (shortId === undefined || shortId < 1 || shortId > 65534) throw new TrinoError("short_id is missing");
  const name = MODES[mode ?? -1];
  if (!name) throw new TrinoError("unknown mode");
  if (battery === undefined || battery < 0 || battery > 100) throw new TrinoError("battery is missing");
  const lastOrder = got.get(Q.lastOrder), noFly = got.get(Q.noFly), eyes = got.get(Q.eyes), chargePct = got.get(Q.chargePct), power = got.get(Q.charge), time = got.get(Q.time), offMm = got.get(Q.off);
  const charge = power === undefined ? undefined : (Object.keys(CHARGES) as TrinoCharge[]).find((k) => CHARGES[k] === power);
  if (noFly !== undefined && (noFly < 1 || noFly > 65535)) throw new TrinoError("impossible no-fly version");
  if (eyes !== undefined && !EYES[eyes]) throw new TrinoError("impossible eyes");
  if (power !== undefined && !charge) throw new TrinoError("impossible charge");
  if (chargePct !== undefined && (chargePct < 0 || chargePct > 100)) throw new TrinoError("impossible charge percent");
  if (offMm !== undefined && (offMm < 0 || offMm > 1000)) throw new TrinoError("impossible distance from the middle");
  return {
    ...(offMm === undefined ? {} : { offMm }), shortId, mode: name, battery, alt: (got.get(Q.altitude) ?? 0) / 100, speed: (got.get(Q.speed) ?? 0) / 100, direction: (got.get(Q.direction) ?? 0) / 10,
    ...(time === undefined ? {} : { time }), ...(got.has(Q.pilot) ? { pilot: true as const } : {}), ...(pos ?? {}), ...(lastOrder === undefined ? {} : { lastOrder }), ...(noFly === undefined ? {} : { noFly }), ...(eyes === undefined ? {} : { eyes: EYES[eyes]! }), ...(charge ? { charge } : {}), ...(chargePct === undefined ? {} : { chargePct }),
  };
}

/* ---- Order ---- */

export function encodeOrder(o: TrinoOrder): Uint8Array {
  const wayId = "wayId" in o ? o.wayId : undefined, b = new Uint8Array(HEAD + ARGS[o.op] + (wayId === undefined ? 0 : 2)), v = view(b);
  if (wayId !== undefined) v.setUint16(b.length - 2, int(wayId, 1, 65535, "way id"));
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
  const flies = op === "GO" || op === "ORBIT" || op === "ROUTE", withWay = flies && b.length === HEAD + ARGS[op] + 2, wayId = withWay ? v.getUint16(b.length - 2) : undefined;
  if ((b.length !== HEAD + ARGS[op] && !withWay) || wayId === 0) throw new TrinoError("arguments of the wrong size", RESULT.malformed, head);
  const a = HEAD, way = wayId === undefined ? {} : { wayId };
  switch (op) {
    case "GO": return { ...head, op, ...getPos(v, a, head), alt: v.getUint16(a + 8), speed: v.getUint16(a + 10) / 10, ...way };
    case "ORBIT": return { ...head, op, ...getPos(v, a, head), alt: v.getUint16(a + 8), radius: v.getUint16(a + 10), turns: b[a + 12]!, ...way };
    case "ROUTE": return { ...head, op, routeId: v.getUint16(a), turns: b[a + 2]!, ...way };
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
  b[5] = (x.internet ? 1 : 0) | (x.deaf ? 2 : 0);
  return b;
}
export function decodeBeacon(b: Uint8Array): Beacon { const v = exact(b, 6); return { time: v.getUint32(1), internet: (b[5]! & 1) > 0, deaf: (b[5]! & 2) > 0 }; }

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

/* ---- HOME ---- */

const HOME_HEAD = 20;
/** CRC-16/CCITT-FALSE. */
export function crc16(b: Uint8Array, crc = 0xffff): number {
  for (const x of b) { crc ^= x << 8; for (let i = 0; i < 8; i++) crc = (crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1) & 0xffff; }
  return crc;
}
const e7 = (deg: number): number => Math.round(deg * E7);
const homeHead = (corners: number, loop: number, lat: number, lon: number): Uint8Array => { const b = new Uint8Array(10), v = view(b); b[0] = corners; b[1] = loop; putPos(v, 2, lat, lon); return b; };
function homeNodes(nodes: HomeNode[], lat: number, lon: number): Uint8Array {
  const b = new Uint8Array(7 * nodes.length);
  nodes.forEach((n, i) => {
    const put = (at: number, d: number) => { const x = int(d, -0x800000, 0x7fffff, "distance to the base"); b[at] = (x >> 16) & 255; b[at + 1] = (x >> 8) & 255; b[at + 2] = x & 255; };
    put(7 * i, e7(n.lat) - e7(lat)); put(7 * i + 3, e7(n.lon) - e7(lon)); b[7 * i + 6] = int(n.next, 0, 255, "next node");
  });
  return b;
}
/** CRC of a whole way, in order to know that parts of two ways were not mixed. */
export const homeCrc = (w: HomeWay, lat: number, lon: number): number => crc16(homeNodes(w.nodes, lat, lon), crc16(homeHead(w.corners, w.loop, lat, lon)));
/** The parts of a way home, ready to send. Throws if it does not make sense: a way that never ends in the nest must not leave the server. */
export function encodeHome(shortId: number, wayId: number, w: HomeWay): Uint8Array[] {
  int(w.nodes.length, 2, MAX_NODES, "nodes"); int(w.corners, 2, w.nodes.length, "corners");
  if (w.loop !== NO_LOOP) int(w.loop, 0, w.corners - 2, "corner where it repeats");
  if (!endsInNest(w.nodes)) throw new TrinoError("a way home that never ends");
  const { lat, lon } = w.nodes[0]!, crc = homeCrc(w, lat, lon), parts = Math.ceil(w.nodes.length / NODES_PER_PART);
  return Array.from({ length: parts }, (_, part) => {
    const nodes = w.nodes.slice(part * NODES_PER_PART, (part + 1) * NODES_PER_PART), b = new Uint8Array(HOME_HEAD + 7 * nodes.length), v = view(b);
    b[0] = VERSION; v.setUint16(1, int(shortId, 1, 65534, "short id")); v.setUint16(3, int(wayId, 1, 65535, "way id")); v.setUint16(5, crc);
    b[7] = part; b[8] = parts; b[9] = w.corners; b[10] = w.loop; b[11] = nodes.length;
    putPos(v, 12, lat, lon); b.set(homeNodes(nodes, lat, lon), HOME_HEAD);
    return b;
  });
}
/** Every node leads to the landing place, without going round. */
export function endsInNest(nodes: { next: number }[]): boolean {
  return nodes.every((n) => { let next = n.next; for (let steps = 0; next !== NEST; steps++) { const to = nodes[next]; if (!to || steps >= nodes.length) return false; next = to.next; } return true; });
}
/** One part. Only with all of them can be known if every way ends in the nest. */
export function decodeHomePart(b: Uint8Array): HomePart {
  if (b.length < 1 || b[0] !== VERSION) throw new TrinoError("unknown version");
  if (b.length < HOME_HEAD) throw new TrinoError("truncated way home");
  const v = view(b), shortId = v.getUint16(1), wayId = v.getUint16(3), part = b[7]!, parts = b[8]!, corners = b[9]!, loop = b[10]!, n = b[11]!, most = parts * NODES_PER_PART;
  if (shortId < 1 || shortId > 65534 || !wayId || !parts || parts > MAX_PARTS || part >= parts || !n || n > NODES_PER_PART || b.length !== HOME_HEAD + 7 * n || (part + 1 < parts && n !== NODES_PER_PART) || corners < 2 || corners > most || (loop !== NO_LOOP && loop + 1 >= corners)) throw new TrinoError("impossible way home");
  const { lat, lon } = getPos(v, 12), i24 = (at: number) => ((b[at]! << 24) | (b[at + 1]! << 16) | (b[at + 2]! << 8)) >> 8;
  const nodes = Array.from({ length: n }, (_, i): HomeNode => {
    const at = HOME_HEAD + 7 * i, y = v.getInt32(12) + i24(at), x = v.getInt32(16) + i24(at + 3), next = b[at + 6]!;
    if (Math.abs(y) > 9e8 || Math.abs(x) > 18e8 || (next !== NEST && next >= most)) throw new TrinoError("impossible node");
    return { lat: y / E7, lon: x / E7, next };
  });
  return { shortId, wayId, crc: v.getUint16(5), part, parts, corners, loop, lat, lon, nodes };
}
