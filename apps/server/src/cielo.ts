/** Cielo, the simulator: the port, the weather, the drones, the Centinelas and what goes wrong. The server sees it only through `Field`. */
import { SimShells } from "./shells.ts";
import type { RadioStats, SimEvent, Vessel } from "@oroneta/contract";
import { TYPE, decodeBeacon, decodeState, encodeAlert, encodeBeacon, encodeOrder, type OrderBody, type State, type TrinoClass, type TrinoSensor } from "@oroneta/trino";
import type { AirspaceBook } from "./airspace.ts";
import { SimDrone } from "./ave.ts";
import type { Field, FieldEvents, Layer, Standing, Tx, Uplink } from "./field.ts";
import { bearing, dist, inside, lerp, type P } from "./geo.ts";
import { TOWER, snrAt, type Delivered, type Radio, type RadioNode } from "./radio.ts";
import { Rng } from "./rng.ts";
import type { SentinelSpec, World } from "./site.ts";

const CAMERA_RANGE_M = 420;
const SITE_NET_MS = 5;
/** Two reports of the same thing from the same eye are at least this far apart. */
const REPEAT_MS = 40_000;
const BEACON_MS = 10_000;
const JAM_RADIUS_M = 140;
const BEACON_FAR_MS = 20_000;
/** A Centinela that hears no state on the flock layer for this long says so in its beacon. */
const DEAF_MS = 30_000;
/** The models that say again what others say. A Mini has its second radio for itself. */
const REPEATS = new Set(["QN100", "QN210"]);
/** A drone that relays says again the states of the others at most this often in all, and each of them once in 15 s: the backbone may be used 10 % of the time. */
const ECHO_MS = 3000, ECHO_EACH_MS = 15_000, ECHO_NEST_MS = 40_000;
/** Whoever says the states of others again: when the next turn is, when each one had its last, and the newest state of each that waits. */
/** Alone for this long, the Centinelas send drones by themselves: as in firmware/centinela. By then every shell is open. */
const EDGE_MS = 30_000;
interface Echo { echoAt: number; echoed: Map<number, number>; waiting: Map<number, { at: number; nest: boolean; bytes: Uint8Array }> }
/** Takes note of a state, and if there is a turn gives the one to say now: those in flight first, and of them who has waited longest. If it went to whoever speaks first, one could be left out for more than a minute. */
function nextEcho(e: Echo, bytes: Uint8Array, now: number): Uint8Array | null {
  const s = decodeState(bytes);
  e.waiting.set(s.shortId, { at: now, nest: s.mode === "nest", bytes });
  if (now < e.echoAt) return null;
  let best: { id: number; nest: boolean; last: number; bytes: Uint8Array } | null = null;
  for (const [id, w] of e.waiting) {
    const last = e.echoed.get(id) ?? 0;
    if (now - w.at > 10_000) { e.waiting.delete(id); continue; }
    if (now - last < (w.nest ? ECHO_NEST_MS : ECHO_EACH_MS)) continue;
    if (!best || (best.nest && !w.nest) || (best.nest === w.nest && last < best.last)) best = { id, nest: w.nest, last, bytes: w.bytes };
  }
  if (!best) return null;
  e.waiting.delete(best.id); e.echoed.set(best.id, now); e.echoAt = now + ECHO_MS;
  return best.bytes;
}

type Kind = "person" | "fire" | "vessel_dark" | "man" | "jammer" | "van" | "broken_tower";
/** How each sensor names each thing, and how sure it is at best. */
const LOOKS: Record<Kind, Partial<Record<TrinoSensor, [TrinoClass, number]>>> = {
  person: { camera360: ["person", 58], camera: ["person", 74], thermal: ["person", 91] },
  fire: { camera360: ["smoke", 55], camera: ["smoke", 72], thermal: ["fire", 94] },
  vessel_dark: { camera360: ["vessel", 60], camera: ["vessel", 82], thermal: ["vessel", 88] },
  man: { camera360: ["object_in_water", 48], camera: ["object_in_water", 63], thermal: ["person", 90] },
  jammer: { radio: ["interference", 80] },
  van: { camera: ["vehicle", 84], thermal: ["vehicle", 78], camera360: ["vehicle", 70] },
  broken_tower: { radio: ["tamper", 55], camera: ["tamper", 81], thermal: ["tamper", 60], camera360: ["tamper", 62] },
};
interface Thing { id: number; kind: Kind; at: P; track: P[]; speed: number; since: number; until: number }
interface Tower extends SentinelSpec, Echo { xy: P; online: boolean; internet: boolean; buffer: Uplink[]; heardAt: Map<number, { at: number; state: State }>; beaconAt: number; farAt: number; /** The last state on the flock layer, straight from a drone. */ flockAt: number; /** Orders said again on the flock layer: how many times. */ said: Map<number, number> }
interface Relay extends Echo { said: Set<number>; beaconAt: number }
interface Boat { v: Vessel; at: P; track: P[]; i: number; speed: number }

