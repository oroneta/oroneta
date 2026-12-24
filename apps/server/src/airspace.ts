/**
 * Where a drone may fly at a height, and the shortest way around what it may not. Used by the server to plan and by the simulated Ave on board.
 *
 * Nobody crosses the column over somebody else's nest: there, drones climb and come down. Places of one nest are SEP_H apart and are entered side by side.
 * What keeps drones apart everywhere else is in corridors.ts.
 */
import { circle, dist, edgeDist, inflate, inside, lerp, pathLength, segmentHits, type P, type Poly } from "./geo.ts";
import { SEP_H, SEP_INDOOR } from "./separation.ts";
import type { DroneSpec, PlacedNest, World } from "./site.ts";

const NO_FLY_MARGIN = 15, BUILDING_MARGIN = 12, BUILDING_CLEARANCE = 8;
export const FENCE_MARGIN = 15;
/** A long leg has a corner at least this often. From each corner there is a reserved way home. */
const CORNER_EVERY_M = 150;
const TIE_M = 0.05;
export const columnR = (bays: number): number => Math.max(30, ((bays - 1) / 2) * SEP_H + SEP_H + 1);

interface Block { why: string; soft: Poly; minX: number; maxX: number; minY: number; maxY: number }
const block = (why: string, soft: Poly): Block => ({ why, soft, minX: Math.min(...soft.map((p) => p.x)), maxX: Math.max(...soft.map((p) => p.x)), minY: Math.min(...soft.map((p) => p.y)), maxY: Math.max(...soft.map((p) => p.y)) });
interface Tree { d: number[]; via: number[] }

/** The map at one height, shared by every drone that flies there. */
class Chart {
  readonly blocks: Block[] = [];
  readonly nodes: P[] = [];
  private readonly links: { to: number; d: number }[][];
  private readonly fence: Poly; private readonly margin: number; private readonly outside: string;
  private readonly trees = new Map<string, Tree>();
  constructor(fence: Poly, margin: number, outside: string, blocks: Block[]) {
    this.fence = fence; this.margin = margin; this.outside = outside; this.blocks = blocks;
    for (const b of this.blocks) for (const p of inflate(b.soft, 1)) if (!this.blocked(p)) this.nodes.push(p);
    this.links = this.nodes.map(() => []);
    for (let i = 0; i < this.nodes.length; i++) for (let j = i + 1; j < this.nodes.length; j++)
      if (this.clear(this.nodes[i]!, this.nodes[j]!)) { const w = dist(this.nodes[i]!, this.nodes[j]!); this.links[i]!.push({ to: j, d: w }); this.links[j]!.push({ to: i, d: w }); }
  }
  /** Why a point cannot be flown to, ready to show, or null. */
  blocked(p: P): string | null {
    if (!inside(p, this.fence) || edgeDist(p, this.fence) < this.margin) return this.outside;
    for (const b of this.blocks) if (p.x >= b.minX && p.x <= b.maxX && p.y >= b.minY && p.y <= b.maxY && inside(p, b.soft)) return b.why;
    return null;
  }
  /** The fence is convex (there is a test), so only the blocks can cut a segment between two valid points. */
  clear(a: P, b: P): boolean {
    const minX = Math.min(a.x, b.x), maxX = Math.max(a.x, b.x), minY = Math.min(a.y, b.y), maxY = Math.max(a.y, b.y);
    for (const k of this.blocks) if (maxX >= k.minX && minX <= k.maxX && maxY >= k.minY && minY <= k.maxY && segmentHits(a, b, k.soft)) return false;
    return true;
  }
  /** Closest point that can be flown to. */
  nearestFree(p: P): P | null {
    if (!this.blocked(p)) return p;
    for (let r = 5; r <= 400; r += 5) {
      const ring = circle(p, r, Math.max(12, Math.round(r / 3))).filter((q) => !this.blocked(q));
      if (ring.length) return ring[0]!;
    }
    return null;
  }

  /** Distances from every node to a point. The points of the routes repeat, so they are kept. */
  tree(to: P): Tree {
    const key = `${to.x},${to.y}`;
    let t = this.trees.get(key);
    if (!t) { t = this.dijkstra(to); this.trees.set(key, t); if (this.trees.size > 600) this.trees.delete(this.trees.keys().next().value!); }
    return t;
  }
  private dijkstra(from: P): Tree {
    const n = this.nodes.length, d = new Array<number>(n).fill(Infinity), via = new Array<number>(n).fill(-1), done = new Array<boolean>(n).fill(false);
    this.nodes.forEach((p, i) => { if (this.clear(from, p)) d[i] = dist(from, p); });
    for (;;) {
      let u = -1;
      for (let i = 0; i < n; i++) if (!done[i] && d[i]! < Infinity && (u < 0 || d[i]! < d[u]!)) u = i;
      if (u < 0) return { d, via };
      done[u] = true;
      for (const l of this.links[u]!) if (d[u]! + l.d < d[l.to]!) { d[l.to] = d[u]! + l.d; via[l.to] = u; }
    }
  }

  /** Shortest path a -> b, without a, with b. Null if there is none. */
  path(a: P, b: P): P[] | null {
    if (this.blocked(b)) return null;
    const start = this.nearestFree(a);
    if (!start) return null;
    const head = start === a ? [] : [start];
    if (this.clear(start, b)) return [...head, b];
    const way = this.descend(start, this.tree(b));
    return way && [...head, ...way.nodes, b];
  }
  /** Another way has to be shorter by TIE_M: a position by radio is rounded to 1 cm, and with two equal ways the server and the drone could choose differently. */
  descend(p: P, { d, via }: Tree): { nodes: P[]; length: number } | null {
    let best = Infinity, first = -1;
    for (let i = 0; i < this.nodes.length; i++) { const c = d[i]!; if (c < best) { const all = c + dist(p, this.nodes[i]!); if (all < best - TIE_M && this.clear(p, this.nodes[i]!)) { best = all; first = i; } } }
    if (first < 0) return null;
    const nodes: P[] = [];
    for (let i = first; i >= 0; i = via[i]!) nodes.push(this.nodes[i]!);
    return { nodes, length: best };
  }
}

