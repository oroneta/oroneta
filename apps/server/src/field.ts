/** What the server sees of the port. Behind it there may be the simulator (cielo.ts) or real Centinelas (gateway.ts). */
import type { RadioHop, RadioStats, SimEvent, Vessel } from "@oroneta/contract";

export type Layer = "bandada" | "troncal";
export interface Uplink { sentinel: string; type: number; bytes: Uint8Array; hops: number; snr: number; layer: Layer; at: number; latencyMs: number; /** Short id of the drone whose own radio said it. Absent: a Centinela, or not known. */ from?: number }
/** to = short id of a drone, or 0 for everyone. */
export interface Tx { sentinel: string; to: number; type: number; bytes: Uint8Array; layer: Layer; reliable: boolean; tag: string }
/** Patrols a Centinela keeps alive by itself while nothing connects it with the server. */
export interface Standing { routeId: string; /** Version of the no-fly zones that a drone must have on board to go. */ noFly: number; /** Kept free for these patrols: the server never sends anybody there. */ altM: number; /** Who is on it now. */ on: number[]; crew: { shortId: number; parts: Uint8Array[]; radioRouteId: number; /** Its reserved way home, spec/HOME.md. */ wayId: number; home: Uint8Array[] }[] }

export interface FieldEvents {
  uplink(u: Uplink): void;
  /** The drone's radio acknowledged the message, or ARIS gave up. */
  txDone(tag: string, ok: boolean): void;
  /** `internet` of a Centinela means that it reaches the server over the site network. */
  sentinel(id: string, change: { online?: boolean; internet?: boolean; dutyPct?: number }): void;
  hops(h: RadioHop[]): void;
}
export interface Field {
  readonly kind: "sim" | "gateway";
  events: FieldEvents;
  /** False if that Centinela cannot be reached now. */
  tx(t: Tx): boolean;
  standing(list: Standing[]): void;
  radio(): RadioStats;
  vessels(): Vessel[];
  windMs(): number;
  trigger?(e: SimEvent): void;
  active?(): SimEvent[];
  /** Can anybody outside the site reach the server? */
  remoteAccess?(): boolean;
  /** The person on the ground has closed it: the scene of the simulator ends. */
  resolved?(pos: { x: number; y: number }, confirmed: boolean): void;
}