export interface CieloOptions { seed: number; now: number }

export class Cielo implements Field {
  readonly kind = "sim" as const;
  events: FieldEvents = { uplink() {}, txDone() {}, sentinel() {}, hops() {} };
  readonly drones: SimDrone[];
  readonly towers: Tower[];
  readonly things: Thing[] = [];
  /** The shells of the nests on a post. */ readonly shells: SimShells;
  /** Since when no Centinela reaches the server. */ private aloneAt = 0;
  now: number;
  private readonly world: World; private readonly radioEngine: Radio; private readonly rng: Rng;
  private readonly boats: Boat[];
  private readonly later: { at: number; run: () => void }[] = [];
  private readonly told = new Map<string, number>();
  private readonly on = new Map<SimEvent, number>();
  private standingList: Standing[] = [];
  private nextStanding = 0;
  private alertId: number;
  private edgeOrder: number;
  private thingId = 0;
  private detour = 0;
  private readonly detours = new Map<string, () => void>();
  private wind: P = { x: 3, y: 1.5 }; private windBase = 4; private windAim = 4; private windDir = 1.1;
  private senseAt = 0;
  private readonly relays = new Map<string, Relay>();

  constructor(world: World, book: AirspaceBook, radio: Radio, o: CieloOptions) {
    this.world = world; this.radioEngine = radio; this.now = o.now; this.rng = new Rng(o.seed);
    this.alertId = this.edgeOrder = Math.floor(o.now / 1000) >>> 0;
    this.drones = world.drones.map((d) => new SimDrone(world, book, d, new Rng(o.seed * 1000 + d.shortId), o.now));
    this.shells = new SimShells(world, o.now);
    for (const d of this.drones) d.lights = () => (this.shells.of(d.spec.nest, d.spec.bay) ?? "open") === "open";
    this.towers = world.sentinels.map((s) => ({ ...s, online: true, internet: true, buffer: [], heardAt: new Map(), beaconAt: o.now + this.rng.range(0, BEACON_MS), farAt: o.now + this.rng.range(0, BEACON_FAR_MS), flockAt: o.now, said: new Map(), echoAt: 0, echoed: new Map(), waiting: new Map() }));
    this.boats = world.file.vessels.map(({ track, speedMs, ...v }) => ({ v: { ...v }, at: world.frame.toXY(v.pos), track: (track ?? []).map(world.frame.toXY), i: 0, speed: speedMs ?? 0 }));
    radio.events = { delivered: (d) => this.delivered(d), done: (r) => { if (r.tag.startsWith("s:")) this.toServer(r.from, () => this.events.txDone(r.tag.slice(2), r.ok)); else { if (r.ok) this.heard(r.from, r.layer); if (!r.ok) this.detours.get(r.tag)?.(); this.detours.delete(r.tag); } }, hops: (h) => this.events.hops(h) };
  }
  async start(): Promise<void> {
    const nodes: RadioNode[] = [
      ...this.towers.map((t): RadioNode => ({ id: t.id, x: t.xy.x, y: t.xy.y, role: "centinela", layers: ["bandada", "troncal"] })),
      ...this.drones.map((d): RadioNode => ({ id: d.nodeId, x: d.at.x, y: d.at.y, role: "drone", layers: d.model.radios === 2 ? ["bandada", "troncal"] : ["bandada"] })),
    ];
    await this.radioEngine.start(nodes, this.now);
  }

