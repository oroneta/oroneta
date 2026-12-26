/** A synthetic site for the stress test: flat ground with some buildings and no-fly zones, and as many nests and patrols as asked. It stands for nothing real. */
import type { LatLon, ModelCode } from "@oroneta/contract";
import { Frame, inside, type P } from "./geo.ts";
import { Rng } from "./rng.ts";
import type { SiteFile } from "./site.ts";

export interface Size { /** Outdoor drones allowed in the air at once. */ up: number; /** Drones for each one in the air: the rest charge. */ perUp: number; widthM: number; depthM: number }

export function bigSite({ up, perUp, widthM, depthM }: Size): SiteFile {
  const rng = new Rng(up), centre: LatLon = [39.45, -0.32], f = new Frame(centre), ll = (x: number, y: number) => f.toLatLon({ x, y }), W = widthM / 2, H = depthM / 2;
  const box = (x: number, y: number, w: number, d: number): P[] => [{ x: x - w / 2, y: y - d / 2 }, { x: x + w / 2, y: y - d / 2 }, { x: x + w / 2, y: y + d / 2 }, { x: x - w / 2, y: y + d / 2 }];
  const zone = (name: string, kind: SiteFile["zones"][number]["kind"], p: P[], heightM?: number) => ({ id: name, name, kind, polygon: p.map(f.toLatLon), ...(heightM ? { heightM } : {}) });
  const zones = [zone("Limit", "geofence", box(0, 0, widthM, depthM))];
  /* One nest of 4 places in each square of a grid, and what stands in the way between them. */
  const fleet = Math.ceil(up * perUp), nestsN = Math.ceil(fleet / 4), cols = Math.ceil(Math.sqrt((nestsN * widthM) / depthM)), rows = Math.ceil(nestsN / cols), dx = (widthM - 300) / cols, dy = (depthM - 300) / rows;
  const spot = (n: number): P => ({ x: -W + 150 + dx * ((n % cols) + 0.5), y: -H + 150 + dy * (Math.floor(n / cols) + 0.5) });
  const nests: SiteFile["nests"] = Array.from({ length: nestsN }, (_, n) => { const p = spot(n); return { id: `NI-${n + 1}`, name: `Nest ${n + 1}`, pos: ll(p.x, p.y), size: "M", bays: 4, exit: n % 2 ? "n" : "s" }; });
  const obstacles: P[][] = [];
  for (let n = 0; n < cols * rows; n += 3) {
    const p = spot(n), o = box(p.x + dx / 2, p.y + dy / 2, 70, 50);
    if (n % 6) zones.push(zone(`Building ${n}`, "building", o, rng.pick([15, 30, 55]))); else zones.push(zone(`Closed ${n}`, "no_fly", o));
    obstacles.push(o.map((q) => ({ x: p.x + dx / 2 + (q.x - p.x - dx / 2) * 2.2, y: p.y + dy / 2 + (q.y - p.y - dy / 2) * 2.2 })));
  }
  const mix: ModelCode[] = ["QN060", "QN100", "QN060", "QN210", "QN060", "QN100", "QN035"], tall: Partial<Record<ModelCode, number>> = { QN035: 24, QN060: 42, QN100: 78, QN210: 96 };
  const drones: SiteFile["drones"] = Array.from({ length: fleet }, (_, n) => { const model = mix[n % mix.length]!; return { id: `d-${n + 1}`, shortId: n + 1, dic: `TEST-${n + 1}`, name: `Drone ${n + 1}`, model, nest: `NI-${Math.floor(n / 4) + 1}`, bay: n % 4, layerM: tall[model]!, battery: Math.round(rng.range(55, 100)) }; });
  /* Two patrols leave their places free for handovers. Neighbours overlap on purpose: their loops cross. */
  const free = (p: P) => Math.abs(p.x) < W - 40 && Math.abs(p.y) < H - 40 && !obstacles.some((o) => inside(p, o)) && !nests.some((n) => { const q = f.toXY(n.pos); return Math.hypot(q.x - p.x, q.y - p.y) < 60; });
  const routes: SiteFile["routes"] = Array.from({ length: Math.round(up * 0.92) }, (_, n) => {
    const c = spot(Math.floor((n * nestsN) / (up * 0.92))), pts: P[] = [];
    while (pts.length < 6) { const p = { x: c.x + rng.range(-450, 450), y: c.y + rng.range(-450, 450) }; if (free(p)) pts.push(p); }
    return { id: `RT-${n + 1}`, name: `Patrol ${n + 1}`, loop: true, unpredictable: true, models: ["QN060", "QN100", "QN210", "QN035"], drones: [], points: pts.map((p) => ({ pos: ll(p.x, p.y), alt: 48, holdS: 5 })) };
  });
  const sentinels: SiteFile["sentinels"] = [];
  for (let x = -W + 400; x < W; x += 900) for (let y = -H + 400; y < H; y += 900) sentinels.push({ id: `CN-${sentinels.length + 1}`, shortId: 1001 + sentinels.length, name: `Centinela ${sentinels.length + 1}`, pos: ll(x, y), heightM: 12 });
  return { id: "stress", name: "Stress", centre, maxAltM: 120, maxDronesPerPilot: up, maxDronesNote: "Raised for the test only", pilotsOnDuty: 1, timeZone: "UTC", radioRegions: { bandada: "EU868", troncal: "EU869" }, zones, sentinels, nests, drones, routes, vessels: [] };
}
