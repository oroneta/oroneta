/** When each square of the patrolled area was last seen by a drone. */
import type { Coverage, Route } from "@oroneta/contract";
import { dist, distToSegment, inside, type P } from "./geo.ts";
import type { World } from "./site.ts";

const CELL_M = 80, REACH_M = 130;
export class CoverageMap {
  /** passedAt: a drone was there. seenAt: and it could see. The patrols are planned with the first one, and people get the second. */
  readonly cells: { xy: P; seenAt: number; passedAt: number }[] = [];
  private readonly world: World;
  constructor(world: World) { this.world = world; }
  /** The area is what lies close to any outdoor route. What was already seen stays. */
  rebuild(routes: Route[]): void {
    const old = new Map(this.cells.map((c) => [`${c.xy.x},${c.xy.y}`, c]));
    const lines = routes.map((r) => r.points.map((p) => this.world.frame.toXY(p.pos))).filter((l) => l.length > 0);
    this.cells.length = 0;
    const xs = this.world.fence.map((p) => p.x), ys = this.world.fence.map((p) => p.y), first = (v: number[]) => (Math.floor(Math.min(...v) / CELL_M) + 0.5) * CELL_M;
    for (let x = first(xs); x <= Math.max(...xs); x += CELL_M) for (let y = first(ys); y <= Math.max(...ys); y += CELL_M) {
      const p = { x, y };
      if (!inside(p, this.world.fence) || this.world.zones.some((z) => z.kind === "no_fly" && inside(p, z.poly))) continue;
      if (lines.some((l) => l.some((a, i) => distToSegment(p, a, l[(i + 1) % l.length]!) < REACH_M))) this.cells.push({ xy: p, seenAt: old.get(`${x},${y}`)?.seenAt ?? 0, passedAt: old.get(`${x},${y}`)?.passedAt ?? 0 });
    }
  }
  see(at: P, radius: number, now: number, sees = true): void { for (const c of this.cells) if (dist(c.xy, at) < radius) { c.passedAt = now; if (sees) c.seenAt = now; } }
  /** Seconds since the surroundings of a point were seen, on average. Never counts as one hour. */
  age(at: P, now: number): number {
    let sum = 0, n = 0;
    for (const c of this.cells) if (dist(c.xy, at) < 140) { sum += Math.min(3600, (now - c.passedAt) / 1000); n++; }
    return n ? sum / n : 0;
  }
  /** The squares near a line that have waited longest, not next to each other. */
  oldest(line: P[], n: number, now: number): P[] {
    const out: P[] = [], near = this.cells.filter((c) => now - c.passedAt > 240_000 && line.some((a, i) => distToSegment(c.xy, a, line[(i + 1) % line.length]!) < REACH_M)).sort((a, b) => a.passedAt - b.passedAt);
    for (const c of near) { if (out.length >= n) break; if (out.every((p) => dist(p, c.xy) > 150)) out.push(c.xy); }
    return out;
  }
  oldestS(now: number): number { return this.cells.reduce((m, c) => Math.max(m, c.seenAt ? (now - c.seenAt) / 1000 : 0), 0); }
  contract(): Coverage { return { cellM: CELL_M, cells: this.cells.map((c) => ({ pos: this.world.frame.toLatLon(c.xy), seenAt: c.seenAt })) }; }
}
