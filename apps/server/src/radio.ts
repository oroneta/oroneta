/** The air of the simulator. Two engines: the real ARIS node code in a separate process (aris.ts), or this simple statistical model. */
import type { RadioHop, RadioStats } from "@oroneta/contract";
import type { Layer } from "./field.ts";
import { Rng } from "./rng.ts";

export interface RadioNode { id: string; x: number; y: number; role: "centinela" | "drone"; layers: Layer[] }
/** to: a node, "*" for everyone in range, or TOWER for the Centinela with the best route. */
export interface Send { from: string; to: string; type: number; bytes: Uint8Array; tag: string; layer: Layer; reliable: boolean }
export interface Delivered { at: number; layer: Layer; to: string; from: string; hops: number; ms: number; type: number; bytes: Uint8Array }
export interface RadioEvents {
  delivered(d: Delivered): void;
  /** Only for reliable messages. */
  done(r: { from: string; to: string; tag: string; layer: Layer; ok: boolean }): void;
  hops(h: RadioHop[]): void;
}
export const TOWER = "tower";
export interface Radio {
  readonly engine: RadioStats["engine"];
  events: RadioEvents;
  /** epoch: Unix ms of the first step. */
  start(nodes: RadioNode[], epoch: number): Promise<void>;
  move(nodes: [id: string, x: number, y: number][]): void;
  power(id: string, on: boolean): void;
  send(m: Send): void;
  step(ms: number): Promise<void>;
  stats(): RadioStats;
  /** Share of time that a node has been transmitting on the flock layer, percent. In Europe the law allows 1. */
  duty(id: string): number;
  close(): void;
}
export const noRadioEvents: RadioEvents = { delivered() {}, done() {}, hops() {} };

/** Mean range in metres of the ARIS simulator with its default losses. */
export const RANGE_M: Record<Layer, number> = { bandada: 1021, troncal: 4652 };
/** Calculated from distance with the path loss of a port. Not measured. */
export const snrAt = (metres: number, layer: Layer): number => Math.round((30 * Math.log10(RANGE_M[layer] / Math.max(5, metres)) + (layer === "bandada" ? 8 : -7)) * 10) / 10;

/** Counters shared by both engines. Broadcasts are not counted: nobody can tell who should have heard them. */
export class Tally {
  delivered = 0; lost = 0;
  private readonly times: number[] = [];
  hit(ms?: number): void { this.delivered++; if (ms !== undefined) this.times.push(ms); if (this.times.length > 400) this.times.shift(); }
  percentile(q: number): number { const s = [...this.times].sort((a, b) => a - b); return Math.round(s[Math.min(s.length - 1, Math.floor(s.length * q))] ?? 0); }
}
export const kindOf = (type: number): RadioHop["kind"] => (type === 1 ? "status" : (["order", "reply", "alert", "order", "beacon", "order"] as const)[type & 7]!);

const FRAME_BYTES = 66, HELLO_MS = 15_000;
const airMs = (bytes: number, layer: Layer): number => (layer === "bandada" ? ((bytes + FRAME_BYTES) * 8) / 50 : 25 + (bytes + FRAME_BYTES) * 1.5);

interface Node extends RadioNode { on: boolean; airMs: number; hello: number }
interface Flight { m: Send; to: string; at: number; ok: boolean; ms: number }

/** Loss grows with distance. No collisions and no forwarding, so it is kinder than the real thing. Reported as engine "model". */
export class ModelRadio implements Radio {
  readonly engine = "model" as const;
  events: RadioEvents = noRadioEvents;
  private readonly rng: Rng;
  private nodes = new Map<string, Node>();
  private epoch = 0; private now = 0;
  private flights: Flight[] = [];
  private readonly tally = new Tally();
  private air: Record<Layer, number> = { bandada: 0, troncal: 0 };
  constructor(seed: number) { this.rng = new Rng(seed ^ 0xa515); }