  /* ---- Field ---- */

  tx(t: Tx): boolean {
    const tower = this.towers.find((s) => s.id === t.sentinel);
    if (!tower?.online || !tower.internet) return false;
    this.after(SITE_NET_MS, () => this.radioEngine.send({ from: tower.id, to: t.to ? `D${t.to}` : "*", type: t.type, bytes: t.bytes, tag: `s:${t.tag}`, layer: t.layer, reliable: t.reliable && t.to !== 0 }));
    return true;
  }
  standing(list: Standing[]): void { if (this.towers.some((t) => t.online && t.internet)) this.standingList = list; }
  radio(): RadioStats { return this.radioEngine.stats(); }
  windMs(): number { return Math.round(Math.hypot(this.wind.x, this.wind.y) * 10) / 10; }
  vessels(): Vessel[] {
    const dark = this.things.filter((t) => t.kind === "vessel_dark").map((t): Vessel => ({ id: `BQ-X${t.id}`, name: "Unidentified vessel", pos: this.world.frame.toLatLon(t.at), heading: t.track[0] ? bearing(t.at, t.track[0]) : 300, lengthM: 11 }));
    return [...this.boats.map((b) => ({ ...b.v, pos: this.world.frame.toLatLon(b.at) })), ...dark];
  }
  remoteAccess(): boolean { return !this.on.has("internet_down"); }
  active(): SimEvent[] { return [...this.on.keys()]; }
  resolved(pos: P, confirmed: boolean): void {
    for (const t of this.things) if (dist(t.at, pos) < 250) t.until = Math.min(t.until, this.now + (confirmed ? 120_000 : 0));
  }

  /* ---- time ---- */

  private after(ms: number, run: () => void): void { this.later.push({ at: this.now + ms, run }); }
  private toServer(towerId: string, run: () => void): void { const t = this.towers.find((s) => s.id === towerId); if (t?.online && t.internet) this.after(SITE_NET_MS, run); }

