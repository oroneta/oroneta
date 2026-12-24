import type { DroneModel } from "@oroneta/contract";
import type { Lines, SiteFile } from "@oroneta/server/engine";
import fleet from "../../../../spec/fleet.json";
import site from "../../../../spec/port-llevant.json";
import { Host, type FromEngine, type ToEngine } from "./host";

/** The other end is the radio worker, which answers each command with one message. A new engine takes the line over, and must not hear the answers owed to the one before. */
let port: MessagePort | null = null, owing = 0;
const lines = (): Lines => {
  const p = port!;
  let skip = owing, open = true;
  return {
    send: (l) => { owing++; p.postMessage(l); },
    onLine: (f) => { p.onmessage = (e: MessageEvent<{ lines?: string[]; fail?: string }>) => {
      if (e.data.fail) return failed(e.data.fail);
      owing--;
      if (skip) skip--; else if (open) e.data.lines!.forEach(f);
    }; },
    onFail: (f) => { failed = (why) => f(new Error(why)); },
    close: () => { open = false; },
  };
};
let failed: (why: string) => void = () => {};
const say = (m: FromEngine) => postMessage(m);
const host = new Host({ site: site as unknown as SiteFile, models: fleet.models as unknown as DroneModel[] }, lines, say);
const broken = (x: unknown) => { console.error(x); say({ t: "failed", error: x instanceof Error ? x.message : String(x) }); };

const loop = () => { const t = performance.now(); host.pump(t).then(() => setTimeout(loop, Math.max(0, 50 - (performance.now() - t))), broken); };
self.onmessage = (e: MessageEvent<ToEngine | { t: "port"; port: MessagePort }>) => {
  const m = e.data;
  if (m.t === "port") { port = m.port; loop(); }
  else if (m.t === "open") host.open(m.place, m.seed).catch(broken);
  else if (m.t === "speed") host.setSpeed(m.speed);
  else host.call(m);
};
