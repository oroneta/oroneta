import type { Order } from "@oroneta/contract";
import { TYPE } from "@oroneta/trino";
import { RESULT_TEXT } from "../src/dispatch.ts";
import { dist, inside, type P } from "../src/geo.ts";
import { Rng } from "../src/rng.ts";
import type { SiteFile } from "../src/site.ts";
import { bench, open } from "./helpers.ts";

export interface Alarm { at: number; real: boolean; /** Metres to the nearest nest with a drone, in a straight line. */ nestM: number; /** Seconds until a drone looks at the place, or null: never. */ s: number | null; noDrone: boolean; who?: string; /** Less than 200 m from another incident of the last minutes: the server takes both for one, and no time is counted. */ joined?: boolean }
export interface Guard { hours: number; alarms: Alarm[]; rounds: Record<string, { done: number; missed: number; longestMin: number }>; /** Hours with a drone on its round. */ roundH: number; flownH: Record<string, number>; orders: { n: number; in5s: number; never: number }; sep: number; battery: number }
export interface GuardOptions { seed: number; hours: number; everyMin: number; site: SiteFile; hot?: boolean; radio?: "model" | "aris"; windMs?: number; /** Out of service from the start. */ towerDown?: string; dronesOut?: string[] }

/** The fence of the port on land, 5.1 km: from the root of one breakwater to the root of the other. */
export const FENCE: P[] = [[618, 680], [-200, 680], [-700, 700], [-1207, 720], [-1207, -700], [-700, -690], [-200, -630], [618, -585]].map(([x, y]) => ({ x: x!, y: y! }));
const YARD = { x0: -515, x1: 415, y0: 312, y1: 575 };
/** Where an alarm goes off: two of three on the fence, one of three in the container yard. */
export function place(rng: Rng): P {
  if (rng.chance(1 / 3)) return { x: rng.range(YARD.x0, YARD.x1), y: rng.range(YARD.y0, YARD.y1) };
  const legs = FENCE.slice(1).map((b, i) => ({ a: FENCE[i]!, b, d: dist(FENCE[i]!, b) }));
  let t = rng.range(0, legs.reduce((s, l) => s + l.d, 0));
  for (const l of legs) { if (t <= l.d) return { x: l.a.x + ((l.b.x - l.a.x) * t) / l.d, y: l.a.y + ((l.b.y - l.a.y) * t) / l.d }; t -= l.d; }
  return FENCE.at(-1)!;
}

/**
 * Alarms from a fence sensor or a fixed camera, wired to the nearest Centinela that works. One of three is a person, the others are nothing. Their times are drawn at random, `everyMin` apart on average.
 * The drone leaves by itself, as the server does, and a person decides 2 minutes after the proposal.
 */
