/**
 * Bandada, the swarm engine: who goes where, who takes over from whom, and who goes to look at an alert.
 * It knows of the drones only what they said by radio. It proposes; a person decides what an incident is.
 */
import { LEVEL, MOVES, STEP, ahead, turned } from "./steps.ts";
import { PatrolLog } from "./watch.ts";
import { LEAVE_AGAIN_MS, LEAVE_S, OPEN_S, type Shells } from "./shells.ts";
import type { AlertClass, Drone, Incident, LatLon, Live, Nest, NestPlace, Order, OrderRequest, PatrolWatch, Rehearsal, StepCheck, StepMove, StepRequest, Route, Sensor, Sentinel, ShellState, SimEvent, Site, Snapshot } from "@oroneta/contract";
import { DIRECTION_ONLY, RESULT, TYPE, TrinoError, decodeAlert, decodeReply, decodeState, encodeHome, encodeRoute, type Alert, type OrderBody, type RoutePoint, type State, type TrinoCharge } from "@oroneta/trino";
import { type Airspace, AirspaceBook } from "./airspace.ts";
import { CoverageMap } from "./coverage.ts";
import { VIDEO_RANGE_M, withoutPicture } from "./video.ts";
import { Corridors, Lease, homeWay, loadLease, saveLease, track, type SavedLease, type Track } from "./corridors.ts";
import { Dispatch, RESULT_TEXT, type SavedOrder, type Target } from "./dispatch.ts";
import { onBoard, orbitRing } from "./ave.ts";
import { SEP_V, layers } from "./separation.ts";
import { TRIGGER_PCT, climbS, drain, flightPct, groundSpeed, reserve } from "./energy.ts";
import type { Field, Standing, Uplink } from "./field.ts";
import { bearing, dist, edgeDist, inside, pathLength, type P, type Poly } from "./geo.ts";
import { Rng } from "./rng.ts";
import type { DroneSpec, Model, World } from "./site.ts";

const ENGINE = "Bandada";
/** With its proposal ready, how long a drone stays above while a person decides. Then it is free, and anyone can ask for another look. */
const WAIT_CONFIRM_MS = 8 * 60_000, WAIT_DISMISS_MS = 45_000;
const STALE_MS = 90_000, PAUSE_MS = 10 * 60_000, LOOK_MS = 75_000, /** A round with more than this without seeing does not count. */ UNSEEN_MS = 30_000, /** The cameras have to see for this long before we say so. */ SURE_MS = 60_000, /** A drone sees it, but no second kind of sensor does: after this time a person decides. */ UNSURE_MS = 180_000;
/** After a landing the engine leaves a drone alone until it has at least this. A person may still use it. */
const READY_PCT = 88, WAKE_TTL_S = 120;
/** Time that a corner costs over flying straight on, from the simulated drones. */
const CORNER_S = 1.3;
/** A Centinela is heard well up to here. The mean range of the flock layer is 1021 m. */
const TOWER_REACH_M = 800;
/** With the last piece of a patrol done, how long a drone waits in the air for free lines to the next one. */
const NO_LINES_MS = 90_000;
/** Longer without a word, and a drone does not count as being on its patrol. */
const HEARD_MS = 30_000;
/** Two radios. Without a word on the flock for this long, it is lost for us: in the air it speaks every 5 s, in the nest every 30 s. On the backbone it speaks at least every 5 minutes. */
/** Room around a drone that a person flies by hand, and half of it above and below. */
const PILOT_ROOM_M = 80;
const FLOCK_LOST_MS = 30_000, FLOCK_LOST_NEST_MS = 75_000, FAR_LOST_MS = 11 * 60_000, CALL_MS = 50_000;
/** Nothing accepted from a drone for this long, and the flock brings an older time: its clock jumped. The flock does not keep messages for minutes. */
const CLOCK_JUMP_MS = 60_000;
/** The time that a state carries, 16 bits of seconds, against the clock of the server: made up to 15 s ago, or 5 s ahead. */
const fresh = (time: number, now: number): boolean => ((Math.floor(now / 1000) - time + 5) & 0xffff) <= 20;
/** Further than this from all its lines, by its own report: something is wrong. */
const AWAY_M = 8;
/** Still at the end of its GO for this long: its "done" got lost. */
const DONE_LOST_MS = 10_000;
/** The same alert can come twice, by each radio. */
/** Somebody still has to decide it or close it. It is never left out, however old. */
export const unfinished = (i: Incident): boolean => i.state === "new" || i.state === "verifying" || i.inProgress === true;
const SAME_ALERT_MS = 30 * 60_000;
const NO_CHARGE: Partial<Record<TrinoCharge, string>> = { cold: "The battery is too cold to charge", hot: "The battery is too hot to charge", battery: "Something is wrong with the battery, so it does not charge", feet: "It does not touch the charging plates well", cutoff: "The charge board cut the current" };
/** Two directions, or a direction and a place, are about the same thing if they differ by less than this. */
const IN_LINE_DEG = 12;
/** The stress test goes up to here (scripts/stress.ts). More have never been tried, so the server does not allow them, whatever the site says. */
const TESTED_DRONES = 100;
/** Patrols that look for a drone in the same second. With 100 of them at once, the server would stop for a while. */
const SEARCHES = 5;

interface Job { duty: string; phase: "called" | "on"; since: number; entry: P }
/** What an order makes a drone fly: the points of the work, and the order itself once the height is known. */
interface Shape { work: (air: Airspace, from: P) => P[] | null; repeats: boolean; body: (alt: number) => OrderBody; /** Another height than the one that the drone has. */ alt?: number; /** Where it ends, when that depends on where the drone stops. */ goal?: () => P; /** Seconds to wait at each point of the work. */ holds?: number[] }
/** What travels for a flight: the order, its route if it has one, and its reserved way home. */
type Flown = Pick<Target, "body" | "route"> & { home: Uint8Array[] };
/** What a drone does when it gets to where the last order took it. */
interface Then { lease: Lease; at: P; go: () => void }
type Ways = NonNullable<Drone["link"]["ways"]>;
interface Known {
  /** Number of the last order that it accepted. */ obeyed: number;
  /** The height that it has now, or likes best. */ layer: number; directAt: number; /** When each radio of its own was last heard, and by whom. */ ways: Ways; /** What is said about its radios now, and when it was last called by the backbone. */ warned: string; calledAt: number; next: Shape | null; then: Then | null; /** It holds here and looks at the incident: there is no free circle around it. */ watch: P | null; /** Holding since. */ waitFrom: number; retryAt: number; off: boolean; /** Why it does not charge. */ noCharge?: string | undefined;
  spec: DroneSpec; model: Model; air: Airspace; state: State | null; xy: P; at: number; /** When it said that: `at` is when we heard it. */ said: number; /** The time of that state by its own clock, 16 bits of seconds, and whether that clock went right. */ clock: { time: number; agrees: boolean } | null;
  link: Drone["link"]; /** Since when a person has it on a hand controller. */ pilotAt: number; /** Since when it is on the safe place next to its nest, and not on it. */ beside: number; /** Since when its nest knows that it is going to leave, and when we said it last. */ leaveAt: number; leaveTold: number; /** Since when it says that it is on the ground. */ downAt: number; job: Job | null; restUntil: number; target?: P; manual: string | null; /** The order that `manual` comes from. */ manualId: string;
  /** Somebody moves it by steps. `aim`: when it was last told to turn its nose back, and how many times. */ steps: { by: string; until: number; heading: number; order: Order | null; aim: { at: number; n: number } } | null; ended: { at: number; why: string } | null;
  /** Its last flight order was a circle, so "observe" means moving. */ circling: boolean; /** Its cameras do not see: since when, and since when they see again. */ blind: { since: number; again: number } | null; /** Milliseconds of this piece of patrol without seeing. */ unseen: number; idleSince: number; recalledAt: number;
}
interface Duty { id: string; kind: "patrol" | "verify" | "relay"; label: string; crew: string[]; since: number; routeId?: string; incident?: string; at?: P; dueAt: number; releaseAt: number; gapAt: number; observedSince: number; seq: number; reliefAt: number; everOn: boolean; /** Milliseconds with a drone there, and none that sees. */ blindMs?: number }

export interface BandadaHooks { push(m: Live): void; log(actor: string, action: string, detail: Record<string, unknown>): void; saveIncident(i: Incident): void; saveOrder(o: SavedOrder): void; saveLeases(drone: string, list: SavedLease[]): void }
export class Refused extends Error { readonly status: number; /** The largest step in metres that would fit. */ readonly fits: StepCheck["fits"]; constructor(message: string, status = 422, fits?: StepCheck["fits"]) { super(message); this.status = status; this.fits = fits; } }

const NO_PICTURE = "No live picture there: video does not reach that place. The drone records it, and its alerts arrive.";
const FAMILY: Record<AlertClass, number> = { person: 1, intrusion: 1, vehicle: 1, fire: 2, smoke: 2, hotspot: 2, vessel: 3, object_in_water: 3, tamper: 4, interference: 5 };
const WHAT: Record<AlertClass, string> = { person: "Person", vehicle: "Vehicle", vessel: "Vessel without identification", fire: "Fire", smoke: "Smoke", intrusion: "Person in a restricted area", object_in_water: "Possible person in the water", hotspot: "Hot spot", tamper: "A Centinela does not answer. Possible tampering", interference: "Satellite positioning is being disturbed" };
/** The same, for what a drone is doing: "Checking the smoke at the Container Yard". */
const THE: Record<AlertClass, string> = { person: "the person", vehicle: "the vehicle", vessel: "the vessel", fire: "the fire", smoke: "the smoke", intrusion: "the intrusion", object_in_water: "the person in the water", hotspot: "the hot spot", tamper: "the tower that does not answer", interference: "the interference" };
/** How long the drone stays above after a person confirms, and after they ask it to stay. */
const STAY_MS = 120_000, STAY_MORE_MS = 5 * 60_000;
/** After "False alarm", repeats from what a person has already judged stay quiet there. Fire and smoke wait only this short time, and never when somebody else sees them. */
const QUIET_MS = 10 * 60_000, QUIET_FIRE_MS = 2 * 60_000, QUIET_M = 150, /** Points of confidence more: clearly surer than what was judged. */ SURER = 15;
/** Before "in progress" existed, confirming also closed. What was confirmed this recently in an old database may still be going on: a person says when it is over. */
const RECENT_MS = 12 * 3600_000;
export const mayGoOn = (i: Incident, now: number): boolean => i.state === "confirmed" && !i.inProgress && !i.closedAt && now - (i.decidedAt ?? 0) < RECENT_MS;
const EYE: Record<Sensor, string> = { camera: "camera", thermal: "thermal camera", camera360: "360 camera", radio: "radio", other: "sensor" };

export class Bandada {
  readonly known = new Map<string, Known>();
  readonly incidents: Incident[] = [];
  readonly routes: Route[];
  readonly coverage: CoverageMap;
  readonly dispatch: Dispatch;
  readonly handovers: { at: number; duty: string; from: string; to: string }[] = [];
  now: number;
  private readonly world: World; private readonly field: Field; private readonly hooks: BandadaHooks; private readonly rng: Rng;
  private readonly sentinels: Sentinel[];
  private readonly duties = new Map<string, Duty>();
  private pausedUntil = 0;
  private plans: Standing[] = [];
  private radioRoute = 0;
  /** Number of the last HOME. It starts at the time, so that a restart does not repeat the ones just used. */
  private radioWay: number;
  private incidentN: number;
  private readonly startedAt: number;
  private nestKey = "";
  private lastEvents = "";
  private coverageAt = 0;
  private relayAt = 0;
  private searches = 0;
  readonly corridors: Corridors;
  private readonly book: AirspaceBook;
  private readonly heights: number[];
  private readonly noGo: Poly[];
  /** Heights that only the Centinelas use, when they are left alone. */
  private standby = new Set<number>();
  private readonly kept = new PatrolLog();
  /** How many times there were no free lines for a flight, for the tests. */
  noLines = 0;

  constructor(world: World, book: AirspaceBook, field: Field, hooks: BandadaHooks, o: { now: number; seed: number; incidents?: Incident[]; routes?: Route[]; removedRoutes?: string[]; orders?: SavedOrder[]; leases?: SavedLease[] }) {
    this.book = book; this.heights = layers(world.maxAltM); this.noGo = onBoard(world);
    this.corridors = new Corridors((drone, list) => hooks.saveLeases(drone, list.map(saveLease)));
    this.world = world; this.field = field; this.hooks = hooks; this.now = this.startedAt = o.now; this.rng = new Rng(o.seed ^ 0xb4d); this.radioWay = Math.floor(o.now / 1000) % 65535;
    this.sentinels = world.contractSentinels();
    /* A real one is there when it has connected. */
    if (field.kind === "gateway") for (const s of this.sentinels) s.online = s.internet = false;
    this.routes = [...world.file.routes.filter((r) => !o.removedRoutes?.includes(r.id)).map((r) => ({ ...r })), ...(o.routes ?? [])];
    for (const l of o.leases ?? []) if (world.byId.has(l.drone)) this.corridors.take(loadLease(l));
    this.incidents.push(...(o.incidents ?? []));
    this.incidentN = this.incidents.reduce((m, i) => Math.max(m, Number(i.id.slice(2)) || 0), 0);
    for (const spec of world.drones) {
      const air = book.get(spec);
      this.known.set(spec.id, { pilotAt: 0, beside: 0, downAt: 0, leaveAt: 0, leaveTold: -Infinity, manualId: "", steps: null, ended: null, circling: false, blind: null, unseen: 0, obeyed: 0, layer: spec.layerM, directAt: 0, ways: { bandada: null, troncal: null }, warned: "", calledAt: 0, next: null, then: null, watch: null, waitFrom: 0, retryAt: 0, off: false, spec, model: world.model(spec), air, state: null, xy: air.pad, at: 0, said: 0, clock: null, link: { via: null, hops: 0, snr: 0, lastHeard: 0, layer: null }, job: null, restUntil: 0, manual: null, idleSince: 0, recalledAt: 0 });
    }
    this.coverage = new CoverageMap(world);
    this.coverage.rebuild(this.outdoor());
    this.dispatch = new Dispatch(field, { mayLeave: (d) => this.mayLeave(this.known.get(d)!), towersFor: (d) => this.towersFor(this.known.get(d)!), obeyed: (d, id) => { this.known.get(d)!.obeyed = id; }, shadowed: (d) => this.shadowed(this.known.get(d)!), farFirst: (d) => this.farFirst(this.known.get(d)!), changed: (order) => { hooks.push({ t: "order", data: order }); hooks.saveOrder(this.dispatch.save(order)); }, result: (order, drone, result, lease, beside) => this.answered(order, drone, result, lease, beside) }, o.now);
    this.dispatch.restore((o.orders ?? []).filter((x) => x.legs.every((l) => world.byId.has(l.drone))), (drone, ids) => this.corridors.of(drone).find((l) => ids.some((id) => l.ids.includes(id))));
    field.events = {
      uplink: (u) => this.uplink(u), txDone: (tag, ok) => this.dispatch.txDone(tag, ok, this.now), sentinel: (id, c) => this.sentinelChanged(id, c),
      hops: (h) => hooks.push({ t: "hops", data: h.map((x) => ({ ...x, from: this.nodeName(x.from), to: this.nodeName(x.to) })) }),
    };
    this.syncDuties();
    /* What was open when the last server stopped still needs a look and a decision. */
    for (const i of this.incidents) if (mayGoOn(i, o.now)) { i.inProgress = true; hooks.saveIncident(i); }
    /* No drone is above it any more. */
    for (const i of this.incidents) if (i.state === "confirmed" && (i.assigned.length || i.stayUntil)) { i.assigned = []; delete i.stayUntil; }
    for (const i of this.incidents) if (i.state === "new" || i.state === "verifying") { i.assigned = []; if (!i.proposal && !i.directionOnly) this.dutyFor(i); this.describe(i); }
  }

