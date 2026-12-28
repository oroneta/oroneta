import type { Drone, Incident, Snapshot, Zone } from "@oroneta/contract";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { toLatLon } from "../src/lib/geo";

/** A canvas that only counts what was drawn on it. */
class Shape { constructor(readonly d = "") {} }
let drawn = { drones: 0, towers: 0, incidents: 0, words: [] as string[] }, broken = false, frame: FrameRequestCallback = () => {};
function canvas(): HTMLCanvasElement {
  const own: Record<string, unknown> = {
    measureText: (s: string) => ({ width: s.length * 7.4 }), createLinearGradient: () => ({ addColorStop() {} }), globalAlpha: 1,
    stroke: (p?: Shape) => { if (p instanceof Shape && p.d) drawn.drones++; },
    roundRect: (x: number, _y: number, w: number) => { if (x === -9 && w === 18) drawn.incidents++; },
    arc: (_x: number, _y: number, r: number) => { if (r === 2.5) drawn.towers++; },
    strokeText: (s: string) => { if (broken) throw new Error("a name that cannot be written"); drawn.words.push(s); },
  };
  const g = new Proxy(own, { get: (o, k) => (k in o ? o[k as string] : () => {}), set: (o, k, v) => { o[k as string] = v; return true; } });
  return { getContext: () => g, addEventListener() {}, style: {}, getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }) } as unknown as HTMLCanvasElement;
}
const CENTRE: [number, number] = [39.7, -0.1], at = (x: number, y: number) => toLatLon({ x, y }, CENTRE);
/** The same numbers every time, so that a failure can be repeated. */
const dice = (seed: number) => () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 2 ** 32; };
const box = (id: string, x: number, y: number, w: number, h: number): Zone => ({ id, name: `Zone ${id}`, kind: "restricted", polygon: [at(x, y), at(x + w, y), at(x + w, y + h), at(x, y + h)] }) as Zone;
const zones = [{ ...box("limit", -1200, -800, 2400, 1600), kind: "geofence" as const }, box("thin", -900, -40, 1800, 60), box("yard", -700, 200, 600, 300), box("quay", 100, -500, 700, 90), box("pier", 300, 200, 90, 420), box("dock", -1000, -600, 500, 180)];
const sentinels = Array.from({ length: 6 }, (_, i) => ({ id: `CN-${i}`, name: `Centinela Tower ${i}`, pos: at(-900 + i * 360, i % 2 ? 300 : -300), heightM: 10, online: true, internet: true, camera360: true, neighbours: [], dutyPct: 0 }));
const layers = { zones: true, patrol: false, heard: false, routes: true, vessels: true, links: true, radio: false, labels: true, photo: false };
function snapshot(next: () => number, count: number): Snapshot {
  const drones = Array.from({ length: count }, (_, i) => ({ id: `d${i}`, shortId: i, name: `Mini ${i}`, model: "QN060", mode: "route", pos: at((next() - 0.5) * 2000, (next() - 0.5) * 1200), heading: next() * 360, alt: 40, speed: 5, battery: 80, link: { lastHeard: 1, via: null, snr: 0, hops: 0 } })) as unknown as Drone[];
  const incidents = [0, 1].map((i) => ({ id: `I-${i}`, at: 1, state: "new", class: "fire", confidence: 90, pos: at((next() - 0.5) * 1600, (next() - 0.5) * 900), sources: [], assigned: [], summary: "" })) as Incident[];
  return { now: 1, drones, incidents, vessels: [], routes: [], orders: [], site: { id: "none", centre: CENTRE, zones, sentinels, nests: [] } } as unknown as Snapshot;
}
async function map() {
  vi.resetModules();
  const { PortMap } = await import("../src/map/engine"), none = () => {};
  return new PortMap({ getBoundingClientRect: () => ({ width: 1440, height: 900 }) } as unknown as HTMLElement, canvas(), canvas(), { pick: none, ground: none, lasso: none, moveDraft: none, hover: none });
}
const show = (m: Awaited<ReturnType<typeof map>>, snap: Snapshot) => m.setView({ snap, layers, selected: [], focus: null, stale: false, pin: null, orbit: null, rehearsal: null, draft: null, draftLoop: false, onlyRoute: null });
const draw = (now: number) => { drawn = { drones: 0, towers: 0, incidents: 0, words: [] }; frame(now); return drawn; };

beforeEach(() => {
  const kept = { getItem: () => null, setItem() {}, removeItem() {} };
  broken = false;
  for (const [k, v] of Object.entries({ localStorage: kept, sessionStorage: kept, Path2D: Shape, matchMedia: () => ({ matches: true }), ResizeObserver: class { observe() {} disconnect() {} }, devicePixelRatio: 1, document: { hidden: false, fonts: { load: async () => [] } }, requestAnimationFrame: (f: FrameRequestCallback) => { frame = f; return 1; }, cancelAnimationFrame() {} })) vi.stubGlobal(k, v);
});
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("the map", () => {
  it("keeps every drone, tower and incident, going 400 times from the whole port to an incident with 40 drones out", async () => {
    const said = vi.spyOn(console, "error").mockImplementation(() => {}), m = await map(), next = dice(7);
    let now = 100;
    for (let n = 0; n < 400; n++) {
      const s = snapshot(next, 40);
      show(m, s); m.goHome();
      // In the whole port all of them are inside the picture.
      const home = draw((now += 50)); expect([home.drones >= 40, home.towers, home.incidents], `turn ${n}`).toEqual([true, 6, 2]);
      m.show([s.incidents[n % 2]!.pos], [1.1, 4, 0.3][n % 3]);
      const near = draw((now += 50)); expect([near.towers, near.incidents], `turn ${n}`).toEqual([6, 2]);
      m.pan((next() - 0.5) * 900, (next() - 0.5) * 900); m.zoom(0.3 + next() * 3); draw((now += 50));
    }
    expect(said).not.toHaveBeenCalled();
  });
  it("survives a place that was remembered for a name and is no longer there", async () => {
    const said = vi.spyOn(console, "error").mockImplementation(() => {}), m = await map(), s = snapshot(dice(3), 12);
    show(m, s); draw(100);
    (m as unknown as { nameAt: Map<string, number> }).nameAt = new Map(zones.map((z) => [z.id, 9999]));
    const d = draw(200); expect(d.drones).toBeGreaterThanOrEqual(12); expect(d.words).toContain("ZONE YARD"); expect(said).not.toHaveBeenCalled();
  });
  it("draws them also when no name can be written", async () => {
    const said = vi.spyOn(console, "error").mockImplementation(() => {}), m = await map(), s = snapshot(dice(5), 25);
    show(m, s); broken = true;
    for (let n = 1; n < 20; n++) { const d = draw(n * 100); expect([d.drones >= 25, d.towers, d.incidents]).toEqual([true, 6, 2]); }
    expect(said).toHaveBeenCalledTimes(1);
  });
});
