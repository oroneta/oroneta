/**
 * Real Nests: spec/NEST.md. Each landing place opens a WebSocket to /api/nest with `Authorization: Bearer <its token>`. Its name is the nest, and the number of the place if there are several: "NI-01", "NI-06/2".
 * They charge without the server. Here it only hears how they are, and tells them who is coming and who leaves. Nothing that it sends can start a charge.
 */
import { createHash, timingSafeEqual } from "node:crypto";
import type { NestPlace, ShellState } from "@oroneta/contract";
import type { WebSocket } from "ws";
import { z } from "zod";
import { LEAVE_S, type Shells } from "./shells.ts";

const Up = z.object({
  t: z.literal("nest"), state: z.enum(["empty", "check", "charge", "full", "wait", "fault"]), reason: z.number().int().min(0).max(255),
  model: z.enum(["QN020", "QN035", "QN060", "QN100", "QN210"]).optional(), drone: z.number().int().min(1).max(65534).optional(),
  shell: z.enum(["closed", "opening", "open", "closing", "stuck"]).optional(),
  volts: z.number().min(0).max(60).optional(), amps: z.number().min(0).max(30).optional(), contactMohm: z.number().min(0).max(100_000).optional(), stripC: z.number().min(-60).max(200).optional(), boardC: z.number().min(-60).max(200).optional(),
});
/** Ready to show. The numbers are in spec/NEST.md. */
const WHY: Record<number, string> = {
  1: "The drone does not answer by radio", 2: "The drone stands too much to one side: it has to land again", 3: "There is salt water or dirt on the deck", 4: "Clean its contacts. It charges slowly", 5: "It is too hot, and waits to cool",
  6: "The battery of the drone does not accept charge", 7: "This nest is not for that model", 8: "On hold", 9: "The drone is turned round, or its feet are shorted",
  20: "A strip switch is broken", 21: "The main switch is broken", 22: "The safety watchdog is broken", 23: "The charger does not answer", 24: "The landing light is broken. It goes on charging", 25: "A supply is out of its limits", 26: "The current jumped three times", 27: "The strip switch board does not answer",
};
/** It speaks every 10 s. */
const SILENT_MS = 35_000;
/** The nest keeps its landing light on for this long after each message. It goes again while the drone is on its way. */
const EXPECT_S = 60, AGAIN_MS = 20_000;
/** It forgets the wind after 3 minutes. */
const WIND_AGAIN_MS = 60_000, WIND_MOST_MS = 20;
/** A drone rests on its deck and the shell is still open, much longer than the 30 s that it waits. */
const OPEN_LONG_MS = 180_000;
const STUCK = "The shell does not move. Somebody has to look at it", OPEN = "The shell stays open: the drone does not know that it stands in the middle, or something is in the way";

interface Box { nest: string; bay: number; token: Buffer; ws?: WebSocket; at: number; said?: z.infer<typeof Up>; toldAt: number; windAt: number; windy: boolean; /** Since when a drone rests there under an open shell. */ openAt: number }
const digest = (s: string) => createHash("sha256").update(s).digest();