  private outdoor(): Route[] { return this.routes.filter((r) => !r.models?.every((m) => m === "QN020") || !r.models.length); }
  private nodeName(node: string): string { return node.startsWith("D") ? (this.world.byShort.get(Number(node.slice(1)))?.id ?? node) : node; }
  private name(id: string): string { return this.world.byId.get(id)?.name ?? this.sentinels.find((s) => s.id === id)?.name ?? id; }
  private toLL(p: P): LatLon { return this.world.frame.toLatLon(p); }
  private online(): boolean { return this.sentinels.some((s) => s.online && s.internet); }
  private towersFor(k: Known): Sentinel[] {
    const p = this.position(k), score = (s: Sentinel) => (s.id === k.link.via && this.now - k.link.lastHeard < 20_000 ? -1 : dist(this.world.frame.toXY(s.pos), p));
    return this.sentinels.filter((s) => s.online && s.internet).sort((a, b) => score(a) - score(b));
  }

  /** Heard only through a drone that relays, or a Centinela without the site network. */
  private shadowed(k: Known): boolean { return k.model.radios < 2 && k.link.layer === "troncal" && this.now - k.link.lastHeard < 60_000; }

  /** An order begins by the backbone if the flock has not brought the drone for a while, or no working Centinela is near it: there ARIS needs up to 8 s on the flock to say that a message was lost. */
  private farFirst(k: Known): boolean {
    return k.model.radios === 2 && (this.flockLost(k) || !this.sentinels.some((s) => s.online && dist(this.world.frame.toXY(s.pos), k.xy) < TOWER_REACH_M));
  }
  /** With two radios: heard on the backbone after the last time on the flock, which is long ago. */
  private flockLost(k: Known): boolean {
    const { bandada: near, troncal: far } = k.ways;
    return k.model.radios === 2 && far !== null && far.at > (near?.at ?? 0) && this.now - (near?.at ?? 0) > (k.state?.mode === "nest" ? FLOCK_LOST_NEST_MS : FLOCK_LOST_MS);
  }
  private radioWarning(k: Known): string {
    if (k.model.radios < 2 || !k.state) return "";
    const near = k.ways.bandada?.at ?? 0, far = k.ways.troncal?.at ?? 0;
    if (this.flockLost(k)) return this.now - far < FAR_LOST_MS ? "Flock lost, on the backbone" : "";
    return this.now - Math.max(far, this.startedAt) > FAR_LOST_MS && this.now - near < FLOCK_LOST_NEST_MS ? "Backbone radio not heard. Only the flock reaches it" : "";
  }
  /** Says when one of the two radios goes and comes back, and calls by the backbone a drone in the air that the flock does not hear. */
  private radios(k: Known): void {
    if (k.model.radios < 2 || !k.state) return;
    const w = this.radioWarning(k);
    if (w !== k.warned) { this.hooks.log(k.spec.name, w || "Both radios are heard", {}); k.warned = w; }
    if (k.state.mode === "nest" || !this.online() || this.now - (k.ways.bandada?.at ?? 0) < FLOCK_LOST_MS || this.now - k.at > FAR_LOST_MS || this.now - k.calledAt < CALL_MS) return;
    k.calledAt = this.now;
    const [lat, lon] = this.toLL(this.position(k));
    this.dispatch.call({ drone: k.spec.id, shortId: k.spec.shortId, lat, lon }, this.now);
  }

  /* ---- what the radio says ---- */

  private uplink(u: Uplink): void {
    try {
      if (u.type === TYPE.state) this.heardState(decodeState(u.bytes), u);
      else if (u.type === TYPE.reply) { const r = decodeReply(u.bytes); this.dispatch.reply(r, u.hops, Math.round(u.at)); }
      else if (u.type === TYPE.alert) this.heardAlert(decodeAlert(u.bytes));
    } catch (e) { if (!(e instanceof TrinoError)) throw e; }
  }
  private heardState(s: State, u: Uplink): void {
    const spec = this.world.byShort.get(s.shortId), k = spec && this.known.get(spec.id);
    if (!k) return;
    /* Said by its own radio, and not again by somebody. That it speaks counts even if what it says is already known. */
    const own = u.layer === "bandada" || u.from === s.shortId;
    if (own && u.at > (k.ways[u.layer]?.at ?? 0)) k.ways[u.layer] = { at: u.at, via: u.sentinel };
    /* Several towers hear the same message: keep the strongest. */
    if (u.at <= k.at && u.snr <= k.link.snr) return;
    if (u.at < k.at) return;
    /* ARIS can deliver an old one after a newer one. Whoever says it again may have kept it for 10 s. */
    const said = u.at - u.latencyMs - (own ? 0 : 10_000);
    if (own && said < k.said - 1000) return;
    /* A full backbone can keep a state for minutes. Its own time says so; without one, while the flock is heard, that it follows an older order. */
    const agrees = s.time !== undefined && fresh(s.time, this.now);
    if (s.time !== undefined && k.clock) {
      const older = (k.clock.time - s.time) & 0xffff, corrected = agrees && !k.clock.agrees, jumped = u.layer === "bandada" && this.now - k.at > CLOCK_JUMP_MS;
      if (older >= 1 && older <= 0x7fff && !corrected && !jumped) return;
    } else if (u.layer === "troncal" && this.now - (k.ways.bandada?.at ?? 0) < 15_000 && s.lastOrder !== undefined && s.lastOrder < (k.state?.lastOrder ?? 0)) return;
    /* Said again by somebody: older than what we heard straight from it. */
    if (!own) { if (this.now - k.directAt < 9000 || u.at - u.latencyMs - 1000 < k.at || u.latencyMs > 10_000) return; } else k.directAt = u.at;
    const was = k.state?.mode, op = this.dispatch.opOf(s.lastOrder);
    if (op && op !== "LOOK" && op !== "SIGNAL") k.circling = op === "ORBIT";
    /* Ave also says "observe" when it stays in a place and has looked at something before. For every rule here that is a hold. */
    if (s.mode === "observe" && !k.circling && (op || s.speed <= 0.5)) s.mode = "hold";
    k.state = s; k.at = u.at; k.said = said;
    if (s.time !== undefined) k.clock = { time: s.time, agrees };
    /* Somebody has put it back. The safe place is 5 m from the nest or more. */
    if (k.beside && s.mode === "nest" && s.lat !== undefined && this.now - k.beside > 60_000 && dist(this.world.frame.toXY([s.lat, s.lon!]), k.air.pad) < 3) { k.beside = 0; this.hooks.log(k.spec.name, "Back on its nest", {}); }
    this.sight(k);
    if (Boolean(s.pilot) !== k.pilotAt > 0) this.piloted(k, Boolean(s.pilot));
    if (s.lat !== undefined && s.lon !== undefined) k.xy = this.world.frame.toXY([s.lat, s.lon]);
    /* The backbone of a drone that the flock hears well is only a sign of life: its link is the flock. */
    if (u.layer === "troncal" && this.now - (k.ways.bandada?.at ?? 0) < 15_000) k.link = { ...k.link, lastHeard: u.at };
    else k.link = { via: u.sentinel, hops: u.hops, snr: u.snr, lastHeard: u.at, layer: u.layer };
    const flying = s.mode !== "nest", trouble = s.charge && NO_CHARGE[s.charge];
    if (trouble && trouble !== k.noCharge) this.hooks.log(k.spec.name, "It does not charge", { why: trouble });
    k.noCharge = trouble;
    if (s.mode !== "hold") k.waitFrom = 0; else k.waitFrom ||= this.now;
    this.corridors.heard(k.spec.id, { at: u.at, lastOrder: s.lastOrder, nest: !flying, out: s.mode === "route" || s.mode === "observe" || s.mode === "hold", pos: k.xy, alt: s.alt });
    if (s.lastOrder !== undefined) this.dispatch.follows(s.shortId, s.lastOrder, said, u.hops, this.now);
    if (s.lastOrder !== undefined && s.mode === "hold" && s.speed <= 0.5 && this.now - k.waitFrom > DONE_LOST_MS) this.dispatch.arrived(s.shortId, s.lastOrder, (at) => dist(this.world.frame.toXY(at), k.xy) < 15, u.hops, this.now);
    this.follow(k);
    /* Its answer comes with this state, and says whether it is on its nest or beside it: time for it to arrive. */
    if (flying) k.downAt = 0; else k.downAt ||= this.now;
    if (!flying && this.now - k.downAt > 8000) this.dispatch.landed(k.spec.id, this.now);
    if (was && was !== "nest" && s.mode === "nest") {
      /* Told to stop while it was taking off, it stays in its nest. The order of a person that comes after that stop is still on its way. */
      if (!k.manual || !this.dispatch.pending(k.manualId, k.spec.id)) { k.target = undefined; k.manual = null; }
      if (k.job) this.leaveDuty(k);
    }
    if (k.steps && ["return", "landing", "lost", "fault", "nest"].includes(s.mode)) this.endSteps(k, s.mode === "fault" ? "It reports a fault, so it is no longer yours to move." : s.mode === "lost" ? "It lost the link, so it comes home by itself." : "It is on its way home.");
    if (was !== s.mode && s.mode === "lost") this.hooks.log(k.spec.name, "Link lost", { note: "It returns to its nest by itself" });
    if (was !== s.mode && s.mode === "fault") this.hooks.log(k.spec.name, "Fault reported", {});
  }
  /** false only when it says so. A drone that says nothing about its cameras counts as one that sees. This changes what people are told, and never a flight. */
  private sees(k: Known): boolean { return k.state?.eyes !== "blind" && k.state?.eyes !== "off"; }
  private sight(k: Known): void {
    const m = k.state!.mode, eyes = k.state!.eyes, up = m !== "nest" && m !== "takeoff" && m !== "landing";
    /* In its nest they may rest. In the air they have to look. */
    if (eyes === "blind" || (eyes === "off" && up)) {
      if (!k.blind) { k.blind = { since: this.now, again: 0 }; this.hooks.log(k.spec.name, "Cameras do not see", { inTheAir: up }); }
      k.blind.again = 0;
    } else if (k.blind) {
      k.blind.again ||= this.now;
      if (this.now - k.blind.again < SURE_MS) return;
      this.hooks.log(k.spec.name, eyes === "off" ? "Cameras are resting" : "Cameras see again", { seconds: Math.round((k.blind.again - k.blind.since) / 1000) });
      k.blind = null;
    }
  }
  /** Its height and its map are those of the lines it flies on. And if it flies on none, or away from them, somebody has to know. */
  private follow(k: Known): void {
    const s = k.state!, l = this.corridors.of(k.spec.id)[0], out = s.mode !== "nest" && s.mode !== "takeoff" && s.mode !== "landing";
    k.layer = l?.confirmedAt ? l.alt : out && s.alt !== undefined ? Math.round(s.alt) : k.spec.layerM;
    k.air = this.book.get(k.spec, k.layer);
    if (!out || s.alt === undefined || s.lat === undefined) { k.off = false; return; }
    if (!l) {
      if ([...this.standby].some((h) => Math.abs(h - s.alt!) < 5)) return;
      const t = track(k.air, k.xy, [k.xy], false);
      if (t) { const own = new Lease(k.spec.id, k.layer, k.air.indoor, t, this.now); own.confirmedAt = this.now; this.corridors.take(own); this.hooks.log(ENGINE, "Drone in the air without reserved lines", { drone: k.spec.name, note: "Its way home is reserved now" }); }
      return;
    }
    /* An answer can get lost: until the drone says which order it follows, the lines of each are reserved for it. */
    const off = Math.min(...this.corridors.of(k.spec.id).map((x) => x.off(k.xy)));
    if (off < AWAY_M || k.air.indoor) { k.off = false; return; }
    if (!k.off) { k.off = true; this.hooks.log(ENGINE, "Drone away from its lines", { drone: k.spec.name, metres: Math.round(off) }); }
  }
  private sentinelChanged(id: string, c: { online?: boolean; internet?: boolean; dutyPct?: number }): void {
    const s = this.sentinels.find((x) => x.id === id);
    if (!s) return;
    Object.assign(s, c);
    if (c.online !== undefined) this.hooks.log(s.name, c.online ? "Centinela is back" : "Centinela does not answer", {});
    if (c.internet !== undefined) this.hooks.log(s.name, c.internet ? "Site network is back" : "Site network lost", c.internet ? {} : { note: "Its alerts go round by the backbone radio" });
    this.hooks.push({ t: "sentinels", data: this.sentinels });
  }
  /** Between two messages, where it should be by now. */
  private position(k: Known): P {
    const s = k.state;
    if (!s || s.speed < 0.3) return k.xy;
    const t = Math.min(6, Math.max(0, (this.now - k.at) / 1000)), a = (s.direction * Math.PI) / 180;
    return { x: k.xy.x + Math.sin(a) * s.speed * t, y: k.xy.y + Math.cos(a) * s.speed * t };
  }
  /** Wind for everyone, or for one drone: inside a warehouse there is none. */
  private wind(k?: Known): number { return k?.air.indoor ? 0 : this.field.windMs(); }
  private spareMin(k: Known): number {
    if (!k.state) return 0;
    /* It goes home from a corner of its line, not straight: some metres more. */
    const left = k.state.battery - reserve(k.model, k.air.homeDist(this.position(k)) + 60, k.layer, this.wind(k)) - TRIGGER_PCT;
    return Math.max(0, Math.round((left / drain(k.model, k.model.cruise_ms) / 60) * 10) / 10);
  }

  /* ---- alerts and incidents ---- */

