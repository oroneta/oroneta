/**
 * One simulated drone: how it moves, and Ave, the program on board that obeys, checks limits and decides when left alone.
 * It knows only its own sensors, its stored map and the bytes that arrive by radio. Receiver rules: spec/TRINO.md.
 */
import { RESULT, TYPE, TrinoError, decodeHomePart, decodeOrder, decodeRoutePart, encodeReply, encodeState, type RoutePoint, type TrinoEyes, type TrinoMode, type TrinoOrder } from "@oroneta/trino";
import type { Airspace, AirspaceBook } from "./airspace.ts";
import type { Layer } from "./field.ts";
import { TRIGGER_PCT, climbS, drain, flightPct, groundSpeed, reserve } from "./energy.ts";
import { bearing, circle, dist, inflate, inside, lerp, pathLength, segmentHits, type P, type Poly } from "./geo.ts";
import { SENSOR } from "./separation.ts";
import { WayIn, wayCorner, wayCovers, wayLeg, wayNodes, waySafe, type Way } from "./way.ts";
import type { Rng } from "./rng.ts";
import { chargeRate, type DroneSpec, type Model, type World } from "./site.ts";

/** Nothing from any Centinela for this long: the link is lost. Each one sends a beacon every 10 s. */
export const LINK_LOST_MS = 30_000;
/** Without a link it waits this long before going home, in case the link comes back or a relay arrives. Same as the firmware. */
const LOST_WAIT_MS = 60_000;
/** Two radios. The backbone says the state this often to show that it works, and this often while the flock is bad: sooner with another mode or order. */
const FAR_MS = 300_000, FAR_BAD_MS = 20_000, FAR_EACH_MS = 700, FAR_NEWS_MS = 5000;
/** Nothing from any Centinela on the flock for this long, or an order for it alone by the backbone this recently: the flock is bad for it. */
const FLOCK_QUIET_MS = 25_000, CALLED_MS = 60_000;
/** On its charge board. The nest lowers the current if it hears nothing for 30 s. */
const NEST_MS = 10_000;
/** The landing lights: from this height, for this long, and so many times. Like the firmware, but always from the same height. */
const LOOK_M = 6, LOOK_MS = 8000, LOOKS = 3;
const ACCEL = 2.5, CORNER_MS = 3;

export interface Outgoing { type: number; bytes: Uint8Array; delayMs: number; /** To every Centinela in range, not to one. */ all?: boolean; /** The node that brought the order, when it was a drone that repeats. */ to?: string; /** Which radio says it first. Absent: the flock. */ layer?: Layer }
interface Pause { mission: Mission | null; path: P[]; mode: TrinoMode; waitUntil: number }
interface Mission { order: TrinoOrder; pts: { p: P; holdS: number }[]; i: number; lapsLeft: number; look?: P; doneMode: TrinoMode; speed: number }

