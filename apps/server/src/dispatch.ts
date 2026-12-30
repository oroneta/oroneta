/** Orders on their way: which tower sends them, retries, answers and expiry. An order is never "done" because we sent it, only because the drone says so. */
import type { Order, OrderStatus, Sentinel } from "@oroneta/contract";
import { RESULT, TYPE, encodeOrder, encodeRoute, fromHex, toHex, type OrderBody, type Reply, type RoutePoint } from "@oroneta/trino";
import type { Lease } from "./corridors.ts";
import type { Field, Tx } from "./field.ts";

/** Its state comes at least this often, also through a relay. */
const DOUBT_MS = 25_000;
const PARTS_AT_ONCE = 3;
/** ARIS tries for up to 8 s before it says that a message was lost. Without a receipt in this time, a drone with two radios gets it by the other one too. */
const OTHER_MS = 1500;
/** ARIS has four places in each module. */
const WAIT_MAX = 4, COPIES_MAX = 2;
const RETRY_MS = 9000, COPY_MS = 1300;
/** Without a receipt, an order can still arrive this long after it was sent. The second: said to everybody nearby, or by whoever repeats; that has no receipt. */
const LATE_MS = 30_000, LATE_SAID_MS = 3000;
export const RESULT_TEXT: Record<number, string> = {
  [RESULT.accepted]: "Accepted", [RESULT.done]: "Done", [RESULT.expired]: "It arrived too late", [RESULT.repeated]: "Already received", [RESULT.outOfBounds]: "Outside its limits",
  [RESULT.lowBattery]: "Not enough battery to do it and come back, or its cells are too hot", [RESULT.unsupported]: "This drone cannot do it now", [RESULT.noTime]: "Its clock is wrong. It only obeys hold and return", [RESULT.malformed]: "The message was damaged", [RESULT.noRoute]: "The route did not arrive complete",
};
interface Leg { drone: string; shortId: number; radios: number; trinoId: number; /** All the numbers that it has had, the last one too. */ ids: number[]; /** It refused a later copy. Perhaps because it already does what an earlier one said: its next state tells. */ doubt?: { r: Reply; hops: number; at: number } | undefined; body: OrderBody; /** What has to be on board before the order: the way home, and the route. */ /** It waits for the shell of its nest. */ shut?: boolean; parts: { type: number; bytes: Uint8Array; ok: boolean; sentAt: number; /** Times that it was lost. */ tries?: number; /** Copies without a receipt yet. */ out?: number; /** Both radios have it. */ both?: boolean }[]; status: Exclude<OrderStatus, "partial">; firstAt: number; lastTry: number; tries: number; both?: boolean; broadcast: boolean; closed: boolean; lease: Lease | undefined;
  /** It must stop first: the order that says so, and until it has been seen still nothing else goes out. */ stop: { id: number; sentAt: number } | null; /** Said by the backbone for others to repeat. */ far: boolean }
/** An order that moves a drone, on the air. `until`: it can still arrive, and be obeyed after a newer one. */
interface OnAir { id: number; /** Of the copies without a receipt yet: HOLD and RETURN go by both radios at once. */ tags: Set<string>; /** One of the copies arrived. */ got: boolean; from: number; until: number }
interface Open { order: Order; legs: Leg[]; copies: number; nextCopy: number }

export interface DispatchHooks {
  towersFor(drone: string): Sentinel[];
  /** Only a drone that repeats orders reaches it. */
  shadowed(drone: string): boolean;
  /** With two radios: orders begin by the backbone. */ farFirst(drone: string): boolean;
  /** It may take off now. If its nest has a shell, this asks for it: false until it is open. */ mayLeave(drone: string): boolean;
  changed(o: Order): void;
  /** It obeys the order with this number: what it said before that is old. */
  obeyed(drone: string, id: number): void;
  /** `beside`: done, but it came down on the safe place next to its nest. */
  result(o: Order, drone: string, result: number, lease?: Lease, beside?: boolean): void;
}
/** An order with what is needed to go on with it after the server restarts. */
export interface SavedOrder { id: string; order: Order; legs: (Omit<Leg, "lease" | "parts" | "lastTry"> & { parts: { type: number; hex: string; ok: boolean }[]; leaseIds: number[] })[]; copies: number }
export interface Target { drone: string; shortId: number; radios: number; body: OrderBody; route?: { id: number; points: RoutePoint[] }; /** The reserved way home, in its messages. */ home?: Uint8Array[]; lease?: Lease;
  /** It is moving: it has to stop before it gets this order. */ stop?: boolean }

