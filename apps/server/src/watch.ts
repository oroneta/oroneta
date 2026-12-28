/** How well each patrol was really kept: what happened, and not what the plan says. */
import type { PatrolWatch, Route } from "@oroneta/contract";

const MIN = 60_000, WINDOW_MIN = 240;
/** A round is missed when half an interval more has gone by. A continuous patrol, after this long with nobody there. */
const LATE = 1.5, EMPTY_MS = 3 * MIN, /** Without a miss for this long, it is kept again. */ CALM_MS = 60 * MIN;
interface Kept { from: number; at: number; /** Milliseconds with somebody there, for each minute. */ minutes: Map<number, number>; emptySince: number; rounds: number[]; /** The last moment it was late, and since when it goes wrong. */ lateAt: number; behind: number; /** When it was late or empty, and for how many minutes. */ slips: { at: number; min: number }[] }

export class PatrolLog {
  private readonly of = new Map<string, Kept>();
  private get(id: string, now: number): Kept {
    let k = this.of.get(id);
    if (!k) this.of.set(id, k = { from: now, at: now, minutes: new Map(), emptySince: now, rounds: [], lateAt: 0, behind: 0, slips: [] });
    return k;
  }
  /** At every step of the server: is somebody there now? */
  see(id: string, there: boolean, now: number, everyMin = 0): void {
    const k = this.get(id, now), m = Math.floor(now / MIN);
    if (there && !everyMin && k.emptySince) this.slip(k, now, now - Math.max(k.emptySince, k.from + 2 * MIN), EMPTY_MS, 0);
    if (there) { k.minutes.set(m, (k.minutes.get(m) ?? 0) + now - k.at); k.emptySince = 0; } else k.emptySince ||= now;
    k.at = now;
    /* At the start nobody can be there yet. */
    const late = everyMin ? now - (k.rounds.at(-1) ?? k.from) > LATE * everyMin * MIN : !there && now - Math.max(k.emptySince, k.from + 2 * MIN) > EMPTY_MS;
    if (late) { k.lateAt = now; k.behind ||= now; } else if (k.behind && now - k.lateAt > CALM_MS) k.behind = 0;
    for (const x of k.minutes.keys()) if (x < m - WINDOW_MIN) k.minutes.delete(x); else break;
  }
  private slip(k: Kept, now: number, ms: number, most: number, due: number): void { if (ms > most) k.slips = [...k.slips.filter((x) => now - x.at < CALM_MS), { at: now, min: Math.max(1, Math.round((ms - due) / MIN)) }]; }
  /** Minutes of each delay, or of each gap, of the last hour. */
  slips(id: string, now: number): number[] { return (this.of.get(id)?.slips ?? []).filter((x) => now - x.at <= CALM_MS).map((x) => x.min); }
  round(id: string, now: number, everyMin = 0): void { const k = this.get(id, now); if (everyMin) this.slip(k, now, now - (k.rounds.at(-1) ?? k.from), LATE * everyMin * MIN, everyMin * MIN); k.rounds = [...k.rounds.filter((t) => t > now - WINDOW_MIN * MIN), now]; }
  /** Not kept: since when, and whether it is late at this moment. */
  behind(id: string, now: number): { since: number; late: boolean } | null { const k = this.of.get(id); return k?.behind ? { since: k.behind, late: k.lateAt >= now - 1000 } : null; }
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
