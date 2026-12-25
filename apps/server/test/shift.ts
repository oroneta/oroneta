import type { SimEvent } from "@oroneta/contract";
import type { SiteFile } from "../src/site.ts";
import { bench, open } from "./helpers.ts";

const TROUBLE: SimEvent[] = ["intruder", "fire", "sentinel_down"];
export interface Shift { /** Percent of the time with a drone at the quays. */ quays: number; quaysGapMin: number; /** For each patrol by rounds. missed: places in the timetable without a round, seen from the time between two that ended. */ rounds: Record<string, { done: number; missed: number; longestMin: number }>; checks: number; unchecked: number; slowestCheckS: number; sep: number; battery: number }

/** Hours at the port as it is. Every `everyMin` minutes something happens, in turns: an intruder, a fire, a Centinela down. A person decides 2 minutes after the proposal. 0: nothing happens. */
export async function shift(seed: number, hours: number, everyMin: number, hot: boolean, radio: "model" | "aris" = "model", site?: SiteFile): Promise<Shift> {
  const b = await bench({ seed, radio, hot, ...(site ? { site } : {}) }), rounds = b.app.bandada.routes.filter((r) => r.everyMin), quays = b.app.bandada.routes.find((r) => !r.everyMin)!;
  const start = b.app.now, last = new Map(rounds.map((r) => [r.id, start])), out: Shift["rounds"] = Object.fromEntries(rounds.map((r) => [r.id, { done: 0, missed: 0, longestMin: 0 }]));
  const proposed = new Map<string, number>(), born = new Map<string, number>(), seen = new Map<string, number>();
  let there = 0, n = 0, gap = 0;
  const gone = (id: string, now: number) => { const o = out[id]!, min = (now - last.get(id)!) / 60_000; o.longestMin = Math.max(o.longestMin, Math.round(min)); o.missed += Math.max(0, Math.round(min / rounds.find((r) => r.id === id)!.everyMin!) - 1); last.set(id, now); };
  try {
    for (let s = 0; s < hours * 3600; s += 10) {
      if (everyMin && s % (everyMin * 60) === 600) b.app.cielo!.trigger(TROUBLE[Math.floor(s / (everyMin * 60)) % TROUBLE.length]!);
      await b.run(10);
      for (const w of b.app.bandada.patrols()) {
        const o = out[w.routeId];
        if (w.routeId === quays.id && s >= 300) { n++; if (!w.emptySince) there++; else gap = Math.max(gap, b.app.now - w.emptySince); }
        if (!o) continue;
        if (w.lastAt && w.lastAt > last.get(w.routeId)!) { o.done++; gone(w.routeId, w.lastAt); }
      }
      for (const i of b.app.bandada.incidents) {
        if (!born.has(i.id)) born.set(i.id, b.app.now);
        if (!seen.has(i.id) && b.app.bandada.drones().some((d) => d.taskId === i.id && d.mode === "observe")) seen.set(i.id, b.app.now);
      }
      for (const i of open(b)) if (i.proposal) { if (!proposed.has(i.id)) proposed.set(i.id, b.app.now); else if (b.app.now - proposed.get(i.id)! >= 120_000) b.app.bandada.decide(i.id, i.proposal === "confirm" ? "confirmed" : "dismissed", undefined, "test"); }
    }
    for (const r of rounds) gone(r.id, b.app.now);
    return { quays: Math.floor((1000 * there) / n) / 10, quaysGapMin: Math.round(gap / 6000) / 10, rounds: out, checks: seen.size, unchecked: born.size - seen.size, slowestCheckS: Math.round(Math.max(0, ...[...seen].map(([id, t]) => t - born.get(id)!)) / 1000), sep: b.worst.sep, battery: b.worst.battery };
  } finally { b.app.close(); }
}