export class SimDrone {
  readonly spec: DroneSpec; readonly model: Model; readonly nodeId: string;
  mode: TrinoMode = "nest";
  /** Where it believes that it flies, and how high: on its line. The truth is `pos` and `trueAlt`. */
  at: P; alt = 0; heading = 0; speed = 0; battery: number;
  light = false; speaker = false; look: P | undefined;
  /** Like Ave: once it has looked at something, it says "observe" and not "hold" whenever it stays in a place. */
  private looked = false;
  /** What the GNSS says minus the truth. */
  gnssError: P = { x: 0, y: 0 };
  gnssJammed = false;
  /** Version of the no-fly zones on board. 0: none have been loaded. */
  noFly: number;
  /** What its camera program would say. The simulator has none: missing. */ eyes: TrinoEyes | undefined;
  chargePower = true;
  /** Where it stands in its nest, from the middle, by its landing sensor. */ offMm: number | undefined;
  /** It could not land on its nest and stands on the safe place next to it. */ beside: P | null = null;
  /** Can it see the landing lights of its nest? A shell that is not open has none. */ lights: () => boolean = () => true;
  private looks = 0; private lookUntil = 0; private aside: P | null = null;
  lastHeard: number;
  lastOrder: number | undefined;
  /** Seen from tests: battery at the last landing. */
  landedWith: number | null = null;
  readonly out: Outgoing[] = [];
  air: Airspace;
  /** The height that it was told to fly at. */
  layer: number;
  readonly pad: P;
  private offset: P = { x: 0, y: 0 };
  /** What its sensors say minus the truth. Nobody on board knows it. */
  private nav: P; private baro = 0;
  /** The leg it is on, or was on when it stopped. The way home begins at one end of it. */
  private leg: [P, P];
  /** It changes height where it is, and only then goes on. */
  private levelling = false;
  private homeward: P[] | null = null;
  /** The reserved way home of this flight, on which of its legs it is, and the one that arrives. */
  private way: Way | null = null; private wayLeg = 0; private readonly wayIn = new WayIn();
  /** It was moving when it was told to stop. */
  private braking = false;
  private stopped: Pause | null = null;
  private replyTo: string | undefined;
  private path: P[] = [];
  private mission: Mission | null = null;
  private waitUntil = 0;
  private lostSince = 0;
  private jamSince = 0;
  private readonly seen = new Map<number, number>();
  private pending: { id: number; parts: RoutePoint[][]; got: number; total: number } | null = null;
  private route: { id: number; pts: RoutePoint[] } | null = null;
  private nextState = 0;
  /** Two radios: its last state by the backbone, the last thing from a Centinela on the flock, the last order for it alone by the backbone, and how each Centinela is heard. */
  private farSaid = 0; private flockAt: number; private calledAt = -Infinity; private replyBy: Layer = "bandada";
  private readonly towers = new Map<string, { at: number; snr: number; deaf: boolean }>();
  private readonly farMs: number;
  /** Another mode or another order since its last state by the backbone. */ private farNews = false;
  private returnOrder: number | null = null;
  private checkAt = 0;
  /** What it may not touch, as loaded on board: the no-fly zones with their margin. */
  private readonly noGo: Poly[];
  private readonly world: World; private readonly book: AirspaceBook; private readonly rng: Rng;

  constructor(world: World, book: AirspaceBook, spec: DroneSpec, rng: Rng, now: number) {
    this.world = world; this.book = book; this.spec = spec; this.layer = spec.layerM; this.rng = rng;
    this.model = world.model(spec); this.nodeId = `D${spec.shortId}`;
    this.air = book.get(spec); this.pad = this.air.pad; this.at = { ...this.pad };
    this.cellsC = this.model.cells?.air ?? 0;
    this.battery = spec.battery; this.lastHeard = now; this.noFly = world.noFlyVersion;
    this.leg = [this.pad, this.pad];
    if (world.nests.get(spec.nest)!.post) this.offMm = this.standsAt();
    this.noGo = onBoard(world);
    const s = this.air.indoor ? SENSOR.indoorM : SENSOR.gnssM;
    this.nav = { x: rng.gauss() * s, y: rng.gauss() * s };
    this.nextState = now + rng.range(0, 5000);
    this.flockAt = now;
    this.farMs = Math.max(FAR_BAD_MS, FAR_EACH_MS * world.drones.filter((d) => world.model(d).radios === 2).length);
    if (this.model.radios === 2) this.farSaid = now - rng.range(0, FAR_MS);
  }
  /** The mode that it reports. */
  get said(): TrinoMode { return this.mode === "hold" && this.looked ? "observe" : this.mode; }
  get flying(): boolean { return this.mode !== "nest"; }
  /** Where it really is: gusts move it, and its sensors deceive it. */
  get pos(): P { return this.mode === "nest" ? (this.beside ?? this.pad) : { x: this.at.x + this.offset.x - this.nav.x, y: this.at.y + this.offset.y - this.nav.y }; }
  get trueAlt(): number { return this.mode === "nest" ? 0 : Math.max(0, this.alt - this.baro); }
  /** Where it says that it is. */
  private get seenAt(): P { if (this.mode === "nest" && this.beside) return { x: this.beside.x + this.gnssError.x, y: this.beside.y + this.gnssError.y }; return { x: this.at.x + this.offset.x + this.gnssError.x, y: this.at.y + this.offset.y + this.gnssError.y }; }
  private get returning(): boolean { return this.mode === "return" || this.mode === "landing"; }

  /* ---- radio ---- */

