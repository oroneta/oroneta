import type { Incident, Live, Order, OrderOp, OrderRequest, Snapshot } from "@oroneta/contract";
import { t } from "../i18n";

const upsert = <T extends { id: string }>(list: T[], item: T): T[] =>
  list.some((x) => x.id === item.id) ? list.map((x) => (x.id === item.id ? item : x)) : [item, ...list];

/** Apply one live message. Messages that carry no snapshot state (hops, log) leave it untouched. */
export function applyLive(s: Snapshot | null, m: Live): Snapshot | null {
  if (m.t === "snapshot") return m.data;
  if (!s) return s;
  switch (m.t) {
    case "tick": return { ...s, now: m.now, drones: m.drones, vessels: m.vessels, radio: m.radio, windMs: m.windMs };
    case "sentinels": return { ...s, site: { ...s.site, sentinels: m.data } };
    case "nests": return { ...s, site: { ...s.site, nests: m.data } };
    case "incident": return { ...s, incidents: upsert(s.incidents, m.data) };
    case "order": return { ...s, orders: upsert(s.orders, m.data) };
    case "route": return { ...s, routes: upsert(s.routes, m.data) };
    case "coverage": return { ...s, coverage: m.data };
    case "events": return { ...s, events: m.data };
    default: return s;
  }
}

export const isOpen = (i: Incident) => i.state === "new" || i.state === "verifying";
/** Open incidents first in the order a person should attend them: unattended before attended, newest first. */
export const queue = (list: Incident[]): Incident[] =>
  list.filter(isOpen).sort((a, b) => Number(a.state !== "new") - Number(b.state !== "new") || b.at - a.at);

/** "In the air: 5 of 10 allowed", when the site has a limit. Drones without GNSS fly indoors and do not count. */
export function airLimit(s: Snapshot): string | null {
  const { maxDronesPerPilot, pilotsOnDuty = 1 } = s.site;
  if (!maxDronesPerPilot) return null;
  const outdoor = new Set(s.models.filter((m) => m.sensors.some((x) => x.startsWith("gnss"))).map((m) => m.code));
  return t.ops.inAir(s.drones.filter((d) => outdoor.has(d.model) && d.mode !== "nest" && d.mode !== "fault").length, maxDronesPerPilot * pilotsOnDuty);
}
/** Whether people outside can connect. Losing it does not stop anything at the site. */
export const remoteAccess = (s: Snapshot) => s.site.remoteAccess !== false && !s.events?.includes("internet_down");

export const NEEDS_POINT: ReadonlySet<OrderOp> = new Set(["GO", "ORBIT", "LOOK"]);
/** What is still missing before an order can be rehearsed, in words for the operator. */
export function missing(op: OrderOp | null, drones: string[], hasPoint: boolean): string | null {
  if (!drones.length) return t.ops.needDrone;
  if (!op) return t.ops.needOp;
  if (NEEDS_POINT.has(op) && !hasPoint) return t.ops.needPoint;
  return null;
}
/** Two requests are the same order when this matches. A rehearsal only backs the exact order it was made for. */
export const orderKey = (o: OrderRequest) => JSON.stringify(o);

export const orderDrones = (o: Order, all: string[]): string[] => ("all" in o.to ? all : o.to.drones);
export const answered = (o: Order) => new Set(o.replies.map((r) => r.drone)).size;
