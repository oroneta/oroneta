import type { LatLon, Zone } from "@oroneta/contract";
import { toXY, type XY } from "./geo";

/** The site file ends in a straight cut. Points on that cut are pushed far out so land and sea go on past the edge of the screen. */
export function openEdges(zones: Zone[], centre: LatLon): Map<string, XY[]> {
  const flat = new Map(zones.map((z) => [z.id, z.polygon.map((p) => toXY(p, centre))]));
  const all = zones.filter((z) => z.kind === "land" || z.kind === "water").flatMap((z) => flat.get(z.id)!);
  if (!all.length) return flat;
  const x0 = Math.min(...all.map((p) => p.x)), x1 = Math.max(...all.map((p) => p.x)), y0 = Math.min(...all.map((p) => p.y)), y1 = Math.max(...all.map((p) => p.y));
  const FAR = 12_000, near = (a: number, b: number) => Math.abs(a - b) < 1;
  for (const z of zones) if (z.kind === "land" || z.kind === "water")
    flat.set(z.id, flat.get(z.id)!.map((p) => ({ x: near(p.x, x0) ? p.x - FAR : near(p.x, x1) ? p.x + FAR : p.x, y: near(p.y, y0) ? p.y - FAR : near(p.y, y1) ? p.y + FAR : p.y })));
  return flat;
}