  private place(p: P): string {
    const tower = this.sentinels.find((s) => dist(this.world.frame.toXY(s.pos), p) < 35);
    if (tower) return tower.name;
    const z = this.world.zoneAt(p, inside);
    if (z && z.kind !== "land" && z.name !== "Open sea") return z.kind === "building" ? z.name : `the ${z.name}`;
    let best = "", d = Infinity;
    for (const x of this.world.zones) if (["building", "restricted", "no_fly"].includes(x.kind) && !x.name.startsWith("Stack")) { const e = edgeDist(p, x.poly); if (e < d) { d = e; best = x.name; } }
    return d < 250 ? `near ${best}` : "in the port waters";
  }
  private at(p: P): string { const s = this.place(p); return /^(near|in) /.test(s) ? s : `at ${s}`; }
  /** By drone and number: when it came. */
  private readonly alerts = new Map<string, number>();
  private heardAlert(a: Alert): void {
    /* A late copy must not open again what a person has closed. */
    const key = `${a.shortId}/${a.id}`;
    for (const [x, at] of this.alerts) { if (this.now - at < SAME_ALERT_MS) break; this.alerts.delete(x); }
    if (this.alerts.has(key)) return;
    this.alerts.set(key, this.now);
    const p = this.world.frame.toXY([a.lat, a.lon]), by = this.world.byShort.get(a.shortId)?.id ?? this.world.sentinels.find((s) => s.shortId === a.shortId)?.id;
    if (!by) return;
    const drone = this.known.get(by), from = drone ? this.position(drone) : this.world.frame.toXY(this.sentinels.find((s) => s.id === by)!.pos), blind = a.errorM === DIRECTION_ONLY;
    const way = blind && dist(from, p) > 1 ? bearing(from, p) : undefined;
    /* Metres from the alert to an incident. When one of the two is only a direction, they match if they are in line. */
    const inLine = (x: number | undefined, y: number) => x !== undefined && Math.abs(((x - y + 540) % 360) - 180) <= IN_LINE_DEG;
    const near = (i: Incident): number => {
      const q = this.world.frame.toXY(i.pos);
      if (blind && i.directionOnly) return dist(from, q) < 30 && (way === undefined ? i.bearing === undefined : inLine(i.bearing, way)) ? 0 : Infinity;
      if (blind) return inLine(way, bearing(from, q)) ? 0 : Infinity;
      return i.directionOnly ? (inLine(i.bearing, bearing(q, p)) ? 0 : Infinity) : dist(q, p);
    };
    const at = a.time * 1000;
    const open = this.incidents.filter((i) => i.state === "new" || i.state === "verifying" || (i.state === "confirmed" && !i.closedAt && at - (i.decidedAt ?? 0) < 20 * 60_000));
    const same = open.find((i) => i.assigned.includes(by) && near(i) < 250) ?? open.find((i) => FAMILY[i.class] === FAMILY[a.class] && near(i) < (FAMILY[i.class] === 3 ? 500 : 200));
    /* Seen before a person closed it, and heard after. What is seen later is new. */
    const over = this.incidents.some((i) => i.closedAt !== undefined && at <= i.closedAt && FAMILY[i.class] === FAMILY[a.class] && near(i) < 200);
    if (!same && (over || this.quiet(a, by, at, near))) return;
    const source = { by, sensor: a.sensor, confidence: a.confidence, at };
    if (same) {
      if (!blind && same.directionOnly) this.located(same, p, a.errorM);
      else if (!blind && same.errorM !== undefined) same.errorM = Math.min(same.errorM, a.errorM);
      if (a.class !== same.class && FAMILY[a.class] === FAMILY[same.class] && same.class !== "intrusion" && a.confidence > Math.max(...same.sources.map((s) => s.confidence))) same.class = a.class;
      if (!blind && same.class === "vessel" && near(same) > 80 && !same.proposal && by.startsWith("CN")) this.moved(same, p);
      const old = same.sources.find((s) => s.by === by && s.sensor === a.sensor);
      if (old) { old.confidence = Math.max(old.confidence, a.confidence); old.first ??= old.at; old.at = Math.max(old.at, at); if (same.state === "confirmed" || same.proposal) return; } else same.sources.push(source);
      this.weigh(same);
      this.saveIncident(same);
      if (!old) this.hooks.log(this.name(by), "Alert added to incident", { incident: same.id, sensor: EYE[a.sensor], confidence: a.confidence });
      return;
    }
    const i: Incident = { id: `I-${String(++this.incidentN).padStart(4, "0")}`, class: a.class, confidence: a.confidence, pos: this.toLL(blind ? from : p), at, state: "new", sources: [source], assigned: [], summary: "", ...(blind ? { directionOnly: true, ...(way === undefined ? {} : { bearing: Math.round(way) % 360 }) } : { errorM: a.errorM }) };
    if (!blind) this.setZone(i, p);
    this.incidents.push(i);
    this.weigh(i);
    this.saveIncident(i);
    this.hooks.log(this.name(by), "Incident opened", { incident: i.id, class: i.class, confidence: a.confidence, where: blind ? this.towards(i) : this.place(p) });
    /* Nobody is sent to a direction. The operator can send a drone, or it waits for somebody who sees the place. */
    if (!blind) this.dutyFor(i);
  }
  /** What a person marked here as a false alarm is not opened again by the same thing seen by the same eyes. Each one is logged once, so that nothing is hidden. */
  private readonly quieted = new Set<string>();
  private quiet(a: Alert, by: string, at: number, near: (i: Incident) => number): boolean {
    const judged = this.incidents.filter((i) => i.state === "dismissed" && FAMILY[i.class] === FAMILY[a.class] && near(i) < QUIET_M);
    const knew = (i: Incident) => i.sources.some((s) => s.by === by);
    /* A late copy of what was already there when the person decided. */
    if (judged.some((i) => at <= (i.decidedAt ?? 0) && (i.quietUntil === undefined || knew(i)))) return true;
    const still = judged.filter((i) => i.quietUntil !== undefined && at < i.quietUntil), last = still.at(-1);
    if (!last) return false;
    /* Fire: for another device, only so that a place opens at most one incident every two minutes. */
    const fire = FAMILY[a.class] === FAMILY.fire;
    if (fire ? !still.some(knew) && still.every((i) => at - Math.max(i.at, ...(i.history ?? []).map((h) => h.at)) >= QUIET_FIRE_MS) : !still.some(knew) || a.confidence >= Math.max(...still.flatMap((i) => i.sources.map((s) => s.confidence))) + SURER) return false;
    if (!this.quieted.has(last.id)) {
      this.quieted.add(last.id);
      this.hooks.log(this.name(by), "Alerts kept quiet", { incident: last.id, class: a.class, confidence: a.confidence, note: fire ? "Marked as a false alarm here. If it is still seen after 2 minutes, it opens again" : "Marked as a false alarm here less than 10 minutes ago" });
    }
    return true;
  }
  private setZone(i: Incident, p: P): void { const z = this.world.zoneAt(p, inside); if (z && z.name !== "Open sea" && z.kind !== "land") i.zone = z.name; }
  private towards(i: Incident): string { return i.bearing === undefined ? `somewhere around ${this.name(i.sources[0]!.by)}` : `at ${i.bearing} degrees from ${this.name(i.sources[0]!.by)}, distance not known`; }
  /** Somebody has seen the place of what was only a direction. */
  private located(i: Incident, p: P, errorM: number): void {
    delete i.directionOnly; delete i.bearing;
    i.pos = this.toLL(p); i.errorM = errorM;
    this.setZone(i, p);
    if (i.state === "new" || i.state === "verifying") this.dutyFor(i);
  }
  /** A vessel does not wait for us. Until the second look, the drone goes to the last place where a Centinela saw it. */
  private moved(i: Incident, p: P): void {
    i.pos = this.toLL(p);
    const d = this.duties.get(`V:${i.id}`);
    if (!d) return;
    d.at = p;
    for (const id of d.crew) this.orbit(this.known.get(id)!, i, d);
  }
  private orbit(k: Known, i: Incident, d: Duty): boolean {
    const radius = i.class === "interference" ? 175 : 40;
    for (const r of radius === 40 ? [40, 60, 25] : [radius])
      if (this.assign(k, this.circle(d.at!, r, 0), { op: "ORBIT", to: { drones: [k.spec.id] }, pos: this.toLL(d.at!), radius: r, turns: 0, ttlS: 60 }, ENGINE)) { k.target = d.at!; return true; }
    /* No free circle around it, because of a no-fly zone or an obstacle. It holds at one of the points that are, and looks. */
    const here = this.position(k), free = orbitRing(d.at!, radius, here).filter((p) => !k.air.blocked(p)).sort((a, b) => dist(a, here) - dist(b, here)).filter((_, n) => n % 3 === 0), near = free.length ? null : k.air.nearestFree(d.at!);
    for (const p of near ? [near] : free) if (this.assign(k, this.goTo(p), { op: "GO", to: { drones: [k.spec.id] }, pos: this.toLL(p), ttlS: 60 }, ENGINE)) { k.target = d.at!; k.watch = p; return true; }
    return false;
  }
  /** Joins what each kind of sensor says. Only two different kinds make a strong case. */
  private weigh(i: Incident): void {
    const best = new Map<Sensor, number>();
    for (const s of i.sources) best.set(s.sensor, Math.max(best.get(s.sensor) ?? 0, s.confidence));
    const miss = [...best.values()].reduce((m, c) => m * (1 - c / 100), 1), top = i.sources.reduce((a, b) => (b.confidence > a.confidence ? b : a));
    const task = this.duties.get(`V:${i.id}`);
    if (task) task.label = this.task(i);
    i.confidence = best.size > 1 ? Math.min(98, Math.round((1 - miss) * 100)) : Math.min(75, top.confidence);
    if (best.size > 1 && i.confidence >= 80 && i.sources.some((s) => !s.by.startsWith("CN")) && !i.proposal) {
      i.proposal = "confirm";
      this.hooks.log(ENGINE, "Second look agrees", { incident: i.id, confidence: i.confidence, proposal: "confirm" });
    } else if (best.size > 1 && i.confidence >= 80 && i.proposal === "dismiss") i.proposal = "confirm";
    this.describe(i);
  }
  /** A picture from here arrives: a Centinela or a nest with a video module is near. The one inside a building serves only what flies inside. */
  private videoAt(p: P, indoor = false): boolean {
    return (!indoor && this.sentinels.some((t) => t.online && t.internet && dist(this.world.frame.toXY(t.pos), p) < VIDEO_RANGE_M))
      || [...this.world.nests.values()].some((n) => n.video && (n.indoor === true) === indoor && dist(n.xy, p) < VIDEO_RANGE_M);
  }
  private describe(i: Incident): void {
    const task = this.duties.get(`V:${i.id}`);
    if (i.arrives && !i.assigned.includes(i.arrives.drone)) delete i.arrives;
    if (i.directionOnly || this.videoAt(this.world.frame.toXY(i.pos))) delete i.noPicture; else i.noPicture = NO_PICTURE;
    const what = `${WHAT[i.class]} ${i.directionOnly ? this.towards(i) : this.at(this.world.frame.toXY(i.pos))}.`, seen = [...new Map(i.sources.map((s) => [s.by + s.sensor, `${this.name(s.by)} (${EYE[s.sensor]})`])).values()];
    const by = `Seen by ${seen.length > 1 ? `${seen.slice(0, 3).join(", ")}${seen.length > 3 ? " and others" : ""}` : seen[0]}.`;
    const next = i.proposal === "confirm" ? (new Set(i.sources.map((s) => s.sensor)).size > 1 && i.confidence >= 80 ? "" : i.sources.every((s) => s.by.startsWith("CN")) ? "A drone went, but its cameras do not see: nobody has checked it." : "A drone saw it too, but no other kind of sensor is sure.") : i.proposal === "dismiss" ? `${i.assigned[0] ? this.name(i.assigned[0]) : "The drone"} has looked and sees nothing.`
      : i.assigned.length ? `${this.name(i.assigned[0]!)} ${task?.crew.some((c) => this.known.get(c)?.job?.phase === "on") ? "is there and looks" : "is on its way"}.` : i.directionOnly ? "No drone goes until its place is known." : "Looking for a drone to check it.";
    i.summary = `${what} ${by}${i.state === "new" || i.state === "verifying" ? `${next && ` ${next}`}${i.noPicture ? ` ${i.noPicture}` : ""}` : ""}`;
  }
  private saveIncident(i: Incident): void { this.hooks.saveIncident(i); this.hooks.push({ t: "incident", data: i }); }
  private task(i: Incident): string { return i.class === "tamper" && !i.directionOnly ? `Checking ${this.place(this.world.frame.toXY(i.pos))}` : `Checking ${THE[i.class]}${i.directionOnly ? "" : ` ${this.at(this.world.frame.toXY(i.pos))}`}`; }
  private dutyFor(i: Incident): Duty {
    const id = `V:${i.id}`, old = this.duties.get(id);
    if (old) return old;
    const d: Duty = { id, kind: "verify", label: this.task(i), crew: [], since: this.now, incident: i.id, at: this.world.frame.toXY(i.pos), dueAt: this.now, releaseAt: Infinity, gapAt: 0, observedSince: 0, seq: 0, reliefAt: 0, everOn: false };
    this.duties.set(id, d);
    return d;
  }
  /** silence: false when the simulator clears its faults, which says nothing about what is seen later. */
  decide(id: string, state: "confirmed" | "dismissed", note: string | undefined, by: string, silence = true): Incident {
    const i = this.incidents.find((x) => x.id === id);
    if (!i) throw new Refused("That incident does not exist.", 404);
    if (i.state === "confirmed" || i.state === "dismissed") throw new Refused(`${i.decidedBy ?? "Somebody"} already ${i.state} this incident.`, 409);
    i.state = state; if (state === "confirmed") i.inProgress = true; i.decidedBy = by; i.decidedAt = this.now;
    if (note) i.note = note;
    if (state === "dismissed" && silence) i.quietUntil = this.now + (FAMILY[i.class] === FAMILY.fire ? QUIET_FIRE_MS : QUIET_MS);
    delete i.arrives;
    const d = this.duties.get(`V:${id}`);
    /* A confirmed one keeps its drone above for two minutes, while people arrive. */
    if (d) d.releaseAt = this.now + (state === "confirmed" ? STAY_MS : 0);
    if (state === "confirmed" && d?.crew.length) i.stayUntil = d.releaseAt;
    this.describe(i);
    this.saveIncident(i);
    this.hooks.log(by, state === "confirmed" ? "Incident confirmed" : "Incident dismissed", { incident: id, confidence: i.confidence, ...(note ? { note } : {}) });
    if (state === "confirmed" && i.class === "object_in_water") for (const c of d?.crew ?? []) if (this.known.get(c)!.model.sensors.includes("light"))
      this.issue({ op: "SIGNAL", to: { drones: [c] }, light: true }, ENGINE, [this.target(this.known.get(c)!, { op: "SIGNAL", light: true, speaker: false, messageId: 0 })]);
    /* A wrong "False alarm" puts nothing out: what is there stays, and can be seen again. */
    if (!i.directionOnly && state === "confirmed") this.field.resolved?.(this.world.frame.toXY(i.pos), true);
    return i;
  }
  /** Somebody marked it as a false alarm and it was not, or nobody is sure. It is as new, and a drone goes to look. */
  reopen(id: string, by: string): Incident {
    const i = this.incidents.find((x) => x.id === id);
    if (!i) throw new Refused("That incident does not exist.", 404);
    if (i.state !== "dismissed") throw new Refused(i.state === "confirmed" ? "It was confirmed, not marked as a false alarm." : "This incident is already open.", 409);
    i.history = [...(i.history ?? []), { at: i.decidedAt ?? i.at, by: i.decidedBy ?? "", what: "dismissed", ...(i.note ? { note: i.note } : {}) }, { at: this.now, by, what: "reopened" }];
    i.state = "new"; i.assigned = [];
    delete i.decidedBy; delete i.decidedAt; delete i.note; delete i.proposal; delete i.quietUntil;
    this.quieted.delete(id);
    this.hooks.log(by, "Incident opened again", { incident: id, class: i.class });
    const old = this.duties.get(`V:${id}`);
    /* Who had not left yet stays, and looks again. */
    if (old) { old.releaseAt = Infinity; old.blindMs = 0; old.observedSince = old.crew.some((c) => this.known.get(c)?.job?.phase === "on") ? this.now : 0; i.assigned = [...old.crew]; if (old.crew.length) i.state = "verifying"; }
    this.weigh(i);
    if (!i.directionOnly) this.dutyFor(i);
    this.saveIncident(i);
    return i;
  }
  /** What was confirmed stays in progress until a person says how it ended. It moves no drone. */
  close(id: string, note: string, by: string): Incident {
    const i = this.incidents.find((x) => x.id === id), said = note.replace(/\s+/g, " ").trim();
    if (!i) throw new Refused("That incident does not exist.", 404);
    if (i.state === "new" || i.state === "verifying") throw new Refused("Decide first what it is: confirm it, or mark it as a false alarm.", 409);
    if (!i.inProgress) throw new Refused(`${i.closedBy ?? i.decidedBy ?? "Somebody"} already closed this incident.`, 409);
    if (!said) throw new Refused("Write one line about what happened.", 400);
    delete i.inProgress;
    i.closedBy = by; i.closedAt = this.now; i.outcome = said;
    if (!i.directionOnly) this.field.resolved?.(this.world.frame.toXY(i.pos), false);
    this.saveIncident(i);
    this.hooks.log(by, "Incident closed", { incident: id, note: said });
    return i;
  }
  verify(id: string, by: string): Incident {
    const i = this.incidents.find((x) => x.id === id);
    if (!i) throw new Refused("That incident does not exist.", 404);
    if (i.state === "dismissed") throw new Refused("This incident is already dismissed.", 409);
    if (i.state === "confirmed" && !i.inProgress) throw new Refused("This incident is already closed.", 409);
    if (i.directionOnly) throw new Refused("Only its direction is known, not its place. Send a drone to a place that you choose.", 409);
    this.hooks.log(by, "Second look requested", { incident: id });
    delete i.proposal;
    const d = this.dutyFor(i);
    d.releaseAt = i.state === "confirmed" ? this.now + STAY_MORE_MS : Infinity; d.observedSince = 0; d.blindMs = 0;
    if (!d.crew.length && !this.staff(d)) throw new Refused("No drone can go now: battery, wind or distance do not allow it.", 409);
    if (i.state === "confirmed") i.stayUntil = d.releaseAt;
    this.describe(i);
    this.saveIncident(i);
    return i;
  }