/** The way home goes first: a drone that loses the radio in the middle still has the old one, whole. */
const partsOf = ({ home, route }: Pick<Target, "home" | "route">): Leg["parts"] => [...(home ?? []).map((bytes) => ({ type: TYPE.home as number, bytes })), ...(route ? encodeRoute(route.id, route.points) : []).map((bytes) => ({ type: TYPE.route as number, bytes }))].map((p) => ({ ...p, ok: false, sentAt: -Infinity }));

export class Dispatch {
  readonly orders: Order[] = [];
  private open: Open[] = [];
  private readonly byTrino = new Map<string, { o: Open; leg: Leg }>();
  private nextId: number;
  private readonly born: number;
  private readonly waits = new Map<string, { sentinel: string; tag: string; at: number; copy: boolean }>();
  private now = 0;
  private readonly onAir = new Map<string, OnAir[]>();
  private readonly field: Field; private readonly hooks: DispatchHooks;
  constructor(field: Field, hooks: DispatchHooks, now: number) { this.field = field; this.hooks = hooks; this.nextId = Math.floor(now / 1000) >>> 0; this.born = now; }

  /** Ids only grow: they start at the current time in seconds, so a restart never repeats one that a drone remembers. */
  issue(base: Omit<Order, "id" | "status" | "replies">, targets: Target[], now: number): Order {
    const all = "all" in base.to, id = ++this.nextId;
    const order: Order = { ...base, id: `O-${id}`, status: "queued", replies: [] };
    const o: Open = { order, legs: [], copies: all ? 3 : 0, nextCopy: now };
    for (const t of targets) {
      for (const p of this.open) for (const l of p.legs) if (l.drone === t.drone && !l.closed && t.body.op !== "SIGNAL" && t.body.op !== "LOOK") { l.closed = true; if (l.status === "accepted") l.status = "done"; else if (l.status !== "done") { l.status = "rejected"; this.note(p.order, l, "Replaced by a newer order", now, 0); } this.refresh(p); }
      const leg: Leg = { drone: t.drone, shortId: t.shortId, radios: t.radios, trinoId: all ? id : targets.length === 1 ? id : ++this.nextId, ids: [], body: t.body, parts: partsOf(t), status: "queued", firstAt: 0, lastTry: -Infinity, tries: 0, broadcast: all, closed: false, lease: t.lease, stop: t.stop ? { id: ++this.nextId, sentAt: -Infinity } : null, far: false };
      o.legs.push(leg);
      this.name(o, leg);
    }
    this.orders.push(order);
    if (this.orders.length > 120) this.orders.shift();
    this.open.push(o);
    this.pump(o, now);
    return order;
  }

  /** The last kind of flight that goes with an order number, for the last orders of each drone. */
  private readonly ops = new Map<number, OrderBody["op"]>();
  opOf(id: number | undefined): OrderBody["op"] | undefined { return id === undefined ? undefined : this.ops.get(id); }
  private sent(drone: string, body: OrderBody, id: number, tags: string[], receipt: boolean, now: number): void {
    this.ops.set(id, body.op);
    if (this.ops.size > 3000) this.ops.delete(this.ops.keys().next().value!);
    if (body.op === "LOOK" || body.op === "SIGNAL") return;
    const list = this.onAir.get(drone) ?? [];
    this.onAir.set(drone, [...list.filter((x) => x.until > now - 60_000 && x.id !== id), { id, tags: new Set(tags), got: false, from: list.find((x) => x.id === id)?.from ?? now, until: now + (receipt ? LATE_MS : LATE_SAID_MS) }]);
  }
  /**
   * Has every order sent to this drone arrived or been lost by then? `last` is the one that it says it follows. ARIS does not keep the order of the messages, and it tries again for seconds:
   * a drone that stopped can still get an older "return", or any order that was replaced before it answered. What it said before that is worth nothing.
   */
  settled(drone: string, at: number, last?: number): boolean {
    const list = this.onAir.get(drone) ?? [], since = Math.max(at, list.find((x) => x.id === last)?.from ?? 0);
    return list.every((x) => x.id === last || x.until < since);
  }