  /** Something from a Centinela on the flock layer: its beacon, an order or a receipt. */
  heardFlock(now: number, beacon?: { tower: string; snr: number; deaf: boolean }): void { this.flockAt = now; if (beacon) this.towers.set(beacon.tower, { at: now, snr: beacon.snr, deaf: beacon.deaf }); }
  /** With two radios: nobody hears it on the flock layer, or it hears nobody. */
  flockBad(now: number): boolean {
    if (this.model.radios < 2) return false;
    if (now - this.flockAt > FLOCK_QUIET_MS || now - this.calledAt < CALLED_MS) return true;
    /* A nest without a charge board speaks every 30 s, so a Centinela with only nests around it could be "deaf" all the time. */
    if (this.mode === "nest") return false;
    let best: { snr: number; deaf: boolean } | undefined;
    for (const t of this.towers.values()) if (now - t.at < 35_000 && (!best || t.snr > best.snr)) best = t;
    return best?.deaf ?? false;
  }
  private get charging(): boolean { return this.mode === "nest" && this.chargePower && !this.beside && this.battery < 100; }
  /** Its cells, C, and whether they are too hot to take off. */
  cellsC = 0; tooHot = false;
  private warm(dt: number): void {
    const c = this.model.cells;
    if (!c) return;
    const [to, min] = this.flying ? [c.fly, c.flyMin] : [c.nest, c.nestMin];
    this.cellsC += (to - this.cellsC) * (1 - Math.exp(-dt / 60 / min));
    this.tooHot = this.cellsC > (this.tooHot ? c.cool : c.hot);
  }
  /** A person in sight has it on a hand controller, or has just given it back. The controller goes straight to the autopilot, not through Oroneta. */
  pilot = false;
  sticks(on: boolean, now: number): void {
    if (on === this.pilot || this.mode === "nest") return;
    this.pilot = on; this.farNews = true; this.nextState = Math.min(this.nextState, now);
    this.route = null; this.way = null; this.leg = [this.at, this.at];
    this.setMode("hold", now);
  }
  private stateBytes(now: number): Uint8Array {
    const [lat, lon] = this.world.frame.toLatLon(this.seenAt);
    return encodeState({ shortId: this.spec.shortId, time: Math.floor(now / 1000) & 0xffff, ...(this.pilot ? { pilot: true as const } : {}), mode: this.said, battery: Math.max(0, Math.min(100, Math.floor(this.battery))), lat, lon, alt: this.alt, speed: this.speed, direction: this.heading, ...(this.eyes ? { eyes: this.eyes } : {}), ...(this.lastOrder === undefined ? {} : { lastOrder: this.lastOrder }), ...(this.mode === "nest" && this.noFly ? { noFly: this.noFly } : {}),
      ...(this.mode === "nest" && !this.beside && this.offMm !== undefined ? { offMm: this.offMm } : {}),
      ...(this.mode === "nest" ? { charge: this.beside ? "off" : this.charging ? "charging" : this.chargePower ? "full" : "waiting", ...(this.charging ? { chargePct: Math.round((100 * chargeRate(this.model.charge, this.battery)) / chargeRate(this.model.charge, 0)) } : {}) } as const : {}) });
  }
  private reply(order: number, result: number, data = 0, delayMs = 0, all = false): void {
    this.out.push({ all, ...(this.replyTo && !all ? { to: this.replyTo } : {}), layer: this.replyBy, type: TYPE.reply, bytes: encodeReply({ shortId: this.spec.shortId, orderId: order, result, data }), delayMs });
  }
  private setMode(m: TrinoMode, now: number): void { if (m !== this.mode) { if (m !== "hold") this.pilot = false; this.mode = m; this.farNews = true; this.nextState = Math.min(this.nextState, now); } }

