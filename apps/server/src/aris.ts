/**
 * The real ARIS node code, `aris-air` (radio/README.md). One JSON line per command; time moves only with `step`.
 * Where it runs is not known here: node.ts starts it as a process, and in the browser it is WebAssembly.
 */
import type { RadioStats } from "@oroneta/contract";
import { fromHex, toHex } from "@oroneta/trino";
import type { Layer } from "./field.ts";
import { Tally, kindOf, noRadioEvents, type Radio, type RadioEvents, type RadioNode, type Send } from "./radio.ts";

/** Lines to and from aris-air, without their end. Each command gets its answers in order. */
export interface Lines { send(line: string): void; onLine(f: (line: string) => void): void; onFail(f: (e: Error) => void): void; close(): void }
/** Nodes need this long to find each other after power on. */
const DISCOVERY_MS = 40_000;
const POLL_MS = 10_000;
/** What the installer sets, spec/TRINO.md. With 30 s the backbone is full much sooner. */
const HELLO_S = 60;

type Line = Record<string, unknown> & { ev: string };
interface Hop { t: number; from: string; to: string; layer: Layer; origin: string }
interface Stats { now: number; layers: Record<Layer, { channel_pct: number }>; nodes: ({ id: string } & Partial<Record<Layer, { air_pct: number; hour_pct?: number }>>)[] }

export class ArisRadio implements Radio {
  readonly engine = "aris" as const;
  events: RadioEvents = noRadioEvents;
  private readonly lines: Lines;
  private readonly waiting: { resolve: (l: Line) => void; reject: (e: Error) => void }[] = [];
  private readonly seed: number;
  private zero = 0; private now = 0; private polled = 0; private n = 0;
  private readonly tally = new Tally();
  private recent: Hop[] = [];
  private failure: Error | null = null;
  /** What we sent, by our own tag: ARIS returns it with every event. */
  private readonly sent = new Map<string, { m: Send; at: number }>();
  private readonly last: Record<Layer, { pct: number; now: number }> = { bandada: { pct: 0, now: 0 }, troncal: { pct: 0, now: 0 } };
  private air: Record<Layer, number> = { bandada: 0, troncal: 0 };
  private duties = new Map<string, number>();

  constructor(seed: number, lines: Lines) {
    this.seed = seed; this.lines = lines;
    lines.onFail((e) => { this.failure ??= e; for (const w of this.waiting.splice(0)) w.reject(e); });
    lines.onLine((s) => {
      let l: Line;
      try { l = JSON.parse(s) as Line; } catch { return; }
      if (l.ev === "ok" || l.ev === "error") this.waiting.shift()?.resolve(l);
      else this.heard(l);
    });
  }

  private cmd(o: Record<string, unknown>): Promise<Line> {
    if (this.failure) return Promise.reject(this.failure);
    return new Promise((resolve, reject) => { this.waiting.push({ resolve, reject }); this.lines.send(JSON.stringify(o)); });
  }
  private quiet(o: Record<string, unknown>): void { this.cmd(o).catch(() => {}); }

  async start(nodes: RadioNode[], epoch: number): Promise<void> {
    const must = async (o: Record<string, unknown>) => { const r = await this.cmd(o); if (r.ev === "error") throw new Error(`aris-air: ${JSON.stringify(r)}`); };
    await must({ cmd: "reset", seed: this.seed, hello_s: HELLO_S });
    await must({ cmd: "trace", hops: true });
    for (const n of nodes) await must({ cmd: "add", id: n.id, x: Math.round(n.x), y: Math.round(n.y), role: n.role, layers: n.layers });
    await must({ cmd: "step", ms: DISCOVERY_MS });
    this.recent = [];
    this.now = this.polled = DISCOVERY_MS;
    this.zero = epoch - DISCOVERY_MS;
  }
  move(nodes: [string, number, number][]): void { if (nodes.length) this.quiet({ cmd: "move", nodes: nodes.map(([id, x, y]) => [id, Math.round(x), Math.round(y)]) }); }
  power(id: string, on: boolean): void { this.quiet({ cmd: "power", id, on }); }
  duty(id: string): number { return this.duties.get(id) ?? 0; }
  close(): void { this.lines.close(); }

