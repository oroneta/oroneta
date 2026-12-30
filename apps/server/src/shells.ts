/** The shells of the nests on a post, as the engine sees them: spec/NEST.md. Behind them there may be real nests (nests.ts) or the simulated ones, here. */
import type { ShellState } from "@oroneta/contract";
import type { SimDrone } from "./ave.ts";
import type { World } from "./site.ts";

export interface Shells {
  /** null: nobody says how it is. Undefined: that place has no shell. */
  of(nest: string, bay: number, now: number): ShellState | null | undefined;
  /** A drone is going to take off from there: open, and stay open. */
  leave(nest: string, bay: number, shortId: number, now: number): void;
}
/** How long a nest keeps its shell open after each word about a drone that leaves, and how often it is said again. */
export const LEAVE_S = 60, LEAVE_AGAIN_MS = 20_000;
/** What a closed shell adds to the time to arrive. */
export const OPEN_S = 7;

/** From one end to the other; nobody needs it open; no server; more wind than this, and it does not begin to move. The same as firmware/nest/core. */
const MOVE_MS = 6000, REST_MS = 30_000, ALONE_MS = 20_000, WIND_MS = 20, SAFE_MM = 80, STUCK_MS = 12_000;

interface Shell { nest: string; bay: number; state: ShellState; /** 0 shut, 1 wide. */ at: number; since: number; needAt: number; leaveUntil: number; /** Something is broken: it does not move. */ jammed: boolean }

export class SimShells implements Shells {
  private readonly list: Shell[] = [];
  private serverAt: number;
  constructor(world: World, now: number) {
    this.serverAt = now;
    for (const n of world.nests.values()) if (n.post) for (let bay = 0; bay < n.bays; bay++) this.list.push({ nest: n.id, bay, state: "closed", at: 0, since: now, needAt: -Infinity, leaveUntil: 0, jammed: false });
  }
  private find(nest: string, bay: number): Shell | undefined { return this.list.find((s) => s.nest === nest && s.bay === bay); }
  of(nest: string, bay: number): ShellState | undefined { return this.find(nest, bay)?.state; }
  leave(nest: string, bay: number, _shortId: number, now: number): void { const s = this.find(nest, bay); if (s) s.leaveUntil = now + LEAVE_S * 1000; }
  /** For the tests: its motors stop turning, or turn again and somebody has pressed the button. */
  jam(nest: string, bay: number, on: boolean, now: number): void { const s = this.find(nest, bay)!; s.jammed = on; if (!on && s.state === "stuck") { s.state = "opening"; s.since = now; } }

  /** `server`: the nests have a connection with it. A nest hears its drone come home by its own radio, and if it cannot hear it, it opens too. */
  step(ms: number, now: number, windMs: number, drones: SimDrone[], server: boolean): void {
    if (server) this.serverAt = now;
    for (const s of this.list) {
      const d = drones.find((x) => x.spec.nest === s.nest && x.spec.bay === s.bay);
      const coming = d && (d.mode === "return" || d.mode === "landing" || d.mode === "lost"), unsure = d?.mode === "nest" && !d.beside && (d.offMm ?? Infinity) > SAFE_MM;
      if (coming || unsure || now < s.leaveUntil || now - this.serverAt > ALONE_MS) s.needAt = now;
      const need = s.needAt === now, go = (state: ShellState) => { s.state = state; s.since = now; };
      if (s.state === "closed" && need) go("opening");
      else if (s.state === "closing" && need) go("opening");
      else if (s.state === "open" && now - s.needAt >= REST_MS && windMs <= WIND_MS) go("closing");
      if (s.state !== "opening" && s.state !== "closing") continue;
      const still = windMs > WIND_MS && (s.at === 0 || s.at === 1);
      if (still) { s.since = now; continue; }
      if (!s.jammed) s.at = Math.max(0, Math.min(1, s.at + (s.state === "opening" ? ms : -ms) / MOVE_MS));
      if (s.state === "opening" ? s.at === 1 : s.at === 0) go(s.state === "opening" ? "open" : "closed");
      else if (now - s.since > STUCK_MS) go("stuck");
    }
  }
}