  /* ---- choosing a drone ---- */

  private usable(k: Known): string | null {
    const s = k.state;
    if (s?.pilot) return "A pilot flies it by hand";
    if (k.beside) return "It is beside its nest. Somebody has to put it back";
    if (s?.mode === "nest" && s.charge === "hot") return "Its battery is too hot to take off";
    if (!s) return "Nothing heard from it yet";
    if (this.now - k.at > STALE_MS) return `No link for ${Math.round((this.now - k.at) / 1000)} s`;
    if (s.mode === "fault") return "It reports a fault";
    if (s.mode === "lost") return "It has no link and is going home";
    if (s.mode === "landing") return "It is landing";
    if (s.mode === "nest" && s.noFly !== this.world.noFlyVersion) return s.noFly === undefined ? "It has no no-fly zones on board. Load them first" : "Its no-fly zones are out of date. Load them again";
    const shell = s.mode === "nest" ? this.shell(k.spec.nest, k.spec.bay) : undefined;
    if (shell === "stuck") return "The shell of its nest does not open. Somebody has to look at it";
    if (shell === null) return "Its nest does not say whether its shell is open";
    if (this.wind(k) > k.model.wind_ms) return `Wind of ${this.wind()} m/s is over its limit of ${k.model.wind_ms} m/s`;
    return null;
  }
  private flight(k: Known, points: P[]): { path: P[]; metres: number; etaS: number; use: number } | null {
    const here = this.position(k), inNest = k.state?.mode === "nest" || k.state?.mode === "takeoff";
    const first = k.air.out(inNest ? k.air.pad : here, points[0]!);
    if (!first) return null;
    const path = [...first];
    for (let i = 1; i < points.length; i++) { const leg = k.air.path(points[i - 1]!, points[i]!); if (!leg) return null; path.push(...leg); }
    const metres = pathLength([here, ...path]), up = inNest ? climbS(k.model, k.layer) : 0;
    const v = groundSpeed(k.model, this.wind(k));
    const shell = inNest ? this.shell(k.spec.nest, k.spec.bay) : undefined;
    return { path, metres, etaS: up + (shell === undefined || shell === "open" ? 0 : OPEN_S) + (metres / v) * 1.08 + 2, use: flightPct(k.model, metres, this.wind(k)) + drain(k.model, 0) * up };
  }
  /** Candidates for a place, best first: time to arrive, plus what it costs to take each one. */
  private rank(at: P, o: { models?: string[]; notOnly?: Sensor; stealPatrols?: boolean; workS: number; exclude?: string[]; airborneOnly?: boolean; ready?: number; /** Someone in the air is waiting for it: sooner is worth more than a round, or the usual model. */ urgent?: boolean }): { k: Known; score: number; etaS: number; goal: P }[] {
    const out: { k: Known; score: number; etaS: number; goal: P }[] = [];
    /* The nearest first, in a straight line. Looking for the real way is slow, so it stops when nobody further away can do better. */
    const near = [...this.known.values()].map((k) => ({ k, least: dist(this.position(k), at) / k.model.cruise_ms })).sort((a, b) => a.least - b.least);
    for (const { k, least } of near) {
      if (out.length >= 6 && least > out.map((x) => x.score).sort((a, b) => a - b)[5]!) break;
      const s = k.state;
      if (!s || k.model.code === "QN020" !== Boolean(o.models?.includes("QN020")) || (o.models?.length && !o.models.includes(k.model.code)) || o.exclude?.includes(k.spec.id)) continue;
      if (k.manual || this.usable(k) || this.now < k.restUntil || this.wind(k) > k.model.wind_ms * 0.9) continue;
      if (s.mode === "return" || (o.airborneOnly && s.mode === "nest" && k.model.code !== "QN020")) continue;
      if (s.mode === "nest" && s.battery < (o.ready ?? READY_PCT)) continue;
      if (k.job && (!o.stealPatrols || !k.job.duty.startsWith("P:"))) continue;
      const eyes = k.model.sensors.filter((x) => x === "camera" || x === "thermal" || x === "camera360");
      if (o.notOnly && !eyes.some((e) => e !== o.notOnly)) continue;
      const goal = k.air.nearestFree(at);
      if (!goal || dist(goal, at) > 200) continue;
      const f = this.flight(k, [goal]);
      if (!f) continue;
      const margin = s.battery - f.use - reserve(k.model, k.air.homeDist(goal), k.layer, this.wind(k)) - TRIGGER_PCT - drain(k.model, 0) * o.workS;
      if (margin < 0) continue;
      /* The first model of a route is the one it was made for; the others stand in. */
      const standIn = o.urgent ? 0 : Math.max(0, o.models?.indexOf(k.model.code) ?? 0) * 120, score = f.etaS + standIn + (k.job ? (o.workS >= 300 && !o.urgent && this.every(this.duties.get(k.job.duty)!) ? 180 : 45) : 0) + (o.notOnly && !k.model.thermal ? 25 : 0) + (k.model.code === "QN210" && !o.models?.includes("QN210") ? 60 : 0) + Math.max(0, 15 - margin) * 2;
      out.push({ k, score, etaS: f.etaS, goal });
    }
    return out.sort((a, b) => a.score - b.score);
  }

  /* ---- lines in the air: see corridors.ts ---- */

  /** Under 8 m the drone and the server could take a circle for a point, or the other way round. */
  private circle(c: P, wanted: number, turns: number): Shape {
    const radius = Math.max(8, wanted);
    const [lat, lon] = this.toLL(c);
    return { work: (air, from) => { const ring = orbitRing(c, radius, from); return ring.every((p, i) => !air.blocked(p) && air.clear(p, ring[(i + 1) % ring.length]!)) ? ring : null; }, repeats: true, body: (alt) => ({ op: "ORBIT", lat, lon, alt, radius, turns }) };
  }
  private goTo(p: P, speed = 0): Shape { const [lat, lon] = this.toLL(p); return { work: (air) => (air.blocked(p) ? null : [p]), repeats: false, body: (alt) => ({ op: "GO", lat, lon, alt, speed }) }; }
  private along(pts: { p: P; holdS: number }[], turns: number): Shape {
    return { work: (air) => (pts.some((x) => air.blocked(x.p)) ? null : pts.map((x) => x.p)), repeats: turns !== 1, holds: pts.map((x) => x.holdS), body: () => ({ op: "ROUTE", routeId: 0, turns }) };
  }
  /** Not moving, by its last report. A report from before the last order that it accepted says nothing: it may be on its way by now. Numbers of orders only grow. */
  private still(k: Known): boolean {
    const m = k.state?.mode, l = this.corridors.of(k.spec.id).at(-1);
    if ((k.state?.lastOrder ?? 0) < k.obeyed) return false;
    if (!this.dispatch.settled(k.spec.id, k.said, k.state?.lastOrder)) return false;
    if (l?.confirmedAt && l.ids.length && (k.state?.lastOrder ?? 0) < Math.min(...l.ids)) return false;
    /* At less than 1.5 m/s and braking it stops within a metre: two seconds later there is no need to hear it again. */
    return m === "nest" || (m === "hold" && (k.state!.speed <= 0.5 || (k.state!.speed <= 1.5 && this.now - k.said > 2000)));
  }
  /** Over its own landing place, where it may change height. */
  private atHome(k: Known): boolean { return k.state?.mode === "nest" || (this.still(k) && dist(k.xy, k.air.pad) < 3); }
  /** Nobody knows exactly where a drone on the move is, so it has to stop before it gets other lines. The same for one that may be about to leave: it is taking off, or has an order that it has not answered. */
  private moving(k: Known): boolean { return !this.still(k) || this.corridors.of(k.spec.id).some((l) => !l.confirmedAt && this.now < l.until); }
  /** Looks for a height where the whole flight, with its ways home, is free. Away from its landing place, the height is the one it has. */
  private fit(k: Known, shape: Shape, ttlMs: number): Lease | string {
    const home = this.atHome(k), start = home ? k.air.pad : k.xy;
    const alts = k.air.indoor ? [k.spec.layerM] : shape.alt !== undefined ? [shape.alt] : home ? this.heights.filter((h) => !this.standby.has(h)).sort((a, b) => Math.abs(a - k.spec.layerM) - Math.abs(b - k.spec.layerM)) : [k.layer];
    const air0 = k.air;
    let why = "There is no way there that respects the limits";
    if ((!home || shape.alt !== undefined) && [...this.standby].some((h) => Math.abs(h - alts[0]!) < SEP_V)) return shape.alt !== undefined ? `${shape.alt} m is too close to a height kept for the Centinelas` : "It flies at a height kept for the Centinelas. It has to land first";
    /* It changes height where it is, so it needs all the heights in between. */
    const now = home && shape.alt === undefined ? undefined : k.state?.alt, begins = (alt: number) => (now === undefined || air0.indoor || Math.abs(now - alt) <= 2 ? alt : Math.round(now));
    const done = new Map<Airspace, ReturnType<typeof track>>();
    for (const alt of alts) {
      const air = this.book.get(k.spec, alt);
      let t = done.get(air);
      if (t === undefined) { const work = shape.work(air, start); t = work && track(air, start, work, shape.repeats); done.set(air, t); }
      if (!t) continue;
      if (t.way.length > 96) { why = "The way there has too many corners for one route"; continue; }
      const lease = new Lease(k.spec.id, alt, air.indoor, t, this.now + ttlMs + 10_000);
      lease.from = begins(alt);
      const other = this.corridors.conflict(k.spec.id, alt, air.indoor, lease.lines, lease.from);
      if (!other && !homeWay(t, this.ll)) { why = "Its ways home have too many corners for one message"; continue; }
      if (!other) return lease;
      why = `${this.name(other)} has the lines it needs${alts.length > 1 ? ", and the other heights are taken too" : ""}`;
    }
    this.noLines++;
    return why;
  }
  /** Gives a flight to a drone, if there are free lines for it. If it is moving it stops first, and the lines are reserved from where it stops. */
  /** A Micro sleeps in its nest and needs up to 40 s to wake up, so an order for it has to be good for longer. */
  private patient(req: OrderRequest, ks: Known[]): OrderRequest { return (req.ttlS ?? 60) < WAKE_TTL_S && ks.some((k) => k.model.code === "QN035" && k.state?.mode === "nest") ? { ...req, ttlS: WAKE_TTL_S } : req; }
  private assign(k: Known, shape: Shape, req: OrderRequest, by: string): boolean {
    req = this.patient(req, [k]);
    const l = this.fit(k, shape, (req.ttlS ?? 60) * 1000);
    if (typeof l === "string") return false;
    /* The drone does the same sum and would refuse. */
    if (!this.affords(k, shape, l)) return false;
    this.issue(req, by, [this.booked(k, shape, l)]);
    return true;
  }
  /**
   * Battery for the whole order, one lap if it has no end, and what is needed then to come home. On board the drone does the same sum before it leaves, and in flight it comes home as soon as it has no more than it needs from where it is.
   * So for a flight with an end that has to hold at every corner, and not only at the last one: the far side of a round can be the dearest place to come home from. Each corner costs a moment more, for the braking.
   */
  private cost(k: Known, shape: Shape, l: Lease): { metres: number; use: number; need: number } {
    const { corners, homes, loop } = l.track, body = shape.body(l.alt), laps = "turns" in body && body.turns > 1 ? body.turns : 1;
    const metres = loop > 0 ? pathLength(corners.slice(0, loop + 1)) + laps * pathLength(corners.slice(loop)) : pathLength(corners), waits = laps * (shape.holds ?? []).reduce((s, x) => s + x, 0);
    const up = k.state?.mode === "nest" || k.state?.mode === "takeoff" ? climbS(k.model, l.alt) : l.alt - (k.state?.alt ?? l.alt) > 2 ? climbS(k.model, l.alt - k.state!.alt!) : 0, home = homes.at(-1)!.reduce((m, x) => m + dist(x.a, x.b), 0);
    const wind = this.wind(k), use = flightPct(k.model, metres, wind) + drain(k.model, 0) * (up + waits + CORNER_S * corners.length);
    let need = reserve(k.model, home, l.alt, wind) + TRIGGER_PCT, m = 0;
    if (!shape.repeats) for (const [i, c] of corners.entries()) {
      if (i) m += dist(corners[i - 1]!, c);
      const left = use * (1 - m / Math.max(1, metres));
      need = Math.max(need, reserve(k.model, homes[i]!.reduce((x, y) => x + dist(y.a, y.b), 0), l.alt, wind) + TRIGGER_PCT - left);
    }
    return { metres, use, need };
  }
  private affords(k: Known, shape: Shape, l: Lease): boolean { const c = this.cost(k, shape, l); return k.state!.battery - c.use > c.need; }
  private booked(k: Known, shape: Shape, l: Lease): Target {
    const stop = this.moving(k);
    k.next = stop ? shape : null; k.then = null; k.watch = null;
    if (shape.goal) k.target = shape.goal();
    if (stop) return { ...this.target(k, shape.body(l.alt)), stop };
    this.corridors.take(l);
    return { ...this.target(k, shape.body(l.alt)), ...this.told(k, shape, l), lease: l };
  }
  /**
   * The order for a flight, with every corner of the lines reserved for it. A drone flies straight between the points that it is given and refuses a leg that touches a no-fly zone,
   * and if it chose the way itself it could take another one than the reserved.
   * What repeats (a circle, a loop) goes in two orders when there are corners before it: first the way there, and once there the rest, on the same lines.
   * Each order names its own HOME, cut from the same lines: without it the drone does not go (spec/HOME.md).
   */
  private told(k: Known, shape: Shape, l: Lease): Flown {
    const { way } = l.track, body = shape.body(l.alt), point = (x: { p: P; work: number }) => ({ p: x.p, holdS: x.work < 0 ? 0 : (shape.holds?.[x.work] ?? 0) });
    const flown = (pts: { p: P; holdS: number }[], turns: number) => { const id = (this.radioRoute = (this.radioRoute % 50_000) + 1); return { body: { op: "ROUTE" as const, routeId: id, turns }, route: { id, points: this.radioPoints(pts, l.alt) } }; };
    const { loop, corners } = l.track, end = corners.length - 1, homed = (f: Omit<Flown, "home">, from: number, to: number, again?: number): Flown => { const { wayId, home } = this.homeFor(k, l.track, from, to, again)!; return { ...f, body: { ...f.body, wayId } as OrderBody, home }; };
    if (!shape.repeats) return homed(body.op === "GO" && way.length === 1 ? { body } : flown(way.map(point), 1), 0, end);
    const n = way.findIndex((x) => x.work === 0), there = way.slice(0, n + 1), lap = way.slice(n, way.length > n + 1 ? -1 : undefined);
    const rest = (): Omit<Flown, "home"> => (body.op === "ROUTE" ? flown(lap.map(point), body.turns) : { body });
    if (there.length === 1) return homed(rest(), 0, end, loop);
    const at = way[n]!.p;
    k.then = { lease: l, at, go: () => { const r = homed(rest(), loop, end, 0); this.issue({ op: body.op, to: { drones: [k.spec.id] }, ttlS: 60 }, ENGINE, [{ ...this.target(k, r.body), ...r, lease: l }]); } };
    return homed(flown(there.map((x) => ({ p: x.p, holdS: 0 })), 1), 0, loop);
  }
  private readonly ll = (p: P): [number, number] => this.toLL(p);
  /** The HOME of a track, or of a part of it, with a number of its own. Null if it does not fit in the message: fit() has looked at that before. */
  private homeFor(k: Known, t: Track, from = 0, to = t.corners.length - 1, loop?: number): { wayId: number; home: Uint8Array[] } | null {
    const w = homeWay(t, this.ll, from, to, loop);
    if (!w) return null;
    this.radioWay = (this.radioWay % 65535) + 1;
    return { wayId: this.radioWay, home: encodeHome(k.spec.shortId, this.radioWay, w) };
  }
  /** Drones that have arrived where their last order took them go on with the second part. */
  private arrivals(): void {
    for (const k of this.known.values()) {
      const t = k.then, s = k.state;
      if (!t || !s) continue;
      if (!this.corridors.of(k.spec.id).includes(t.lease)) { k.then = null; continue; }
      if (s.mode === "hold" && s.speed < 0.5 && s.lastOrder !== undefined && t.lease.ids.includes(s.lastOrder) && dist(k.xy, t.at) < 15) { k.then = null; t.go(); }
    }
  }
  /** Drones that have stopped get the order that waited for it. */
  private stopped(): void {
    for (const w of this.dispatch.waiting()) {
      const k = this.known.get(w.drone)!;
      if (!k.next || k.state?.lastOrder !== w.stopId || !this.still(k)) continue;
      const l = this.fit(k, k.next, Math.max(0, w.order.at + (w.order.ttlS ?? 60) * 1000 - this.now));
      const next = k.next;
      k.next = null;
      if (typeof l === "string") this.dispatch.refuse(w.drone, l, this.now); else { if (next.goal) k.target = next.goal(); this.corridors.take(l); this.dispatch.release(w.drone, l, this.now, this.told(k, next, l)); }
    }
  }

