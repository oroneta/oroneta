/**
 * Who has which lines in the air. A drone flies only on lines reserved for it, and two reservations at one height never come closer than SEP_H.
 *
 *  - A reservation has the whole flight: the way there, the work, and the way home from every corner. So a drone that loses its link, or runs low, needs to ask nobody.
 *  - What it has already flown past is given back, so the same air serves many drones.
 *  - Height is an extra dimension: the same place can be used at several heights, SEP_V apart. Height changes only over the own landing place, or by a step of a person:
 *    then the reservation has all the heights from the old one to the new one, until the drone says that it is there.
 *  - An order that may not have arrived keeps its lines and the old ones, both, until the drone says which it obeys.
 */
import { MAX_NODES, NEST, NO_LOOP, type HomeWay } from "@oroneta/trino";
import type { Airspace } from "./airspace.ts";
import { dist, distToSegment, segmentsCross, type P } from "./geo.ts";
import { SEP_H, SEP_INDOOR, SEP_V } from "./separation.ts";

export interface Line { a: P; b: P; minX: number; maxX: number; minY: number; maxY: number }
const line = (a: P, b: P): Line => ({ a, b, minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minY: Math.min(a.y, b.y), maxY: Math.max(a.y, b.y) });
const gap = (p: Line, q: Line): number => (segmentsCross(p.a, p.b, q.a, q.b) ? 0 : Math.min(distToSegment(p.a, q.a, q.b), distToSegment(p.b, q.a, q.b), distToSegment(q.a, p.a, p.b), distToSegment(q.b, p.a, p.b)));

/** Corners of a flight; from each one there is a reserved way home. `loop`: the corner where a part that repeats begins. */
export interface Track { corners: P[]; homes: Line[][]; loop: number;
  /** The corners that a drone must be told, because it flies straight from one to the next. `work`: which point of the work it is, or -1 for a turn on the way. */ way: { p: P; work: number }[] }

/** The lines of a flight. Null if some part of it cannot be flown. Over its own landing place, start is the pad itself. */
export function track(air: Airspace, start: P, work: P[], repeats: boolean): Track | null {
  const corners: P[] = [start], told: Track["way"] = [];
  let loop = -1, at = corners[0]!;
  const go = (way: P[] | null, n: number): boolean => {
    if (!way) return false;
    way.forEach((p, i) => { if (i === way.length - 1) told.push({ p, work: n }); else if (dist(p, told.at(-1)?.p ?? start) > 0.5) told.push({ p, work: -1 }); });
    for (const p of way) { corners.push(...air.split(at, p)); at = p; }
    return true;
  };
  if (!work.length || !go(air.out(at, work[0]!), 0)) return null;
  if (repeats) loop = corners.length - 1;
  for (let i = 1; i < work.length; i++) if (!go(air.path(at, work[i]!), i)) return null;
  if (repeats && work.length > 1 && !go(air.path(at, work[0]!), 0)) return null;
  const homes = corners.map((c) => {
    const out: Line[] = [];
    let p = c;
    for (const q of air.home(c)) { if (dist(p, q) > 0.01) out.push(line(p, q)); p = q; }
    return out;
  });
  return { corners, homes, loop, way: told };
}

/**
 * The ways home of a track, or of a part of it, as they are sent to the drone (spec/HOME.md): the same lines that are reserved, so that nobody works them out twice.
 * `loop`: counted from `from`. Null if it is too long for the message.
 */
export function homeWay(t: Track, toLL: (p: P) => [number, number], from = 0, to = t.corners.length - 1, loop: number = NO_LOOP): HomeWay | null {
  const at: { p: P; next: number }[] = t.corners.slice(from, to + 1).map((p) => ({ p, next: NEST })), known = new Map<string, number>();
  /* A flight to where it already is still needs a leg. */
  if (at.length === 1) at.push({ ...at[0]! });
  const corners = at.length;
  if (corners > MAX_NODES) return null;
  for (let c = 0; c < corners; c++) {
    let next: number = NEST;
    for (const { b } of t.homes[Math.min(from + c, to)]!.toReversed()) {
      const key = `${b.x},${b.y},${next}`;
      if (!known.has(key)) { known.set(key, at.length); at.push({ p: b, next }); }
      next = known.get(key)!;
    }
    at[c]!.next = next;
  }
  if (at.length > MAX_NODES) return null;
  return { corners, loop: loop + 1 >= corners ? NO_LOOP : loop, nodes: at.map(({ p, next }) => { const [lat, lon] = toLL(p); return { lat, lon, next }; }) };
}