  /** A message from a Centinela. ARIS has already checked who sent it; what is not authenticated never gets here as such. */
  receive(type: number, bytes: Uint8Array, authenticated: boolean, now: number, outsideWind: number, repeater?: string, layer: Layer = "bandada"): void {
    if (!authenticated) return;
    this.replyBy = layer;
    this.replyTo = repeater;
    const windMs = this.air.indoor ? 0 : outsideWind;
    if (type === TYPE.route) { this.receiveRoute(bytes); return; }
    if (type === TYPE.home) { try { const h = decodeHomePart(bytes); if (h.shortId === this.spec.shortId) this.wayIn.take(h, this.world.frame.toXY); } catch { /* damaged: the order that needs it will ask again */ } return; }
    if (type !== TYPE.order) return;
    let o: TrinoOrder;
    try { o = decodeOrder(bytes); } catch (e) {
      if (!(e instanceof TrinoError) || !e.head) return;
      if (layer === "troncal" && e.head.dest === "one" && e.head.target === this.spec.shortId) this.calledAt = now;
      const h = e.head, mine = h.dest === "all" || (h.dest === "one" && h.target === this.spec.shortId);
      if (mine && !this.repeated(h.id, h.dest === "one")) this.answer(h.id, e.result, h.dest !== "one");
      return;
    }
    if (o.dest === "group" || (o.dest === "one" && o.target !== this.spec.shortId)) return;
    /* The second copy of a HOLD or a RETURN is no call: a copy only makes longer the one that there is. */
    if (layer === "troncal" && o.dest === "one" && (!this.seen.has(o.id) || now - this.calledAt < CALLED_MS)) this.calledAt = now;
    if (this.repeated(o.id, o.dest === "one")) return;
    if (this.pilot) { this.answer(o.id, RESULT.unsupported, o.dest !== "one"); return; }
    const s = now / 1000;
    /* From the future: its own clock is slow. It still stops and comes home; for the rest it says so and forgets the number, so that another copy is good later. */
    if (o.issuedAt > s + 5 && o.op !== "HOLD" && o.op !== "RETURN") { this.reply(o.id, RESULT.noTime, 0, o.dest === "all" ? this.rng.range(0, 3000) : 0, o.dest === "all"); return; }
    if (s > o.issuedAt + o.ttlS) { this.answer(o.id, RESULT.expired, o.dest === "all"); return; }
    const [result, data] = this.obey(o, now, windMs);
    if (result === RESULT.accepted) { this.lastOrder = o.id; this.lastHeard = now; this.farNews = true; this.nextState = Math.min(this.nextState, now + 300); }
    this.answer(o.id, result, o.dest === "all", data);
  }
  private repeated(id: number, tell: boolean): boolean {
    const first = this.seen.get(id);
    if (first === undefined) return false;
    if (tell) this.reply(id, RESULT.repeated, first);
    return true;
  }
  private answer(id: number, result: number, broadcast: boolean, data = 0): void {
    this.seen.set(id, result);
    if (this.seen.size > 32) this.seen.delete(this.seen.keys().next().value!);
    this.reply(id, result, data, broadcast ? this.rng.range(0, 3000) : 0, broadcast);
  }
  private receiveRoute(bytes: Uint8Array): void {
    let r;
    try { r = decodeRoutePart(bytes); } catch { return; }
    if (!this.pending || this.pending.id !== r.routeId || this.pending.total !== r.parts) this.pending = { id: r.routeId, parts: [], got: 0, total: r.parts };
    if (!this.pending.parts[r.part]) this.pending.got++;
    this.pending.parts[r.part] = r.points;
    if (this.pending.got === r.parts) { this.route = { id: r.routeId, pts: this.pending.parts.flat() }; this.pending = null; }
  }

