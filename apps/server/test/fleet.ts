import { portFile } from "../src/node.ts";
import type { SiteFile } from "../src/site.ts";

/** The port with more drones in some nests, of the model that already lives there. */
export function crowdedPort(extra: Record<string, number>): SiteFile {
  const site = portFile();
  let id = 500;
  for (const [name, n] of Object.entries(extra)) {
    const nest = site.nests.find((x) => x.id === name)!, like = site.drones.find((d) => d.nest === name)!;
    for (let i = 0; i < n; i++) site.drones.push({ ...like, id: `x-${++id}`, shortId: id, name: `X ${id}`, bay: nest.bays++ });
  }
  return site;
}