  /** Notes under which id the answers come. */
  private name(o: Open, leg: Leg): void { if (!leg.ids.includes(leg.trinoId)) leg.ids.push(leg.trinoId); this.byTrino.set(`${leg.trinoId}/${leg.shortId}`, { o, leg }); leg.lease?.ids.push(leg.trinoId); }
  /** Orders that wait for their drone to stop, with the id of the order to stop. */
  waiting(): { drone: string; stopId: number; order: Order; body: OrderBody }[] { return this.open.flatMap((o) => o.legs.filter((l) => l.stop && !l.closed).map((l) => ({ drone: l.drone, stopId: l.stop!.id, order: o.order, body: l.body }))); }
  /** It has stopped: the order goes out now, with its lines reserved. */
  release(drone: string, lease: Lease, now: number, t: Pick<Target, "body" | "route" | "home">): void {
    for (const o of this.open) for (const l of o.legs) if (l.drone === drone && l.stop && !l.closed) { l.stop = null; l.lease = lease; l.body = t.body; l.parts = partsOf(t); lease.ids.push(l.trinoId); this.pump(o, now); }
  }
  refuse(drone: string, why: string, now: number): void {
    for (const o of this.open) for (const l of o.legs) if (l.drone === drone && l.stop && !l.closed) { l.closed = true; l.status = "rejected"; this.note(o.order, l, `Not sent: ${why}`, now, 0); this.refresh(o); this.hooks.result(o.order, drone, RESULT.unsupported); }
  }