  async step(ms: number): Promise<void> {
    this.now += ms;
    const dt = ms / 1000;
    this.weather(dt);
    const reached = this.towers.some((t) => t.online && t.internet);
    if (reached) this.aloneAt = this.now;
    this.shells.step(ms, this.now, this.windMs(), this.drones, reached);
    for (const d of this.drones) d.step(dt, this.now, this.wind);
    for (const b of this.boats) if (b.track.length) {
      const next = b.track[b.i]!, d = dist(b.at, next), go = b.speed * dt;
      b.v.heading = Math.round(bearing(b.at, next));
      if (d <= go) b.i = (b.i + 1) % b.track.length; else b.at = lerp(b.at, next, go / d);
    }
    for (const t of this.things) {
      const next = t.track[0];
      if (next) { const d = dist(t.at, next), go = t.speed * dt; if (d <= go) t.track.shift(); else t.at = lerp(t.at, next, go / d); }
    }
    for (let i = this.things.length - 1; i >= 0; i--) if (this.things[i]!.until <= this.now) this.things.splice(i, 1);
    for (const [e, until] of this.on) if (until <= this.now) this.finish(e);
    if (this.now >= this.senseAt) { this.senseAt = this.now + 1000; this.sense(); this.jam(); }
    if (this.now >= this.nextStanding) { this.nextStanding = this.now + 5000; this.keepStanding(); }

    for (const t of this.towers) if (t.online && this.now >= t.beaconAt) {
      t.beaconAt = this.now + BEACON_MS + this.rng.range(-300, 300);
      const bytes = encodeBeacon({ time: Math.floor(this.now / 1000), internet: t.internet, deaf: this.now - t.flockAt > DEAF_MS });
      this.radioEngine.send({ from: t.id, to: "*", type: TYPE.beacon, bytes, tag: "n", layer: "bandada", reliable: false });
      if (this.now >= t.farAt) { t.farAt = this.now + BEACON_FAR_MS; this.radioEngine.send({ from: t.id, to: "*", type: TYPE.beacon, bytes, tag: "n", layer: "troncal", reliable: false }); }
    }
    this.radioEngine.move(this.drones.filter((d) => d.flying).map((d) => [d.nodeId, d.at.x, d.at.y]));
    for (const d of this.drones) for (const o of d.out.splice(0)) this.after(o.delayMs, () => this.fromDrone(d, o.type, o.bytes, o.all, o.to, o.layer));
    for (let i = 0; i < this.later.length;) if (this.later[i]!.at <= this.now) this.later.splice(i, 1)[0]!.run(); else i++;
    await this.radioEngine.step(ms);
  }
  /** State goes to everyone in range: any Centinela will do. The rest goes to one, with acknowledgement, and with two radios by the other one if nobody confirms. An alert that fails goes to all, 3 times. */
  private fromDrone(d: SimDrone, type: number, bytes: Uint8Array, all = false, repeater?: string, by?: Layer): void {
    const two = d.model.radios === 2, first: Layer = two && (by === "troncal" || ((all || type === TYPE.alert) && d.flockBad(this.now))) ? "troncal" : "bandada";
    const say = (to: string, tag: string, layer = first) => this.radioEngine.send({ from: d.nodeId, to, type, bytes, tag, layer, reliable: to !== "*" });
    if (all || type === TYPE.state) { say("*", "d"); return; }
    const last = type === TYPE.alert ? () => { for (const ms of [0, 1000, 2000]) this.after(ms, () => say("*", "d")); } : null;
    /* Sends it, and does this if nobody confirms it. */
    const or = (layer: Layer, otherwise: (() => void) | null) => { const tag = otherwise ? `b:${++this.detour}` : "d"; if (otherwise) this.detours.set(tag, otherwise); say(repeater ?? TOWER, tag, layer); };
    if (two && !repeater) or(first, () => or(first === "bandada" ? "troncal" : "bandada", last)); else or(first, last);
  }
  private weather(dt: number): void {
    this.windBase += (this.windAim - this.windBase) * dt * 0.03;
    this.windDir += this.rng.gauss() * 0.01 * Math.sqrt(dt);
    const s = Math.max(0, this.windBase + Math.sin(this.now / 47_000) * 0.7 + Math.sin(this.now / 13_000) * 0.35);
    this.wind = { x: Math.cos(this.windDir) * s, y: Math.sin(this.windDir) * s };
  }

  /* ---- radio in ---- */

