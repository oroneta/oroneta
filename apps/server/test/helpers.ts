import type { App } from "../src/app.ts";
import { createApp, type NodeOptions } from "../src/node.ts";
import type { SimDrone } from "../src/ave.ts";
import type { Incident } from "@oroneta/contract";

export const T0 = 1_800_000_000_000;
export interface Entry { at: number; actor: string; action: string; detail: Record<string, unknown> }
export interface Bench { app: App; log: Entry[]; worst: { sep: number; pair: string; battery: number; /** Seconds, added over all pairs, closer than 8, 10 and 12 m. */ near: [number, number, number] }; run(s: number): Promise<void>; until(what: () => boolean, s: number): Promise<boolean> }

/** A port with accelerated time. It watches the true positions at every step for near misses and empty batteries. */
export async function bench(o: Partial<NodeOptions> = {}): Promise<Bench> {
  const log: Entry[] = [];
  let now = o.now ?? T0;
  const app = await createApp({ seed: 5, now, radio: "model", log: (actor, action, detail) => { log.push({ at: now, actor, action, detail }); }, ...o });
  const worst = { sep: Infinity, pair: "", battery: 100, near: [0, 0, 0] as [number, number, number] };
  const watch = () => {
    now = app.now;
    const up: SimDrone[] = app.cielo!.drones.filter((d) => d.flying);
    /* In every scene: nobody passes through a shell that is not open. */
    for (const d of up) { const s = app.cielo!.shells.of(d.spec.nest, d.spec.bay); if (s !== undefined && s !== "open" && d.alt < 3 && Math.hypot(d.at.x - d.pad.x, d.at.y - d.pad.y) < 1.5) throw new Error(`${d.spec.name} (${d.mode}) at ${d.alt.toFixed(1)} m, and the shell of its nest is ${s}`); }
    for (let i = 0; i < up.length; i++) {
      const a = up[i]!, p = a.pos;
      worst.battery = Math.min(worst.battery, a.battery);
      for (let j = i + 1; j < up.length; j++) { const b = up[j]!, q = b.pos, s = Math.hypot(p.x - q.x, p.y - q.y, a.trueAlt - b.trueAlt); if (s < 12) { worst.near[2] += 0.2; if (s < 10) worst.near[1] += 0.2; if (s < 8) worst.near[0] += 0.2; } if (s < worst.sep) { worst.sep = s; worst.pair = `${a.spec.id} (${a.mode}, ${a.trueAlt.toFixed(1)} m) and ${b.spec.id} (${b.mode}, ${b.trueAlt.toFixed(1)} m)`; } }
    }
  };
  const run = (s: number) => app.advance(s * 1000, watch);
  const until = async (what: () => boolean, s: number) => { for (let i = 0; i < s; i++) { if (what()) return true; await run(1); } return what(); };
  return { app, log, worst, run, until };
}
export const open = (b: Bench): Incident[] => b.app.bandada.incidents.filter((i) => i.state === "new" || i.state === "verifying");
export const sim = (b: Bench, id: string): SimDrone => b.app.cielo!.drones.find((d) => d.spec.id === id)!;

/** How far each drone in the air believes that it is from all the lines reserved for it, at most: metres and who. The rule that keeps them apart rests on this. */
export function stray(b: Bench): { m: number; who: string } {
  let worst = { m: 0, who: "" };
  for (const d of b.app.cielo!.drones) {
    if (!d.flying || d.air.indoor) continue;
    const leases = b.app.bandada.corridors.of(d.spec.id), m = Math.min(...leases.map((l) => l.off(d.at)));
    if (m > worst.m) worst = { m, who: `${d.spec.id} (${d.mode}, order ${d.lastOrder}) leases ${leases.map((l) => l.ids.join("/")).join(", ") || "none"}` };
  }
  return worst;
}
