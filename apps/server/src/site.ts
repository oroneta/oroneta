import type { DroneModel, LatLon, ModelCode, Nest, Route, Sentinel, Vessel, Zone } from "@oroneta/contract";
import { sha256 } from "./chain.ts";
import { SEP_H } from "./separation.ts";
import { Frame, dist, type P, type Poly } from "./geo.ts";

export interface DroneSpec { id: string; shortId: number; dic: string; name: string; model: ModelCode; nest: string; bay: number; layerM: number; battery: number }
export interface NestSpec { id: string; name: string; pos: LatLon; size: Nest["size"]; bays: number; indoor?: true; exit: "n" | "s" | "e" | "w";
  /** Flat and free, 5 to 30 m from the nest: a drone that cannot land on it comes down here. */ safePlace?: LatLon; /** Where the front of the nest points, clockwise from the north. */ headingDeg?: number;
  /** It has a network cable and carries a video module, like a Centinela. */ video?: boolean;
  /** On a post, under a shell that opens in two halves. No drone takes off from it before the shell is open. */ post?: true }
export interface SentinelSpec { id: string; shortId: number; name: string; pos: LatLon; heightM: number }
export interface VesselSpec extends Vessel { track?: LatLon[]; speedMs?: number }
export interface SiteFile { id: string; name: string; centre: LatLon; maxAltM: number; maxDronesPerPilot: number; maxDronesNote: string; pilotsOnDuty: number; timeZone: string; radioRegions: { bandada: string; troncal: string }; zones: Zone[]; sentinels: SentinelSpec[]; nests: NestSpec[]; drones: DroneSpec[]; routes: Route[]; vessels: VesselSpec[];
  /** Seconds without a step after which Oroneta takes a drone back from the person who moves it. 180 if absent. */ stepTimeoutS?: number }

export interface XYZone extends Zone { poly: Poly }
export interface PlacedNest extends NestSpec { xy: P; dir: P }
export interface Model extends DroneModel { climbMs: number; sinkMs: number; footprintM: number; thermal: boolean; charge: Charge; /** Only for a drone that has to look at its cells. */ cells?: Cells }
/** Temperature of the cells, C. Over `hot` it does not take off, until they are at `cool`; at `home` it comes home. In the air they go to `fly` with the time constant `flyMin`, in the nest to `nest` with `nestMin`. */
export interface Cells { air: number; hot: number; cool: number; home: number; fly: number; flyMin: number; nest: number; nestMin: number }
/**
 * The Micro, from hardware/qn035/README.md ("Heat"): in full sun, from 35 C they reach 45 C in 9.6 minutes with air of 35 C, and from 40 C in 5.4. That is a curve to 25 C over the air in 19 minutes.
 * In the nest, in the shade with its fan: hardware/calc/charge.py. `cool` is what Ave does (hot_cells_c in firmware/ave). All calculated.
 */
export function cellsOf(m: DroneModel, air: number): Cells | undefined {
  /* The Nano, from hardware/qn020/README.md: smaller, and closed in. From 35 C it reaches 43 C in 3.2 minutes. */
  if (m.code === "QN020") return { air, hot: 40, cool: 38, home: 43, fly: air + 46, flyMin: 17, nest: air + 1, nestMin: 10 };
  return m.code === "QN035" ? { air, hot: 40, cool: 38, home: 43, fly: air + 25, flyMin: 19, nest: air + 1, nestMin: 10 } : undefined;
}
/** Minutes to charge from 20 to 90 %, and from 20 to 99 %. The last part is slow. */
export interface Charge { to90: number; to99: number }

