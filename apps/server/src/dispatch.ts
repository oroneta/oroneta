/** Orders on their way: which tower sends them, retries, answers and expiry. An order is never "done" because we sent it, only because the drone says so. */
import type { Order, OrderStatus, Sentinel } from "@oroneta/contract";
import { RESULT, TYPE, encodeOrder, encodeRoute, fromHex, toHex, type OrderBody, type Reply, type RoutePoint } from "@oroneta/trino";
import type { Lease } from "./corridors.ts";
import type { Field } from "./field.ts";

const RETRY_MS = 9000, COPY_MS = 1300;
export const RESULT_TEXT: Record<number, string> = {
  [RESULT.accepted]: "Accepted", [RESULT.done]: "Done", [RESULT.expired]: "It arrived too late", [RESULT.repeated]: "Already received", [RESULT.outOfBounds]: "Outside its limits",
  [RESULT.lowBattery]: "Not enough battery to do it and come back", [RESULT.unsupported]: "This drone cannot do it now", [RESULT.noTime]: "Its clock is wrong. It only obeys hold and return", [RESULT.malformed]: "The message was damaged", [RESULT.noRoute]: "The route did not arrive complete",
};
interface Leg { drone: string; shortId: number; radios: number; trinoId: number; body: OrderBody; parts: { bytes: Uint8Array; ok: boolean; sentAt: number }[]; status: Exclude<OrderStatus, "partial">; firstAt: number; lastTry: number; tries: number; broadcast: boolean; closed: boolean; lease: Lease | undefined;
  /** It must stop first: the order that says so, and until it has been seen still nothing else goes out. */ stop: { id: number; sentAt: number } | null; /** Said by the backbone for others to repeat. */ far: boolean }
interface Open { order: Order; legs: Leg[]; copies: number; nextCopy: number }

export interface DispatchHooks {
  towersFor(drone: string): Sentinel[];
  /** Only a drone that repeats orders reaches it. */
  shadowed(drone: string): boolean;
  changed(o: Order): void;
  /** It obeys the order with this number: what it said before that is old. */
  obeyed(drone: string, id: number): void;
  result(o: Order, drone: string, result: number, lease?: Lease): void;
}
/** An order with what is needed to go on with it after the server restarts. */
export interface SavedOrder { id: string; order: Order; legs: (Omit<Leg, "lease" | "parts" | "lastTry"> & { parts: { hex: string; ok: boolean }[]; leaseIds: number[] })[]; copies: number }
export interface Target { drone: string; shortId: number; radios: number; body: OrderBody; route?: { id: number; points: RoutePoint[] }; lease?: Lease;
  /** It is moving: it has to stop before it gets this order. */ stop?: boolean }

const partsOf = (r: Target["route"]): Leg["parts"] => (r ? encodeRoute(r.id, r.points).map((bytes) => ({ bytes, ok: false, sentAt: -Infinity })) : []);

export class Dispatch {
  readonly orders: Order[] = [];
  private open: Open[] = [];
  private readonly byTrino = new Map<string, { o: Open; leg: Leg }>();
  private nextId: number;
  private readonly field: Field; private readonly hooks: DispatchHooks;
  constructor(field: Field, hooks: DispatchHooks, now: number) { this.field = field; this.hooks = hooks; this.nextId = Math.floor(now / 1000) >>> 0; }

  /** Ids only grow: they start at the current time in seconds, so a restart never repeats one that a drone remembers. */
  issue(base: Omit<Order, "id" | "status" | "replies">, targets: Target[], now: number): Order {
    const all = "all" in base.to, id = ++this.nextId;
    const order: Order = { ...base, id: `O-${id}`, status: "queued", replies: [] };
    const o: Open = { order, legs: [], copies: all ? 3 : 0, nextCopy: now };
    for (const t of targets) {
      for (const p of this.open) for (const l of p.legs) if (l.drone === t.drone && !l.closed && t.body.op !== "SIGNAL" && t.body.op !== "LOOK") { l.closed = true; if (l.status === "accepted") l.status = "done"; else if (l.status !== "done") { l.status = "rejected"; this.note(p.order, l, "Replaced by a newer order", now, 0); } this.refresh(p); }
      const leg: Leg = { drone: t.drone, shortId: t.shortId, radios: t.radios, trinoId: all ? id : targets.length === 1 ? id : ++this.nextId, body: t.body, parts: partsOf(t.route), status: "queued", firstAt: 0, lastTry: -Infinity, tries: 0, broadcast: all, closed: false, lease: t.lease, stop: t.stop ? { id: ++this.nextId, sentAt: -Infinity } : null, far: false };
      o.legs.push(leg);
      this.name(o, leg);
    }
    this.orders.push(order);
    if (this.orders.length > 120) this.orders.shift();
    this.open.push(o);
    this.pump(o, now);
    return order;
  }

