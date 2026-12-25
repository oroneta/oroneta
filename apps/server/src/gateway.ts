/**
 * Real Centinelas instead of the simulator. Each one opens a WebSocket to /api/centinela with `Authorization: Bearer <its token>`.
 *
 * Tower -> server, JSON, one object per message:
 *   {t:"rx", type, hex, hops, snr, layer, ms, at, auth, from?}   a message from the radio (at: Unix ms; from: short id of the drone whose own radio said it, absent if it was a Centinela or it is not known; auth: ARIS authenticated it; ms and snr only if the module knows them)
 *   {t:"done", tag, ok}                                   result of a reliable tx
 *   {t:"health", dutyPct, windMs?}                        every 10 s
 * Server -> tower:
 *   {t:"tx", to, type, hex, layer, reliable, tag}         to: short id, 0 = everyone
 *   {t:"standing", list}                                  patrols to keep going without the server. noFly: only with drones whose State says this version.
 *                                                         Each of the crew has its route (parts) and its reserved way home (wayId, home), in hexadecimal
 */
import { createHash, timingSafeEqual } from "node:crypto";
import type { RadioStats, Vessel } from "@oroneta/contract";
import { TYPE, fromHex, toHex } from "@oroneta/trino";
import type { WebSocket } from "ws";
import { z } from "zod";
import type { Field, FieldEvents, Standing, Tx } from "./field.ts";
import { Tally } from "./radio.ts";

const Up = z.discriminatedUnion("t", [
  z.object({ t: z.literal("rx"), type: z.number().int().min(0).max(65535), hex: z.string().max(500).regex(/^([0-9a-f]{2})*$/i), hops: z.number().int().min(0).max(15), snr: z.number().optional(), layer: z.enum(["bandada", "troncal"]), ms: z.number().min(0).optional(), at: z.number(), auth: z.boolean(), from: z.number().int().min(1).max(65534).optional() }),
  z.object({ t: z.literal("done"), tag: z.string().max(47), ok: z.boolean() }),
  z.object({ t: z.literal("health"), dutyPct: z.number().min(0).max(100), windMs: z.number().min(0).max(80).optional() }),
]);
const digest = (s: string) => createHash("sha256").update(s).digest();
const OURS = new Set<number>(Object.values(TYPE));

export class Gateway implements Field {
  readonly kind = "gateway" as const;
  events: FieldEvents = { uplink() {}, txDone() {}, sentinel() {}, hops() {} };
  private readonly tokens: Map<string, Buffer>;
  private readonly open = new Map<string, WebSocket>();
  private readonly wind = new Map<string, number>();
  private readonly tally = new Tally();
  private list: Standing[] = [];
  /** tokens: Centinela id -> token, from the environment. */
  constructor(tokens: Record<string, string>) { this.tokens = new Map(Object.entries(tokens).map(([id, t]) => [id, digest(t)])); }

  /** Which Centinela owns this token, or null. */
  who(token: string): string | null { const d = digest(token); let id: string | null = null; for (const [k, t] of this.tokens) if (timingSafeEqual(t, d)) id = k; return id; }
  attach(id: string, ws: WebSocket): void {
    this.open.get(id)?.close(4000, "Another connection of this Centinela took over");
    this.open.set(id, ws);
    this.events.sentinel(id, { online: true, internet: true });
    ws.send(JSON.stringify(this.standingMessage()));
    ws.on("message", (raw) => {
      let m;
      try { m = Up.safeParse(JSON.parse(String(raw))); } catch { return; }
      if (!m.success) return;
      const u = m.data;
      if (u.t === "rx") {
        if (!u.auth || !OURS.has(u.type)) return;
        this.tally.hit(u.ms || undefined);
        this.events.uplink({ sentinel: id, type: u.type, bytes: fromHex(u.hex), hops: u.hops, snr: u.snr ?? 0, layer: u.layer, at: Math.min(u.at, Date.now()), latencyMs: u.ms ?? 0, ...(u.from === undefined ? {} : { from: u.from }) });
      } else if (u.t === "done") { if (!u.ok) this.tally.lost++; this.events.txDone(u.tag, u.ok); }
      else { this.events.sentinel(id, { dutyPct: u.dutyPct }); if (u.windMs !== undefined) this.wind.set(id, u.windMs); }
    });
    ws.on("close", () => { if (this.open.get(id) === ws) { this.open.delete(id); this.wind.delete(id); this.events.sentinel(id, { online: false, internet: false }); } });
  }
  tx(t: Tx): boolean {
    const ws = this.open.get(t.sentinel);
    if (ws?.readyState !== 1) return false;
    ws.send(JSON.stringify({ t: "tx", to: t.to, type: t.type, hex: toHex(t.bytes), layer: t.layer, reliable: t.reliable, tag: t.tag }));
    return true;
  }
  private standingMessage() { return { t: "standing", list: this.list.map((s) => ({ routeId: s.routeId, noFly: s.noFly, altM: s.altM, on: s.on, crew: s.crew.map((c) => ({ shortId: c.shortId, radioRouteId: c.radioRouteId, parts: c.parts.map(toHex), wayId: c.wayId, home: c.home.map(toHex) })) })) }; }
  standing(list: Standing[]): void { this.list = list; for (const ws of this.open.values()) ws.send(JSON.stringify(this.standingMessage())); }
  radio(): RadioStats { return { engine: "aris", delivered: this.tally.delivered, lost: this.tally.lost, p50Ms: this.tally.percentile(0.5), p95Ms: this.tally.percentile(0.95), airtimePct: { bandada: 0, troncal: 0 } }; }
  /** AIS is not connected yet. */
  vessels(): Vessel[] { return []; }
  windMs(): number { return Math.max(0, ...this.wind.values()); }
}
