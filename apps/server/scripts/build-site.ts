/** Draws the fictional "Port de Llevant" in metres and writes spec/port-llevant.json in degrees. Run: pnpm site */
import { writeFileSync } from "node:fs";
import type { LatLon, ModelCode, Zone } from "@oroneta/contract";
import { Frame, circle, type P, type Poly } from "../src/geo.ts";
import { HEADING, safePlace } from "./safe-place.ts";

const centre: LatLon = [39.748, -0.17];
const f = new Frame(centre);
const L = (x: number, y: number): LatLon => f.toLatLon({ x, y });
const poly = (pts: [number, number][]): LatLon[] => pts.map(([x, y]) => L(x, y));
const out = (p: Poly): LatLon[] => p.map(f.toLatLon);
const box = (x: number, y: number, w: number, h: number, deg = 0): Poly => {
  const a = (deg * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a);
  return ([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]] as const).map(([u, v]): P => ({ x: x + u * c - v * s, y: y + u * s + v * c }));
};

const zones: Zone[] = [];
const add = (name: string, kind: Zone["kind"], polygon: LatLon[], heightM?: number) =>
  zones.push({ id: `Z-${String(zones.length + 1).padStart(3, "0")}`, name, kind, polygon, ...(heightM ? { heightM } : {}) });

add("Open sea", "water", poly([[-1300, -820], [1320, -820], [1320, 820], [-1300, 820]]));
add("Land and breakwaters", "land", poly([
  [-1300, 820], [-835, 820], [-790, 740], [-742, 694], [-700, 676], [-300, 694], [150, 704], [520, 692], [820, 602], [1012, 440], [1112, 250], [1137, 95],
  [1118, 78], [1097, 90], [1070, 235], [975, 412], [800, 560], [515, 646], [430, 650], [430, 270], [-620, 262], [-620, 95], [-64, 95], [-20, 58], [-20, -28],
  [-64, -62], [-620, -62], [-620, -112], [-470, -112], [-470, -136], [-620, -136], [-620, -190], [-470, -190], [-470, -214], [-620, -214], [-620, -300],
  [-560, -330], [262, -330], [262, -562], [310, -584], [618, -556], [812, -436], [896, -286], [916, -270], [940, -290], [852, -470], [642, -600],
  [300, -632], [-200, -644], [-600, -654], [-692, -694], [-745, -762], [-790, -820], [-1300, -820],
]));
add("North Basin", "water", poly([[-620, 95], [-620, 262], [430, 270], [430, 95]]));
add("South Basin", "water", poly([[-470, -62], [-470, -330], [262, -330], [262, -62]]));
add("Fishing Dock", "water", poly([[-620, -62], [-470, -62], [-470, -112], [-620, -112]]));

add("Flight limit", "geofence", poly([[-1240, 760], [-300, 775], [620, 755], [960, 620], [1190, 360], [1225, 60], [1100, -330], [780, -640], [300, -720], [-700, -745], [-1240, -745]]));

/* Container yard: seven columns by five rows of stacks, with a few gaps. */
const tiers = [4, 5, 3, 6, 5, 4, 2, 6, 5, 3, 4, 6, 5, 2, 4, 5, 6, 3, 5, 4, 6, 0, 3, 5, 4, 6, 5, 3, 2, 5, 4, 0, 6, 4, 3];
[335, 380, 425, 505, 550].forEach((y, r) => {
  for (let c = 0; c < 7; c++) {
    const t = tiers[r * 7 + c]!;
    if (t) add(`Stack ${"ABCDE"[r]}${c + 1}`, "building", out(box(-435 + c * 130, y, 112, 27)), Math.round(t * 26) / 10);
  }
});
[-420, -170, 60, 300].forEach((x, i) => add(`Crane ${i + 1}`, "building", out(box(x, 268, 26, 58)), 72));

const shed = (name: string, x: number, y: number, w: number, h: number, height: number, deg = 0) => add(name, "building", out(box(x, y, w, h, deg)), height);
shed("Warehouse 1", -1050, 560, 130, 52, 12, 2); shed("Warehouse 2", -890, 566, 130, 52, 12, 2);
shed("Warehouse 3", -1050, 440, 130, 52, 12, 2); shed("Warehouse 4", -885, 180, 170, 64, 16); shed("Warehouse 5", -890, 446, 130, 52, 14, 2);
shed("Customs", -1075, -60, 78, 42, 10); shed("Port Offices", -960, -40, 46, 70, 15);
shed("Cold Store", -790, -160, 96, 58, 13); shed("Fish Market", -672, -160, 44, 96, 8);
shed("Shipyard", -1010, -500, 110, 60, 15, -3); shed("Workshop", -850, -430, 60, 44, 9);
shed("Passenger Terminal", -500, 18, 104, 40, 12); shed("Harbour Control Tower", -668, 20, 22, 22, 45);
shed("North Gate", -1165, 330, 34, 18, 7); shed("South Gate", -1165, -290, 34, 18, 7);
shed("Fuel Pumps", -110, -500, 40, 28, 7);
for (const [i, x] of [-480, -400, -320, -240].entries()) for (const [j, y] of [-420, -505].entries())
  add(`Tank ${i * 2 + j + 1}`, "building", out(circle({ x, y }, 27, 20)), 17);

