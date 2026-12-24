import type { LatLon } from "@oroneta/contract";

/** Local flat frame around the site centre: x metres east, y metres north. Exact enough for a few kilometres. */
export type XY = { x: number; y: number };
const M_PER_DEG = 111_320;

export const toXY = (p: LatLon, c: LatLon): XY => ({
  x: (p[1] - c[1]) * M_PER_DEG * Math.cos((c[0] * Math.PI) / 180),
  y: (p[0] - c[0]) * M_PER_DEG,
});
export const toLatLon = (p: XY, c: LatLon): LatLon => [
  c[0] + p.y / M_PER_DEG,
  c[1] + p.x / (M_PER_DEG * Math.cos((c[0] * Math.PI) / 180)),
];
export const dist = (a: LatLon, b: LatLon): number => {
  const d = toXY(b, a);
  return Math.hypot(d.x, d.y);
};
/** Compass bearing from a to b, 0 north, 90 east. */
export const bearing = (a: LatLon, b: LatLon): number => {
  const d = toXY(b, a);
  return (Math.atan2(d.x, d.y) * 180) / Math.PI + (d.x < 0 ? 360 : 0);
};
/** Signed shortest turn from one heading to another, -180 to 180. */
export const turn = (from: number, to: number): number => ((((to - from) % 360) + 540) % 360) - 180;

/** cx, cy: metres at the middle of the screen. k: pixels per metre. */
export interface Camera { cx: number; cy: number; k: number }
export interface Size { w: number; h: number }
export const MIN_K = 0.04;
export const MAX_K = 8;

export const project = (p: XY, cam: Camera, s: Size): XY => ({ x: s.w / 2 + (p.x - cam.cx) * cam.k, y: s.h / 2 - (p.y - cam.cy) * cam.k });
export const unproject = (p: XY, cam: Camera, s: Size): XY => ({ x: cam.cx + (p.x - s.w / 2) / cam.k, y: cam.cy - (p.y - s.h / 2) / cam.k });

/** Zoom keeping the point under the cursor still. */
export function zoomAt(cam: Camera, s: Size, at: XY, factor: number): Camera {
  const k = Math.min(MAX_K, Math.max(MIN_K, cam.k * factor));
  const g = unproject(at, cam, s);
  return { k, cx: g.x - (at.x - s.w / 2) / k, cy: g.y + (at.y - s.h / 2) / k };
}

export interface Padding { top: number; right: number; bottom: number; left: number }
/** Camera that shows every point inside the part of the screen no panel covers. */
export function fit(points: XY[], s: Size, pad: Padding): Camera {
  if (!points.length) return { cx: 0, cy: 0, k: 0.5 };
  const xs = points.map((p) => p.x), ys = points.map((p) => p.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const w = Math.max(60, s.w - pad.left - pad.right), h = Math.max(60, s.h - pad.top - pad.bottom);
  const k = Math.min(MAX_K, Math.max(MIN_K, Math.min(w / Math.max(40, x1 - x0), h / Math.max(40, y1 - y0))));
  return { k, cx: (x0 + x1) / 2 + (pad.right - pad.left) / 2 / k, cy: (y0 + y1) / 2 - (pad.bottom - pad.top) / 2 / k };
}

export function inPolygon(p: XY, poly: XY[]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i]!, b = poly[j]!;
    if (a.y > p.y !== b.y > p.y && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) inside = !inside;
  }
  return inside;
}
export const centroid = (poly: XY[]): XY => ({
  x: poly.reduce((s, p) => s + p.x, 0) / poly.length,
  y: poly.reduce((s, p) => s + p.y, 0) / poly.length,
});