  /** Notes under which id the answers come. */
  private name(o: Open, leg: Leg): void { this.byTrino.set(`${leg.trinoId}/${leg.shortId}`, { o, leg }); leg.lease?.ids.push(leg.trinoId); }
  /** Orders that wait for their drone to stop, with the id of the order to stop. */
  waiting(): { drone: string; stopId: number; order: Order; body: OrderBody }[] { return this.open.flatMap((o) => o.legs.filter((l) => l.stop && !l.closed).map((l) => ({ drone: l.drone, stopId: l.stop!.id, order: o.order, body: l.body }))); }
  /** It has stopped: the order goes out now, with its lines reserved. */
  release(drone: string, lease: Lease, now: number, body: OrderBody, route?: Target["route"]): void {
    for (const o of this.open) for (const l of o.legs) if (l.drone === drone && l.stop && !l.closed) { l.stop = null; l.lease = lease; l.body = body; l.parts = partsOf(route); lease.ids.push(l.trinoId); this.pump(o, now); }
  }
  refuse(drone: string, why: string, now: number): void {
    for (const o of this.open) for (const l of o.legs) if (l.drone === drone && l.stop && !l.closed) { l.closed = true; l.status = "rejected"; this.note(o.order, l, `Not sent: ${why}`, now, 0); this.refresh(o); this.hooks.result(o.order, drone, RESULT.unsupported); }
  }

  save(order: Order): SavedOrder {
    const o = this.open.find((x) => x.order === order);
    return { id: order.id, order, copies: o?.copies ?? 0, legs: (o?.legs ?? []).map(({ lease, parts, lastTry: _, ...l }) => ({ ...l, stop: l.stop && { ...l.stop, sentAt: 0 }, parts: parts.map((p) => ({ hex: toHex(p.bytes), ok: p.ok })), leaseIds: [...(lease?.ids ?? [])] })) };
  }
  /** Goes on where the last server stopped: what was on its way is sent again, and what was accepted waits for its end. */
  restore(list: SavedOrder[], leaseOf: (drone: string, ids: number[]) => Lease | undefined): void {
    for (const s of list) {
      this.orders.push(s.order);
      for (const l of s.legs) this.nextId = Math.max(this.nextId, l.trinoId, l.stop?.id ?? 0);
      if (s.legs.every((l) => l.closed)) continue;
      const o: Open = { order: s.order, copies: s.copies, nextCopy: 0, legs: s.legs.map(({ parts, leaseIds, ...l }) => ({ ...l, lastTry: -Infinity, parts: parts.map((p) => ({ bytes: fromHex(p.hex), ok: p.ok, sentAt: -Infinity })), lease: leaseOf(l.drone, leaseIds) })) };
      this.open.push(o);
      for (const l of o.legs) if (!l.closed) this.byTrino.set(`${l.trinoId}/${l.shortId}`, { o, leg: l });
    }
  }
  /** It is in its nest and has been there for a while: whatever it had accepted is over. */
  landed(drone: string, now: number): void {
    for (const o of this.open) for (const l of o.legs) if (l.drone === drone && !l.closed && l.status === "accepted" && now - Math.max(l.firstAt, o.order.at) > 60_000) {
      l.closed = true; l.status = "done"; this.note(o.order, l, "It is back in its nest", now, 0); this.refresh(o);
    }
  }