  /** Outdoor drones in the air, or on their way out of the nest. */
  private airborne(): number { return [...this.known.values()].filter((k) => !k.air.indoor && k.state && (k.state.mode !== "nest" || k.job !== null || k.manual !== null)).length; }
  private get limit(): number { return Math.min(TESTED_DRONES, this.world.file.maxDronesPerPilot * this.world.file.pilotsOnDuty); }
  private limitText(): string { return this.limit === TESTED_DRONES ? `${TESTED_DRONES} drones in the air is the most that this server has been tested with` : `${this.limit} drones in the air is the limit for ${this.world.file.pilotsOnDuty === 1 ? "one pilot" : `${this.world.file.pilotsOnDuty} pilots`}`; }

  /* ---- duties: patrols and checks, and the handover ---- */

  private syncDuties(): void {
    for (const r of this.routes) if (!this.duties.has(`P:${r.id}`)) this.duties.set(`P:${r.id}`, { id: `P:${r.id}`, kind: "patrol", label: r.name, crew: [], since: this.now, routeId: r.id, dueAt: r.everyMin ? this.now + this.rng.range(1, 4) * 60_000 : 0, releaseAt: Infinity, gapAt: 0, observedSince: 0, seq: 0, reliefAt: 0, everOn: false });
    for (const [id, d] of this.duties) if (d.kind === "patrol" && !this.routes.some((r) => r.id === d.routeId)) { this.dismiss(d); this.duties.delete(id); }
    this.planStandby();
    this.tellTowers();
  }
  /**
   * What each Centinela keeps in case the server cannot be reached: the plain loop of every continuous patrol, for the drones that may fly it.
   * Nobody will be there to ask for lines, so they are checked beforehand, at a height that the server leaves free. At most two heights: patrols that do not fit wait for the network.
   */
  private planStandby(): void {
    this.plans = []; this.standby = new Set();
    const book = new Corridors();
    this.routes.forEach((r, n) => {
      if (r.everyMin) return;
      const first = this.world.frame.toXY(r.points[0]!.pos), crew = [...this.known.values()].filter((k) => !k.air.indoor && this.mayFly(k, r)).sort((a, b) => dist(a.air.pad, first) - dist(b.air.pad, first)).slice(0, 4);
      for (const alt of this.heights.slice(-2).reverse()) {
        const flights = crew.flatMap((k) => {
          const air = this.book.get(k.spec, alt), pts = this.routePoints(air, r).slice(0, 96), t = track(air, air.pad, pts.map((x) => x.p), true);
          const home = t && t.way.length <= 96 ? this.homeFor(k, t) : null;
          return t && home ? [{ k, home, pts: t.way.map((x) => ({ p: x.p, holdS: x.work < 0 ? 0 : (pts[x.work]?.holdS ?? 0) })), lease: new Lease(r.id, alt, false, t, 0) }] : [];
        });
        if (!flights.length || flights.some((f) => book.conflict(r.id, alt, false, f.lease.lines) || this.corridors.conflict("", alt, false, f.lease.lines))) continue;
        for (const f of flights) book.take(f.lease);
        this.standby.add(alt);
        this.plans.push({ routeId: r.id, noFly: this.world.noFlyVersion, altM: alt, on: [], crew: flights.map(({ k, pts, home }) => ({ ...home, shortId: k.spec.shortId, radioRouteId: 60_000 + n, parts: encodeRoute(60_000 + n, this.radioPoints(pts, alt)) })) });
        break;
      }
    });
  }
  /** After each change of crew, so that a Centinela left alone knows who was where. */
  private tellTowers(): void { this.field.standing(this.plans.map((p) => ({ ...p, on: this.dutyCrew(p.routeId).map((id) => this.world.byId.get(id)!.shortId) }))); }
  private mayFly(k: Known, r: Route): boolean {
    if (r.drones.length) return r.drones.includes(k.spec.id);
    return r.models?.length ? r.models.includes(k.model.code) : k.model.code !== "QN020";
  }
  private routePoints(air: Airspace, r: Route): { p: P; holdS: number }[] { return r.points.map((x) => ({ p: this.world.frame.toXY(x.pos), holdS: x.holdS })).filter((x) => !air.blocked(x.p)); }
  private radioPoints(pts: { p: P; holdS: number }[], alt: number): RoutePoint[] { return pts.map((x) => { const [lat, lon] = this.toLL(x.p); return { lat, lon, alt, holdS: Math.min(255, Math.round(x.holdS)) }; }); }

  /** Next piece of a patrol. Unpredictable ones go first where nobody has looked for longest, with some luck in it. */
  private piece(k: Known, r: Route): { p: P; holdS: number }[] {
    const pts = this.routePoints(k.air, r), here = this.position(k);
    if (!pts.length) return [];
    if (!r.unpredictable) {
      const n = pts.reduce((b, x, i) => (dist(x.p, here) < dist(pts[b]!.p, here) ? i : b), 0);
      return [...pts.slice(n), ...pts.slice(0, n)].slice(0, 60);
    }
    /* A watch from above keeps to its points, and a round goes to all of its own: that is what it promises. The rest also go to the squares of their area that have waited longest. */
    const line = r.points.map((x) => this.world.frame.toXY(x.pos)), watch = pts.some((x) => x.holdS >= 60);
    const old = watch || r.everyMin ? [] : this.coverage.oldest(line, 8, this.now).filter((p) => !k.air.blocked(p)).map((p) => ({ p, holdS: 0 }));
    const left = [...pts, ...old].map((x) => ({ ...x, age: this.coverage.age(x.p, this.now) * this.rng.range(0.6, 1.4) })), out: { p: P; holdS: number }[] = [];
    let at = here;
    for (let n = r.everyMin ? pts.length : Math.min(5, pts.length); n > 0; n--) {
      const v = (x: (typeof left)[number]) => (dist(x.p, at) < 25 ? -1 : (x.age + 20) / (dist(x.p, at) / k.model.cruise_ms + 25));
      left.sort((a, b) => v(b) - v(a));
      const next = left.shift()!;
      out.push({ p: next.p, holdS: next.holdS });
      at = next.p;
    }
    return out;
  }
  private target(k: Known, body: OrderBody, route?: Target["route"]): Target { return { drone: k.spec.id, shortId: k.spec.shortId, radios: k.model.radios, body, ...(route ? { route } : {}) }; }
  private issue(req: OrderRequest, by: string, targets: Target[]): Order {
    const o = this.dispatch.issue({ ...req, by, at: this.now }, targets, this.now);
    this.hooks.log(by, "Order given", { order: o.id, op: o.op, to: targets.map((t) => t.drone) });
    return o;
  }
  private sendPiece(k: Known, d: Duty): boolean {
    const r = this.routes.find((x) => x.id === d.routeId)!;
    /* Each try is another piece, and shorter: somebody may have the lines of the first. A round is never shorter, only in another order. */
    for (let n = 0; n < (r.unpredictable ? 4 : 1); n++) {
      const all = this.piece(k, r), pts = n && !r.everyMin ? all.slice(0, Math.max(1, all.length - n)) : all;
      if (!pts.length) return false;
      if (!this.assign(k, this.along(pts, 1), { op: "ROUTE", to: { drones: [k.spec.id] }, routeId: r.id, turns: 1, ttlS: 90 }, ENGINE)) continue;
      k.target = pts[0]!.p;
      if (k.job) { k.job.entry = pts[0]!.p; k.job.since = this.now; }
      return true;
    }
    return false;
  }
  /** Sends the best drone to a duty. False if there is none. */
  private staff(d: Duty, exclude: string[] = []): boolean {
    this.searches++;
    const incident = this.incidents.find((i) => i.id === d.incident), route = this.routes.find((r) => r.id === d.routeId);
    /* Places in the air are kept for what matters more: one for handovers, one more for checks. */
    const keep = d.kind !== "patrol" ? 0 : d.crew.length ? 1 : 2, airborneOnly = this.airborne() >= this.limit - keep;
    let picks: ReturnType<Bandada["rank"]> = [];
    if (d.kind === "relay") picks = this.rank(d.at!, { models: ["QN100", "QN210"], stealPatrols: true, workS: 300, exclude, airborneOnly, ready: 60, urgent: this.cutOff() });
    else if (d.kind === "verify" && incident) {
      const from = incident.sources[0]!.sensor;
      picks = this.rank(d.at!, { notOnly: from, stealPatrols: true, workS: 150, exclude, airborneOnly, ready: 60, ...(incident.class === "interference" ? { models: ["QN035", "QN060"] } : {}) });
    } else if (route) {
      const may = [...this.known.values()].filter((k) => this.mayFly(k, route)), models = [...new Set(may.map((k) => k.model.code))];
      if (!may.length) return false;
      const mid = this.world.frame.toXY(route.points[Math.floor(route.points.length / 2)]!.pos), no = [...this.known.keys()].filter((id) => !may.some((k) => k.spec.id === id));
      const ask = { models: route.models?.length ? route.models : models, workS: 120, exclude: [...exclude, ...no], airborneOnly };
      /* Better one that is half charged than a gap. */
      picks = this.rank(mid, ask);
      if (!picks.length) picks = this.rank(mid, { ...ask, ready: 60, workS: 300 });
    }
    /* The best one that finds free lines. */
    for (const { k, etaS, goal } of picks.slice(0, 5)) {
      const old = k.job, before = old && this.duties.get(old.duty);
      k.job = { duty: d.id, phase: "called", since: this.now, entry: goal };
      const goes = d.kind === "patrol" ? this.sendPiece(k, d) : d.kind === "relay" ? this.assign(k, this.goTo(d.at!), { op: "GO", to: { drones: [k.spec.id] }, pos: this.toLL(d.at!), ttlS: 90 }, ENGINE) : this.orbit(k, incident!, d);
      if (!goes) { k.job = old; continue; }
      if (before) { before.crew = before.crew.filter((x) => x !== k.spec.id); if (before.kind === "patrol") this.tellTowers(); }
      d.crew.push(k.spec.id); d.gapAt = 0;
      if (d.kind === "patrol") this.tellTowers();
      else if (d.kind === "relay") k.target = d.at!;
      else if (incident) {
        if (incident.state === "new") incident.state = "verifying";
        incident.assigned = [...d.crew];
        incident.arrives = { drone: k.spec.id, at: Math.round(this.now + etaS * 1000) };
        this.describe(incident);
        this.saveIncident(incident);
      }
      return true;
    }
    return false;
  }
  /** A person takes it with the hand controller, or gives it back. That goes from the controller to the autopilot; here the drone is only let go, or gets work again. */
  private piloted(k: Known, on: boolean): void {
    this.hooks.log(k.spec.name, on ? "A pilot flies it by hand" : "The pilot gives it back", {});
    k.pilotAt = on ? this.now : 0; k.idleSince = 0; k.next = null; k.then = null; k.watch = null; k.target = undefined; k.manual = null; k.manualId = "";
    this.leaveDuty(k); this.endSteps(k, on ? "A pilot flies it by hand." : undefined);
  }
  /** Nobody here knows where a pilot goes next. The others that are near it stop, and leave when it has gone. */
  private makeRoom(k: Known): void {
    const at = this.position(k), alt = k.state!.alt ?? 0;
    for (const o of this.known.values()) {
      const m = o.state?.mode;
      if (o === k || o.pilotAt || o.air.indoor !== k.air.indoor || (m !== "route" && m !== "observe") || this.now - o.recalledAt < 10_000) continue;
      if (dist(this.position(o), at) > PILOT_ROOM_M || Math.abs((o.state!.alt ?? 0) - alt) > PILOT_ROOM_M / 2) continue;
      this.leaveDuty(o); this.endSteps(o, "A pilot flies another drone close to it."); o.manual = null; o.next = null; o.then = null; o.watch = null; o.target = undefined;
      o.recalledAt = this.now; o.restUntil = this.now + 30_000;
      this.hooks.log(ENGINE, "Stops: a pilot is near", { drone: o.spec.name, pilot: k.spec.name });
      this.issue({ op: "HOLD", to: { drones: [o.spec.id] } }, ENGINE, [this.target(o, { op: "HOLD" })]);
    }
  }
  private leaveDuty(k: Known): void {
    const d = k.job && this.duties.get(k.job.duty);
    k.job = null;
    if (!d) return;
    d.crew = d.crew.filter((x) => x !== k.spec.id);
    if (d.kind === "patrol") this.tellTowers();
    const i = d.incident && this.incidents.find((x) => x.id === d.incident);
    if (i) { i.assigned = [...d.crew]; if (!i.assigned.length) delete i.stayUntil; this.describe(i); this.saveIncident(i); }
  }
  private sendHome(k: Known, by = ENGINE): void {
    this.leaveDuty(k);
    k.target = undefined;
    this.issue({ op: "RETURN", to: { drones: [k.spec.id] }, ttlS: 300 }, by, [this.target(k, { op: "RETURN" })]);
  }
  private dismiss(d: Duty): void { for (const id of [...d.crew]) this.sendHome(this.known.get(id)!); }
  private answered(order: Order, drone: string, result: number, lease?: Lease, beside = false): void {
    const k = this.known.get(drone)!;
    if (beside && !k.beside) { k.beside = this.now; this.leaveDuty(k); k.manual = null; this.hooks.log(k.spec.name, "Landed beside its nest", { note: "It could not land on it after three tries. Somebody has to put it back" }); }
    if (lease && result === RESULT.accepted) this.corridors.confirm(lease, this.now);
    /* It said no, so it will not fly there. If it said nothing, the lines stay until we know. */
    else if (lease && !lease.confirmedAt && result !== RESULT.done && result !== RESULT.expired) this.corridors.drop(lease);
    if (result === RESULT.accepted) { this.hooks.log(k.spec.name, "Order accepted", { order: order.id }); return; }
    if (result === RESULT.done) { if (order.op !== "ROUTE" || order.by !== ENGINE) this.hooks.log(k.spec.name, "Order done", { order: order.id }); return; }
    this.hooks.log(k.spec.name, "Order not carried out", { order: order.id, reason: order.replies.at(-1)?.result ?? "" });
    if (order.op === "RETURN") return;
    if (order.by === ENGINE && k.job && order.op !== "SIGNAL") {
      /* The server counted the battery before it asked. If a drone in its nest says no to that, its cells are hot: they need minutes. */
      const hot = k.state?.mode === "nest" && k.model.cells && order.replies.at(-1)?.result === RESULT_TEXT[RESULT.lowBattery];
      this.leaveDuty(k); k.restUntil = this.now + (hot ? 10 : 1) * 60_000;
    } else if (order.id === k.manualId) k.manual = null;
  }

