/**
 * The engine without the server: for a browser, in a Web Worker. Nothing here, or reached from here, may import from Node (test/engine.test.ts checks it).
 * It gives the same Snapshot and Live messages as the server, and refuses with the same words. There are no accounts and nothing is stored.
 */
import type { DroneModel, Incident, Live, LogEntry, Order, OrderRequest, Rehearsal, Route, SimEvent, Snapshot, StepCheck, StepMove, StepRequest } from "@oroneta/contract";
import { App, STEP_MS } from "./app.ts";
import { ZERO_HASH, canonical, entryText, sha256 } from "./chain.ts";
import type { Radio } from "./radio.ts";
import type { SiteFile } from "./site.ts";

export { App, STEP_MS, type AppOptions } from "./app.ts";
export { ArisRadio, type Lines } from "./aris.ts";
export { Refused } from "./bandada.ts";
export { bigSite } from "./big-site.ts";
export { sha256 } from "./chain.ts";
export { crowd } from "./crowd.ts";
export { ModelRadio, type Radio } from "./radio.ts";
export { World, type SiteFile } from "./site.ts";

export interface EngineOptions {
  /** spec/port-llevant.json, or crowd() of it. */ site: SiteFile;
  /** `models` of spec/fleet.json. */ models: DroneModel[];
  /** new ArisRadio(seed, lines) for the real ARIS code. Without it, the simple model. */ radio?: Radio;
  seed: number;
  /** Unix ms where the simulated clock starts. */ now: number;
  /** Only said in the snapshot: whoever calls advance() decides how fast time goes. */ speed?: number;
  /** Who gives the orders, for the log. */ user?: string;
  push(m: Live): void;
}
const LOG_KEPT = 1000;

export class Engine {
  readonly app: App;
  private readonly o: EngineOptions;
  private readonly user: string;
  private readonly entries: LogEntry[];
  private readonly write: (actor: string, action: string, detail: Record<string, unknown>) => void;
  private constructor(app: App, o: EngineOptions, entries: LogEntry[], write: Engine["write"]) { this.app = app; this.o = o; this.user = o.user ?? "visitor"; this.entries = entries; this.write = write; }

  static async create(o: EngineOptions): Promise<Engine> {
    const entries: LogEntry[] = [];
    let app: App | undefined, prev = ZERO_HASH, seq = 0;
    const write = (actor: string, action: string, detail: Record<string, unknown>) => {
      const body = canonical(detail), e = { seq: ++seq, at: Math.round(app?.now ?? o.now), actor, action, prev }, hash = sha256(entryText(e, body));
      prev = hash;
      const entry: LogEntry = { ...e, detail: JSON.parse(body) as Record<string, unknown>, hash };
      entries.push(entry);
      if (entries.length > LOG_KEPT) entries.shift();
      o.push({ t: "log", data: entry });
    };
    app = await App.create({ seed: o.seed, now: o.now, site: o.site, models: o.models, ...(o.radio ? { radio: o.radio } : {}), push: o.push, log: write });
    return new Engine(app, o, entries, write);
  }

  /** Moves the simulated clock, in steps of STEP_MS. Wait for it before calling it again. */
  advance(ms: number): Promise<void> { return this.app.advance(ms); }
  /** The message with the drones and vessels. The server sends one every half second of real time. */
  tick(): void { const a = this.app; this.o.push({ t: "tick", now: a.now, drones: a.bandada.drones(), vessels: a.field.vessels(), radio: a.field.radio(), windMs: a.field.windMs(), patrols: a.bandada.patrols(), people: a.cielo!.people() }); }
  snapshot(): Snapshot { return this.app.bandada.snapshot(this.o.speed ?? 1); }
  /** The last entries of the black box, or `limit` of those that come after one. */
  log(after = 0, limit = LOG_KEPT): LogEntry[] { return this.entries.filter((e) => e.seq > after).slice(0, limit); }
  /** Works out every hash again. The first ones are no longer here: the chain is checked from the oldest that is kept. */
  verifyLog(): { ok: boolean; entries: number; brokenAt?: number } {
    let prev = this.entries[0]?.prev ?? ZERO_HASH;
    for (const e of this.entries) {
      if (e.prev !== prev || sha256(entryText(e, canonical(e.detail))) !== e.hash) return { ok: false, entries: e.seq - 1, brokenAt: e.seq };
      prev = e.hash;
    }
    return { ok: true, entries: this.entries.at(-1)?.seq ?? 0 };
  }

  /* These throw Refused, with a message ready to show and the HTTP status that the server would give. */
  rehearse(r: OrderRequest): Rehearsal { return this.app.bandada.rehearse(r); }
  order(r: OrderRequest): Order { return this.app.bandada.order(r, this.user); }
  steps(drone: string, size?: 5 | 10 | 25, degrees?: 15 | 45): Record<StepMove, StepCheck> { return this.app.bandada.steps(drone, this.user, size, degrees); }
  step(drone: string, r: StepRequest): Order { return this.app.bandada.step(drone, r, this.user); }
  take(drone: string): Order { return this.app.bandada.take(drone, this.user); }
  giveBack(drone: string): void { this.app.bandada.giveBack(drone, this.user); }
  decide(incident: string, state: "confirmed" | "dismissed", note?: string): Incident { return this.app.bandada.decide(incident, state, note, this.user); }
  /** A person says how a confirmed one ended. */
  closeIncident(incident: string, note: string): Incident { return this.app.bandada.close(incident, note, this.user); }
  /** It was not a false alarm, or nobody is sure. */
  reopen(incident: string): Incident { return this.app.bandada.reopen(incident, this.user); }
  verify(incident: string): Incident { return this.app.bandada.verify(incident, this.user); }
  addRoute(r: Omit<Route, "id">): Route { const saved = this.app.bandada.addRoute(r, this.user); this.o.push({ t: "snapshot", data: this.snapshot() }); return saved; }
  removeRoute(id: string): void { this.app.bandada.removeRoute(id, this.user); this.o.push({ t: "snapshot", data: this.snapshot() }); }
  /** soon: an intruder comes by the way where a camera sees them at once. */
  trigger(event: SimEvent, soon = false): void {
    this.write(this.user, "Simulator event", { event });
    if (event === "reset") this.app.bandada.closeAll(this.user, "Simulator reset");
    this.app.cielo!.trigger(event, soon);
  }
  close(): void { this.app.close(); }
}
