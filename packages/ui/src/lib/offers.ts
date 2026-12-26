import type { Drone, OrderRequest, Rehearsal, Snapshot } from "@oroneta/contract";
import { dist, toLatLon, toXY } from "./geo";

/** Something close to what was asked for, and already rehearsed. */
export type Offer = { kind: "radius"; radius: number } | { kind: "drone"; drone: string; awayM: number } | { kind: "point"; pos: [number, number]; awayM: number };
export const RADII = [20, 40, 60, 100];
/** Whether it can be asked for something now. The server has the last word. */
export const free = (d: Drone) => d.link.lastHeard > 0 && !["fault", "lost", "landing", "return"].includes(d.mode) && !d.manual && !d.pilot && !d.besideNest && d.spareMin > 0;

/** What does work when one drone cannot do an order: another radius, another drone, or a point close by. In that order, and at most three. */
export async function offersFor(req: OrderRequest, snap: Snapshot, rehearse: (r: OrderRequest) => Promise<Rehearsal>, stop: () => boolean = () => false): Promise<Offer[]> {
  if ("all" in req.to || req.to.drones.length !== 1 || !req.pos) return [];
  const pos = req.pos, id = req.to.drones[0]!, out: Offer[] = [];
  const works = async (r: OrderRequest) => (await rehearse(r)).ok;
  if (req.op === "ORBIT") {
    const asked = req.radius ?? 40;
    for (const radius of RADII.filter((r) => r !== asked).sort((a, b) => Math.abs(a - asked) - Math.abs(b - asked))) {
      if (stop()) return [];
      if (await works({ ...req, radius })) { out.push({ kind: "radius", radius }); break; }
    }
  }
  if (stop()) return [];
  const near = snap.drones.filter((d) => d.id !== id && free(d)).sort((a, b) => dist(a.pos, pos) - dist(b.pos, pos)).slice(0, 8);
  // One by one: asked together, they would add up against the limit in the air.
  for (const d of near) {
    if (stop()) return [];
    if (await works({ ...req, to: { drones: [d.id] } })) { out.push({ kind: "drone", drone: d.id, awayM: dist(d.pos, pos) }); break; }
  }
  const c = toXY(pos, snap.site.centre);
  for (const r of [30, 80, 150]) for (let a = 0; a < 6; a++) {
    if (stop()) return [];
    const angle = ((a + (r === 80 ? 0.5 : 0)) * Math.PI) / 3, p = toLatLon({ x: c.x + r * Math.sin(angle), y: c.y + r * Math.cos(angle) }, snap.site.centre) as [number, number];
    if (await works({ ...req, pos: p })) return [...out, { kind: "point", pos: p, awayM: r }];
  }
  return out;
}