  private work(d: Duty): void {
    const incident = d.incident ? this.incidents.find((i) => i.id === d.incident) : undefined;
    if (this.now >= d.releaseAt) { this.dismiss(d); if (d.kind !== "patrol") this.duties.delete(d.id); return; }
    /* Who has left by itself, or never answered. */
    for (const id of [...d.crew]) {
      const k = this.known.get(id)!, m = k.state?.mode;
      if (m === "return" || m === "landing" || m === "lost" || m === "fault") { this.hooks.log(ENGINE, "Drone left its duty", { drone: k.spec.name, duty: d.label, mode: m }); this.leaveDuty(k); }
      else if (k.job?.phase === "called" && this.now - k.job.since > 5 * 60_000) this.sendHome(k);
      else if (k.job?.phase === "called" && this.arrived(k, d)) {
        k.job.phase = "on"; d.everOn = true; k.unseen = 0;
        if (d.kind === "verify") { d.observedSince ||= this.now; if (incident) { delete incident.arrives; this.describe(incident); this.saveIncident(incident); } }
        if (d.kind === "relay") this.hooks.log(k.spec.name, "Radio relay in place", { duty: d.label });
        const others = d.crew.filter((x) => x !== id && this.known.get(x)!.job?.phase === "on");
        for (const o of others) { this.handovers.push({ at: this.now, duty: d.id, from: o, to: id }); this.hooks.log(ENGINE, "Handover", { duty: d.label, from: this.name(o), to: this.name(id) }); this.sendHome(this.known.get(o)!); }
      }
    }
    const on = d.crew.map((id) => this.known.get(id)!).filter((k) => k.job?.phase === "on");
    if (on.length && !on.some((k) => this.sees(k))) d.blindMs = (d.blindMs ?? 0) + 1000;
    /* Nothing seen says something only if it could see. */
    if (incident && incident.state === "verifying" && !incident.proposal && d.observedSince && this.now - d.observedSince - (d.blindMs ?? 0) > LOOK_MS && incident.sources.every((s) => s.by.startsWith("CN"))) {
      incident.proposal = "dismiss"; incident.confidence = Math.round(incident.confidence * 0.4);
      this.describe(incident); this.saveIncident(incident);
      this.hooks.log(ENGINE, "Second look sees nothing", { incident: incident.id, proposal: "dismiss" });
    }
    if (incident && incident.state === "verifying" && !incident.proposal && d.observedSince && this.now - d.observedSince > UNSURE_MS) {
      const nobody = incident.sources.every((s) => s.by.startsWith("CN"));
      /* The confidence stays as it is: more time looking does not make it surer. */
      incident.proposal = "confirm";
      this.describe(incident); this.saveIncident(incident);
      this.hooks.log(ENGINE, nobody ? "The drone that went does not see" : "Second look is not sure", { incident: incident.id, confidence: incident.confidence, proposal: "confirm" });
    }
    if (incident?.proposal && incident.state === "verifying" && d.releaseAt === Infinity) d.releaseAt = this.now + (incident.proposal === "confirm" ? WAIT_CONFIRM_MS : WAIT_DISMISS_MS);
    if (d.kind === "patrol" && (this.now < d.dueAt || this.now < this.pausedUntil)) return;
    if (!d.crew.length) {
      const r = this.routes.find((x) => x.id === d.routeId);
      if (this.now - d.reliefAt > 3000 && (d.kind !== "patrol" || this.searches < SEARCHES)) {
        d.reliefAt = this.now;
        if (!this.staff(d) && !d.gapAt && this.now - this.startedAt > 40_000) { d.gapAt = this.now; this.hooks.log(ENGINE, d.kind === "patrol" ? "Patrol without a drone" : d.kind === "relay" ? "No drone free to relay" : "No drone free to check", { duty: d.label, ...(d.incident ? { incident: d.incident } : {}), note: "It goes as soon as one is ready" }); }
        else if (r?.everyMin && d.crew.length) d.seq = 0;
      }
      return;
    }
    for (const id of [...d.crew]) {
      const k = this.known.get(id)!;
      if (d.kind === "patrol" && k.job?.phase === "on" && k.state?.mode === "hold" && this.still(k) && this.now - k.job.since > 6000) {
        if (this.routes.find((r) => r.id === d.routeId)?.everyMin) { if (k.unseen <= UNSEEN_MS) this.kept.round(d.routeId!, this.now, this.routes.find((r) => r.id === d.routeId)!.everyMin); else this.hooks.log(k.spec.name, "Round flown without seeing", { patrol: d.label, seconds: k.unseen / 1000 }); d.dueAt = d.since + Math.ceil((this.now - d.since) / (this.every(d) * 60_000)) * this.every(d) * 60_000; this.sendHome(k); return; }
        if (this.now < k.retryAt || this.sendPiece(k, d)) continue;
        /* No free lines at its height. It tries again in a moment. If it stays like this it goes home, and another one takes another height. */
        k.retryAt = this.now + 5000;
        if (k.waitFrom && this.now - k.waitFrom > NO_LINES_MS) this.sendHome(k);
      }
    }
    /* Handover: call the next one early enough to arrive before this one has to leave. */
    const only = d.crew.length === 1 ? this.known.get(d.crew[0]!)! : null;
    if (only?.job?.phase === "on" && this.now - d.reliefAt > 5000 && (d.kind !== "patrol" || !this.every(d))) {
      const spare = this.spareMin(only) * 60;
      if (spare < 300) {
        d.reliefAt = this.now;
        if (spare < this.reliefTime(d, only) + 75) this.staff(d, [only.spec.id]);
      }
    }
  }
  private every(d: Duty): number { return this.routes.find((r) => r.id === d.routeId)?.everyMin ?? 0; }
  private reliefTime(d: Duty, only: Known): number {
    if (d.kind !== "patrol") return this.rank(d.at!, { stealPatrols: true, workS: 120, ready: 60, exclude: [only.spec.id], ...(d.kind === "relay" ? { models: ["QN100", "QN210"] } : {}) })[0]?.etaS ?? 200;
    const r = this.routes.find((x) => x.id === d.routeId)!, mid = this.world.frame.toXY(r.points[Math.floor(r.points.length / 2)]!.pos);
    return this.rank(mid, { models: [...(r.models ?? [])], workS: 120, exclude: [only.spec.id] })[0]?.etaS ?? 200;
  }
  /** A drone does not take a LOOK at a point inside a no-fly zone: then, the edge of the zone on this side is close enough to aim. */
  private lookable(p: P): P { return this.noGo.some((z) => inside(p, z)) ? (this.book.get(this.world.drones.find((d) => d.model !== "QN020")!).nearestFree(p) ?? p) : p; }
  private arrived(k: Known, d: Duty): boolean {
    const m = k.state?.mode;
    if (d.kind === "verify") {
      if (!k.watch) return m === "observe";
      if (m !== "hold" || dist(this.position(k), k.watch) > 20) return false;
      const look = this.lookable(d.at!), [lat, lon] = this.toLL(look);
      this.issue({ op: "LOOK", to: { drones: [k.spec.id] }, pos: [lat, lon] }, ENGINE, [this.target(k, { op: "LOOK", lat, lon })]);
      return true;
    }
    if (d.kind === "relay") return m === "hold" && dist(this.position(k), d.at!) < 20;
    return (m === "route" || m === "hold") && dist(this.position(k), k.job!.entry) < 60;
  }

  /** A drone with one radio is in the air and out of reach of every Centinela that works. It goes home 90 s after the last thing it heard. */
  private cutOff(): boolean {
    const up = this.sentinels.filter((s) => s.online).map((s) => this.world.frame.toXY(s.pos));
    return [...this.known.values()].some((k) => k.model.radios === 1 && k.state && k.state.mode !== "nest" && !up.some((t) => dist(t, this.position(k)) < TOWER_REACH_M));
  }
  /** Where drones are left without radio because a Centinela is down, a Plus or a Pro goes up and repeats. Only for those with one radio: the others go on by the backbone, which reaches the whole site. */
  private relays(): void {
    const at = (s: Sentinel) => this.world.frame.toXY(s.pos), down = this.sentinels.filter((s) => !s.online), up = this.sentinels.filter((s) => s.online), want = new Map<string, { at: P; name: string }>();
    const any = this.world.drones.find((d) => d.model === "QN100" || d.model === "QN210");
    if (down.length && any && this.world.drones.some((d) => d.model !== "QN020" && this.world.model(d).radios === 1) && up.some((s) => s.internet)) {
      const reach = (p: P, s: Sentinel) => dist(p, at(s)) < TOWER_REACH_M, air = this.book.get(any);
      let dark = [...this.coverage.cells.map((c) => c.xy), ...this.outdoor().flatMap((r) => r.points.map((p) => this.world.frame.toXY(p.pos)))].filter((p) => down.some((s) => reach(p, s)) && !up.some((s) => reach(p, s)));
      while (dark.length > 2 && want.size < 3) {
        const best = [...dark, ...down.map(at)].filter((p) => !air.blocked(p)).map((p) => ({ p, n: dark.filter((q) => dist(p, q) < TOWER_REACH_M).length, d: Math.min(...up.map((s) => dist(p, at(s)))) })).sort((a, b) => b.n - a.n || a.d - b.d)[0];
        if (!best) break;
        const s = down.reduce((a, b) => (dist(at(b), best.p) < dist(at(a), best.p) ? b : a));
        if (!want.has(`R:${s.id}`)) want.set(`R:${s.id}`, { at: best.p, name: s.name });
        dark = dark.filter((q) => dist(best.p, q) >= TOWER_REACH_M);
      }
    }
    for (const [id, w] of want) if (!this.duties.has(id)) {
      this.duties.set(id, { id, kind: "relay", label: `Radio relay for ${w.name}`, crew: [], since: this.now, at: w.at, dueAt: this.now, releaseAt: Infinity, gapAt: 0, observedSince: 0, seq: 0, reliefAt: 0, everOn: false });
      this.hooks.log(ENGINE, "An area without radio", { instead: w.name, note: "A Plus or a Pro goes there to repeat orders and alerts" });
    }
    for (const [id, d] of this.duties) if (d.kind === "relay") d.releaseAt = want.has(id) ? Infinity : Math.min(d.releaseAt, this.now + 20_000);
  }

  /** Once a second. */
  tick(now: number): void {
    this.now = now;
    this.dispatch.tick(now);
    for (const k of this.known.values()) {
      const m = k.state?.mode;
      if (!m || m === "nest") continue;
      if (k.pilotAt) { this.makeRoom(k); k.idleSince = 0; continue; }
      if (m !== "takeoff" && m !== "landing" && k.model.code !== "QN020") this.coverage.see(this.position(k), k.model.footprintM, now, this.sees(k));
      if (k.job?.phase === "on" && !this.sees(k)) k.unseen += 1000;
      if (m === "route" || m === "hold" || m === "observe") {
        if (k.job || k.manual) k.idleSince = 0; else k.idleSince ||= now;
        if (!this.online() || now - k.recalledAt < 30_000) continue;
        if (this.wind(k) > k.model.wind_ms) { this.hooks.log(ENGINE, "Called home by the wind", { drone: k.spec.name, windMs: this.wind() }); this.endSteps(k, "The wind is over its limit, so it comes home."); k.manual = null; k.recalledAt = now; this.sendHome(k); }
        /* Flying without a job: left over from an outage or a cancelled duty. */
        else if (k.idleSince && now - k.idleSince > 25_000) { k.recalledAt = now; this.sendHome(k); }
      } else k.idleSince = 0;
    }
    this.stopped();
    this.arrivals();
    for (const k of this.known.values()) { this.keepSteps(k); this.radios(k); }
    if (now - this.relayAt > 5000) { this.relayAt = now; this.relays(); }
    this.searches = 0;
    const first = { verify: 0, relay: 1, patrol: 2 };
    if (this.online()) for (const d of [...this.duties.values()].sort((a, b) => first[a.kind] - first[b.kind])) this.work(d);
    for (const r of this.routes) {
      const was = this.kept.behind(r.id, now) !== null;
      this.kept.see(r.id, this.there(r), now, r.everyMin);
      const is = this.kept.behind(r.id, now) !== null;
      if (is !== was) this.hooks.log(ENGINE, is ? "Patrol not kept" : "Patrol kept again", { patrol: r.name, ...(is ? { why: this.shortOf(r) || "Not known" } : {}) });
    }
    const nests = this.nests(), key = JSON.stringify(nests);
    if (key !== this.nestKey) { this.nestKey = key; this.hooks.push({ t: "nests", data: nests }); }
    const events = this.field.active?.() ?? [], ev = events.join();
    if (ev !== this.lastEvents) {
      const was = this.lastEvents.includes("internet_down"), is = ev.includes("internet_down");
      if (was !== is) this.hooks.log(ENGINE, is ? "Internet lost" : "Internet is back", { note: is ? "No access from outside. The port keeps its panel, its orders and its video" : "Access from outside works again" });
      this.lastEvents = ev; this.hooks.push({ t: "events", data: events }); }
    if (now - this.coverageAt > 5000) { this.coverageAt = now; this.hooks.push({ t: "coverage", data: this.coverage.contract() }); }
  }

  /* ---- orders from a person ---- */

