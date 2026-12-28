/** The engine of the server, driven by the page: the same paths as its REST interface, a clock that can stop, run or crawl, and the scenarios. */
import type { DroneModel, Live, OrderRequest, Route, SessionInfo, SimEvent, StepRequest } from "@oroneta/contract";
import { ArisRadio, crowd, Engine, STEP_MS, type Lines, type SiteFile } from "@oroneta/server/engine";
import { PEOPLE, STAFF, VISITOR } from "./visitor";

export type Place = "port" | "crowd";
export type FromEngine =
  | { t: "live"; m: Live } | { t: "answer"; id: number; data?: unknown; error?: string; status?: number; fits?: StepRequest["size"] }
  | { t: "opening"; done: number } | { t: "ready"; place: Place } | { t: "failed"; error: string };
export type ToEngine = { t: "open"; place: Place; seed: number } | { t: "speed"; speed: number } | { t: "call"; id: number; method: string; path: string; body?: unknown };

/** The port is shown when the first patrols are already out. */
const HEAD_START_MS = 150_000;
const TICK_MS = 480;

export class Host {
  engine: Engine | null = null;
  private speed = 1; private owed = 0; private last = 0; private shown = 0;
  private busy: Promise<void> = Promise.resolve();
  private opening = 0;
  constructor(private readonly files: { site: SiteFile; models: DroneModel[] }, private readonly lines: () => Lines, private readonly tell: (m: FromEngine) => void) {}
  /** With the names of the people, as the server sends them. */
  private say(m: FromEngine) { this.tell(m.t === "live" && m.m.t === "snapshot" ? { t: "live", m: { t: "snapshot", data: { ...m.m.data, staff: STAFF } } } : m); }

  async open(place: Place, seed: number, headStart = HEAD_START_MS): Promise<void> {
    const turn = ++this.opening;
    // One clock step may still be on its way to the radio.
    await this.busy;
    if (turn !== this.opening) return;
    this.engine?.close();
    this.engine = null;
    let quiet = true;
    const site = place === "crowd" ? crowd(this.files.site, 60) : this.files.site;
    const e = await Engine.create({ site, models: this.files.models, radio: new ArisRadio(seed, this.lines()), seed, now: Date.now() - headStart, speed: 1, user: VISITOR.email, push: (m) => { if (!quiet) this.say({ t: "live", m }); } });
    for (let t = 0; t < headStart; t += 5000) { await e.advance(5000); if (turn !== this.opening) return e.close(); this.say({ t: "opening", done: Math.round((100 * (t + 5000)) / headStart) }); }
    quiet = false;
    this.engine = e;
    this.owed = 0; this.last = performance.now();
    this.say({ t: "live", m: { t: "snapshot", data: e.snapshot() } });
    this.say({ t: "ready", place });
  }
  setSpeed(speed: number) {
    // Going slow, the next step starts now instead of after a step's worth of waiting.
    if (speed < 1 && speed > 0 && speed !== this.speed) this.owed = STEP_MS;
    this.speed = speed;
  }
  /** Called often. Works out the steps whose time has come. */
  pump(now: number): Promise<void> {
    const e = this.engine;
    if (!e) return Promise.resolve();
    return (this.busy = (async () => {
      this.owed = Math.min(this.owed + (now - this.last) * this.speed, Math.max(STEP_MS, 1500 * this.speed));
      this.last = now;
      const ms = Math.floor(this.owed / STEP_MS) * STEP_MS;
      if (ms && this.speed) { this.owed -= ms; await e.advance(ms); }
      if ((ms && this.speed < 1) || now - this.shown >= TICK_MS) { this.shown = now; e.tick(); }
    })());
  }

  call(m: Extract<ToEngine, { t: "call" }>): void {
    try { this.say({ t: "answer", id: m.id, data: this.route(m.method, m.path, m.body) }); }
    catch (x) { const { status, fits } = x as { status?: number; fits?: StepRequest["size"] }; this.say({ t: "answer", id: m.id, error: status ? (x as Error).message : "That did not work. Try again.", status: status ?? 500, ...(fits && { fits }) }); if (!status) console.error(x); }
  }
  private route(method: string, path: string, body: unknown): unknown {
    const e = this.engine;
    if (!e) throw Object.assign(new Error("The port is still opening."), { status: 503 });
    const key = `${method} ${path}`, page = /^\/log\?after=(\d+)&limit=(\d+)$/.exec(path), incident = /^POST \/incidents\/([\w-]+)\/(decision|verify|close|reopen)$/.exec(key), route = /^DELETE \/routes\/([\w-]+)$/.exec(key);
    if (key === "GET /snapshot") return e.snapshot();
    if (method === "GET" && page) return e.log(Number(page[1]), Number(page[2]));
    if (key === "GET /log/verify") return e.verifyLog();
    if (key === "GET /session") return { user: VISITOR, expires: e.app.now + 12 * 3_600_000, leftMs: 12 * 3_600_000, remote: false, secondFactor: false, recoveryLeft: 0 } satisfies SessionInfo;
    if (key === "GET /users") return PEOPLE;
    if (key === "POST /rehearse") return e.rehearse(body as OrderRequest);
    if (key === "POST /orders") return e.order(body as OrderRequest);
    if (key === "POST /routes") return e.addRoute(body as Omit<Route, "id">);
    if (route) return e.removeRoute(route[1]!);
    if (incident) { const d = body as { state: "confirmed" | "dismissed"; note?: string }; return incident[2] === "reopen" ? e.reopen(incident[1]!) : incident[2] === "close" ? e.closeIncident(incident[1]!, d.note ?? "") : incident[2] === "verify" ? e.verify(incident[1]!) : e.decide(incident[1]!, d.state, d.note); }
    const hand = /^\/drones\/([^/]+)\/(steps|step|take|give-back)(?:\?size=(\d+))?$/.exec(path);
    if (hand) { const id = decodeURIComponent(hand[1]!); return hand[2] === "steps" ? e.steps(id, Number(hand[3] ?? 10) as StepRequest["size"], 45) : hand[2] === "step" ? e.step(id, body as StepRequest) : hand[2] === "take" ? e.take(id) : e.giveBack(id); }
    if (key === "POST /sim") return e.trigger((body as { event: SimEvent }).event, true);
    throw Object.assign(new Error("There is nothing at this address."), { status: 404 });
  }
}