  private heard(nodeId: string, layer: Layer): void { const d = this.drones.find((x) => x.nodeId === nodeId); if (d) { d.lastHeard = this.now; if (layer === "bandada") d.heardFlock(this.now); } }
  private delivered(r: Delivered): void {
    if (r.to.startsWith("D")) {
      const d = this.drones.find((x) => x.nodeId === r.to)!, tower = r.from.startsWith("CN");
      if (REPEATS.has(d.model.code) && d.flying) this.relay(d, r);
      /* The link is a Centinela, or its beacon said again by a drone that relays. */
      if (tower || r.type === TYPE.beacon) d.lastHeard = this.now;
      if (tower && r.layer === "bandada") { const t = this.towers.find((x) => x.id === r.from)!; d.heardFlock(this.now, r.type === TYPE.beacon ? { tower: t.id, snr: snrAt(Math.hypot(dist(t.xy, d.at), d.alt), "bandada"), deaf: decodeBeacon(r.bytes).deaf ?? false } : undefined); }
      /* aris-air delivers only what it could decrypt and authenticate. */
      if (tower || r.type === TYPE.order || r.type === TYPE.home) d.receive(r.type, r.bytes, true, this.now, Math.hypot(this.wind.x, this.wind.y), tower ? undefined : r.from, r.layer);
      return;
    }
    const t = this.towers.find((x) => x.id === r.to);
    const mate = this.towers.find((x) => x.id === r.from);
    if (t?.online && (r.type === TYPE.order || r.type === TYPE.home)) { this.passOn(t, r); return; }
    if (mate && r.type === TYPE.beacon) return;
    if (t?.online && mate) { this.up(t, { sentinel: t.id, type: r.type, bytes: r.bytes, hops: r.hops + 1, snr: snrAt(dist(t.xy, mate.xy), r.layer), layer: r.layer, at: r.at, latencyMs: r.ms }); return; }
    const d = this.drones.find((x) => x.nodeId === r.from);
    if (!t?.online || !d) return;
    /* By the backbone it can be its own radio, or a drone that says again what another one said. */
    let own = r.layer === "bandada";
    if (r.type === TYPE.reply || r.type === TYPE.alert) own = new DataView(r.bytes.buffer, r.bytes.byteOffset).getUint16(1) === d.spec.shortId;
    if (r.type === TYPE.state) try { const state = decodeState(r.bytes); t.heardAt.set(state.shortId, { at: this.now, state }); if (r.layer === "bandada") t.flockAt = this.now; own = state.shortId === d.spec.shortId; } catch { /* not a state of ours */ }
    this.up(t, { sentinel: t.id, type: r.type, bytes: r.bytes, hops: own ? r.hops : r.hops + 1, snr: snrAt(Math.hypot(dist(t.xy, d.at), d.alt), r.layer), layer: r.layer, at: r.at, latencyMs: r.ms, from: d.spec.shortId });
  }
  /** The number of an order, without reading the rest: version, operation, id. */
  private orderId(b: Uint8Array): number { return new DataView(b.buffer, b.byteOffset).getUint32(2); }
  /** A Centinela without the site network says again nearby the orders that it hears on the backbone, up to 3 times each. With it, the server has already asked it. */
  private passOn(t: Tower, r: Delivered): void {
    if (t.internet || r.layer !== "troncal" || r.bytes.length < 15) return;
    /* The way home goes before the order that comes behind it. */
    if (r.type === TYPE.home) { this.after(10, () => { if (t.online) this.radioEngine.send({ from: t.id, to: "*", type: r.type, bytes: r.bytes, tag: "r", layer: "bandada", reliable: false }); }); return; }
    const id = this.orderId(r.bytes), n = t.said.get(id) ?? 0;
    if (n >= 3) return;
    t.said.set(id, n + 1);
    if (t.said.size > 500) t.said.delete(t.said.keys().next().value!);
    this.after(20 + this.rng.range(0, 150), () => { if (t.online) this.radioEngine.send({ from: t.id, to: "*", type: TYPE.order, bytes: r.bytes, tag: "r", layer: "bandada", reliable: false }); });
  }
  /**
   * What a Plus or a Pro in the air does for the others, all by itself:
   *  - down: each order and beacon heard on the backbone, once on the flock layer, and the ways home that go before the orders;
   *  - up, only while it holds a place: alerts and answers heard on the flock layer, once on the backbone, and the states of the others now and then.
   */
  private relay(d: SimDrone, r: Delivered): void {
    let m = this.relays.get(d.nodeId);
    if (!m) this.relays.set(d.nodeId, (m = { said: new Set(), beaconAt: 0, echoAt: 0, echoed: new Map(), waiting: new Map() }));
    const say = (to: string, layer: "bandada" | "troncal", wait: number) => this.after(wait, () => this.radioEngine.send({ from: d.nodeId, to, type: r.type, bytes: r.bytes, tag: "r", layer, reliable: to !== "*" }));
    if (r.layer === "troncal") {
      if (r.type === TYPE.beacon && this.now >= m.beaconAt) { m.beaconAt = this.now + BEACON_MS; say("*", "bandada", this.rng.range(0, 500)); }
      if (r.type === TYPE.home && new DataView(r.bytes.buffer, r.bytes.byteOffset).getUint16(1) !== d.spec.shortId) say("*", "bandada", this.rng.range(0, 100));
      /* An order for itself alone is of no use to the others. */
      if (r.type === TYPE.order && r.bytes.length >= 15 && r.bytes[12] === 1 && new DataView(r.bytes.buffer, r.bytes.byteOffset).getUint16(13) === d.spec.shortId) return;
      if (r.type !== TYPE.order || r.bytes.length < 15 || m.said.has(this.orderId(r.bytes))) return;
      m.said.add(this.orderId(r.bytes));
      if (m.said.size > 32) m.said.delete(m.said.values().next().value!);
      say("*", "bandada", 100 + this.rng.range(0, 400));
    } else if (d.mode !== "hold" || !r.from.startsWith("D")) return;
    else if (r.type === TYPE.alert || r.type === TYPE.reply) say(TOWER, "troncal", this.rng.range(0, 1000));
    else if (r.type === TYPE.state) { const bytes = nextEcho(m, r.bytes, this.now); if (bytes) this.radioEngine.send({ from: d.nodeId, to: TOWER, type: r.type, bytes, tag: "r", layer: "troncal", reliable: true }); }
  }
  private up(t: Tower, u: Uplink): void {
    if (t.internet) { this.after(SITE_NET_MS, () => this.events.uplink(u)); return; }
    if (u.type === TYPE.state) {
      /* The position of each drone that only it hears: once in 15 s, so that the backbone holds. */
      if (u.hops > 1) return;
      const bytes = nextEcho(t, u.bytes, this.now);
      if (!bytes) return;
      u = { ...u, bytes };
    } else if (u.type !== TYPE.alert && u.type !== TYPE.reply) return;
    /* Cut off from the site network: round by the backbone radio, tower to tower. If nobody answers, it waits in the buffer. */
    const mate = this.towers.filter((x) => x.online && x.internet).sort((a, b) => dist(a.xy, t.xy) - dist(b.xy, t.xy))[0];
    const keep = () => { if (u.type === TYPE.state) return; t.buffer.push(u); if (t.buffer.length > 300) t.buffer.shift(); };
    if (!mate) { keep(); return; }
    const tag = `b:${++this.detour}`;
    this.detours.set(tag, keep);
    this.radioEngine.send({ from: t.id, to: mate.id, type: u.type, bytes: u.bytes, tag, layer: "troncal", reliable: true });
  }