export class Airspace {
  readonly pad: P;
  /** Entrance to the landing column: outside it, straight in front of the pad. */
  readonly gate: P;
  readonly indoor: boolean;
  private readonly chart: Chart;
  constructor(chart: Chart, pad: P, gate: P, indoor: boolean) { this.chart = chart; this.pad = pad; this.gate = gate; this.indoor = indoor; }

  blocked(p: P): string | null { return this.chart.blocked(p); }
  clear(a: P, b: P): boolean { return this.chart.clear(a, b); }
  nearestFree(p: P): P | null { return this.chart.nearestFree(p); }
  path(a: P, b: P): P[] | null { return this.chart.path(a, b); }
  /** Way home from the air: to the gate, then straight over the pad. */
  home(p: P): P[] {
    if (this.onLane(p)) return [this.pad];
    const start = this.chart.nearestFree(p) ?? p, head = start === p ? [] : [start], tail = this.indoor ? [this.pad] : [this.gate, this.pad];
    if (this.chart.clear(start, this.gate)) return [...head, ...tail];
    return [...head, ...(this.chart.descend(start, this.chart.tree(this.gate))?.nodes ?? []), ...tail];
  }
  /** Between its own landing place and the gate, where nobody else goes. */
  private onLane(p: P): boolean { return dist(p, this.pad) < 1.5 || dist(p, this.gate) + dist(p, this.pad) < dist(this.gate, this.pad) + 1; }
  /** From wherever it is to a point. */
  out(p: P, b: P): P[] | null { return this.onLane(p) ? this.leave(b) : this.path(p, b); }
  homeDist(p: P): number { return pathLength([p, ...this.home(p)]); }
  /** From the pad to a point: out through the gate. */
  leave(b: P): P[] | null {
    const rest = this.path(this.gate, b);
    return rest && (this.indoor ? rest : [this.gate, ...rest]);
  }
  /** The corners of a leg, without its start and with its end. */
  split(a: P, b: P): P[] {
    const n = Math.max(1, Math.ceil(dist(a, b) / CORNER_EVERY_M));
    return Array.from({ length: n }, (_, i) => (i === n - 1 ? b : lerp(a, b, (i + 1) / n)));
  }
  /** Way home for a drone somewhere on the leg a-b: along it to one of the two corners next to it, whichever is shorter, and from there home. */
  homeFromLeg(p: P, a: P, b: P): P[] {
    if (dist(a, b) < 0.5) return this.home(a);
    const c = [a, ...this.split(a, b)], i = Math.max(1, c.findIndex((q) => dist(a, q) >= dist(a, p) - 0.01));
    const ways = [c[i - 1]!, c[i]!].map((q) => (q === this.pad ? [q] : [q, ...this.home(q)]));
    return pathLength([p, ...ways[0]!]) < pathLength([p, ...ways[1]!]) ? ways[0]! : ways[1]!;
  }
}

const column = (n: PlacedNest): Poly => circle(n.xy, columnR(n.bays) / Math.cos(Math.PI / 8), 8);

/** One map per set of obstacles and one view of it per nest place; they are built once and only read. */
export class AirspaceBook {
  private readonly cache = new Map<string, Airspace>();
  private readonly charts = new Map<string, Chart>();
  private readonly world: World;
  constructor(world: World) { this.world = world; }
  get(d: DroneSpec, alt = d.layerM): Airspace {
    const w = this.world, own = w.nests.get(d.nest)!, indoor = own.size === "XS", tall = indoor ? "in" : String(w.zones.filter((z) => z.kind === "building" && (z.heightM ?? 0) + BUILDING_CLEARANCE > alt).length);
    const key = `${d.nest}/${d.bay}/${tall}`;
    let a = this.cache.get(key);
    if (a) return a;
    const pad = w.pad(d), reach = columnR(own.bays) + 8;
    if (indoor) {
      const fence = w.zones.find((z) => z.kind === "building" && inside(own.xy, z.poly))!.poly;
      const pads = w.drones.filter((o) => (o.nest !== d.nest || o.bay !== d.bay) && inside(w.pad(o), fence)).map((o) => block("Landing place of another drone", circle(w.pad(o), SEP_INDOOR / Math.cos(Math.PI / 8), 8)));
      a = new Airspace(new Chart(fence, 3, "Outside its warehouse", pads), pad, pad, true);
    } else {
      let chart = this.charts.get(tall);
      if (!chart) {
        const blocks: Block[] = [];
        for (const z of w.zones) {
          if (z.kind === "no_fly") blocks.push(block(`No-fly zone: ${z.name}`, inflate(z.poly, NO_FLY_MARGIN)));
          if (z.kind === "building" && (z.heightM ?? 0) + BUILDING_CLEARANCE > alt) blocks.push(block(`Obstacle: ${z.name}`, inflate(z.poly, BUILDING_MARGIN)));
        }
        for (const n of w.nests.values()) if (n.size !== "XS") blocks.push(block(`Landing column of ${n.name}`, column(n)));
        this.charts.set(tall, (chart = new Chart(w.fence, FENCE_MARGIN, "Outside the flight limit", blocks)));
      }
      a = new Airspace(chart, pad, { x: pad.x + own.dir.x * reach, y: pad.y + own.dir.y * reach }, false);
    }
    this.cache.set(key, a);
    return a;
  }
}
