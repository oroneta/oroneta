/** Plane geometry in metres (x east, y north) around the centre of the site. */
import type { LatLon } from "@oroneta/contract";

export interface P { x: number; y: number }
export type Poly = P[];

const M_LAT = 111_132;
export class Frame {
  readonly lat0: number; readonly lon0: number; private readonly mLon: number;
  constructor([lat, lon]: LatLon) { this.lat0 = lat; this.lon0 = lon; this.mLon = 111_320 * Math.cos((lat * Math.PI) / 180); }
  toXY = ([lat, lon]: LatLon): P => ({ x: (lon - this.lon0) * this.mLon, y: (lat - this.lat0) * M_LAT });
  toLatLon = (p: P): LatLon => [round7(this.lat0 + p.y / M_LAT), round7(this.lon0 + p.x / this.mLon)];
}
const round7 = (v: number) => Math.round(v * 1e7) / 1e7;

export const dist = (a: P, b: P): number => Math.hypot(a.x - b.x, a.y - b.y);
export const lerp = (a: P, b: P, t: number): P => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
/** Compass heading from a to b, degrees clockwise from north. */
export const bearing = (a: P, b: P): number => ((Math.atan2(b.x - a.x, b.y - a.y) * 180) / Math.PI + 360) % 360;
export const pathLength = (path: P[]): number => path.reduce((sum, p, i) => (i ? sum + dist(path[i - 1]!, p) : 0), 0);

export function inside(p: P, poly: Poly): boolean {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i]!, b = poly[j]!;
    if (a.y > p.y !== b.y > p.y && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) hit = !hit;
  }
  return hit;
}
export function distToSegment(p: P, a: P, b: P): number {
  const dx = b.x - a.x, dy = b.y - a.y, len2 = dx * dx + dy * dy;
  const t = len2 ? Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / len2)) : 0;
  return Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy);
}
export const edgeDist = (p: P, poly: Poly): number => poly.reduce((m, a, i) => Math.min(m, distToSegment(p, a, poly[(i + 1) % poly.length]!)), Infinity);

const cross = (o: P, a: P, b: P) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
export function segmentsCross(a: P, b: P, c: P, d: P): boolean {
  const d1 = cross(c, d, a), d2 = cross(c, d, b), d3 = cross(a, b, c), d4 = cross(a, b, d);
  return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
}
const TOUCH_M = 1e-6;
/** Does the segment touch the inside of the polygon? */
export function segmentHits(a: P, b: P, poly: Poly): boolean {
  if (inside(a, poly) || inside(b, poly) || inside(lerp(a, b, 0.5), poly)) return true;
  for (let i = 0; i < poly.length; i++) if (segmentsCross(a, b, poly[i]!, poly[(i + 1) % poly.length]!)) return true;
  /* It can go in and out exactly by corners, and then it crosses no side. Between two corners on it, it is inside or it is not. */
  const len = dist(a, b), at = poly.filter((p) => distToSegment(p, a, b) < TOUCH_M).map((p) => dist(a, p) / len).sort((x, y) => x - y);
  if (!at.length || !len) return false;
  const stops = [0, ...at, 1];
  return stops.some((t, i) => i > 0 && (t - stops[i - 1]!) * len > 10 * TOUCH_M && inside(lerp(a, b, (t + stops[i - 1]!) / 2), poly));
}
export function area(poly: Poly): number {
  let s = 0;
  for (let i = 0; i < poly.length; i++) { const a = poly[i]!, b = poly[(i + 1) % poly.length]!; s += a.x * b.y - b.x * a.y; }
  return s / 2;
}
/** Convex hull, counter-clockwise. */
export function hull(points: P[]): Poly {
  const s = [...points].sort((a, b) => a.x - b.x || a.y - b.y);
  const half = (list: P[]) => { const h: P[] = []; for (const p of list) { while (h.length > 1 && cross(h.at(-2)!, h.at(-1)!, p) <= 0) h.pop(); h.push(p); } h.pop(); return h; };
  return [...half(s), ...half(s.reverse())];
}
export const circle = (c: P, r: number, n = 12): Poly => Array.from({ length: n }, (_, i) => ({ x: c.x + r * Math.cos((2 * Math.PI * i) / n), y: c.y + r * Math.sin((2 * Math.PI * i) / n) }));
/** Convex polygon that contains every point closer than r to poly. */
export const inflate = (poly: Poly, r: number): Poly => hull(poly.flatMap((p) => circle(p, r / Math.cos(Math.PI / 8), 8)));