  /** When no Centinela reaches the server, they keep the patrols going with what the server left them. */
  private keepStanding(): void {
    const alone = this.towers.filter((t) => t.online);
    if (!alone.length || alone.some((t) => t.internet)) return;
    const last = new Map<number, { at: number; state: State; tower: Tower }>();
    for (const t of alone) for (const [id, h] of t.heardAt) if (!last.has(id) || last.get(id)!.at < h.at) last.set(id, { ...h, tower: t });
    const taken = new Set(this.standingList.flatMap((s) => s.on));
    for (const s of this.standingList) {
      const heard = s.crew.map((c) => ({ c, h: last.get(c.shortId)! })).filter((x) => x.h !== undefined && this.now - x.h.at < 60_000);
      const mine = heard.filter((x) => s.on.includes(x.c.shortId)), there = ({ h }: { h: { state: State } }) => h.state.mode !== "nest" && Math.abs((h.state.alt ?? 0) - s.altM) < 5;
      const send = (from: string, shortId: number, type: number, bytes: Uint8Array) => this.radioEngine.send({ from, to: `D${shortId}`, type, bytes, tag: "e", layer: "bandada", reliable: true });
      const order = (h: { tower: Tower }, shortId: number, body: OrderBody) => encodeOrder({ ...body, id: ++this.edgeOrder, issuedAt: Math.floor(this.now / 1000), ttlS: 60, dest: "one", target: shortId });
      /* Whoever has finished what the server gave it goes home at its own height. */
      for (const { c, h } of mine) if (h.state.mode === "hold" && !there({ h })) send(h.tower.id, c.shortId, TYPE.order, order(h, c.shortId, { op: "RETURN" }));
      /* One at a time in the height that is kept for them: the next leaves its nest when the one before is down. */
      const up = heard.filter(there);
      if (up.some(({ h }) => h.state.mode !== "hold" || h.state.battery <= 45) || (!up.length && mine.some(({ h }) => h.state.mode === "takeoff" || h.state.mode === "route"))) continue;
      const pick = up[0] ?? (this.now - this.aloneAt < EDGE_MS ? [] : heard).filter(({ c, h }) => !taken.has(c.shortId) && h.state.mode === "nest" && h.state.noFly === s.noFly && h.state.battery > 85).sort((x, y) => y.h.state.battery - x.h.state.battery)[0];
      if (!pick) continue;
      s.on = [pick.c.shortId]; taken.add(pick.c.shortId);
      const { c, h } = pick, bytes = order(h, c.shortId, { op: "ROUTE", routeId: c.radioRouteId, turns: 1, wayId: c.wayId });
      for (const p of c.home) send(h.tower.id, c.shortId, TYPE.home, p);
      for (const p of c.parts) send(h.tower.id, c.shortId, TYPE.route, p);
      this.after(1500, () => send(h.tower.id, c.shortId, TYPE.order, bytes));
    }
  }

