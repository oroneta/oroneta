/** Where the picture of a drone arrives. Video does not go by ARIS: it has its own module, on every Centinela and on every nest with a network cable. */
import type { LatLon, Route } from "@oroneta/contract";
import { dist, type P } from "./geo.ts";
import type { World } from "./site.ts";

/** Assumed, the same for both. A nest is low, so what stands around it can make it shorter: to be measured. */
export const VIDEO_RANGE_M = 420;
/** Parts of the patrols without a picture, with everything working. */
export function withoutPicture(world: World, routes: Route[]): { routeId: string; metres: number; line: LatLon[] }[] {
  const from = [...world.sentinels.map((s) => s.xy), ...[...world.nests.values()].filter((n) => n.video && n.size !== "XS").map((n) => n.xy)], out: { routeId: string; metres: number; line: LatLon[] }[] = [];
  for (const r of routes) {
    if (r.models?.length && r.models.every((m) => m === "QN020")) continue;
    const pts = r.points.map((p) => world.frame.toXY(p.pos)), part: P[] = [];
    const end = () => { if (part.length > 1) out.push({ routeId: r.id, metres: (part.length - 1) * 10, line: [part[0]!, ...part.filter((_, i) => i && i % 5 === 0), part.at(-1)!].map((p) => world.frame.toLatLon(p)) }); part.length = 0; };
    for (let i = 0; i < (r.loop ? pts.length : pts.length - 1); i++) {
      const a = pts[i]!, b = pts[(i + 1) % pts.length]!, n = Math.max(1, Math.round(dist(a, b) / 10));
      for (let k = 0; k < n; k++) { const p = { x: a.x + ((b.x - a.x) * k) / n, y: a.y + ((b.y - a.y) * k) / n }; if (from.some((q) => dist(q, p) < VIDEO_RANGE_M)) end(); else part.push(p); }
    }
    end();
  }
  return out;
}