  private obey(o: TrinoOrder, now: number, windMs: number): [result: number, data: number] {
    const xy = (p: { lat: number; lon: number }): P => this.world.frame.toXY([p.lat, p.lon]);
    const map = (alt: number) => this.book.get(this.spec, alt), indoor = this.air.indoor;
    const free = (a: P, b: P) => this.free(a, b);
    const bounds = (p: P, alt: number) => alt > 0 && alt <= this.world.maxAltM && (indoor ? !this.air.blocked(p) : inside(p, this.world.fence) && free(p, p));
    const legs = (pts: P[], again: boolean) => [this.at, ...pts].every((p, i, l) => i === 0 || free(l[i - 1]!, p)) && (!again || free(pts.at(-1)!, pts[0]!));
    /* An order with a reserved way home is only good with that way. What it flies now does not change. */
    let way: Way | null = null;
    if ("wayId" in o && o.wayId !== undefined) {
      way = this.wayIn.ready;
      if (way?.id !== o.wayId) return [RESULT.noRoute, 0];
      const lines = (a: P, b: P) => free(a, b) && (indoor || (inside(a, this.world.fence) && inside(b, this.world.fence)));
      if (!waySafe(way, lines, this.pad, this.seenAt)) return [RESULT.outOfBounds, 0];
    }
    /* The whole order, and the way home from its last place. Without an end, one lap. */
    const enough = (m: Pick<Mission, "pts" | "lapsLeft" | "look">, alt: number) => {
      const pts = m.pts.map((x) => x.p), laps = Number.isFinite(m.lapsLeft) ? m.lapsLeft : 1, again = m.lapsLeft !== 1 && pts.length > 1, last = again && m.look ? pts[0]! : pts.at(-1)!;
      const metres = dist(this.at, pts[0]!) + laps * pathLength(again ? [...pts, pts[0]!] : pts), waits = laps * m.pts.reduce((s, x) => s + x.holdS, 0);
      const use = flightPct(this.model, metres, windMs) + drain(this.model, 0) * (climbS(this.model, Math.max(0, alt - this.alt)) + waits);
      return this.battery - use > reserve(this.model, way ? way.metres[way.corners - 1]! : map(alt).homeDist(last), alt, windMs) + TRIGGER_PCT;
    };
    const start = (m: Omit<Mission, "order" | "i">, alt: number): [number, number] => {
      if (way && !wayCovers(way, m.pts.map((x) => x.p), m.lapsLeft !== 1)) return [RESULT.outOfBounds, 0];
      if ((!this.flying && this.tooHot) || !enough(m, alt)) return [RESULT.lowBattery, 0];
      this.layer = alt; this.air = map(alt);
      this.mission = { ...m, order: o, i: 0 }; this.way = way; this.wayLeg = 0;
      this.look = m.look; this.path = []; this.waitUntil = 0; this.returnOrder = null; this.homeward = null; this.stopped = null; this.leg = [this.at, this.at];
      /* Over its own landing place it first climbs, and only then leaves. */
      if (!this.flying || this.mode === "takeoff") { this.setMode("takeoff", now); return [RESULT.accepted, 0]; }
      /* To go more than 2 m higher it climbs in place, like the firmware. Over its landing place it also comes down in place, because that is where height changes. */
      this.levelling = alt > this.alt + 2 || (dist(this.at, this.pad) < 1.5 && Math.abs(alt - this.alt) > 1);
      this.setMode("route", now); this.steer();
      return [RESULT.accepted, 0];
    };
    switch (o.op) {
      case "GO": {
        const p = xy(o);
        return bounds(p, o.alt) && legs([p], false) ? start({ pts: [{ p, holdS: 0 }], lapsLeft: 1, doneMode: "hold", speed: o.speed || this.model.cruise_ms }, o.alt) : [RESULT.outOfBounds, 0];
      }
      case "ORBIT": {
        const c = xy(o);
        if (o.alt <= 0 || o.alt > this.world.maxAltM) return [RESULT.outOfBounds, 0];
        /* The reserved way says where the circle begins, and in which direction. */
        let ring = orbitRing(c, o.radius, way ? way.at[way.loop < way.corners ? way.loop : way.corners - 1]! : this.at);
        if (way && !wayCovers(way, ring, true)) ring = [ring[0]!, ...ring.slice(1).reverse()];
        if (!ring.every((p) => bounds(p, o.alt)) || !legs(ring, true)) return [RESULT.outOfBounds, 0];
        return start({ pts: ring.map((p) => ({ p, holdS: 0 })), lapsLeft: o.turns || Infinity, look: c, doneMode: "hold", speed: Math.min(this.model.cruise_ms, 6) }, o.alt);
      }
      case "ROUTE": {
        if (this.route?.id !== o.routeId) return [RESULT.noRoute, 0];
        const pts = this.route.pts.map((p) => ({ p: xy(p), alt: p.alt, holdS: p.holdS }));
        return pts.every((p) => bounds(p.p, p.alt)) && legs(pts.map((x) => x.p), o.turns !== 1) ? start({ pts, lapsLeft: o.turns || Infinity, doneMode: "hold", speed: this.model.cruise_ms }, pts[0]!.alt) : [RESULT.outOfBounds, 0];
      }
      case "LOOK":
        if (!inside(xy(o), this.world.fence) || this.noGo.some((z) => inside(xy(o), z))) return [RESULT.outOfBounds, 0];
        this.look = xy(o); this.looked = true; if (this.speed < 0.5) this.heading = bearing(this.at, this.look); return [RESULT.accepted, 0];
      case "SIGNAL": {
        const has = (s: string) => this.model.sensors.includes(s);
        if ((o.light && !has("light")) || (o.speaker && !has("speaker"))) return [RESULT.unsupported, 0];
        this.light = o.light; this.speaker = o.speaker;
        return [RESULT.accepted, 0];
      }
      case "HOLD":
        if (!this.flying) return [RESULT.accepted, 0];
        this.stop(); this.stopped = null;
        this.setMode("hold", now);
        return [RESULT.accepted, 0];
      case "RETURN": case "LAND":
        this.returnOrder = o.id;
        if (this.flying) this.goHome(now); else { this.reply(o.id, RESULT.done, 0, o.dest === "all" ? 3500 : 500); this.returnOrder = null; }
        return [RESULT.accepted, o.op === "LAND" && this.flying && dist(this.at, this.pad) > 3 ? 1 : 0];
    }
  }