export class Nests {
  private readonly boxes = new Map<string, Box>();
  private readonly log: (actor: string, action: string, detail: Record<string, unknown>) => void;
  /** tokens: place -> token. bays: how many places each nest of the site has. */
  constructor(tokens: Record<string, string>, bays: Map<string, number>, log: Nests["log"]) {
    this.log = log;
    for (const [id, token] of Object.entries(tokens)) {
      const [nest = "", place = "1"] = id.split("/"), bay = Number(place) - 1, all = bays.get(nest);
      if (all === undefined || !Number.isInteger(bay) || bay < 0 || bay >= all) throw new Error(`There is no landing place ${id} in this site`);
      if (this.boxes.has(`${nest}/${bay}`)) throw new Error(`The landing place ${id} has two tokens`);
      this.boxes.set(`${nest}/${bay}`, { nest, bay, token: digest(token), at: 0, toldAt: 0, windAt: 0, windy: false, openAt: 0 });
    }
  }
  /** Which landing place owns this token, or null. */
  who(token: string): string | null { const d = digest(token); let id: string | null = null; for (const [k, b] of this.boxes) if (timingSafeEqual(b.token, d)) id = k; return id; }
  attach(id: string, ws: WebSocket, now: () => number): void {
    const b = this.boxes.get(id)!;
    b.ws?.close(4000, "Another connection of this nest took over");
    b.ws = ws; b.toldAt = b.windAt = b.openAt = 0;
    ws.on("message", (raw) => {
      let m;
      try { m = Up.safeParse(JSON.parse(String(raw))); } catch { return; }
      if (!m.success || b.ws !== ws) return;
      const before = b.said?.reason ?? 0, stuck = b.said?.shell === "stuck";
      b.openAt = m.data.shell === "open" && (m.data.state === "charge" || m.data.state === "full") ? b.openAt || now() : 0;
      b.said = m.data; b.at = now();
      if (m.data.reason !== before) this.log(b.nest, m.data.reason ? "Nest needs attention" : "Nest is well again", { place: b.bay + 1, ...(m.data.reason ? { why: why(m.data.reason) } : {}) });
      if (stuck !== (m.data.shell === "stuck")) this.log(b.nest, stuck ? "The shell moves again" : "Nest needs attention", { place: b.bay + 1, ...(stuck ? {} : { why: STUCK }) });
    });
    ws.on("close", () => { if (b.ws === ws) { delete b.ws; delete b.said; this.log(b.nest, "Nest disconnected", { place: b.bay + 1 }); } });
  }
  /** At every look of the server: tells each place who is on its way. */
  expect(coming: { nest: string; bay: number; shortId: number }[], now: number): void {
    for (const c of coming) {
      const b = this.boxes.get(`${c.nest}/${c.bay}`);
      if (b?.ws?.readyState !== 1 || now - b.toldAt < AGAIN_MS) continue;
      b.toldAt = now; b.ws.send(JSON.stringify({ t: "expect", drone: c.shortId, s: EXPECT_S }));
    }
  }
  /** For the shells: over 20 m/s they do not begin to move. Said at once when it changes. */
  wind(ms: number, now: number): void {
    for (const b of this.boxes.values()) {
      if (b.ws?.readyState !== 1 || !b.said?.shell || (now - b.windAt < WIND_AGAIN_MS && b.windy === ms > WIND_MOST_MS)) continue;
      b.windAt = now; b.windy = ms > WIND_MOST_MS; b.ws.send(JSON.stringify({ t: "wind", ms: Math.ceil(ms) }));
    }
  }
  private heard(b: Box, now: number): Box["said"] { return b.ws && now - b.at < SILENT_MS ? b.said : undefined; }
  /** Undefined while it says nothing about a shell. If the site says that the nest is on a post, bandada.ts takes that as "nobody knows", and nobody takes off. */
  readonly shells: Shells = {
    of: (nest, bay, now): ShellState | undefined => { const b = this.boxes.get(`${nest}/${bay}`); return b && this.heard(b, now)?.shell; },
    leave: (nest, bay, shortId) => { const b = this.boxes.get(`${nest}/${bay}`); if (b?.ws?.readyState === 1) b.ws.send(JSON.stringify({ t: "leave", drone: shortId, s: LEAVE_S })); },
  };
  /** Its places that have a controller, in order. Undefined: none has, and only the drones know how it goes. */
  of(nest: string, now: number): NestPlace[] | undefined {
    const mine = [...this.boxes.values()].filter((b) => b.nest === nest).sort((a, b) => a.bay - b.bay);
    return mine.length ? mine.map((b) => {
      const s = this.heard(b, now), shut = s?.shell === "stuck" ? STUCK : b.openAt && now - b.openAt > OPEN_LONG_MS ? OPEN : undefined;
      return { bay: b.bay, online: Boolean(s), charging: s?.state === "charge", fault: s?.state === "fault" || s?.shell === "stuck", ...(shut || s?.reason ? { why: [s?.reason ? why(s.reason) : "", shut ?? ""].filter(Boolean).join(". ") } : {}), ...(s?.drone ? { shortId: s.drone } : {}), ...(s?.amps === undefined ? {} : { amps: s.amps }) };
    }) : undefined;
  }
}
const why = (n: number) => WHY[n] ?? `Unknown reason ${n}`;