  send(m: Send): void {
    const tag = `m${++this.n}`;
    this.sent.set(tag, { m, at: this.now });
    this.cmd({ cmd: "send", from: m.from, to: m.to, type: m.type, hex: toHex(m.bytes), tag, layer: m.layer, reliable: m.reliable }).then((r) => {
      if (r.ev !== "error") return;
      this.sent.delete(tag);
      if (m.to !== "*") this.tally.lost++;
      if (m.reliable) this.events.done({ from: m.from, to: m.to, tag: m.tag, layer: m.layer, ok: false });
    }, () => {});
  }

  private heard(l: Line): void {
    const t = Number(l.t), layer = l.layer as Layer, from = String(l.from), to = String(l.to), at = this.zero + t;
    if (l.ev === "hop") {
      if (l.ok !== true) return;
      if (l.kind === "data") { this.recent.push({ t, from, to, layer, origin: String(l.origin) }); if (this.recent.length > 1500) this.recent.splice(0, 500); }
      return;
    }
    const tag = String(l.tag ?? ""), out = this.sent.get(tag);
    if (l.ev === "delivered") {
      const type = Number(l.type), ms = Number(l.ms), hops = Number(l.hops);
      if (out && out.m.to !== "*") {
        this.tally.hit(ms);
        this.events.hops(this.trail(from, to, layer, t, hops).map(([a, b]) => ({ from: a, to: b, layer, at, ok: true, kind: kindOf(type) })));
        if (!out.m.reliable) this.sent.delete(tag);
      }
      this.events.delivered({ at, layer, to, from, hops, ms, type, bytes: fromHex(String(l.hex)) });
    } else if (out?.m.reliable && (l.ev === "sent" || l.ev === "failed")) {
      const ok = l.ev === "sent";
      this.sent.delete(tag);
      if (!ok) { this.tally.lost++; this.events.hops([{ from, to, layer, at, ok: false, kind: kindOf(out.m.type) }]); }
      this.events.done({ from, to, tag: out.m.tag, layer, ok });
    }
  }
  /** Which nodes carried a message, from the transmissions heard just before it arrived. */
  private trail(from: string, to: string, layer: Layer, t: number, hops: number): [string, string][] {
    const way: [string, string][] = [];
    let at = to, before = t;
    while (at !== from && way.length < Math.max(1, hops)) {
      const h: Hop | undefined = this.recent.findLast((x) => x.to === at && x.origin === from && x.layer === layer && x.t <= before && x.t > t - 3000);
      if (!h) break;
      way.unshift([h.from, at]);
      at = h.from; before = h.t;
    }
    return at === from ? way : [[from, to]];
  }

  async step(ms: number): Promise<void> {
    await this.cmd({ cmd: "step", ms });
    this.now += ms;
    if (this.now - this.polled < POLL_MS) return;
    this.polled = this.now;
    /* Broadcasts and unreliable messages have no failure event: forget them after a while. */
    for (const [k, s] of this.sent) if (!s.m.reliable && this.now - s.at > 5000) { this.sent.delete(k); if (s.m.to !== "*") this.tally.lost++; }
    const s = (await this.cmd({ cmd: "stats" })) as unknown as Stats;
    for (const layer of ["bandada", "troncal"] as const) {
      const p = this.last[layer], pct = s.layers[layer].channel_pct;
      this.air[layer] = Math.max(0, Math.round(((pct * s.now - p.pct * p.now) / Math.max(1, s.now - p.now)) * 100) / 100);
      if (s.now - p.now > 60_000) this.last[layer] = { pct, now: s.now };
    }
    this.duties = new Map(s.nodes.map((n) => [n.id, n.bandada?.hour_pct ?? n.bandada?.air_pct ?? 0]));
  }
  stats(): RadioStats {
    return { engine: "aris", delivered: this.tally.delivered, lost: this.tally.lost, p50Ms: this.tally.percentile(0.5), p95Ms: this.tally.percentile(0.95), airtimePct: { ...this.air } };
  }
}
