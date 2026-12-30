/** Starts everything from settings. main.ts reads them from the environment; the tests give their own. */
import type { Live } from "@oroneta/contract";
import { type App, STEP_MS } from "./app.ts";
import { mayGoOn, unfinished } from "./bandada.ts";
import { Gateway } from "./gateway.ts";
import { Http } from "./http.ts";
import { createApp } from "./node.ts";
import { Nests } from "./nests.ts";
import { Store, type User } from "./store.ts";

export interface Settings { host: string; port: number; db: string; sealKey: string; speed: number; seed: number; radio: "auto" | "aris" | "model"; sessionHours: number; origins: string[]; dist: string; centinelas?: Record<string, string>; /** Landing place -> token: nests.ts. */ nests?: Record<string, string>;
  /** The door for a proxy, always on 127.0.0.1. Absent: closed. */ remotePort?: number; remoteSessionHours?: number; remoteIdleMin?: number; /** Locks the second factors in the database. Without it nobody enrols and nobody signs in from outside. */ totpKey?: string;
  users: (User & { password: string })[]; /** false: time moves only when a test says so. */ auto?: boolean }
export interface Running { app: App; http: Http; store: Store; port: number; remotePort?: number; stop(): Promise<void> }

export async function serve(s: Settings): Promise<Running> {
  const store = new Store(s.db, s.sealKey, s.totpKey);
  if (!store.hasUsers()) for (const { password, ...u } of s.users) store.addUser(u, password);
  let http: Http | undefined, app: App | undefined, /** A tower or a nest can say goodbye after the last page of the log. */ closed = false;
  const push = (m: Live) => http?.push(m);
  const log = (actor: string, action: string, detail: Record<string, unknown>) => { if (!closed) push({ t: "log", data: store.append(actor, action, detail, app?.now ?? Date.now()) }); };
  const gateway = s.centinelas ? new Gateway(s.centinelas) : undefined;
  const orders = store.all("order"), old = orders.slice(0, Math.max(0, orders.length - 200));
  for (const o of old) store.remove("order", o.id);
  app = await createApp({
    seed: s.seed, now: Date.now(), radio: s.radio, push, log, ...(gateway ? { field: gateway } : {}),
    saveIncident: (i) => store.put("incident", i), saveOrder: (o) => store.put("order", o), saveLeases: (id, list) => (list.length ? store.put("leases", { id, list }) : store.remove("leases", id)),
    incidents: store.all("incident").filter((i, n, all) => n >= all.length - 200 || unfinished(i) || mayGoOn(i, Date.now())), routes: store.all("route"), removedRoutes: store.all("removed").map((r) => r.id), orders: orders.slice(-50),
    /* The drones of the simulator start again in their nests, so they have no lines. The real ones are where they were. */
    leases: gateway ? store.all("leases").flatMap((l) => l.list) : [],
  });
  const nests = s.nests ? new Nests(s.nests, new Map(app.world.file.nests.map((n) => [n.id, n.bays])), log) : undefined;
  if (nests) app.bandada.places = (id, now) => nests.of(id, now);
  if (nests) app.bandada.shells = nests.shells;
  http = new Http({ app, store, speed: s.speed, sessionHours: s.sessionHours, remote: { sessionHours: s.remoteSessionHours ?? 8, idleMin: s.remoteIdleMin ?? 30 }, origins: s.origins, dist: s.dist, log, ...(gateway ? { gateway } : {}), ...(nests ? { nests } : {}) });
  log("server", "Server started", { radio: app.field.radio().engine, field: app.field.kind });
  await new Promise<void>((resolve, reject) => http!.server.once("error", reject).listen(s.port, s.host, resolve));

  if (s.remotePort !== undefined) {
    await new Promise<void>((resolve, reject) => http!.outside.once("error", reject).listen(s.remotePort, "127.0.0.1", resolve));
    log("server", "Remote door open", { on: "127.0.0.1" });
  }

  let on = true, last = Date.now(), owed = 0, timer: NodeJS.Timeout | undefined, shownAt = 0;
  const loop = async (): Promise<void> => {
    const t = Date.now();
    owed = Math.min(owed + (t - last) * s.speed, 5000 * s.speed);
    last = t;
    const ms = Math.floor(owed / STEP_MS) * STEP_MS;
    owed -= ms;
    if (ms) await app!.advance(ms);
    if (t - shownAt >= 480) { shownAt = t; nests?.expect(app!.bandada.coming(), app!.now); nests?.wind(app!.field.windMs(), app!.now); http!.tick(); }
    if (on) timer = setTimeout(run, Math.max(0, 100 - (Date.now() - t)));
  };
  const run = () => { loop().catch((e) => { if (!on) return; console.error("The simulation stopped:", e); process.exitCode = 1; void stop(); }); };
  const stop = async (): Promise<void> => { if (!on) return; on = false; clearTimeout(timer); await http!.close(); app!.close(); closed = true; store.close(); };
  if (s.auto !== false) run();
  const at = http.server.address(), out = http.outside.address();
  return { app, http, store, port: typeof at === "object" && at ? at.port : s.port, ...(typeof out === "object" && out ? { remotePort: out.port } : {}), stop };
}