  /* ---- flight ---- */

  /** It flies straight to each point. It knows the limit and the no-fly zones; buildings and landing columns are the business of the server, which sends the corners. */
  private free(a: P, b: P): boolean { return this.air.indoor ? this.air.clear(a, b) : !this.noGo.some((z) => inside(a, z) || inside(b, z) || segmentHits(a, b, z)); }
  /** Brakes and stays where it stops. It remembers the leg, because the reserved way home begins there. */
  private stop(): void { if (this.path[0] && this.homeward) this.homeward = this.path; this.mission = null; this.path = []; this.braking = this.speed > 0; this.waitUntil = 0; }
  /** By the lines that the server reserved, if it has them. If it was already on them and somebody stopped it, by the same place. */
  private wayHome(): P[] {
    if (this.homeward) return this.homeward;
    if (this.way) {
      const k = wayCorner(this.way, this.wayLeg, this.seenAt);
      if (k >= 0 && this.free(this.at, this.way.at[k]!)) return [...wayNodes(this.way, k).slice(0, -1), this.pad];
      return this.air.home(this.at);
    }
    return this.path[0] ? this.air.homeFromLeg(this.at, this.leg[0], this.path[0]) : this.air.homeFromLeg(this.at, ...this.leg);
  }
  private goHome(now: number): void {
    if (this.mode === "landing" || this.mode === "return") return;
    this.homeward = this.wayHome();
    this.mission = null; this.stopped = null; this.look = undefined;
    const there = dist(this.at, this.pad) < 1.5;
    if (there) this.homeward = [];
    this.path = this.homeward;
    this.setMode(there ? "landing" : "return", now);
  }
  /** The next point is only a turn: it goes through without stopping. */
  private get passing(): boolean { const m = this.mission; return m !== null && m.pts.length > 1 && !m.pts[m.i]!.holdS && (m.i < m.pts.length - 1 || m.lapsLeft > 1); }
  private steer(): void {
    const m = this.mission;
    if (!m) return;
    this.path = [m.pts[m.i]!.p];
    this.leg = [this.at, this.path[0]!];
  }
  private arrived(now: number): void {
    const m = this.mission;
    if (!m) return;
    const here = m.pts[m.i]!;
    if (!this.waitUntil && here.holdS) { this.waitUntil = now + here.holdS * 1000; return; }
    if (now < this.waitUntil) return;
    this.waitUntil = 0;
    if (m.look && this.mode === "route") this.setMode("observe", now);
    if (++m.i >= m.pts.length) {
      m.i = 0;
      if (--m.lapsLeft <= 0) {
        this.reply(m.order.id, RESULT.done);
        this.mission = null;
        this.setMode(m.doneMode, now);
        return;
      }
    }
    if (m.pts.length > 1) this.steer();
  }

  /** The errors wander slowly around zero. The height is measured from the take-off, so it starts right. */
  private drift(dt: number): void {
    const wander = (v: number, sigma: number, tau: number) => v * (1 - dt / tau) + this.rng.gauss() * sigma * Math.sqrt((2 * dt) / tau);
    const inside = this.air.indoor, s = inside ? SENSOR.indoorM : SENSOR.gnssM, tau = inside ? SENSOR.indoorTauS : SENSOR.gnssTauS;
    this.nav = { x: wander(this.nav.x, s, tau), y: wander(this.nav.y, s, tau) };
    this.baro = wander(this.baro, inside ? SENSOR.indoorM : SENSOR.baroM, inside ? SENSOR.indoorTauS : SENSOR.baroTauS);
  }
  step(dt: number, now: number, wind: P): void {
    this.warm(dt);
    const windMs = this.air.indoor ? 0 : Math.hypot(wind.x, wind.y);
    if (this.mode === "nest") {
      if (this.chargePower && !this.beside) this.battery = Math.min(100, this.battery + (chargeRate(this.model.charge, this.battery) / 60) * dt);
    } else {
      this.drift(dt);
      if (this.way && !this.homeward && this.mode !== "takeoff") this.wayLeg = wayLeg(this.way, this.wayLeg, this.seenAt);
      this.fly(dt, now, windMs);
      this.watch(now, windMs);
    }
    if (now >= this.nextState) {
      this.nextState = now + (this.flying ? 5000 : NEST_MS) + this.rng.range(-400, 400);
      this.out.push({ type: TYPE.state, bytes: this.stateBytes(now), delayMs: 0 });
    }
    if (this.model.radios === 2 && now - this.farSaid >= (!this.flockBad(now) ? FAR_MS : this.farNews ? FAR_NEWS_MS : this.farMs)) { this.farSaid = now; this.farNews = false; this.out.push({ type: TYPE.state, bytes: this.stateBytes(now), delayMs: 0, layer: "troncal" }); }
  }

