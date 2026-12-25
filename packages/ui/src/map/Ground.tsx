import type { Site } from "@oroneta/contract";
import { project, toXY, type Camera, type Size } from "../lib/geo";
import { aerialFiles } from "./aerial";

/** The site from above as a quiet background of a small drawing. Nothing is drawn when the site has no picture. */
export function Ground({ site, cam, size }: { site: Site; cam: Camera; size: Size }) {
  const at = (p: [number, number]) => project(toXY(p, site.centre), cam, size);
  return <g className="ground">{aerialFiles(site.id).slice(0, 2).map((s) => {
    const o = at(s.corners.nw), a = at(s.corners.ne), b = at(s.corners.sw);
    return <image key={s.url} href={s.url} width="1" height="1" preserveAspectRatio="none" transform={`matrix(${a.x - o.x} ${a.y - o.y} ${b.x - o.x} ${b.y - o.y} ${o.x} ${o.y})`} />;
  })}</g>;
}
export const hasGround = (site: Site) => aerialFiles(site.id).length > 0;