/** Not in fleet.json: assumptions of the simulator, to be replaced by measured values. */
const ASSUMED: Record<ModelCode, { climbMs: number; sinkMs: number; footprintM: number }> = {
  QN020: { climbMs: 1, sinkMs: 0.8, footprintM: 12 }, QN035: { climbMs: 4, sinkMs: 3, footprintM: 55 }, QN060: { climbMs: 5, sinkMs: 3, footprintM: 75 },
  QN100: { climbMs: 4, sinkMs: 3, footprintM: 120 }, QN210: { climbMs: 4, sinkMs: 3, footprintM: 170 },
};
/** Calculated in hardware/calc and written in spec/fleet.json, for a nest in the shade with its fan on. `hot`: at 35 C instead of 20. Nothing is measured. */
export function chargeOf(m: DroneModel, hot = false): Charge {
  const f = m as DroneModel & { charge_min_20_90?: number; charge_min_20_90_hot?: number; charge_min_20_99?: number };
  if (!f.charge_min_20_90 || !f.charge_min_20_90_hot || !f.charge_min_20_99) throw new Error(`spec/fleet.json does not say how long ${m.name} takes to charge.`);
  const to90 = hot ? f.charge_min_20_90_hot : f.charge_min_20_90;
  return { to90, to99: to90 + f.charge_min_20_99 - f.charge_min_20_90 };
}
/** Percent per minute in the nest. */
export const chargeRate = (c: Charge, battery: number): number => (battery < 90 ? 70 / c.to90 : 9 / (c.to99 - c.to90));

export class World {
  readonly file: SiteFile;
  readonly rawModels: DroneModel[];
  readonly models: Map<ModelCode, Model>;
  readonly frame: Frame;
  readonly zones: XYZone[];
  readonly fence: Poly;
  readonly nests: Map<string, PlacedNest>;
  readonly drones: DroneSpec[];
  readonly byShort: Map<number, DroneSpec>;
  readonly byId: Map<string, DroneSpec>;
  readonly sentinels: (SentinelSpec & { xy: P })[];
  readonly maxAltM: number;
  /** 1-65535, made from the no-fly zones: if a zone changes, so does this. A drone says which one it carries. */
  readonly noFlyVersion: number;
  /** The site, and the models of spec/fleet.json. In Node, portWorld() of node.ts reads both from disk. */
  constructor(file: SiteFile, models: DroneModel[], hot = false) {
    this.file = file; this.rawModels = models;
    this.models = new Map(this.rawModels.map((m) => [m.code, { ...m, ...ASSUMED[m.code], thermal: m.sensors.includes("thermal"), charge: chargeOf(m, hot), cells: cellsOf(m, hot ? 35 : 20) }]));
    this.frame = new Frame(this.file.centre);
    this.zones = this.file.zones.map((z) => ({ ...z, poly: z.polygon.map(this.frame.toXY) }));
    this.fence = this.zones.find((z) => z.kind === "geofence")!.poly;
    this.nests = new Map(this.file.nests.map((n) => [n.id, { ...n, xy: this.frame.toXY(n.pos), dir: { n: { x: 0, y: 1 }, s: { x: 0, y: -1 }, e: { x: 1, y: 0 }, w: { x: -1, y: 0 } }[n.exit] }]));
    this.drones = this.file.drones;
    this.byShort = new Map(this.drones.map((d) => [d.shortId, d]));
    this.byId = new Map(this.drones.map((d) => [d.id, d]));
    this.sentinels = this.file.sentinels.map((s) => ({ ...s, xy: this.frame.toXY(s.pos) }));
    this.maxAltM = this.file.maxAltM;
    this.noFlyVersion = (parseInt(sha256(JSON.stringify(this.zones.filter((z) => z.kind === "no_fly").map((z) => z.polygon))).slice(0, 8), 16) % 65535) + 1;
  }

  model(d: DroneSpec): Model { return this.models.get(d.model)!; }
  /** Landing place of a drone: places of one nest are SEP_H apart, across the approach. Inside a warehouse, 10 m. */
  pad(d: DroneSpec): P {
    const n = this.nests.get(d.nest)!, off = (d.bay - (n.bays - 1) / 2) * (n.indoor ? 10 : SEP_H);
    return { x: n.xy.x - n.dir.y * off, y: n.xy.y + n.dir.x * off };
  }
  zoneAt(p: P, inside: (p: P, poly: Poly) => boolean): XYZone | undefined {
    const order = ["no_fly", "restricted", "building", "land", "water"];
    return this.zones.filter((z) => order.includes(z.kind) && inside(p, z.poly)).sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind) || this.zones.indexOf(b) - this.zones.indexOf(a))[0];
  }
  contractSentinels(): Sentinel[] {
    return this.sentinels.map((s) => ({
      id: s.id, name: s.name, pos: s.pos, heightM: s.heightM, online: true, internet: true, camera360: true, dutyPct: 0,
      neighbours: this.sentinels.filter((o) => o !== s && dist(o.xy, s.xy) < 1300).map((o) => o.id),
    }));
  }
}