add("Fuel tanks", "no_fly", poly([[-540, -372], [-180, -372], [-180, -556], [-540, -556]]));
add("Passenger Terminal", "no_fly", poly([[-566, 52], [-434, 52], [-434, -16], [-566, -16]]));
add("Rescue Helipad", "no_fly", out(circle({ x: -900, y: -640 }, 55, 16)));
add("Container Yard", "restricted", poly([[-515, 312], [415, 312], [415, 575], [-515, 575]]));
add("Fuel Terminal", "restricted", poly([[-556, -336], [256, -336], [256, -560], [-556, -560]]));
add("West fence", "restricted", poly([[-1225, 720], [-1190, 720], [-1190, -720], [-1225, -720]]));

const cn = (n: number, name: string, x: number, y: number) => ({ id: `CN-0${n}`, shortId: 200 + n, name: `Centinela ${name}`, pos: L(x, y), heightM: 12 });
const sentinels = [cn(1, "North Gate", -1115, 270), cn(2, "Container Terminal", -60, 600), cn(3, "North Breakwater", 1092, 180), cn(4, "Ro-ro Quay", -120, 18), cn(5, "Fuel Terminal", 130, -470), cn(6, "South Gate", -1100, -370)];

/** exit: direction of the approach, always across the row of landing places. */
const ni = (n: number, name: string, x: number, y: number, size: "S" | "M" | "L", bays: number, exit: "n" | "s" | "e" | "w", indoor = false) =>
{
  const safe = safePlace({ x, y }, exit, zones.map((z) => ({ kind: z.kind, poly: z.polygon.map((p) => f.toXY(p)) })));
  return { id: `NI-${String(n).padStart(2, "0")}`, name: `Nest ${name}`, pos: L(x, y), size, ...(indoor ? { indoor: true } : {}), bays, exit, headingDeg: HEADING[exit], video: true, ...(size === "S" && !indoor ? { post: true } : {}), ...(safe ? { safePlace: L(safe.x, safe.y) } : {}) };
};
const nests = [
  ni(1, "Harbour Control", -760, 60, "L", 1, "n"), ni(2, "South Breakwater", 150, -400, "L", 1, "n"), ni(3, "Yard North", -600, 625, "M", 2, "s"), ni(4, "North Breakwater", 640, 634, "M", 1, "n"),
  ni(5, "South Gate", -1000, -300, "M", 1, "s"), ni(6, "Container Terminal", -580, 400, "S", 3, "s"), ni(7, "Ro-ro", -250, 18, "S", 2, "n"), ni(8, "Fishing Dock", -720, -290, "S", 3, "s"),
  ni(9, "Fuel Terminal", 30, -420, "S", 2, "n"), ni(10, "Warehouse 4", -950, 180, "S", 2, "e", true),
];

const names: Record<ModelCode, string> = { QN020: "Nano", QN035: "Micro", QN060: "Mini", QN100: "Plus", QN210: "Pro" };
const count: Partial<Record<ModelCode, number>> = {};
let shortId = 0;
/** layerM: the height that each one likes best. The server gives it another when its lines are taken (apps/server/src/corridors.ts). Indoors it is fixed. */
const dr = (model: ModelCode, nest: string, bay: number, layerM: number, battery = 100) => {
  const n = (count[model] = (count[model] ?? 0) + 1);
  shortId++;
  return { id: `${names[model].toLowerCase()}-${n}`, shortId, dic: `ESP00012-${model.slice(2)}-${String(n).padStart(4, "0")}`, name: `${names[model]} ${n}`, model, nest, bay, layerM, battery };
};
const drones = [
  dr("QN020", "NI-10", 0, 4), dr("QN020", "NI-10", 1, 10, 92),
  dr("QN035", "NI-06", 0, 24), dr("QN035", "NI-07", 0, 24, 96), dr("QN035", "NI-07", 1, 24), dr("QN035", "NI-09", 0, 42, 88), dr("QN035", "NI-09", 1, 42),
  dr("QN060", "NI-06", 1, 42), dr("QN060", "NI-06", 2, 42), dr("QN060", "NI-08", 0, 42, 94), dr("QN060", "NI-08", 1, 60), dr("QN060", "NI-08", 2, 60),
  dr("QN100", "NI-03", 0, 60), dr("QN100", "NI-04", 0, 78), dr("QN100", "NI-05", 0, 78), dr("QN100", "NI-03", 1, 96, 91),
  dr("QN210", "NI-01", 0, 96), dr("QN210", "NI-02", 0, 96),
];