  /* ---- eyes ---- */

  private report(by: { shortId: number; send: (bytes: Uint8Array) => void }, t: Thing, sensor: TrinoSensor, spread: number): void {
    const look = LOOKS[t.kind][sensor];
    if (!look) return;
    const key = `${by.shortId}/${t.id}/${sensor}`;
    if ((this.told.get(key) ?? 0) > this.now) return;
    this.told.set(key, this.now + REPEAT_MS);
    let [cls, best] = look;
    if (cls === "person" && this.world.zones.some((z) => z.kind === "restricted" && inside(t.at, z.poly))) cls = "intrusion";
    best = Math.max(30, Math.min(97, Math.round(best + this.rng.gauss() * 3)));
    const [lat, lon] = this.world.frame.toLatLon({ x: t.at.x + this.rng.gauss() * spread, y: t.at.y + this.rng.gauss() * spread });
    by.send(encodeAlert({ shortId: by.shortId, id: ++this.alertId >>> 0, class: cls, confidence: best, lat, lon, time: Math.floor(this.now / 1000), sensor, errorM: Math.ceil(spread * 3) }));
  }
  private sense(): void {
    for (const t of this.things) {
      if (this.now - t.since < 4000) continue;
      const fromTower = (s: Tower) => ({ shortId: s.shortId, send: (bytes: Uint8Array) => this.up(s, { sentinel: s.id, type: TYPE.alert, bytes, hops: 0, snr: 0, layer: "bandada", at: this.now, latencyMs: 0 }) });
      const near = this.towers.filter((s) => s.online).sort((a, b) => dist(a.xy, t.at) - dist(b.xy, t.at));
      /* Radio trouble is heard, not seen: the nearest Centinela that works reports it. */
      if (LOOKS[t.kind].radio) { if (near[0] && this.now - t.since > 12_000) this.report(fromTower(near[0]), t, "radio", 12); }
      else if (t.kind !== "van" && near[0] && dist(near[0].xy, t.at) < CAMERA_RANGE_M && this.rng.chance(0.35)) this.report(fromTower(near[0]), t, "camera360", 6);
      for (const d of this.drones) {
        if (!d.flying || d.mode === "landing" || d.mode === "takeoff" || d.gnssJammed || d.model.code === "QN020" || d.eyes === "blind" || d.eyes === "off") continue;
        const away = dist(d.at, t.at), aimed = d.look !== undefined && dist(d.look, t.at) < 90;
        if (away > (aimed ? 260 : d.model.footprintM) || !this.rng.chance(aimed ? 0.4 : 0.25)) continue;
        const eyes: TrinoSensor[] = d.model.camera360 ? (aimed ? ["thermal", "camera360"] : ["camera360"]) : d.model.thermal ? (aimed ? ["thermal", "camera"] : ["camera"]) : ["camera"];
        for (const s of eyes) this.report({ shortId: d.spec.shortId, send: (bytes) => this.fromDrone(d, TYPE.alert, bytes) }, t, s, 3);
      }
    }
  }
  private jam(): void {
    const j = this.things.find((t) => t.kind === "jammer");
    for (const d of this.drones) {
      d.gnssJammed = Boolean(j && d.flying && d.model.code !== "QN020" && dist(d.at, j.at) < JAM_RADIUS_M);
      const k = d.gnssJammed ? 1 : 0;
      d.gnssError = { x: clamp((d.gnssError.x + this.rng.gauss() * 4 * k) * (k ? 1 : 0.6), 25), y: clamp((d.gnssError.y + this.rng.gauss() * 4 * k) * (k ? 1 : 0.6), 25) };
    }
  }

  /* ---- what can go wrong ---- */