  private ids(req: OrderRequest): string[] { return "all" in req.to ? [...this.known.keys()] : [...new Set(req.to.drones)]; }
  private plan(k: Known, req: OrderRequest): { reasons: string[]; body?: OrderBody; shape?: Shape; lease?: Lease; path: P[]; metres: number; etaS: number; use: number; target?: P } {
    const none = { path: [] as P[], metres: 0, etaS: 0, use: 0 }, no = (reason: string) => ({ ...none, reasons: [reason] });
    const mode = k.state?.mode, home = req.op === "RETURN" || req.op === "LAND";
    const why = this.usable(k);
    if (k.state?.pilot) return no("A pilot flies it by hand, so it obeys nothing else until they give it back");
    if (why && !(req.op === "HOLD" || home || req.op === "SIGNAL")) return no(why);
    const pos = req.pos && this.world.frame.toXY(req.pos);
    const check = (shape: Shape, target: P) => {
      const lease = this.fit(k, shape, (req.ttlS ?? 60) * 1000);
      if (typeof lease === "string") return no(lease);
      const air = this.book.get(k.spec, lease.alt), points = shape.work(air, lease.track.corners[0]!)!, f = this.flight(k, points);
      if (!f) return no("There is no way there that respects the limits");
      const { need, use } = this.cost(k, shape, lease), left = k.state!.battery - use;
      const base = { path: f.path, metres: f.metres, etaS: f.etaS, use, target };
      if (left <= need) return { ...base, reasons: [`Not enough battery: it would have ${Math.max(0, Math.round(left))} % left there and needs ${Math.ceil(need)} % to come back`] };
      return { ...base, reasons: [], body: shape.body(lease.alt), shape, lease };
    };
    switch (req.op) {
      case "HOLD": return { ...none, reasons: [], body: { op: "HOLD" } };
      case "RETURN": case "LAND": {
        const path = mode === "nest" ? [] : k.air.home(this.position(k)), metres = pathLength([this.position(k), ...path]);
        return { path, metres, etaS: metres / groundSpeed(k.model, this.wind(k)), use: flightPct(k.model, metres, this.wind(k)), reasons: [], body: { op: req.op } };
      }
      case "SIGNAL":
        if (req.light && !k.model.sensors.includes("light")) return no("It carries no light");
        if (req.speaker && !k.model.sensors.includes("speaker")) return no("It carries no speaker");
        return { ...none, reasons: [], body: { op: "SIGNAL", light: req.light ?? false, speaker: req.speaker ?? false, messageId: req.messageId ?? 0 } };
      case "LOOK": return pos ? { ...none, reasons: mode === "nest" ? ["It is in its nest"] : this.noGo.some((z) => inside(pos, z)) ? ["That point is inside a no-fly zone. Choose one at its edge"] : [], body: { op: "LOOK", lat: req.pos![0], lon: req.pos![1] }, target: pos } : no("The place to look at is missing");
      case "GO": {
        if (!pos) return no("The destination is missing");
        const b = k.air.blocked(pos);
        return b ? no(b) : check(this.goTo(pos, Math.min(req.speed ?? 0, k.model.max_ms)), pos);
      }
      case "ORBIT": {
        if (!pos) return no("The centre is missing");
        const goal = k.air.nearestFree(pos), radius = req.radius ?? 40;
        if (!goal || dist(goal, pos) > radius + 60) return no(k.air.blocked(pos) ?? "It cannot get there");
        return check(this.circle(pos, radius, req.turns ?? 0), pos);
      }
      case "ROUTE": {
        const r = this.routes.find((x) => x.id === req.routeId);
        if (!r) return no("That route does not exist");
        const pts = this.routePoints(k.air, r).slice(0, 96);
        if (!pts.length) return no(k.model.code === "QN020" ? "It flies only inside its warehouse" : "No point of the route is open to it");
        return check(this.along(pts, req.turns ?? 1), pts[0]!.p);
      }
    }
  }
  /** Drones of an order that would go over the limit in the air. */
  private overLimit(req: OrderRequest): Set<string> {
    if (!["GO", "ORBIT", "ROUTE"].includes(req.op)) return new Set();
    const out = this.ids(req).filter((id) => { const k = this.known.get(id); return k && k.model.code !== "QN020" && k.state?.mode === "nest" && !k.job && !k.manual; });
    return new Set(out.slice(Math.max(0, this.limit - this.airborne())));
  }
  rehearse(req: OrderRequest): Rehearsal {
    const over = this.overLimit(req);
    const perDrone = this.ids(req).map((id) => {
      const k = this.known.get(id);
      if (!k) throw new Refused(`There is no drone called ${id}.`, 404);
      const p = this.plan(k, req);
      if (over.has(id)) p.reasons.unshift(this.limitText());
      const ok = p.reasons.length === 0 && p.body !== undefined, reasons = [...p.reasons];
      if (ok) {
        if (["GO", "ORBIT", "ROUTE"].includes(req.op) && k.model.code !== "QN020") reasons.push(`It flies at ${p.lease!.alt} m, on lines reserved for it, to keep apart from the others`);
        const duty = k.job && this.duties.get(k.job.duty);
        if (duty && !["LOOK", "SIGNAL"].includes(req.op)) reasons.push(duty.kind === "patrol" ? `It leaves ${duty.label}. Another drone takes over if one is ready` : `It stops ${duty.label.replace(/^./, (c) => c.toLowerCase())}`);
        if (this.wind(k) > k.model.wind_ms * 0.8) reasons.push(`Wind of ${this.wind()} m/s, close to its limit`);
      }
      const battery = k.state?.battery ?? 0;
      return { drone: id, ok, reasons, distanceM: Math.round(p.metres), etaS: Math.round(p.etaS), batteryUse: Math.round(p.use * 10) / 10, batteryLeft: Math.max(0, Math.round((battery - p.use) * 10) / 10), path: p.path.length ? [this.toLL(this.position(k)), ...p.path.map((x) => this.toLL(x))] : [] };
    });
    return { ok: perDrone.length > 0 && perDrone.every((d) => d.ok), perDrone };
  }
  order(req: OrderRequest, by: string): Order {
    const all = "all" in req.to, targets: Target[] = [], refused: { drone: string; result: string; at: number; hops: number; latencyMs: number }[] = [];
    if (all && !["HOLD", "RETURN", "LAND"].includes(req.op)) throw new Refused("To everyone at once you can only order hold, return or land. Choose the drones.");
    for (const id of this.ids(req)) if (!this.known.has(id)) throw new Refused(`There is no drone called ${id}.`, 404);
    req = this.patient(req, this.ids(req).map((id) => this.known.get(id)!));
    const over = this.overLimit(req);
    for (const id of this.ids(req)) {
      const k = this.known.get(id)!, p = this.plan(k, req);
      if (over.has(id)) p.reasons.unshift(this.limitText());
      if (!p.body || p.reasons.length) { refused.push({ drone: id, result: `Not sent: ${p.reasons[0]}`, at: this.now, hops: 0, latencyMs: 0 }); continue; }
      if (req.op !== "LOOK" && req.op !== "SIGNAL") k.next = null;
      /* The drones before it in this order may have taken lines since the plan was made. */
      const l = p.shape && this.fit(k, p.shape, (req.ttlS ?? 60) * 1000);
      if (typeof l === "string") { refused.push({ drone: id, result: `Not sent: ${l}`, at: this.now, hops: 0, latencyMs: 0 }); continue; }
      targets.push(p.shape && l ? this.booked(k, p.shape, l) : this.target(k, p.body));
      if (req.op === "LOOK" && k.steps && p.target) k.steps.heading = bearing(k.xy, p.target);
      if (req.op === "LOOK" || req.op === "SIGNAL") continue;
      this.leaveDuty(k);
      k.target = p.target; k.ended = null;
      /* To stop is part of moving by steps. Anything else from the map ends it. */
      if (k.steps && req.op === "HOLD") { k.steps.until = this.now + this.stepMs; k.steps.order = null; continue; }
      this.endSteps(k);
      k.manual = k.state?.mode === "nest" && (req.op === "HOLD" || req.op === "RETURN" || req.op === "LAND") ? null : req.op;
      if (req.op === "RETURN" || req.op === "LAND") k.restUntil = this.now + 5 * 60_000;
    }
    if (!targets.length) throw new Refused(refused.length === 1 ? `${this.name(refused[0]!.drone)}: ${refused[0]!.result.slice(10)}.` : "None of the chosen drones can do it. Rehearse the order to see why.");
    if (all) { this.pausedUntil = this.now + PAUSE_MS; this.hooks.log(by, "Patrols paused for 10 minutes", {}); }
    const o = this.issue(req, by, targets);
    if (req.op !== "LOOK" && req.op !== "SIGNAL") for (const t of targets) { const k = this.known.get(t.drone)!; if (!k.steps) k.manualId = o.id; }
    if (refused.length) { o.replies.push(...refused); this.hooks.push({ t: "order", data: o }); }
    return o;
  }

  /* ---- moving a drone by steps: each step is an order like the others, with the same checks ---- */

  private get stepMs(): number { return (this.world.file.stepTimeoutS ?? STEP.timeoutS) * 1000; }
  private onStep(k: Known): boolean {
    const o = k.steps?.order, l = this.corridors.of(k.spec.id).at(-1);
    if (!o || !["queued", "sent", "partial", "accepted"].includes(o.status)) return false;
    /* Its "done" can get lost: that it says it is there, and still, is as good. */
    return !(o.status === "accepted" && l && k.target && this.still(k) && dist(k.xy, k.target) < 5 && Math.abs((k.state?.alt ?? l.alt) - l.alt) <= 2);
  }
  /** Why it cannot take any step now. */
  private noStep(k: Known, by: string): string | null {
    const why = this.usable(k), m = k.state?.mode, old = Math.round((this.now - k.at) / 1000);
    if (why) return why;
    if (m === "nest" || m === "takeoff") return "It is not in the air yet";
    if (m === "return") return "It is on its way home. Order Hold first";
    if (k.steps && k.steps.by !== by) return `${k.steps.by} is moving it`;
    if (this.onStep(k)) return "One step at a time: the last one has not ended";
    if (this.now - k.at > STEP.oldMs) return `Its last report is ${old} s old. Wait for the next one`;
    return null;
  }
  private stepShape(k: Known, r: StepRequest): Shape {
    const v = ahead(LEVEL[r.move] === undefined ? 0 : (r.size ?? STEP.size), (k.steps?.heading ?? k.state!.direction ?? 0) + (LEVEL[r.move] ?? 0));
    let goal = { x: k.xy.x + v.x, y: k.xy.y + v.y };
    const up = r.move === "up" ? STEP.upM : r.move === "down" ? -STEP.upM : 0;
    return {
      /* From where it stops, if it is flying now. Straight on: a step does not go round anything. */
      work: (air, from) => { goal = { x: from.x + v.x, y: from.y + v.y }; return air.blocked(goal) || !air.clear(from, goal) ? null : [goal]; },
      repeats: false, goal: () => goal, ...(up ? { alt: Math.round(k.state!.alt ?? k.layer) + up } : {}),
      body: (alt) => { const [lat, lon] = this.toLL(goal); return { op: "GO", lat, lon, alt, speed: STEP.speedMs }; },
    };
  }
  /** Why a flight of this size does not fit, or null. */
  private stepFits(k: Known, r: StepRequest): string | null {
    const shape = this.stepShape(k, r), alt = shape.alt ?? k.layer;
    if (shape.alt !== undefined) {
      if (k.air.indoor) return "Inside the warehouse it keeps its height";
      if (alt > this.heights.at(-1)!) return `${this.heights.at(-1)} m is the highest it may fly here`;
      if (alt < this.heights[0]!) return `${this.heights[0]} m is the lowest it may fly here`;
    }
    const air = this.book.get(k.spec, alt), v = shape.goal!();
    /* The first thing in the way, seen every metre. */
    for (let n = Math.ceil(dist(k.xy, v)), i = 0; i <= n; i++) { const b = air.blocked(n ? { x: k.xy.x + ((v.x - k.xy.x) * i) / n, y: k.xy.y + ((v.y - k.xy.y) * i) / n } : v); if (b) return i ? b : `Where it is now: ${b}`; }
    const l = this.fit(k, shape, STEP.ttlS * 1000);
    if (typeof l === "string") return l;
    if (l.track.way.length !== 1) return "There is something in between";
    const { use, need } = this.cost(k, shape, l), left = k.state!.battery - use;
    return left <= need ? `Not enough battery: it would have ${Math.max(0, Math.round(left))} % left and needs ${Math.ceil(need)} % to come back` : null;
  }
  /** A place to look at in that direction. A drone does not look outside the limits or into a no-fly zone. */
  private lookAt(k: Known, heading: number): P | null {
    for (const m of [200, 120, 70, 40, 20]) { const v = ahead(m, heading), p = { x: k.xy.x + v.x, y: k.xy.y + v.y }; if (inside(p, this.world.fence) && !this.noGo.some((z) => inside(p, z))) return p; }
    return null;
  }
  private checkStep(k: Known, r: StepRequest, by: string): StepCheck {
    const heading = k.steps?.heading ?? k.state?.direction ?? 0, turn = turned(r), here = Math.round(k.state?.alt ?? 0), no = this.noStep(k, by);
    if (turn) {
      const to = (heading + turn + 360) % 360, reason = no ?? (this.lookAt(k, to) ? null : "There it would look outside the limits");
      return { ok: !reason, pos: this.toLL(k.xy), alt: here, heading: Math.round(to), ...(reason ? { reason: `${reason}.` } : {}) };
    }
    const goal = this.stepShape(k, r), reason = no ?? this.stepFits(k, r), base = { pos: this.toLL(goal.goal!()), alt: goal.alt ?? here, heading: Math.round(heading) % 360 };
    if (!reason) return { ok: true, ...base };
    const fits = no || LEVEL[r.move] === undefined ? undefined : STEP.sizes.toReversed().find((size) => size < (r.size ?? STEP.size) && !this.stepFits(k, { ...r, size }));
    return { ok: false, ...base, reason: `${reason}.`, ...(fits ? { fits } : {}) };
  }
  private inStep(id: string): Known { const k = this.known.get(id); if (!k) throw new Refused(`There is no drone called ${id}.`, 404); return k; }
  /** The eight steps at once: what would happen. Nothing is sent. */
  steps(id: string, by: string, size: 5 | 10 | 25 = 10, degrees: 15 | 45 = 45): Record<StepMove, StepCheck> {
    const k = this.inStep(id);
    return Object.fromEntries(MOVES.map((move) => [move, this.checkStep(k, { move, size, degrees }, by)])) as Record<StepMove, StepCheck>;
  }
  /**
   * A person takes the drone, before knowing where to move it: it stops, by both radios at once, and nobody else gives it work. Also in the middle of a round, and with an old report: to stop is always safe.
   * The first step can go out at once after it. It waits until the drone is still.
   */
  take(id: string, by: string): Order {
    const k = this.inStep(id), mode = k.state?.mode;
    const no = !k.state || mode === "nest" ? "It is in its nest" : k.pilotAt ? "A pilot flies it by hand" : mode === "landing" ? "It is landing" : mode === "fault" ? "It reports a fault" : k.steps && k.steps.by !== by ? `${k.steps.by} is moving it` : null;
    if (no) throw new Refused(`${k.spec.name}: ${no}.`, 409);
    if (!k.steps) { this.leaveDuty(k); this.hooks.log(by, "Takes the drone", { drone: k.spec.name }); }
    k.next = null; k.then = null; k.watch = null; k.ended = null; k.manual = "STEPS"; k.manualId = ""; k.target = undefined;
    k.steps = { by, until: this.now + this.stepMs, heading: k.steps?.heading ?? k.state!.direction ?? 0, order: null, aim: { at: this.now, n: 0 } };
    return this.issue({ op: "HOLD", to: { drones: [id] }, ttlS: STEP.ttlS }, by, [this.target(k, { op: "HOLD" })]);
  }
  step(id: string, r: StepRequest, by: string): Order {
    const k = this.inStep(id), c = this.checkStep(k, r, by);
    if (!c.ok) {
      this.hooks.log(by, "Step refused", { drone: k.spec.name, move: r.move, ...(LEVEL[r.move] === undefined ? {} : { metres: r.size ?? STEP.size }), reason: c.reason! });
      throw new Refused(`${k.spec.name}: ${c.reason}`, 409, c.fits);
    }
    const heading = turned(r) ? c.heading : (k.steps?.heading ?? k.state!.direction ?? 0), to = { drones: [id] }, still = !this.moving(k), step = { ...r }, req = { to, step, ttlS: STEP.ttlS };
    if (!k.steps) { this.leaveDuty(k); this.hooks.log(by, "Moves a drone by hand", { drone: k.spec.name }); }
    k.next = null; k.then = null; k.watch = null; k.ended = null; k.manual = "STEPS"; k.manualId = "";
    const steps = k.steps = { by, until: this.now + this.stepMs, heading, order: null as Order | null, aim: { at: this.now, n: 0 } };
    if (turned(r)) {
      /* On the move it stops first, and turns when it is still: see keepSteps(). */
      if (still) { const [lat, lon] = this.toLL(this.lookAt(k, heading)!); steps.order = this.issue({ ...req, op: "LOOK", pos: [lat, lon] }, by, [this.target(k, { op: "LOOK", lat, lon })]); }
      else { k.target = undefined; steps.aim.at = 0; steps.order = this.issue({ ...req, op: "HOLD" }, by, [this.target(k, { op: "HOLD" })]); }
    } else {
      const shape = this.stepShape(k, r), l = this.fit(k, shape, STEP.ttlS * 1000);
      if (typeof l === "string") throw new Refused(`${k.spec.name}: ${l}.`, 409);
      steps.order = this.issue({ ...req, op: "GO", pos: c.pos, alt: l.alt }, by, [this.booked(k, shape, l)]);
    }
    return steps.order;
  }
  giveBack(id: string, by: string): void {
    const k = this.inStep(id);
    if (!k.steps) return;
    this.endSteps(k);
    this.hooks.log(by, "Gives the drone back", { drone: k.spec.name });
  }
  /** Somebody may no longer give orders: what they move by hand goes back at once. */
  release(by: string): void { for (const k of this.known.values()) if (k.steps?.by === by) this.endSteps(k, `${by} can no longer move it.`); }
  /** Oroneta has it again: a patrol takes it, or it goes home. With a reason, it was not the person who ended it. */
  private endSteps(k: Known, why?: string): void {
    if (!k.steps) return;
    if (why) { k.ended = { at: this.now, why }; this.hooks.log(ENGINE, "Takes the drone back", { drone: k.spec.name, from: k.steps.by, why }); }
    k.steps = null;
    if (k.manual === "STEPS") k.manual = null;
  }
  private keepSteps(k: Known): void {
    if (k.ended && this.now - k.ended.at > STEP.sayMs) k.ended = null;
    const s = k.steps;
    if (!s) return;
    if (this.now >= s.until) { const min = this.stepMs / 60_000; this.endSteps(k, `No step for ${min >= 1 ? `${Math.round(min * 10) / 10} ${min === 1 ? "minute" : "minutes"}` : `${Math.round(this.stepMs / 1000)} seconds`}, so Oroneta has it again.`); return; }
    /* In flight the nose may follow the way. Once there, it looks where the person left it. */
    const off = Math.abs(((k.state?.direction ?? s.heading) - s.heading + 540) % 360 - 180);
    if (this.onStep(k) || k.next || off < STEP.offDeg || s.aim.n >= 4 || this.now - s.aim.at < STEP.aimMs || !this.still(k)) return;
    const p = this.lookAt(k, s.heading);
    s.aim = { at: this.now, n: s.aim.n + 1 };
    if (p) { const [lat, lon] = this.toLL(p); this.issue({ op: "LOOK", to: { drones: [k.spec.id] }, pos: [lat, lon] }, ENGINE, [this.target(k, { op: "LOOK", lat, lon })]); }
  }

