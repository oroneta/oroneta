/** How well each patrol was really kept: what happened, and not what the plan says. */
import type { PatrolWatch, Route } from "@oroneta/contract";

const MIN = 60_000, WINDOW_MIN = 240;
interface Kept { from: number; at: number; /** Milliseconds with somebody there, for each minute. */ minutes: Map<number, number>; emptySince: number; rounds: number[] }

export class PatrolLog {
  private readonly of = new Map<string, Kept>();
  private get(id: string, now: number): Kept {
    let k = this.of.get(id);
    if (!k) this.of.set(id, k = { from: now, at: now, minutes: new Map(), emptySince: now, rounds: [] });
    return k;
  }
  /** At every step of the server: is somebody there now? */
  see(id: string, there: boolean, now: number): void {
    const k = this.get(id, now), m = Math.floor(now / MIN);
    if (there) { k.minutes.set(m, (k.minutes.get(m) ?? 0) + now - k.at); k.emptySince = 0; } else k.emptySince ||= now;
    k.at = now;
    for (const x of k.minutes.keys()) if (x < m - WINDOW_MIN) k.minutes.delete(x); else break;
  }
  round(id: string, now: number): void { const k = this.get(id, now); k.rounds = [...k.rounds.filter((t) => t > now - WINDOW_MIN * MIN), now]; }
  forget(id: string): void { this.of.delete(id); }
  list(routes: Route[], now: number): PatrolWatch[] {
    return routes.map((r) => {
      const k = this.get(r.id, now), span = Math.min(WINDOW_MIN * MIN, now - k.from), base = { routeId: r.id, windowMin: Math.floor(span / MIN) };
      if (r.everyMin) {
        const done = k.rounds.filter((t) => t > now - span).length, due = Math.max(done, Math.floor(span / MIN / r.everyMin)), last = k.rounds.at(-1);
        return { ...base, kind: "rounds" as const, pct: due ? Math.floor((100 * done) / due) : 100, done, due, ...(last ? { lastAt: last } : {}) };
      }
      const first = Math.floor((now - span) / MIN), sum = [...k.minutes].reduce((s, [m, ms]) => s + (m >= first ? ms : 0), 0);
      /* Rounded down: 99.6 % is not all the time. */
      return { ...base, kind: "continuous" as const, pct: span ? Math.min(100, Math.floor((100 * sum) / span)) : 0, ...(k.emptySince ? { emptySince: k.emptySince } : {}) };
    });
  }
}