  private put(kind: Kind, at: P, minutes: number, track: P[] = [], speed = 0): void { this.things.push({ id: ++this.thingId, kind, at: { ...at }, track, speed, since: this.now, until: this.now + minutes * 60_000 }); }
  private power(t: Tower, on: boolean): void {
    t.online = on;
    this.radioEngine.power(t.id, on);
    if (!on) t.heardAt.clear(); else t.flockAt = this.now;
    this.events.sentinel(t.id, { online: on });
  }
  private connect(towers: Tower[], on: boolean): void {
    for (const t of towers) {
      if (t.internet === on) continue;
      t.internet = on;
      this.events.sentinel(t.id, { internet: on });
      if (on) for (const u of t.buffer.splice(0)) this.after(SITE_NET_MS + this.rng.range(0, 1500), () => this.events.uplink(u));
    }
  }
  /** For the demo: what is out there, seen or not. */
  people(): { id: string; pos: [number, number] }[] { return this.things.filter((t) => t.kind === "person" && t.until > this.now).map((t) => ({ id: `${t.id}`, pos: this.world.frame.toLatLon(t.at) })); }
  trigger(e: SimEvent, soon = false): void {
    const minutes = (m: number) => this.on.set(e, this.now + m * 60_000);
    switch (e) {
      case "intruder": {
        const ways: P[][] = [
          [{ x: -505, y: 585 }, { x: -370, y: 580 }, { x: -300, y: 528 }],
          [{ x: 418, y: 590 }, { x: 350, y: 527 }, { x: 215, y: 528 }],
          [{ x: 240, y: -555 }, { x: 170, y: -545 }, { x: 60, y: -530 }],
        ], way = soon ? ways[2]! : this.rng.pick(ways);
        this.put("person", way[0]!, 30, way.slice(1), 1.1); minutes(30); break;
      }
      case "fire": this.put("fire", this.rng.pick([{ x: -175, y: 403 }, { x: 85, y: 480 }, { x: -950, y: -490 }, { x: 215, y: 403 }]), 30); minutes(30); break;
      case "vessel_dark": this.put("vessel_dark", { x: 1020, y: -130 }, 30, [{ x: 700, y: -60 }, { x: 420, y: -120 }], 1.4); minutes(30); break;
      case "man_overboard": this.put("man", this.rng.pick([{ x: 20, y: 130 }, { x: -140, y: -110 }, { x: 330, y: 200 }]), 30, [], 0); minutes(30); break;
      case "sentinel_down": {
        const t = this.towers.filter((x) => x.online)[this.towers.some((x) => !x.online) ? 1 : 2];
        if (t) { this.power(t, false); this.put("broken_tower", t.xy, 15); minutes(15); }
        break;
      }
      case "internet_down": minutes(5); break;
      case "site_link_down": this.connect(this.on.has(e) ? this.towers : this.towers.slice(1, 2), false); minutes(4); break;
      case "gnss_jam": this.put("jammer", { x: -1205, y: 60 }, 12); this.put("van", { x: -1205, y: 60 }, 12); minutes(12); break;
      case "low_battery": {
        const d = this.drones.filter((x) => x.mode === "route" && x.battery > 45).sort((a, b) => b.battery - a.battery)[0];
        /* A bad cell: it loses a third of what it had, never so much that it cannot come back. */
        if (d) { d.battery = Math.max(38, d.battery * 0.55); minutes(1); }
        break;
      }
      case "strong_wind": this.windAim = 10.8; minutes(10); break;
      case "reset": for (const k of [...this.on.keys()]) this.finish(k); this.things.length = 0; this.windAim = 4; break;
    }
  }
  private finish(e: SimEvent): void {
    this.on.delete(e);
    if (e === "sentinel_down") { for (const t of this.towers) if (!t.online) this.power(t, true); this.drop("broken_tower"); }
    else if (e === "site_link_down") this.connect(this.towers, true);
    else if (e === "strong_wind") this.windAim = 4;
    else if (e === "gnss_jam") { this.drop("jammer"); this.drop("van"); }
  }
  private drop(kind: Kind): void { for (const t of this.things) if (t.kind === kind) t.until = this.now; }
  dutyPct(id: string): number { return this.radioEngine.duty(id); }
  close(): void { this.radioEngine.close(); }
}
const clamp = (v: number, m: number) => Math.max(-m, Math.min(m, v));
