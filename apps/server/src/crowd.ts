/** The same port with more drones: a scenario to show many at once. It adds nests, drones and patrols, and leaves the rest as it is. */
import type { LatLon, ModelCode } from "@oroneta/contract";
import { columnR } from "./airspace.ts";
import { Frame, circle, dist, distToSegment, edgeDist, inside, type P } from "./geo.ts";
import { Rng } from "./rng.ts";
import { SEP_H } from "./separation.ts";
import type { SiteFile } from "./site.ts";

const PER_NEST = 4;
const EXIT: Record<"n" | "s", P> = { n: { x: 0, y: 1 }, s: { x: 0, y: -1 } };

/** `total` drones in all, about `up` of the outdoor ones in the air at once. Throws if the ground has no room for the nests. */
export function crowd(site: SiteFile, total: number, up = Math.round(total * 0.4)): SiteFile {
  const f = new Frame(site.centre), rng = new Rng(total), zones = site.zones.map((z) => ({ ...z, poly: z.polygon.map(f.toXY) })), fence = zones.find((z) => z.kind === "geofence")!.poly;
  const solid = zones.filter((z) => z.kind === "building" || z.kind === "no_fly"), land = zones.filter((z) => z.kind === "land"), reach = columnR(PER_NEST);
  const nests: SiteFile["nests"] = [...site.nests], at = nests.map((n) => ({ p: f.toXY(n.pos), r: columnR(n.bays) })), towers = site.sentinels.map((s) => f.toXY(s.pos));
  const clear = (p: P, m: number) => inside(p, fence) && edgeDist(p, fence) > m + 16 && solid.every((z) => !inside(p, z.poly) && edgeDist(p, z.poly) > (z.kind === "no_fly" ? 18 : 0) + m);
  const minX = Math.min(...fence.map((p) => p.x)), maxX = Math.max(...fence.map((p) => p.x)), minY = Math.min(...fence.map((p) => p.y)), maxY = Math.max(...fence.map((p) => p.y));
  /* Pads need open ground; the gate in front of them, open air. What is low enough may stay under the drones. */
  const fits = (p: P, dir: P) => {
    const pads = [-1.5, -0.5, 0.5, 1.5].map((k) => ({ x: p.x + k * SEP_H, y: p.y })), gates = pads.map((q) => ({ x: q.x + dir.x * (reach + 8), y: q.y + dir.y * (reach + 8) }));
    if (!pads.every((q) => clear(q, 5) && land.some((z) => inside(q, z.poly)))) return false;
    if (at.some((o) => dist(o.p, p) < o.r + reach + 24 || gates.some((g) => dist(g, o.p) < o.r + 12)) || towers.some((t) => dist(t, p) < 40)) return false;
    return gates.every((g, i) => inside(g, fence) && edgeDist(g, fence) > 18 && zones.every((z) => z.kind !== "no_fly" && (z.kind !== "building" || (z.heightM ?? 0) < 12) || (edgeDist(g, z.poly) > 18 && !inside(g, z.poly) && z.poly.every((q) => distToSegment(q, pads[i]!, g) > 18))));
  };
  const drones: SiteFile["drones"] = [...site.drones], mix: ModelCode[] = ["QN060", "QN100", "QN035", "QN060", "QN210", "QN060", "QN100"], tall: Partial<Record<ModelCode, number>> = { QN035: 24, QN060: 42, QN100: 78, QN210: 96 };
  const names: Partial<Record<ModelCode, string>> = { QN035: "Micro", QN060: "Mini", QN100: "Plus", QN210: "Pro" }, used = new Map<ModelCode, number>();
  for (const d of drones) used.set(d.model, (used.get(d.model) ?? 0) + 1);
  let shortId = Math.max(...drones.map((d) => d.shortId));
  const places: P[] = [];
  for (let x = minX; x <= maxX; x += 20) for (let y = minY; y <= maxY; y += 20) places.push({ x, y });
  while (drones.length < total) {
    let best: { p: P; exit: "n" | "s"; d: number } | null = null;
    /* Close to the nests that there are, so that the water stays free. */
    for (const p of places) for (const exit of ["n", "s"] as const) if (!best || dist(p, { x: 0, y: 0 }) < best.d) if (fits(p, EXIT[exit])) best = { p, exit, d: dist(p, { x: 0, y: 0 }) };
    if (!best) throw new Error(`There is room for ${drones.length} drones, not for ${total}`);
    const id = `NI-${String(nests.length + 1).padStart(2, "0")}`;
    nests.push({ id, name: `Nest ${nests.length + 1}`, pos: f.toLatLon(best.p), size: "M", bays: PER_NEST, exit: best.exit });
    at.push({ p: best.p, r: reach });
    for (let bay = 0; bay < PER_NEST && drones.length < total; bay++) {
      const model = mix[drones.length % mix.length]!, n = (used.get(model) ?? 0) + 1, name = names[model]!;
      used.set(model, n); shortId++;
      while (site.sentinels.some((s) => s.shortId === shortId)) shortId++;
      drones.push({ id: `${name.toLowerCase()}-${n}`, shortId, dic: `ESP00012-${model.slice(2)}-${String(n).padStart(4, "0")}`, name: `${name} ${n}`, model, nest: id, bay, layerM: tall[model]!, battery: Math.round(rng.range(60, 100)) });
    }
  }
  /* A patrol keeps one drone in the air. Each new one goes round a piece of the port. */
  const routes: SiteFile["routes"] = [...site.routes], have = routes.filter((r) => !r.everyMin).length, pads = at.map((n) => n.p);
  const open = (p: P) => clear(p, 25) && pads.every((n, i) => dist(p, n) > at[i]!.r + 15), centres = places.filter((p) => inside(p, fence) && edgeDist(p, fence) > 60);
  for (let n = have; n < Math.max(have, up - 2); n++) {
    let points: P[] = [];
    for (let k = 0; points.length < 5 && k < 60; k++) { const c = rng.pick(centres), r = rng.range(90, 190); points = circle(c, r, 7).filter(open); }
    if (points.length < 5) break;
    routes.push({ id: `RT-${String(routes.length + 1).padStart(2, "0")}`, name: `Sector ${n - have + 1}`, loop: true, unpredictable: true, models: ["QN060", "QN100", "QN035", "QN210"], drones: [], points: points.map((p): { pos: LatLon; alt: number; holdS: number } => ({ pos: f.toLatLon(p), alt: 48, holdS: 5 })) });
  }
  return { ...site, nests, drones, routes, maxDronesPerPilot: Math.ceil(up / 3), pilotsOnDuty: 3, maxDronesNote: `Scenario with ${total} drones and 3 pilots. It assumes an authorisation that this fictional port would have to obtain` };
}