export class Lease {
  readonly drone: string; readonly alt: number; readonly indoor: boolean; readonly track: Track;
  /** Radio ids of the order that uses it. */
  readonly ids: number[] = [];
  /** When the drone said that it obeys that order. */
  confirmedAt = 0;
  /** Until then the order can still be obeyed. */
  until: number;
  /** Everything before this corner has been given back. */
  passed = 0;
  /** The height where it begins, while it has not got to `alt`. */
  from: number;
  private cache: Line[] | null = null;
  constructor(drone: string, alt: number, indoor: boolean, t: Track, until: number) { this.drone = drone; this.alt = alt; this.indoor = indoor; this.track = t; this.until = until; this.from = alt; }
  get low(): number { return Math.min(this.alt, this.from); }
  get high(): number { return Math.max(this.alt, this.from); }
  get lines(): Line[] {
    if (this.cache) return this.cache;
    const { corners, homes } = this.track, seen = new Set<string>(), out: Line[] = [];
    const add = (l: Line) => { const k = `${l.a.x},${l.a.y},${l.b.x},${l.b.y}`; if (!seen.has(k)) { seen.add(k); out.push(l); } };
    for (let i = this.passed; i < corners.length; i++) { if (i + 1 < corners.length) add(line(corners[i]!, corners[i + 1]!)); for (const h of homes[i]!) add(h); }
    if (!out.length) out.push(line(corners.at(-1)!, corners.at(-1)!));
    return (this.cache = out);
  }
  /** It has been heard here, on its way out. The earliest leg that fits counts, so a flight that crosses itself gives back late, never early. */
  progress(p: P): void {
    const { corners, loop } = this.track, last = loop >= 0 ? loop : corners.length - 1;
    for (let i = this.passed; i < last; i++) if (distToSegment(p, corners[i]!, corners[i + 1]!) < 8) { if (i > this.passed) { this.passed = i; this.cache = null; } return; }
  }
  off(p: P): number { return this.lines.reduce((m, l) => Math.min(m, distToSegment(p, l.a, l.b)), Infinity); }
}

export type SavedLease = Pick<Lease, "drone" | "alt" | "indoor" | "track" | "ids" | "confirmedAt" | "until" | "passed"> & { from?: number };
export const saveLease = ({ drone, alt, indoor, track, ids, confirmedAt, until, passed, from }: Lease): SavedLease => ({ drone, alt, indoor, track, ids, confirmedAt, until, passed, from });
export function loadLease(s: SavedLease): Lease { const l = new Lease(s.drone, s.alt, s.indoor, s.track, s.until); l.ids.push(...s.ids); l.confirmedAt = s.confirmedAt; l.passed = s.passed; l.from = s.from ?? s.alt; return l; }

export class Corridors {
  private readonly held = new Map<string, Lease[]>();
  private readonly changed: (drone: string, list: Lease[]) => void;
  /** changed: to keep them on disk. After a restart, drones in the air still have their lines. */
  constructor(changed: (drone: string, list: Lease[]) => void = () => {}) { this.changed = changed; }
  private put(drone: string, list: Lease[]): void { if (list.length) this.held.set(drone, list); else this.held.delete(drone); this.changed(drone, list); }
  of(drone: string): Lease[] { return this.held.get(drone) ?? []; }
  count(): number { return this.held.size; }

  /** The drone that has something too close to these lines, or null. */
  conflict(drone: string, alt: number, indoor: boolean, lines: Line[], from = alt): string | null {
    const sep = indoor ? SEP_INDOOR : SEP_H - 0.1, high = indoor ? SEP_INDOOR : SEP_V - 0.1;
    for (const [id, list] of this.held) if (id !== drone) for (const l of list) {
      if (l.indoor !== indoor || Math.max(l.low - Math.max(alt, from), Math.min(alt, from) - l.high) >= high) continue;
      for (const p of l.lines) for (const q of lines)
        if (p.maxX + sep > q.minX && q.maxX + sep > p.minX && p.maxY + sep > q.minY && q.maxY + sep > p.minY && gap(p, q) < sep) return id;
    }
    return null;
  }
  /** Adds without asking. Whoever calls has looked for conflicts, or knows that the drone is already there. */
  take(l: Lease): void { this.put(l.drone, [...this.of(l.drone), l]); }
  drop(l: Lease): void { const list = this.of(l.drone); if (list.includes(l)) this.put(l.drone, list.filter((x) => x !== l)); }

  /** It has answered that it obeys: what it had before is free. */
  confirm(l: Lease, at: number): void {
    const list = this.of(l.drone), n = list.indexOf(l);
    if (n < 0) return;
    if (l.confirmedAt && n === 0) return;
    l.confirmedAt ||= at;
    this.put(l.drone, list.slice(n));
  }
  /** What a drone has just said: which order it follows, and whether it is in its nest. */
  heard(drone: string, s: { at: number; lastOrder: number | undefined; nest: boolean; out: boolean; pos: P; alt?: number | undefined }): void {
    let list = this.of(drone);
    if (!list.length) return;
    const now = list.findLastIndex((l) => s.lastOrder !== undefined && l.ids.includes(s.lastOrder));
    if (now >= 0) { list[now]!.confirmedAt ||= s.at; list = list.slice(now); }
    list = list.filter((l) => (s.nest ? (l.confirmedAt ? s.at < l.confirmedAt + 3000 : s.at <= l.until) : l.confirmedAt || s.at <= l.until || list.length === 1));
    if (list.length !== this.of(drone).length) this.put(drone, list);
    if (s.out && list.length === 1) {
      const l = list[0]!;
      l.progress(s.pos);
      if (l.from !== l.alt && s.alt !== undefined && Math.abs(s.alt - l.alt) <= 1) { l.from = l.alt; this.put(drone, list); }
    }
  }
}