  tick(now: number): void {
    for (const o of this.open) this.pump(o, now);
    this.open = this.open.filter((o) => {
      const live = o.legs.some((l) => !l.closed) && now - o.order.at < 2 * 3600_000;
      if (!live) for (const l of o.legs) this.byTrino.delete(`${l.trinoId}/${l.shortId}`);
      return live;
    });
  }
  private pump(o: Open, now: number): void {
    const issuedAt = Math.floor(o.order.at / 1000), ttlS = o.order.ttlS ?? 60, late = now > o.order.at + ttlS * 1000;
    if (o.copies > 0 && now >= o.nextCopy && !late) {
      const bytes = encodeOrder({ ...o.legs[0]!.body, id: o.legs[0]!.trinoId, issuedAt, ttlS, dest: "all", target: 0 });
      let sent = 0;
      const towers = new Map(o.legs.flatMap((l) => this.hooks.towersFor(l.drone)).map((s) => [s.id, s]));
      for (const s of towers.values()) if (this.field.tx({ sentinel: s.id, to: 0, type: TYPE.order, bytes, layer: "bandada", reliable: false, tag: "all" })) sent++;
      /* Once more by the backbone: a Centinela without the site network and the drones that repeat say it again nearby. */
      const far = [...towers.values()][0];
      if (far) this.field.tx({ sentinel: far.id, to: 0, type: TYPE.order, bytes, layer: "troncal", reliable: false, tag: "all" });
      if (sent) { o.copies--; o.nextCopy = now + COPY_MS; for (const l of o.legs) this.mark(l, now); }
    }
    for (const l of o.legs) {
      if (l.closed || l.status === "accepted") continue;
      if (late) { l.status = "expired"; l.closed = true; this.note(o.order, l, "No answer before it expired", now, 0); this.hooks.result(o.order, l.drone, RESULT.expired, l.lease); continue; }
      if (l.stop) {
        if (now - l.stop.sentAt > RETRY_MS && (l.far ? (l.stop.id = ++this.nextId) : 1) && this.send(l, TYPE.order, encodeOrder({ op: "HOLD", id: l.stop.id, issuedAt, ttlS, dest: "one", target: l.shortId }), `${l.trinoId}/${l.shortId}:s`)) { l.stop.sentAt = now; this.mark(l, now); }
        continue;
      }
      if (l.broadcast) {
        /* Whoever has not answered the broadcast gets the order alone. */
        if (o.copies === 0 && now - l.firstAt > 9000 && l.firstAt) { this.byTrino.delete(`${l.trinoId}/${l.shortId}`); l.trinoId = ++this.nextId; l.broadcast = false; l.lastTry = -Infinity; this.name(o, l); } else continue;
      }
      const missing = l.parts.findIndex((p) => !p.ok);
      if (missing >= 0) { const p = l.parts[missing]!; if (now - p.sentAt > RETRY_MS && this.send(l, TYPE.route, p.bytes, `${l.trinoId}/${l.shortId}:${missing}`)) { p.sentAt = now; this.mark(l, now); } continue; }
      if (now - l.lastTry <= RETRY_MS) continue;
      /* Whoever repeats says each number once, so another try needs another number. */
      if (l.far && this.byBackbone(l)) { this.byTrino.delete(`${l.trinoId}/${l.shortId}`); l.trinoId = ++this.nextId; this.name(o, l); }
      const bytes = encodeOrder({ ...l.body, id: l.trinoId, issuedAt, ttlS, dest: "one", target: l.shortId });
      if (this.send(l, TYPE.order, bytes, `${l.trinoId}/${l.shortId}:o`)) { l.lastTry = now; this.mark(l, now); }
    }
    this.refresh(o);
  }
  private mark(l: Leg, now: number): void { l.firstAt ||= now; if (l.status === "queued") l.status = "sent"; }
  /**
   * First the tower that heard the drone last, then others. Every third attempt goes by the backbone: straight to a drone that has that radio;
   * for the rest, to whoever is near and can say it again on the flock layer. A drone that is only heard through a relay is called that way from the start.
   */
  private byBackbone(l: Leg): boolean { return l.tries % 3 === 2 || (this.hooks.shadowed(l.drone) && l.tries % 3 === 0); }
  private send(l: Leg, type: number, bytes: Uint8Array, tag: string): boolean {
    const towers = this.hooks.towersFor(l.drone);
    if (!towers.length) return false;
    const tower = towers[l.tries % Math.min(3, towers.length)]!, far = this.byBackbone(l);
    if (far && l.radios < 2 && type === TYPE.order) { l.tries++; l.far = true; return this.field.tx({ sentinel: tower.id, to: 0, type, bytes, layer: "troncal", reliable: false, tag }); }
    return this.field.tx({ sentinel: tower.id, to: l.shortId, type, bytes, layer: far && l.radios === 2 ? "troncal" : "bandada", reliable: true, tag });
  }
  txDone(tag: string, ok: boolean, now: number): void {
    const [key, what] = tag.split(":"), hit = this.byTrino.get(key ?? "");
    if (!hit || hit.leg.closed) return;
    const { leg, o } = hit;
    if (!ok) { leg.tries++; if (what === "s") { if (leg.stop) leg.stop.sentAt = now - RETRY_MS + 1500; } else if (what === "o") leg.lastTry = now - RETRY_MS + 1500; else { const p = leg.parts[Number(what)]; if (p) p.sentAt = now - RETRY_MS + 1500; } }
    else if (what !== "o" && what !== "s") { const p = leg.parts[Number(what)]; if (p) { p.ok = true; this.pump(o, now); } }
  }
  reply(r: Reply, hops: number, now: number): void {
    const hit = this.byTrino.get(`${r.orderId}/${r.shortId}`);
    if (!hit) return;
    const { o, leg } = hit;
    if (leg.closed) return;
    /* "Repeated" carries what it answered the first time: that answer got lost on the way. */
    const result = r.result === RESULT.repeated ? r.data : r.result;
    if (result === RESULT.accepted && leg.status === "accepted") return;
    /* No clock, or a slow one: it has not used up the number, so the same order goes again until it expires. The first time, somebody has to know. */
    if (result === RESULT.noTime && now < o.order.at + (o.order.ttlS ?? 60) * 1000) {
      if (!o.order.replies.some((x) => x.drone === leg.drone && x.result === RESULT_TEXT[result])) { this.note(o.order, leg, RESULT_TEXT[result]!, now, hops); this.refresh(o); }
      return;
    }
    if (result === RESULT.noRoute && leg.tries < 6) {
      this.byTrino.delete(`${leg.trinoId}/${leg.shortId}`);
      leg.trinoId = ++this.nextId; leg.tries++; leg.lastTry = -Infinity;
      for (const p of leg.parts) { p.ok = false; p.sentAt = -Infinity; }
      this.name(o, leg);
      return;
    }
    leg.status = result === RESULT.accepted ? "accepted" : result === RESULT.done ? "done" : result === RESULT.expired ? "expired" : "rejected";
    if (result === RESULT.accepted) this.hooks.obeyed(leg.drone, leg.trinoId);
    leg.closed = leg.status !== "accepted" || leg.body.op === "HOLD" || leg.body.op === "LOOK" || leg.body.op === "SIGNAL";
    if (leg.closed && leg.status === "accepted") leg.status = "done";
    this.note(o.order, leg, RESULT_TEXT[result] ?? "Unknown answer", now, hops);
    this.refresh(o);
    this.hooks.result(o.order, leg.drone, result, leg.lease);
  }
  private note(order: Order, l: Leg, result: string, now: number, hops: number): void { order.replies.push({ drone: l.drone, result, at: now, hops, latencyMs: l.firstAt ? Math.max(0, Math.round(now - l.firstAt)) : 0 }); this.dirty.add(order); }
  private readonly dirty = new Set<Order>();
  private refresh(o: Open): void {
    const s = o.legs.map((l) => l.status), every = (...x: OrderStatus[]) => s.every((v) => x.includes(v)), some = (...x: OrderStatus[]) => s.some((v) => x.includes(v));
    const status: OrderStatus = every("done") ? "done" : every("accepted", "done") ? "accepted" : some("accepted", "done") ? "partial" : every("expired") ? "expired" : every("rejected", "expired") ? "rejected" : some("sent") ? "sent" : "queued";
    if (status !== o.order.status || this.dirty.has(o.order)) { o.order.status = status; this.dirty.delete(o.order); this.hooks.changed(o.order); }
  }
}