  /** 6 m over its nest it looks for the landing lights, like Ave: three times, and then it comes down on the safe place. False: it waits, or goes there. */
  private goesDown(dt: number, now: number): boolean {
    if (this.aside) {
      const d = dist(this.at, this.aside), go = Math.min(d, 2 * dt);
      if (d > 0.1) { this.at = lerp(this.at, this.aside, go / d); return false; }
      return true;
    }
    if (this.alt > LOOK_M || this.alt < LOOK_M - 3 || this.lights()) { this.lookUntil = 0; return true; }
    if (!this.lookUntil) this.lookUntil = now + LOOK_MS;
    else if (now >= this.lookUntil) {
      this.lookUntil = 0;
      if (++this.looks >= LOOKS) { const n = this.world.nests.get(this.spec.nest)!; this.aside = n.safePlace ? this.world.frame.toXY(n.safePlace) : { x: this.pad.x + n.dir.x * 14, y: this.pad.y + n.dir.y * 14 }; }
    }
    return false;
  }
  /** Calculated for the approach: 45 mm at most. Its own dice, so that the rest of a scene does not depend on it. */
  private standsAt(): number { return Math.round(45 * (((this.spec.shortId * 7919 + Math.round(this.battery * 1000)) % 997) / 997)); }
  private fly(dt: number, now: number, windMs: number): void {
    const m = this.model;
    let airSpeed = windMs;
    if (this.mode === "takeoff") {
      this.alt = Math.min(this.layer, this.alt + m.climbMs * dt);
      if (this.alt >= this.layer) { this.setMode("route", now); this.steer(); }
    } else if (this.mode === "landing" && !this.goesDown(dt, now)) {
      this.speed = 0;
    } else if (this.mode === "landing") {
      this.alt = Math.max(0, this.alt - (this.alt > 5 ? m.sinkMs : 0.7) * dt);
      if (this.alt <= 0) {
        this.beside = this.aside; this.offMm = this.aside ? undefined : this.standsAt(); this.aside = null; this.looks = 0;
        this.at = this.pad; this.leg = [this.pad, this.pad]; this.homeward = null; this.way = null; this.speed = 0; this.landedWith = this.battery; this.light = this.speaker = false; this.gnssError = { x: 0, y: 0 }; this.baro = 0;
        if (this.returnOrder !== null) { this.reply(this.returnOrder, RESULT.done, this.beside ? 1 : 0); this.returnOrder = null; }
        this.setMode("nest", now);
      }
    } else {
      /* Another height than the one it has, given in flight. Away from its landing place the server never does it, but the order allows it. */
      if (this.mission && this.mode !== "hold" && this.alt !== this.layer) this.alt = this.alt < this.layer ? Math.min(this.layer, this.alt + m.climbMs * dt) : Math.max(this.layer, this.alt - m.sinkMs * dt);
      const want = groundSpeed(m, windMs, this.mission && this.mode !== "return" ? Math.min(this.mission.speed, m.max_ms) : m.cruise_ms);
      if (!this.mission || Math.abs(this.alt - this.layer) <= 1) this.levelling = false;
      const next = this.levelling ? undefined : this.path[0];
      if (next) {
        this.braking = false;
        /* What is left at the end of this step: with what is left now it would come to the corner too fast. */
        const left = Math.max(0, dist(this.at, next) - this.speed * dt);
        this.speed = Math.min(want, this.speed + ACCEL * dt, Math.sqrt((this.path.length > 1 || this.passing ? CORNER_MS : 0.6) ** 2 + 2 * ACCEL * left));
        let go = this.speed * dt;
        while (go > 0 && this.path[0]) {
          const p = this.path[0], d = dist(this.at, p);
          if (d > 0.01) this.heading = bearing(this.at, p);
          if (d <= go) { this.at = p; go -= d; this.path = this.path.slice(1); this.leg = [p, this.path[0] ?? p]; } else { this.at = { x: this.at.x + ((p.x - this.at.x) * go) / d, y: this.at.y + ((p.y - this.at.y) * go) / d }; go = 0; }
        }
        airSpeed = this.speed + windMs * 0.6;
      } else if (this.braking) {
        /* Straight on, as it was going. Before a corner it was already slow, so it leaves its line by less than 2 m. */
        this.speed = Math.max(0, this.speed - ACCEL * dt);
        const a = (this.heading * Math.PI) / 180;
        this.at = { x: this.at.x + Math.sin(a) * this.speed * dt, y: this.at.y + Math.cos(a) * this.speed * dt };
        this.braking = this.speed > 0;
        airSpeed = this.speed + windMs * 0.6;
      } else {
        this.speed = 0;
        if (this.look && this.mode !== "return") this.heading = bearing(this.at, this.look);
      }
      if (!this.path.length) { if (this.mode === "return") { this.homeward = []; this.setMode("landing", now); } /* Like Ave: it is there when its height is right too. */ else if (!this.mission || this.mode === "hold" || Math.abs(this.alt - this.layer) <= 1) this.arrived(now); }
    }
    this.battery = Math.max(0, this.battery - drain(m, airSpeed) * dt);
    if (this.mode === "nest") { this.offset = { x: 0, y: 0 }; return; }
    const pull = Math.min(0.25, 0.01 * windMs), keep = Math.exp(-dt / 3);
    this.offset = { x: clamp(this.offset.x * keep + this.rng.gauss() * pull * Math.sqrt(dt), 1), y: clamp(this.offset.y * keep + this.rng.gauss() * pull * Math.sqrt(dt), 1) };
  }