  addRoute(r: Omit<Route, "id">, by: string): Route {
    if (r.drones.some((d) => !this.known.has(d))) throw new Refused("The route names a drone that does not exist.", 404);
    const who = [...this.known.values()].filter((k) => this.mayFly(k, r as Route));
    if (!who.length) throw new Refused("No drone may fly this route.");
    for (const [n, p] of r.points.entries()) { const xy = this.world.frame.toXY(p.pos), why = who.map((k) => this.book.get(k.spec).blocked(xy)); if (why.every((w) => w !== null)) throw new Refused(`Point ${n + 1}: ${why[0]}.`); }
    const n = this.routes.reduce((m, x) => Math.max(m, Number(x.id.slice(3)) || 0), 0) + 1, route: Route = { ...r, id: `RT-${String(n).padStart(2, "0")}` };
    this.routes.push(route);
    this.coverage.rebuild(this.outdoor());
    this.syncDuties();
    this.hooks.log(by, "Route created", { route: route.id, name: route.name, points: route.points.length });
    this.hooks.push({ t: "route", data: route });
    return route;
  }
  removeRoute(id: string, by: string): void {
    const at = this.routes.findIndex((r) => r.id === id);
    if (at < 0) throw new Refused("That route does not exist.", 404);
    const [r] = this.routes.splice(at, 1);
    this.kept.forget(id);
    this.syncDuties();
    this.coverage.rebuild(this.outdoor());
    this.hooks.log(by, "Route removed", { route: id, name: r!.name });
  }
  closeAll(by: string, note: string): void { for (const i of this.incidents) if (i.state === "new" || i.state === "verifying") this.decide(i.id, "dismissed", note, by, false); else if (i.inProgress) this.close(i.id, note, by); this.pausedUntil = 0; }

  /* ---- what Mirador sees ---- */

  drones(): Drone[] {
    return [...this.known.values()].map((k) => {
      const p = this.position(k), s = k.state, mode = s?.mode ?? "nest", duty = k.job && this.duties.get(k.job.duty);
      const text = mode === "nest" ? (this.now - k.leaveTold < LEAVE_AGAIN_MS && this.shell(k.spec.nest, k.spec.bay) === "opening" ? "Its nest opens for it" : k.beside ? "Beside its nest: somebody has to put it back" : (s?.battery ?? 0) < 100 ? "Charging" : "Ready in its nest") : mode === "landing" ? "Landing" : mode === "return" ? "Returning to its nest" : mode === "lost" ? "No link: returns by itself" : mode === "fault" ? "Fault"
        : duty ? (k.job!.phase === "called" && duty.crew.length > 1 ? `Taking over from ${this.name(duty.crew.find((x) => x !== k.spec.id)!)}: ${duty.label}` : duty.label) : k.pilotAt ? "Flown by hand by a pilot" : k.steps ? `Moved by ${k.steps.by}` : k.manual ? "Under direct order" : "Holding";
      return {
        id: k.spec.id, shortId: k.spec.shortId, dic: k.spec.dic, name: k.spec.name, model: k.spec.model, mode, pos: this.toLL(p), alt: Math.round((s?.alt ?? 0) * 10) / 10, heading: Math.round(s?.direction ?? 0), speed: Math.round((s?.speed ?? 0) * 10) / 10,
        battery: s?.battery ?? 0, spareMin: this.spareMin(k), homeNest: k.spec.nest, link: { ...k.link, ways: k.ways, ...(this.radioWarning(k) ? { warning: this.radioWarning(k) } : {}) }, ...(s?.charge ? { charge: { state: s.charge, ...(s.chargePct === undefined ? {} : { pct: s.chargePct }), ...(k.noCharge ? { fault: k.noCharge } : {}) } } : {}), duty: text,
        video: mode !== "nest" && this.now - k.at < 15_000 && this.videoAt(p, k.air.indoor),
        ...(k.steps ? { manual: { by: k.steps.by, until: k.steps.until, heading: Math.round(k.steps.heading) % 360, busy: this.onStep(k) } } : {}), ...(k.beside ? { besideNest: { since: k.beside } } : {}), ...(k.pilotAt ? { pilot: { since: k.pilotAt } } : {}), ...(k.ended ? { manualEnded: k.ended } : {}), ...(s?.eyes ? { eyes: s.eyes } : {}), ...(k.blind ? { notSeeing: { since: k.blind.since, text: this.blindText(k) } } : {}),
        ...(duty?.kind === "relay" ? { relay: duty.id.slice(2) } : {}), ...(duty?.routeId ? { routeId: duty.routeId } : {}), ...(duty?.incident ? { taskId: duty.incident } : {}), ...(k.target && mode !== "nest" && mode !== "return" && mode !== "landing" ? { target: this.toLL(k.target) } : {}),
      };
    });
  }
  /** The shells of the nests on a post. */
  shells?: Shells;
  /** Undefined: its nest has no shell. null: nobody says how it is. */
  private shell(nest: string, bay: number): ShellState | null | undefined { const s = this.shells?.of(nest, bay, this.now); return s === undefined && this.world.nests.get(nest)!.post ? null : s; }
  /** Out of its nest, or under an open shell that has had a second to hear that it has to stay so. */
  private mayLeave(k: Known): boolean {
    const { nest, bay, shortId } = k.spec, shell = this.shell(nest, bay);
    if (shell === undefined || (k.state && k.state.mode !== "nest")) return true;
    if (this.now - k.leaveTold >= LEAVE_AGAIN_MS) { if (this.now - k.leaveTold > LEAVE_S * 1000) k.leaveAt = this.now; k.leaveTold = this.now; this.shells?.leave(nest, bay, shortId, this.now); }
    return shell === "open" && this.now - k.leaveAt >= 1000;
  }
  /** How the real nests are. Absent: in the simulator. */
  places?: (nest: string, now: number) => NestPlace[] | undefined;
  nests(): Nest[] {
    return this.world.file.nests.map((n) => {
      const home = [...this.known.values()].filter((k) => k.spec.nest === n.id && k.state?.mode === "nest"), occupants = home.map((k) => k.spec.id);
      return { id: n.id, name: n.name, pos: n.pos, size: n.size, ...(n.indoor ? { indoor: true as const } : {}), bays: n.bays, occupants, ...(occupants[0] ? { occupant: occupants[0] } : {}), ...this.placed(n.id, home.some((k) => k.state!.battery < 100)), ...(n.video ? { video: true } : {}), ...this.shelled(n.id, n.bays) };
    });
  }
  private shelled(id: string, bays: number): Pick<Nest, "shells"> { const all = Array.from({ length: bays }, (_, bay) => this.shell(id, bay)); return all.some((x) => x !== undefined) ? { shells: all.map((x) => x ?? null) } : {}; }
  private placed(id: string, low: boolean): Pick<Nest, "charging" | "online" | "places"> {
    const places = this.places?.(id, this.now);
    return places ? { charging: places.some((p) => p.charging), online: places.some((p) => p.online), places } : { charging: low, online: true };
  }
  /** On their way to their nest, for its landing light. */
  coming(): { nest: string; bay: number; shortId: number }[] { return [...this.known.values()].filter((k) => k.state?.mode === "return" || k.state?.mode === "landing" || k.state?.mode === "lost").map((k) => ({ nest: k.spec.nest, bay: k.spec.bay, shortId: k.spec.shortId })); }
  setDuty(id: string, pct: number): void { const s = this.sentinels.find((x) => x.id === id); if (s) s.dutyPct = pct; }
  sentinelList(): Sentinel[] { return this.sentinels; }
  /** Routes with the drones on them now, so the panel can show who patrols what. */
  routeList(): Route[] { return this.routes; }
  /** On its patrol, heard not long ago, and it sees. On its way there does not count. */
  private there(r: Route): boolean { return this.dutyCrew(r.id).some((id) => { const k = this.known.get(id)!; return k.job?.phase === "on" && this.sees(k) && this.now - k.at < HEARD_MS && (k.state?.mode === "route" || k.state?.mode === "hold"); }); }
  patrols(): PatrolWatch[] {
    return this.kept.list(this.routes, this.now).map((w) => {
      const b = this.kept.behind(w.routeId, this.now), r = this.routes.find((x) => x.id === w.routeId)!;
      if (!b) return w;
      const min = (t: number) => Math.max(1, Math.floor((this.now - t) / 60_000)), why = this.shortOf(r);
      const slips = this.kept.slips(w.routeId, this.now), most = Math.max(1, ...slips), worst = most < 60 ? `${most} min` : `${Math.floor(most / 60)} h${most % 60 ? ` ${most % 60} min` : ""}`;
      /* It is over: say what happened, and not that something is wrong. */
      if (!b.late) return { ...w, warning: { since: b.since, late: false, text: `${r.name}: ${r.everyMin ? (slips.length > 1 ? `${slips.length} rounds were late in the last hour, one of them by ${worst}.` : `One round was ${worst} late.`) : slips.length > 1 ? `${slips.length} gaps in the last hour, the longest of ${worst}.` : `Nobody was there for ${worst} in the last hour.`}` } };
      const what = r.everyMin
        ? `Rounds every ${r.everyMin} min cannot be kept now. ${w.lastAt ? `Last round ${min(w.lastAt)} min ago.` : "No round yet."}`
        : `Nobody watching for ${min(w.emptySince ?? b.since)} min.`;
      return { ...w, warning: { since: b.since, late: b.late, text: `${r.name}: ${what}${why ? ` ${why}` : ""}` } };
    });
  }
  /** What the drones that can fly this patrol are doing, when they are not on it. */
  private shortOf(r: Route): string {
    if (this.now < this.pausedUntil) return "Patrols are paused.";
    const blind = this.dutyCrew(r.id).map((id) => this.known.get(id)!).filter((k) => k.job?.phase === "on" && !this.sees(k));
    if (blind.length) return `${blind.map((k) => k.spec.name).join(" and ")} is there, but its cameras do not see.`;
    const may = [...this.known.values()].filter((k) => this.mayFly(k, r)), n = { charging: 0, checking: 0, hand: 0, other: 0 };
    for (const k of may) {
      const duty = k.job?.duty ?? "";
      if (k.manual) n.hand++; else if (duty.startsWith("V:")) n.checking++; else if (duty.startsWith("P:") && duty !== `P:${r.id}`) n.other++;
      else if (!k.job && (k.state?.mode === "return" || k.state?.mode === "landing" || (k.state?.mode === "nest" && k.state.battery < READY_PCT))) n.charging++;
    }
    const parts = [[n.charging, "charging or on the way to charge"], [n.checking, "checking an incident"], [n.other, "on another patrol"], [n.hand, "under a direct order"]].filter(([x]) => x).map(([x, t]) => `${x} ${t}`);
    return parts.length ? `Of its ${may.length} drones: ${parts.join(", ")}.` : "";
  }
  private blindText(k: Known): string {
    if (k.blind!.again) return `${k.spec.name}: its cameras have just started to see again.`;
    const up = k.state!.mode !== "nest", s = Math.round((this.now - k.blind!.since) / 1000);
    return `${k.spec.name}: its cameras do not see${s >= 120 ? `, for ${Math.floor(s / 60)} min` : ""}. ${up ? "It flies as always, but nobody is watching from there." : "It can fly, but it would not watch."}`;
  }
  dutyCrew(routeId: string): string[] { return this.duties.get(`P:${routeId}`)?.crew ?? []; }
  site(): Site { const f = this.world.file; return { id: f.id, name: f.name, fictional: true, centre: f.centre, zones: f.zones, sentinels: this.sentinels, nests: this.nests(), maxAltM: f.maxAltM, maxDronesPerPilot: f.maxDronesPerPilot, maxDronesNote: f.maxDronesNote, pilotsOnDuty: f.pilotsOnDuty, remoteAccess: this.field.remoteAccess?.() ?? true, timeZone: f.timeZone, radioRegions: f.radioRegions, noPicture: withoutPicture(this.world, this.routes) }; }
  snapshot(speed: number): Snapshot {
    return { now: this.now, simulated: true, speed, windMs: this.wind(), site: this.site(), models: this.world.rawModels, drones: this.drones(), vessels: this.field.vessels(), routes: this.routeList(), incidents: this.incidents.filter((i, n) => n >= this.incidents.length - 100 || unfinished(i)), orders: this.dispatch.orders.slice(-50), radio: this.field.radio(), coverage: this.coverage.contract(), events: this.field.active?.() ?? ([] as SimEvent[]), patrols: this.patrols() };
  }
}