export async function guard({ seed, hours, everyMin, site, hot = false, radio = "model", windMs, towerDown, dronesOut = [] }: GuardOptions): Promise<Guard> {
  const b = await bench({ seed, radio, hot, push: (m) => { if (m.t === "order") orders.set(m.data.id, m.data); }, site: { ...site, drones: site.drones.filter((d) => !dronesOut.includes(d.id)) } }), rng = new Rng(seed * 7919 + 13), cielo = b.app.cielo as any, engine = b.app.bandada, world = b.app.world, t0 = b.app.now;
  const nests = world.drones.map((d) => world.pad(d)), alarms: (Alarm & { id?: string; xy: P })[] = [], flown = new Map<string, number>(world.drones.map((d) => [d.name, 0])), proposed = new Map<string, number>(), orders = new Map<string, Order>();
  const rounds = new Map(engine.routes.map((r) => [r.id, { done: 0, missed: 0, longestMin: 0, last: t0, every: r.everyMin! }]));
  const gone = (id: string, now: number) => { const o = rounds.get(id)!, min = (now - o.last) / 60_000; o.longestMin = Math.max(o.longestMin, Math.round(min)); o.missed += Math.max(0, Math.round(min / o.every) - 1); o.last = now; };
  if (windMs) cielo.windAim = cielo.windBase = windMs;
  if (towerDown) cielo.power(cielo.towers.find((t: any) => t.id === towerDown), false);
  /* At least 5 minutes after the start, and the last one with time to be answered. */
  const gap = () => -Math.log(1 - rng.next()) * everyMin * 60;
  let next = 300 + gap(), roundS = 0, fake = -1;
  try {
    for (let s = 0; s < hours * 3600; s++) {
      if (s >= next && s < hours * 3600 - 600) {
        next = s + gap();
        const real = rng.chance(1 / 3);
        let xy = place(rng);
        while (world.zones.some((z) => z.kind === "building" && inside(xy, z.poly))) xy = place(rng);
        const tower = cielo.towers.filter((t: any) => t.online).sort((x: any, y: any) => dist(x.xy, xy) - dist(y.xy, xy))[0];
        if (real) cielo.put("person", xy, 30);
        const thing = real ? cielo.things.at(-1) : { id: fake--, kind: "person", at: xy };
        alarms.push({ at: b.app.now, real, nestM: Math.round(Math.min(...nests.map((n) => dist(n, xy)))), s: null, noDrone: false, xy });
        cielo.report({ shortId: tower.shortId, send: (bytes: Uint8Array) => cielo.up(tower, { sentinel: tower.id, type: TYPE.alert, bytes, hops: 0, snr: 0, layer: "bandada", at: b.app.now, latencyMs: 0 }) }, thing, "camera360", 3);
      }
      await b.run(1);
      const list = engine.drones();
      for (const a of alarms) {
        if (a.s !== null || a.joined || b.app.now - a.at > 45 * 60_000) continue;
        if (!a.id) {
          const own = engine.incidents.find((x) => x.at >= a.at - 1000 && dist(world.frame.toXY(x.pos), a.xy) < 60);
          if (own) a.id = own.id; else if (b.app.now - a.at > 5000) { a.joined = true; continue; }
        }
        /* Over the place: the true position, not the reported one. */
        const over = cielo.drones.find((d: any) => d.flying && d.mode !== "takeoff" && d.mode !== "landing" && d.mode !== "return" && dist(d.pos, a.xy) < 75 && list.some((x) => x.id === d.spec.id && x.taskId && x.taskId === a.id));
        if (over) { a.s = Math.round((b.app.now - a.at) / 1000); a.who = over.spec.name; }
      }
      for (const w of engine.patrols()) { const o = rounds.get(w.routeId)!; if (w.lastAt && w.lastAt > o.last) { o.done++; gone(w.routeId, w.lastAt); } }
      for (const k of (engine as any).known.values()) if (k.job?.phase === "on" && k.job.duty.startsWith("P:")) roundS++;
      for (const d of cielo.drones) if (d.flying) flown.set(d.spec.name, flown.get(d.spec.name)! + 1);
      for (const i of open(b)) if (i.proposal) { if (!proposed.has(i.id)) proposed.set(i.id, b.app.now); else if (b.app.now - proposed.get(i.id)! >= 120_000) engine.decide(i.id, i.proposal === "confirm" ? "confirmed" : "dismissed", undefined, "test"); }
    }
    for (const id of rounds.keys()) gone(id, b.app.now);
    for (const a of alarms) a.noDrone = b.log.some((e) => e.action === "No drone free to check" && e.detail.duty === `Checking ${a.id}`);
    /* From the order until the first answer of its drone, a refusal too. */
    const said = new Set(Object.values(RESULT_TEXT)), all = [...orders.values()].filter((o) => "drones" in o.to && o.at < b.app.now - 120_000).map((o) => Math.min(Infinity, ...o.replies.filter((r) => said.has(r.result)).map((r) => r.at - o.at)));
    return { hours, alarms: alarms.map(({ xy: _xy, id: _id, ...a }) => a), rounds: Object.fromEntries([...rounds].map(([id, { done, missed, longestMin }]) => [id, { done, missed, longestMin }])), roundH: roundS / 3600, flownH: Object.fromEntries([...flown].map(([n, s]) => [n, s / 3600])), orders: { n: all.length, in5s: all.filter((ms) => ms <= 5000).length, never: all.filter((ms) => ms === Infinity).length }, sep: b.worst.sep, battery: b.worst.battery };
  } finally { b.app.close(); }
}
