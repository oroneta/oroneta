/** Puts the parts together: world, radio, field and engine, and moves time. */
import type { DroneModel, Incident, Live, Route } from "@oroneta/contract";
import { AirspaceBook } from "./airspace.ts";
import { Bandada } from "./bandada.ts";
import { Cielo } from "./cielo.ts";
import type { SavedLease } from "./corridors.ts";
import type { SavedOrder } from "./dispatch.ts";
import type { Field } from "./field.ts";
import { ModelRadio, type Radio } from "./radio.ts";
import { World, type SiteFile } from "./site.ts";

export const STEP_MS = 200;
export interface AppOptions {
  seed: number; now: number; site: SiteFile; models: DroneModel[];
  /** 35 C instead of 20: drones take longer to charge. */ hot?: boolean;
  /** The air of the simulator. Without it, the simple model. */ radio?: Radio;
  /** Real Centinelas instead of the simulator. */ field?: Field;
  push?(m: Live): void; log?(actor: string, action: string, detail: Record<string, unknown>): void; saveIncident?(i: Incident): void;
  incidents?: Incident[]; routes?: Route[]; removedRoutes?: string[]; orders?: SavedOrder[]; leases?: SavedLease[];
  saveOrder?(o: SavedOrder): void; saveLeases?(drone: string, list: SavedLease[]): void;
}
export class App {
  readonly world: World; readonly bandada: Bandada; readonly cielo: Cielo | null; readonly field: Field;
  now: number;
  private tickAt: number; private dutyAt = 0;
  private constructor(world: World, book: AirspaceBook, field: Field, cielo: Cielo | null, o: AppOptions) {
    this.world = world; this.field = field; this.cielo = cielo; this.now = this.tickAt = o.now;
    this.bandada = new Bandada(world, book, field, { push: o.push ?? (() => {}), log: o.log ?? (() => {}), saveIncident: o.saveIncident ?? (() => {}), saveOrder: o.saveOrder ?? (() => {}), saveLeases: o.saveLeases ?? (() => {}) }, { now: o.now, seed: o.seed, incidents: o.incidents ?? [], routes: o.routes ?? [], removedRoutes: o.removedRoutes ?? [], orders: o.orders ?? [], leases: o.leases ?? [] });
  }
  static async create(o: AppOptions): Promise<App> {
    const world = new World(o.site, o.models, o.hot), book = new AirspaceBook(world);
    if (o.field) return new App(world, book, o.field, null, o);
    const cielo = new Cielo(world, book, o.radio ?? new ModelRadio(o.seed), { seed: o.seed, now: o.now });
    await cielo.start();
    const app = new App(world, book, cielo, cielo, o);
    app.bandada.shells = cielo.shells;
    return app;
  }
  /** Advances the simulated clock. With real Centinelas, time is the clock of the machine. */
  async advance(ms: number, each?: () => void): Promise<void> {
    for (let left = ms; left > 0; left -= STEP_MS) {
      this.bandada.now = this.now + STEP_MS;
      if (this.cielo) { await this.cielo.step(STEP_MS); this.now = this.cielo.now; } else this.now += STEP_MS;
      if (this.now >= this.tickAt) {
        this.tickAt += 1000;
        this.bandada.tick(this.now);
        if (this.cielo && this.now >= this.dutyAt) { this.dutyAt = this.now + 10_000; for (const t of this.cielo.towers) this.bandada.setDuty(t.id, this.cielo.dutyPct(t.id)); }
      }
      each?.();
    }
  }
  close(): void { this.cielo?.close(); }
}
