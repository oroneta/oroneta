/**
 * The reserved way home as a drone uses it: spec/HOME.md. The same rules, with the same distances, as firmware/ave/core/way.c; test/parity compares them.
 * The drone never works the way out by itself. It only chooses by which end of its leg it goes, and both are reserved.
 */
import { NEST, NO_LOOP, endsInNest, homeCrc, type HomeNode, type HomePart } from "@oroneta/trino";
import { dist, type P } from "./geo.ts";

const HERE_M = 10, SAME_M = 2, AT_M = 3, LEFT_M = 8, CUT_M = 15, OFF_M = 25;

export interface Way { id: number; corners: number; loop: number; at: P[]; next: number[]; /** Metres from each node to the landing place. */ metres: number[] }

/** Collects the parts. Old and new ones never mix: whatever is different in a part starts a new way. */
export class WayIn {
  private head: HomePart | null = null;
  private parts: (HomeNode[] | undefined)[] = [];
  /** Null until every part is here and the whole makes sense. */
  ready: Way | null = null;
  take(h: HomePart, toXY: (p: [number, number]) => P): void {
    const o = this.head;
    if (!o || o.wayId !== h.wayId || o.crc !== h.crc || o.parts !== h.parts || o.corners !== h.corners || o.loop !== h.loop || o.lat !== h.lat || o.lon !== h.lon) { this.head = h; this.parts = []; this.ready = null; }
    if (this.ready) return;
    this.parts[h.part] = h.nodes;
    for (let i = 0; i < h.parts; i++) if (!this.parts[i]) return;
    const nodes = this.parts.flatMap((p) => p!);
    if (h.corners > nodes.length || !endsInNest(nodes) || homeCrc({ corners: h.corners, loop: h.loop, nodes }, h.lat, h.lon) !== h.crc) { this.head = null; this.parts = []; return; }
    const at = nodes.map((n) => toXY([n.lat, n.lon])), next = nodes.map((n) => n.next);
    const metres = at.map((_, i) => { let m = 0; for (let k = i; next[k] !== NEST; k = next[k]!) m += dist(at[k]!, at[next[k]!]!); return m; });
    this.ready = { id: h.wayId, corners: h.corners, loop: h.loop, at, next, metres };
  }
}

/** It starts where the drone is, ends at its landing place, and no line of it touches a limit. */
export function waySafe(w: Way, free: (a: P, b: P) => boolean, pad: P, from: P): boolean {
  if (dist(w.at[0]!, from) > HERE_M || !free(from, w.at[0]!)) return false;
  return w.at.every((p, i) => {
    const nest = w.next[i] === NEST;
    return !(nest && dist(p, pad) > HERE_M) && free(p, nest ? pad : w.at[w.next[i]!]!) && (i + 1 >= w.corners || free(p, w.at[i + 1]!));
  });
}

/** Metres from the leg a-b, and how far along it, before and after its ends too. */
function off(a: P, b: P, p: P): { m: number; along: number } {
  const l = dist(a, b), along = l > 0 ? ((p.x - a.x) * (b.x - a.x) + (p.y - a.y) * (b.y - a.y)) / l : 0, t = Math.max(0, Math.min(l, along)) / (l || 1);
  return { m: Math.hypot(p.x - a.x - (b.x - a.x) * t, p.y - a.y - (b.y - a.y) * t), along };
}
/** The corners from..to-1 are on the straight line that the drone will fly, in order. */
function straight(w: Way, a: P, b: P, from: number, to: number): boolean {
  let before = 0;
  for (let i = from; i < to; i++) { const o = off(a, b, w.at[i]!); if (o.m > SAME_M || o.along < before) return false; before = o.along; }
  return true;
}
/** The points of an order are corners of the way, and between two of them it does not leave the lines. */
export function wayCovers(w: Way, pts: P[], repeats: boolean): boolean {
  let k = 0, first = 0;
  for (const [i, p] of pts.entries()) {
    let to = k;
    while (to < w.corners && dist(w.at[to]!, p) > SAME_M) to++;
    if (to === w.corners || !straight(w, w.at[k]!, p, k + 1, to)) return false;
    k = to;
    if (!i) first = k;
  }
  const last = w.corners - 1;
  if (repeats && pts.length > 1) return k < last && straight(w, w.at[k]!, pts[0]!, k + 1, last) && w.loop === first && dist(w.at[last]!, pts[0]!) <= SAME_M;
  return w.loop === NO_LOOP && dist(w.at[last]!, pts.at(-1)!) <= SAME_M && k + 2 >= w.corners;
}

const after = (w: Way, leg: number): number => (leg + 2 < w.corners ? leg + 1 : w.loop !== NO_LOOP ? w.loop : -1);
/** On which leg it is now. The server gives back what is behind by the same rule: Lease.progress. */
export function wayLeg(w: Way, leg: number, p: P): number {
  const far = (k: number) => off(w.at[k]!, w.at[k + 1]!, p).m;
  for (let tries = 0; tries < w.corners; tries++) {
    const a = w.at[leg]!, b = w.at[leg + 1]!, len = dist(a, b), o = off(a, b, p), next = after(w, leg);
    if (next < 0) return leg;
    let to = o.along >= len - AT_M ? next : -1, past = 0;
    /* It cuts the corner, and is already closer to a leg after it. */
    for (let k = next, n = 0; to < 0 && o.along > len - CUT_M && k >= 0 && past < CUT_M && n < w.corners; k = after(w, k), n++) { if (far(k) < o.m - 1) to = k; past += dist(w.at[k]!, w.at[k + 1]!); }
    /* It turned round before the corner: the first leg after it that fits. */
    for (let k = next, n = 0; to < 0 && o.m > LEFT_M && k >= 0 && n < w.corners; k = after(w, k), n++) if (far(k) < LEFT_M) to = k;
    if (to < 0) return leg;
    leg = to;
  }
  return leg;
}
/** The end of its leg from where home is closer. -1: it is too far from the leg, so this is not its way any more. */
export function wayCorner(w: Way, leg: number, p: P): number {
  if (off(w.at[leg]!, w.at[leg + 1]!, p).m > OFF_M) return -1;
  return dist(p, w.at[leg + 1]!) + w.metres[leg + 1]! < dist(p, w.at[leg]!) + w.metres[leg]! ? leg + 1 : leg;
}
/** The nodes from one of them to the landing place. */
export function wayNodes(w: Way, k: number): P[] { const out: P[] = []; for (; k !== NEST; k = w.next[k]!) out.push(w.at[k]!); return out; }
