import type { LatLon } from "@oroneta/contract";

/** A picture of the site from above, laid under the map. It may come from a drone, a plane or a satellite: three corners say where it goes, also when it is turned.
    To put a customer's own photo: a folder with the pictures and a file like assets/site/aerial.json, given to `setAerial`. `credit` is always written on the map. */
export interface Aerial { site: string; credit: string; pictures: { file: string; corners: { nw: LatLon; ne: LatLon; sw: LatLon }; /** Only from this zoom on, in pixels per metre: a picture with more detail. */ minK?: number }[];
  /** For the camera view, when there is one: the same ground without cars, trees and cranes. */ ground?: { file: string; corners: { nw: LatLon; ne: LatLon; sw: LatLon } } }
/** What stands on that ground, in metres from the middle of the site: [east, north, …]. */
export interface Things { cars: [x: number, y: number, angle: number, paint: number][]; trucks: [x: number, y: number, angle: number, paint: number][]; trees: [x: number, y: number, size: number][] }
export interface Sheet { image: CanvasImageSource; w: number; h: number; nw: LatLon; ne: LatLon; sw: LatLon; minK: number }

let known: { about: Aerial; url(file: string): string; things?(): Promise<Things> } | null = null;
export const setAerial = (about: Aerial, url: (file: string) => string, things?: () => Promise<Things>) => { known = { about, url, things }; };
export const thingsOf = (site: string) => (known?.about.site === site && known.things ? known.things() : Promise.resolve(null));
export const aerialCredit = (site: string) => (known?.about.site === site ? known.about.credit : null);
/** The files as they are, from coarse to fine, for the camera view. */
export const aerialFiles = (site: string) => (known?.about.site === site ? [...known.about.pictures.slice(0, known.about.ground ? -1 : undefined), ...(known.about.ground ? [known.about.ground] : [])].map((p) => ({ url: known!.url(p.file), corners: p.corners })) : []);
const sheets = new Map<string, Promise<Sheet>>();

/** Darker and with less colour, so that zones, routes and drones stay the first thing you see. Done once for each picture. */
async function dim(url: string, p: Aerial["pictures"][number]): Promise<Sheet> {
  const img = new Image();
  img.src = url;
  await img.decode();
  const c = document.createElement("canvas"), g = c.getContext("2d", { alpha: false })!;
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  if ("filter" in g) g.filter = "saturate(.62) brightness(.74) contrast(1.1)";
  g.drawImage(img, 0, 0);
  if ("filter" in g) g.filter = "none";
  g.fillStyle = "filter" in g ? "rgba(12,11,20,.16)" : "rgba(12,11,20,.46)"; g.fillRect(0, 0, c.width, c.height);
  return { image: c, w: c.width, h: c.height, ...p.corners, minK: p.minK ?? 0 };
}
/** The graphics card was lost, and with it what was painted in advance: it is painted again when it is needed. */
export const forgetSheets = () => sheets.clear();
/** The pictures for this zoom that are ready. `ready` is called when another one arrives. */
export function sheetsFor(site: string, k: number, have: Map<string, Sheet>, ready: () => void): Sheet[] {
  if (known?.about.site !== site) return [];
  const { about, url } = known;
  for (const p of about.pictures) if (k >= (p.minK ?? 0) && !have.has(p.file)) {
    let s = sheets.get(p.file);
    if (!s) { s = dim(url(p.file), p); sheets.set(p.file, s); s.then((x) => { have.set(p.file, x); ready(); }, () => {}); }
    else void s.then((x) => { if (!have.has(p.file)) { have.set(p.file, x); ready(); } }, () => {});
  }
  return about.pictures.flatMap((p) => { const s = have.get(p.file); return s && k >= s.minK ? [s] : []; });
}
