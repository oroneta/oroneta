/** Where a drone comes down when it cannot land on its nest: 5 to 30 m from it, on flat ground, and off the row of landing places. */
import type { Zone } from "@oroneta/contract";
import { dist, inside, type P } from "../src/geo.ts";
import type { NestSpec } from "../src/site.ts";

export const HEADING: Record<NestSpec["exit"], number> = { n: 0, e: 90, s: 180, w: 270 };
/** `zones` in metres. Behind the nest if that is free, then in front. 4 m free all around. Null: there is none, or the nest is indoors. */
export function safePlace(nest: P, exit: NestSpec["exit"], zones: { kind: Zone["kind"]; poly: P[] }[]): P | null {
  const a = (HEADING[exit] * Math.PI) / 180, around = (p: P) => [p, ...[0, 1, 2, 3, 4, 5, 6, 7].map((i) => ({ x: p.x + 4 * Math.cos((i * Math.PI) / 4), y: p.y + 4 * Math.sin((i * Math.PI) / 4) }))];
  const is = (p: P, ...kinds: Zone["kind"][]) => zones.some((z) => kinds.includes(z.kind) && inside(p, z.poly));
  /* The water is drawn as one piece, with the land on top. */
  const no = (p: P) => is(p, "building", "no_fly") || !is(p, "geofence") || (is(p, "water") && !is(p, "land"));
  if (no(nest)) return null;
  for (const m of [-14, 14, -20, 20, -26, 26]) { const p = { x: nest.x + Math.sin(a) * m, y: nest.y + Math.cos(a) * m }; if (dist(p, nest) >= 5 && !around(p).some(no)) return p; }
  return null;
}
