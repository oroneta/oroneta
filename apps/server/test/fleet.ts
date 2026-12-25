import { portFile } from "../src/node.ts";
import type { SiteFile } from "../src/site.ts";

/** The port with more drones in some nests, of the model that already lives there, and with its four big patrols without a pause. */
export function crowdedPort(extra: Record<string, number>): SiteFile {
  const site = biggerPort(extra);
  for (const r of site.routes) if (["RT-01", "RT-02", "RT-05"].includes(r.id)) delete r.everyMin;
  return site;
}
/** The same drones more, with the timetable of the port as it is. */
export function biggerPort(extra: Record<string, number>): SiteFile {
  const site = portFile();
  let id = 500;
  for (const [name, n] of Object.entries(extra)) {
    const nest = site.nests.find((x) => x.id === name)!, like = site.drones.find((d) => d.nest === name)!;
    for (let i = 0; i < n; i++) site.drones.push({ ...like, id: `x-${++id}`, shortId: id, name: `X ${id}`, bay: nest.bays++ });
  }
  return site;
}