  start(nodes: RadioNode[], epoch: number): Promise<void> {
    this.epoch = epoch;
    this.nodes = new Map(nodes.map((n) => [n.id, { ...n, on: true, airMs: 0, hello: this.rng.range(0, HELLO_MS) }]));
    return Promise.resolve();
  }
  move(list: [string, number, number][]): void { for (const [id, x, y] of list) { const n = this.nodes.get(id); if (n) { n.x = x; n.y = y; } } }
  power(id: string, on: boolean): void { const n = this.nodes.get(id); if (n) n.on = on; }
  duty(id: string): number { return this.now ? Math.round(((this.nodes.get(id)?.airMs ?? 0) / this.now) * 10000) / 100 : 0; }
  close(): void { this.flights = []; }

  private quality(a: Node, b: Node, layer: Layer): number {
    if (a === b || !a.on || !b.on || !a.layers.includes(layer) || !b.layers.includes(layer)) return 0;
    const r = Math.hypot(a.x - b.x, a.y - b.y) / RANGE_M[layer];
    return r > 1.3 ? 0 : 1 / (1 + Math.exp((r - 0.95) * 14));
  }
  private spend(n: Node, bytes: number, layer: Layer): number { const ms = airMs(bytes, layer); if (layer === "bandada") n.airMs += ms; this.air[layer] += ms; return ms; }
  send(m: Send): void {
    const from = this.nodes.get(m.from);
    if (!from?.on) { if (m.reliable) this.flights.push({ m, to: m.to, at: this.now, ok: false, ms: 0 }); return; }
    if (m.to === "*") {
      const ms = this.spend(from, m.bytes.length, m.layer) + this.rng.range(4, 20);
      for (const n of this.nodes.values()) { const q = this.quality(from, n, m.layer); if (q > 0 && this.rng.chance(q)) this.flights.push({ m, to: n.id, at: this.now + ms, ok: true, ms }); }
      return;
    }
    const targets = m.to === TOWER ? [...this.nodes.values()].filter((n) => n.role === "centinela") : [this.nodes.get(m.to)].filter((n) => n !== undefined);
    const to = targets.sort((a, b) => this.quality(from, b, m.layer) - this.quality(from, a, m.layer))[0];
    if (!to) return;
    const q = this.quality(from, to, m.layer);
    let ms = 4, ok = false, tries = 0;
    do { ms += this.spend(from, m.bytes.length, m.layer) + this.rng.range(2, 14) + 120 * tries; ok = this.rng.chance(q); tries++; } while (!ok && m.reliable && tries < 6);
    this.flights.push({ m, to: to.id, at: this.now + ms, ok, ms });
  }
  step(ms: number): Promise<void> {
    this.now += ms;
    for (const n of this.nodes.values()) if (n.on && (n.hello -= ms) <= 0) {
      n.hello += HELLO_MS;
      for (const l of n.layers) this.spend(n, 20, l);
    }
    const due = this.flights.filter((f) => f.at <= this.now).sort((a, b) => a.at - b.at);
    this.flights = this.flights.filter((f) => f.at > this.now);
    for (const f of due) {
      const { m, to } = f, t = this.epoch + f.at, ok = f.ok && Boolean(this.nodes.get(to)?.on);
      if (m.to !== "*") {
        if (ok) this.tally.hit(f.ms); else this.tally.lost++;
        this.events.hops([{ from: m.from, to, layer: m.layer, at: t, ok, kind: kindOf(m.type) }]);
      }
      if (ok) this.events.delivered({ at: t, layer: m.layer, to, from: m.from, hops: 1, ms: f.ms, type: m.type, bytes: m.bytes });
      if (m.reliable) this.events.done({ from: m.from, to, tag: m.tag, layer: m.layer, ok });
    }
    return Promise.resolve();
  }
  stats(): RadioStats {
    const pct = (l: Layer) => (this.now ? Math.round((this.air[l] / this.now) * 10000) / 100 : 0);
    return { engine: "model", delivered: this.tally.delivered, lost: this.tally.lost, p50Ms: this.tally.percentile(0.5), p95Ms: this.tally.percentile(0.95), airtimePct: { bandada: pct("bandada"), troncal: pct("troncal") } };
  }
}