const route = (n: number, name: string, models: ModelCode[], alt: number, pts: [number, number, number?][], extra: object = {}) =>
  ({ id: `RT-0${n}`, name, loop: true, unpredictable: true, models, drones: [] as string[], points: pts.map(([x, y, h]) => ({ pos: L(x, y), alt, holdS: h ?? 0 })), ...extra });
/** What 18 drones can keep: only the quays all the time. README.md says how many it takes to watch the other three without a pause. */
const routes = [
  route(1, "North perimeter", ["QN100", "QN060"], 84, [[-1130, 660], [-900, 700], [-560, 690], [-200, 662], [160, 668], [520, 672], [820, 575], [1000, 410], [1090, 220], [700, 480], [250, 460], [-300, 465], [-700, 480], [-1130, 400]], { everyMin: 20 }),
  route(2, "South perimeter", ["QN100", "QN060"], 96, [[-1160, 150], [-1170, -180], [-1160, -450], [-1130, -660], [-690, -610], [-100, -600], [280, -600], [620, -570], [820, -430], [910, -290], [420, -440], [60, -345], [-600, -345], [-880, -290]], { everyMin: 20 }),
  route(3, "Quays and yard", ["QN060", "QN035"], 54, [[-500, 290], [-300, 285], [-50, 290], [180, 285], [400, 300], [410, 470], [150, 465], [-150, 465], [-450, 465], [-640, 170], [-350, 80], [-80, 60], [-90, -45]]),
  route(4, "Fishing dock and ro-ro", ["QN035", "QN060"], 30, [[-120, 70], [-330, -50], [-600, -90], [-560, -125], [-600, -200], [-600, -290], [-300, -200], [-60, -30]], { everyMin: 20 }),
  route(5, "High watch", ["QN210"], 108, [[-300, 180, 150], [320, 150, 150], [100, -200, 150], [-820, -60, 120], [700, 60, 150]], { everyMin: 30 }),
  route(6, "Inside Warehouse 4", ["QN020"], 4, [[-900, 165], [-860, 200], [-820, 165], [-812, 200]], { everyMin: 30, unpredictable: false }),
];

const v = (id: string, name: string, x: number, y: number, heading: number, lengthM: number, track?: [number, number][], ms?: number) =>
  ({ id, name, pos: L(x, y), heading, lengthM, ...(track ? { track: poly(track), speedMs: ms } : {}) });
const vessels = [
  v("BQ-01", "Llevant Express", -270, 238, 90, 294), v("BQ-02", "Costa Garbí", 180, 240, 90, 210), v("BQ-03", "Ferry Migjorn", -270, 112, 90, 176), v("BQ-04", "Mestral Gas", -60, -309, 270, 138),
  v("BQ-05", "La Marina", -545, -100, 90, 22), v("BQ-06", "Verge del Mar", -548, -148, 90, 19), v("BQ-07", "Hermanos Ribes", -540, -179, 270, 24), v("BQ-08", "Xaloc", -550, -226, 90, 17),
  v("BQ-09", "Pilot One", 300, 0, 90, 16, [[-40, 0], [430, 40], [860, -40], [1020, -120], [860, -80], [430, -40]], 4.5),
  v("BQ-10", "Tug Ponent", 600, 180, 90, 31, [[480, 150], [820, 330], [960, 160], [760, 0], [520, 20]], 2.2),
  v("BQ-11", "Tramontana Star", 1250, -260, 300, 168, [[1290, -330], [1010, -110], [700, 60], [470, 80], [700, 60], [1010, -110]], 2.0),
];

writeFileSync(new URL("../../../spec/port-llevant.json", import.meta.url), JSON.stringify({
  _: "An INVENTED port. It does not exist and stands for no customer. Generated by apps/server/scripts/build-site.ts: do not edit by hand.",
  id: "port-de-llevant", name: "Port de Llevant", fictional: true, centre, maxAltM: 120, maxDronesPerPilot: 10, maxDronesNote: "10 drones per pilot assumes an authorisation that this fictional port would have to obtain", pilotsOnDuty: 1, timeZone: "Europe/Madrid", radioRegions: { bandada: "EU868", troncal: "EU869" }, zones, sentinels, nests, drones, routes, vessels,
}, null, 1) + "\n");
console.log(`${zones.length} zones, ${sentinels.length} Centinelas, ${nests.length} nests, ${drones.length} drones, ${routes.length} routes, ${vessels.length} vessels`);