  /** What Ave decides by itself, once a second. */
  private watch(now: number, windMs: number): void {
    if (now < this.checkAt) return;
    this.checkAt = now + 1000;
    if (this.battery <= 1 && this.mode !== "landing") { this.setMode("fault", now); return; }
    if (this.returning || this.mode === "takeoff") return;
    if (this.battery <= reserve(this.model, pathLength([this.at, ...this.wayHome()]), this.alt, windMs) + TRIGGER_PCT) { this.goHome(now); return; }
    if (this.model.cells && this.cellsC >= this.model.cells.home) { this.goHome(now); return; }
    /* Link lost: it waits where it is. If the link comes back it goes on with what it was doing; if not, it goes home, and then nothing stops it but an order. */
    if (now - this.lastHeard > LINK_LOST_MS) {
      if (this.mode !== "lost") { this.stopped = { mission: this.mission, path: this.path, mode: this.mode, waitUntil: this.waitUntil }; const leg = this.leg; this.stop(); this.leg = leg; this.lostSince = now; this.setMode("lost", now); }
      else if (now - this.lostSince > LOST_WAIT_MS) this.goHome(now);
    } else if (this.mode === "lost") {
      const s = this.stopped;
      this.stopped = null;
      this.mission = s?.mission ?? null; this.path = s?.path ?? []; this.waitUntil = s?.waitUntil ?? 0;
      this.setMode(s?.mode ?? "hold", now);
    }
    /* Without a trustworthy position it stops, and if it does not improve it leaves by its other sensors. */
    if (this.gnssJammed) {
      if (!this.jamSince) { this.jamSince = now; this.stop(); this.setMode("hold", now); }
      else if (now - this.jamSince > 8000) { this.jamSince = 0; this.goHome(now); }
    } else this.jamSince = 0;
  }
}
/** No-fly zones as they are loaded on board: the margin is inside them already. The server keeps 15 m, so what it sends always fits. */
export const NO_FLY_ON_BOARD_M = 10;
export const onBoard = (w: World): Poly[] => w.zones.filter((z) => z.kind === "no_fly").map((z) => inflate(z.poly, NO_FLY_ON_BOARD_M));
/** The circle of an ORBIT as the drone flies it, from the nearest point on. The server uses it too, to know the lines. */
export function orbitRing(c: P, radius: number, from: P): P[] {
  const ring = radius < 8 ? [c] : circle(c, radius, 12), first = ring.reduce((b, p, i) => (dist(p, from) < dist(ring[b]!, from) ? i : b), 0);
  return [...ring.slice(first), ...ring.slice(0, first)];
}
const clamp = (v: number, m: number) => Math.max(-m, Math.min(m, v));
