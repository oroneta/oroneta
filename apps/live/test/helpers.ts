import { readFileSync } from "node:fs";
import type { DroneModel, Live, Snapshot } from "@oroneta/contract";
import type { Lines, SiteFile } from "@oroneta/server/engine";
import { applyLive } from "@oroneta/ui/state";
import { Host, type FromEngine } from "../src/engine/host";
import { loadAir } from "../src/radio/air";
import { Desk, type Caught, type Watched } from "../src/radio/desk";

export const file = (p: string) => readFileSync(new URL(`../${p}`, import.meta.url));
const json = (p: string) => JSON.parse(file(p).toString()) as unknown;
export const site = json("../../spec/port-llevant.json") as SiteFile, models = (json("../../spec/fleet.json") as { models: DroneModel[] }).models;

/** The two workers of the page in one place, with the real WebAssembly. */
export async function bench() {
  const caught: Caught[] = [], watched: Watched[] = [], live: Live[] = [], said: FromEngine[] = [];
  const desk = new Desk(await loadAir(file("public/aris-air.wasm")), (c) => caught.push(c), (w) => watched.push(w));
  const lines = (): Lines => { let f = (_: string) => {}; return { send: (l) => { const out = desk.run(l); queueMicrotask(() => out.forEach((x) => f(x))); }, onLine: (g) => { f = g; }, onFail: () => {}, close: () => { f = () => {}; } }; };
  let snap: Snapshot | null = null;
  const host = new Host({ site, models }, lines, (m) => { said.push(m); if (m.t === "live") { live.push(m.m); snap = applyLive(snap, m.m); } });
  const call = (method: string, path: string, body?: unknown) => { host.call({ t: "call", id: 1, method, path, body }); const a = said.at(-1)!; if (a.t !== "answer") throw new Error("no answer"); if (a.error) throw new Error(a.error); return a.data; };
  return { host, desk, caught, watched, live, said, call, snap: () => snap!, run: async (s: number) => { await host.engine!.advance(s * 1000); host.engine!.tick(); } };
}