  save(order: Order): SavedOrder {
    const o = this.open.find((x) => x.order === order);
    return { id: order.id, order, copies: o?.copies ?? 0, legs: (o?.legs ?? []).map(({ lease, parts, lastTry: _, ...l }) => ({ ...l, stop: l.stop && { ...l.stop, sentAt: 0 }, parts: parts.map((p) => ({ type: p.type, hex: toHex(p.bytes), ok: p.ok })), leaseIds: [...(lease?.ids ?? [])] })) };
  }
  /** Goes on where the last server stopped: what was on its way is sent again, and what was accepted waits for its end. */
  restore(list: SavedOrder[], leaseOf: (drone: string, ids: number[]) => Lease | undefined): void {
    for (const s of list) {
      this.orders.push(s.order);
      for (const l of s.legs) this.nextId = Math.max(this.nextId, l.trinoId, l.stop?.id ?? 0);
      /* What the last server sent a moment ago can still arrive, and its receipts are lost. */
      for (const l of s.legs) if (l.firstAt && (!l.closed || this.born - s.order.at < 60_000)) this.sent(l.drone, l.body, l.trinoId, [], true, this.born);
      if (s.legs.every((l) => l.closed)) continue;
      const o: Open = { order: s.order, copies: s.copies, nextCopy: 0, legs: s.legs.map(({ parts, leaseIds, ...l }) => ({ ...l, ids: l.ids ?? [l.trinoId], lastTry: -Infinity, parts: parts.map((p) => ({ type: p.type ?? TYPE.route, bytes: fromHex(p.hex), ok: p.ok, sentAt: -Infinity })), lease: leaseOf(l.drone, leaseIds) })) };
      this.open.push(o);
      for (const l of o.legs) if (!l.closed) for (const id of l.ids) this.byTrino.set(`${id}/${l.shortId}`, { o, leg: l });
    }
  }
  /** It has not answered this order yet, and may still get it. */
  pending(order: string, drone: string): boolean { return this.open.some((o) => o.order.id === order && o.legs.some((l) => l.drone === drone && !l.closed && l.status !== "accepted")); }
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
      if (!live) for (const l of o.legs) for (const id of l.ids) this.byTrino.delete(`${id}/${l.shortId}`);
      return live;
    });
  }
  private pump(o: Open, now: number): void {
    this.now = now;
    const issuedAt = Math.floor(o.order.at / 1000), ttlS = o.order.ttlS ?? 60, late = now > o.order.at + ttlS * 1000;
    if (o.copies > 0 && now >= o.nextCopy && !late) {
      const bytes = encodeOrder({ ...o.legs[0]!.body, id: o.legs[0]!.trinoId, issuedAt, ttlS, dest: "all", target: 0 });
      let sent = 0;
      const towers = new Map(o.legs.flatMap((l) => this.hooks.towersFor(l.drone)).map((s) => [s.id, s]));
      for (const s of towers.values()) if (this.field.tx({ sentinel: s.id, to: 0, type: TYPE.order, bytes, layer: "bandada", reliable: false, tag: "all" })) sent++;
      if (sent) for (const l of o.legs) this.sent(l.drone, l.body, l.trinoId, ["all"], false, now);
      /* Once more by the backbone: a Centinela without the site network and the drones that repeat say it again nearby. */
      const far = [...towers.values()][0];
      if (far) this.field.tx({ sentinel: far.id, to: 0, type: TYPE.order, bytes, layer: "troncal", reliable: false, tag: "all" });
      if (sent) { o.copies--; o.nextCopy = now + COPY_MS; for (const l of o.legs) this.mark(l, now); }
    }
    for (const l of o.legs) {
      if (l.closed || l.status === "accepted") continue;
      if (l.doubt) { if (now - l.doubt.at > DOUBT_MS) this.reply(l.doubt.r, l.doubt.hops, now, true); continue; }
      if (late) { l.status = "expired"; l.closed = true; this.note(o.order, l, l.shut ? "The shell of its nest did not open in time" : "No answer before it expired", now, 0); this.hooks.result(o.order, l.drone, RESULT.expired, l.lease); continue; }
      if (l.stop) {
        /* What is still on the air goes first: if it arrived after the order to stop, the drone would leave again. */
        if (!this.settled(l.drone, now, l.stop.id)) continue;
        if (now - l.stop.sentAt <= RETRY_MS) continue;
        if (l.far) l.stop.id = ++this.nextId;
        const tag = `${l.trinoId}/${l.shortId}:s`, bytes = encodeOrder({ op: "HOLD", id: l.stop.id, issuedAt, ttlS, dest: "one", target: l.shortId });
        if (l.radios === 2) { const tags = this.twice(l, TYPE.order, bytes, tag); if (tags.length) { l.stop.sentAt = now; this.sent(l.drone, { op: "HOLD" }, l.stop.id, tags, true, now); this.mark(l, now); } continue; }
        const how = this.send(l, TYPE.order, bytes, tag);
        if (how) { l.stop.sentAt = now; this.sent(l.drone, { op: "HOLD" }, l.stop.id, [tag], how.receipt, now); this.mark(l, now); }
        continue;
      }
      if (l.broadcast) {
        /* Whoever has not answered the broadcast gets the order alone. */
        if (o.copies === 0 && now - l.firstAt > 9000 && l.firstAt) { l.trinoId = ++this.nextId; l.broadcast = false; l.lastTry = -Infinity; this.name(o, l); } else continue;
      }
      /* The shell of its nest opens while the parts of the order go. The order itself waits for it. */
      const shut = l.shut = (l.body.op === "GO" || l.body.op === "ORBIT" || l.body.op === "ROUTE") && !this.hooks.mayLeave(l.drone);
      /* The parts in order, a few at once: over the backbone each receipt takes a second, and one by one the order would leave after five of them. */
      if (l.parts.some((p) => !p.ok)) {
        for (const [n, p] of l.parts.entries()) {
          if (this.roomForCopy(l) && !p.ok && !p.both && now - p.sentAt > OTHER_MS && now - p.sentAt <= RETRY_MS && this.over(l, this.byBackbone(l, p.tries ?? 0) ? "bandada" : "troncal", p.type, p.bytes, `${l.trinoId}/${l.shortId}:${n}b`, p.tries)) { p.both = true; p.out = (p.out ?? 0) + 1; }
          if (l.parts.filter((x) => !x.ok && now - x.sentAt <= RETRY_MS).length >= PARTS_AT_ONCE) break;
          const tag = `${l.trinoId}/${l.shortId}:${n}`;
          if (!p.ok && now - p.sentAt > RETRY_MS && this.send(l, p.type, p.bytes, tag, l.radios === 2 ? (p.tries ?? 0) : l.tries)) { p.sentAt = now; p.out = 1; p.both = false; this.mark(l, now); }
        }
        if (l.parts.some((p) => !p.ok)) continue;
      }
      if (shut) continue;
      const air = !l.both && this.roomForCopy(l) && !l.far && now - l.lastTry > OTHER_MS && now - l.lastTry <= RETRY_MS ? this.onAir.get(l.drone)?.find((x) => x.id === l.trinoId && !x.got && x.tags.size) : undefined;
      if (air) {
        const tag = `${l.trinoId}/${l.shortId}:ob`;
        if (this.over(l, this.byBackbone(l) ? "bandada" : "troncal", TYPE.order, encodeOrder({ ...l.body, id: l.trinoId, issuedAt, ttlS, dest: "one", target: l.shortId }), tag)) { l.both = true; air.tags.add(tag); air.until = now + LATE_MS; }
      }
      if (now - l.lastTry <= RETRY_MS) continue;
      /* Whoever repeats says each number once, so another try needs another number. */
      if (l.far && this.byBackbone(l)) { l.trinoId = ++this.nextId; this.name(o, l); }
      const bytes = encodeOrder({ ...l.body, id: l.trinoId, issuedAt, ttlS, dest: "one", target: l.shortId });
      const tag = `${l.trinoId}/${l.shortId}:o`;
      if (this.urgent(l)) {
        const tags = this.twice(l, TYPE.order, bytes, tag);
        if (tags.length) { l.lastTry = now; l.both = true; this.sent(l.drone, l.body, l.trinoId, tags, true, now); this.mark(l, now); }
        continue;
      }
      const how = this.send(l, TYPE.order, bytes, tag);
      if (how) { l.lastTry = now; l.both = false; this.sent(l.drone, l.body, l.trinoId, [tag], how.receipt, now); this.mark(l, now); }
    }
    this.refresh(o);
  }
  private mark(l: Leg, now: number): void { l.firstAt ||= now; if (l.status === "queued") l.status = "sent"; }
  /**
   * First the tower that heard the drone last, then others. A drone with two radios is called by one and then by the other, beginning by the backbone if only that one hears it.
   * For the rest every third attempt goes by the backbone to whoever is near and can say it again on the flock layer. A drone that is only heard through a relay is called that way from the start.
   */
  private byBackbone(l: Leg, tries = l.tries): boolean { if (l.radios === 2) return (tries % 2 === 1) !== this.hooks.farFirst(l.drone); return l.tries % 3 === 2 || (this.hooks.shadowed(l.drone) && l.tries % 3 === 0); }
  /** A second copy only for a drone with two radios, and few in the whole site at the same time: with many drones the backbone is nearly full, and more copies would make everybody wait. */
  private roomForCopy(l: Leg): boolean { return l.radios === 2 && [...this.waits.values()].filter((x) => x.copy).length < COPIES_MAX; }
  /** To stop or to come home cannot wait at all: both radios at once, with the same number. The drone obeys the first copy. */
  private urgent(l: Leg): boolean { return l.radios === 2 && (l.body.op === "HOLD" || l.body.op === "RETURN"); }
  private twice(l: Leg, type: number, bytes: Uint8Array, tag: string): string[] { return [this.over(l, "bandada", type, bytes, tag) && tag, this.over(l, "troncal", type, bytes, `${tag}b`) && `${tag}b`].filter((x) => x !== false); }
  /** To a drone with two radios, by this one. */
  private over(l: Leg, layer: Tx["layer"], type: number, bytes: Uint8Array, tag: string, tries = l.tries): boolean {
    const towers = this.hooks.towersFor(l.drone), first = tries % Math.max(1, Math.min(3, towers.length));
    return [...towers.slice(first), ...towers.slice(0, first)].some((t) => this.put({ sentinel: t.id, to: l.shortId, layer, reliable: true, type, bytes, tag }));
  }
  /**
   * An order that is already out of date, by the backbone. The drone does nothing, and answers that it came too late; but an order for it alone by that radio tells it that nobody hears it on the flock,
   * so for the next minute it says its state there. Without this, a drone whose flock radio hears but is not heard would say nothing for five minutes.
   */
  call(t: { drone: string; shortId: number; lat: number; lon: number }, now: number): void {
    const bytes = encodeOrder({ op: "LOOK", lat: t.lat, lon: t.lon, id: ++this.nextId, issuedAt: Math.floor(now / 1000) - 600, ttlS: 1, dest: "one", target: t.shortId });
    this.hooks.towersFor(t.drone).some((s) => this.field.tx({ sentinel: s.id, to: t.shortId, layer: "troncal", reliable: true, type: TYPE.order, bytes, tag: "call" }));
  }
  /** A Centinela keeps few messages that wait for a receipt, for all its drones together. When it is full the message goes by the next one, and what is not an order leaves a place free for those. */
  private put(m: Tx): boolean {
    for (const [tag, x] of this.waits) if (this.now - x.at > LATE_MS) this.waits.delete(tag);
    const id = `${m.tag}@${m.sentinel}`;
    if (m.reliable && [...this.waits.values()].filter((x) => x.sentinel === m.sentinel).length >= (m.type === TYPE.order ? WAIT_MAX : WAIT_MAX - 1)) return false;
    if (!this.field.tx(m)) return false;
    if (m.reliable) this.waits.set(id, { sentinel: m.sentinel, tag: m.tag, at: this.now, copy: m.tag.endsWith("b") });
    return true;
  }
  /** False if nobody could send it. */
  private send(l: Leg, type: number, bytes: Uint8Array, tag: string, tries = l.tries): false | { receipt: boolean } {
    const towers = this.hooks.towersFor(l.drone);
    if (!towers.length) return false;
    /* If that tower cannot be reached now, any other of them. */
    const first = tries % Math.min(3, towers.length), order = [...towers.slice(first), ...towers.slice(0, first)], far = this.byBackbone(l, tries), tx = (m: Omit<Tx, "sentinel" | "type" | "bytes" | "tag">) => order.some((t) => this.put({ ...m, sentinel: t.id, type, bytes, tag }));
    /* Whoever repeats gives no receipt. If a part of the way home is missing the drone says so, and everything goes again. */
    if (far && l.radios < 2 && type === TYPE.home) {
      const sent = tx({ to: 0, layer: "troncal", reliable: false });
      if (sent) for (const p of l.parts) if (p.bytes === bytes) p.ok = true;
      return sent && { receipt: false };
    }
    if (far && l.radios < 2 && type === TYPE.order) { l.tries++; l.far = true; return tx({ to: 0, layer: "troncal", reliable: false }) && { receipt: false }; }
    return tx({ to: l.shortId, layer: far && l.radios === 2 ? "troncal" : "bandada", reliable: true }) && { receipt: true };
  }
  txDone(tag: string, ok: boolean, now: number): void {
    for (const [id, x] of this.waits) if (x.tag === tag) { this.waits.delete(id); break; }
    /* Of two copies, the order can still arrive until both are over. And while one of them did arrive or may still do, there is nothing to send again. */
    let enough = false;
    for (const list of this.onAir.values()) for (const x of list) if (x.tags.delete(tag)) { x.got ||= ok; if (!x.tags.size) x.until = Math.min(x.until, now); enough = x.got || x.tags.size > 0; }
    const [key, part] = tag.split(":"), what = part?.replace("b", ""), hit = this.byTrino.get(key ?? "");
    /* The receipt of an earlier number says nothing of the one that is out now. */
    if (!hit || hit.leg.closed || key !== `${hit.leg.trinoId}/${hit.leg.shortId}`) return;
    const { leg, o } = hit;
    if (!ok) {
      if ((what === "o" || what === "s") && enough) return;
      const lost = leg.parts[Number(what)];
      if (lost && (lost.ok || (lost.out = (lost.out ?? 1) - 1) > 0)) return;
      /* With two radios the next try goes by the other one, so there is nothing to wait for. After both have failed, a moment. */
      const two = leg.radios === 2, tries = two && lost ? (lost.tries = (lost.tries ?? 0) + 1) : ++leg.tries, again = now - RETRY_MS + (two && tries % 2 === 1 ? -1 : 1500);
      if (what === "s") { if (leg.stop) leg.stop.sentAt = again; } else if (what === "o") leg.lastTry = again; else if (lost) lost.sentAt = again;
      if (again < now - RETRY_MS) this.pump(o, now);
    }
    else if (what !== "o" && what !== "s") { const p = leg.parts[Number(what)]; if (p) { p.ok = true; this.pump(o, now); } }
  }
  /** Its state names the last order that it accepted. That is an answer too: the other one can get lost, above all if it went to a drone that repeats. */
  follows(shortId: number, lastOrder: number, said: number, hops: number, now: number): void {
    for (const o of this.open) for (const l of o.legs) if (l.shortId === shortId && !l.closed && l.status !== "accepted") {
      if (l.ids.includes(lastOrder)) this.reply({ shortId, orderId: lastOrder, result: RESULT.accepted, data: 0 }, hops, now);
      else if (l.doubt && said > l.doubt.at) this.reply(l.doubt.r, l.doubt.hops, now, true);
    }
  }
  /** It has been still for a while where a GO sends it, and says that it follows that order: it is done, and its "done" got lost on the way. */
  arrived(shortId: number, lastOrder: number, over: (at: [number, number]) => boolean, hops: number, now: number): void {
    for (const o of this.open) for (const l of o.legs) if (l.shortId === shortId && !l.closed && l.status === "accepted" && l.body.op === "GO" && l.ids.includes(lastOrder) && over([l.body.lat, l.body.lon])) this.reply({ shortId, orderId: lastOrder, result: RESULT.done, data: 0 }, hops, now);
  }
  reply(r: Reply, hops: number, now: number, sure = false): void {
    const hit = this.byTrino.get(`${r.orderId}/${r.shortId}`);
    if (!hit) return;
    const { o, leg } = hit;
    if (leg.closed) return;
    /* "Repeated" carries what it answered the first time: that answer got lost on the way. */
    const result = r.result === RESULT.repeated ? r.data : r.result;
    if (result === RESULT.accepted && leg.status === "accepted") return;
    const yes = result === RESULT.accepted || result === RESULT.done;
    if (!yes && !sure) {
      if (r.orderId !== leg.trinoId || leg.status === "accepted") return;
      /* From the place where the first copy has already taken it, the same flight can be out of its limits. */
      if (leg.ids.length > 1 && result === RESULT.outOfBounds) { leg.doubt ??= { r, hops, at: now }; return; }
    }
    leg.doubt = undefined;
    /* No clock, or a slow one: it has not used up the number, so the same order goes again until it expires. The first time, somebody has to know. */
    if (result === RESULT.noTime && now < o.order.at + (o.order.ttlS ?? 60) * 1000) {
      /* With a number it was asleep, and will be ready in so many seconds: the same order then, with the same number. */
      const wakes = r.result === RESULT.noTime && r.data > 0, text = wakes ? "It is waking up" : RESULT_TEXT[result]!;
      if (wakes) leg.lastTry = now - RETRY_MS + r.data * 1000;
      if (!o.order.replies.some((x) => x.drone === leg.drone && x.result === text)) { this.note(o.order, leg, text, now, hops); this.refresh(o); }
      return;
    }
    if (result === RESULT.noRoute && leg.tries < 6) {
      leg.trinoId = ++this.nextId; leg.tries++; leg.lastTry = -Infinity;
      for (const p of leg.parts) { p.ok = false; p.sentAt = -Infinity; }
      this.name(o, leg);
      this.pump(o, now);
      return;
    }
    leg.status = result === RESULT.accepted ? "accepted" : result === RESULT.done ? "done" : result === RESULT.expired ? "expired" : "rejected";
    if (result === RESULT.accepted) this.hooks.obeyed(leg.drone, r.orderId);
    leg.closed = leg.status !== "accepted" || leg.body.op === "HOLD" || leg.body.op === "LOOK" || leg.body.op === "SIGNAL";
    if (leg.closed && leg.status === "accepted") leg.status = "done";
    /* Done, but not on its nest: after three tries it came down on the safe place beside it. */
    const beside = r.result === RESULT.done && r.data === 1;
    this.note(o.order, leg, beside ? "It landed beside its nest" : (RESULT_TEXT[result] ?? "Unknown answer"), now, hops);
    this.refresh(o);
    this.hooks.result(o.order, leg.drone, result, leg.lease, beside);
  }
  private note(order: Order, l: Leg, result: string, now: number, hops: number): void { order.replies.push({ drone: l.drone, result, at: now, hops, latencyMs: l.firstAt ? Math.max(0, Math.round(now - l.firstAt)) : 0 }); this.dirty.add(order); }
  private readonly dirty = new Set<Order>();
  private refresh(o: Open): void {
    const s = o.legs.map((l) => l.status), every = (...x: OrderStatus[]) => s.every((v) => x.includes(v)), some = (...x: OrderStatus[]) => s.some((v) => x.includes(v));
    const status: OrderStatus = every("done") ? "done" : every("accepted", "done") ? "accepted" : some("accepted", "done") ? "partial" : every("expired") ? "expired" : every("rejected", "expired") ? "rejected" : some("sent") ? "sent" : "queued";
    if (status !== o.order.status || this.dirty.has(o.order)) { o.order.status = status; this.dirty.delete(o.order); this.hooks.changed(o.order); }
  }
}
