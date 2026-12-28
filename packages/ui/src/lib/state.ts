import type { Incident, Live, Order, OrderOp, OrderRequest, PatrolWatch, Snapshot } from "@oroneta/contract";
import { t } from "../i18n";
import { duration, hourMinute, pct, type Tone } from "./format";

const upsert = <T extends { id: string }>(list: T[], item: T): T[] =>
  list.some((x) => x.id === item.id) ? list.map((x) => (x.id === item.id ? item : x)) : [item, ...list];

/** Apply one live message. Messages that carry no snapshot state (hops, log) leave it untouched. */
export function applyLive(s: Snapshot | null, m: Live): Snapshot | null {
  if (m.t === "snapshot") return m.data;
  if (!s) return s;
  switch (m.t) {
    case "tick": return { ...s, now: m.now, drones: m.drones, vessels: m.vessels, radio: m.radio, windMs: m.windMs, ...(m.patrols && { patrols: m.patrols }), ...(m.people && { people: m.people }) };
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

/** Nobody has decided what it is yet. */
export const undecided = (i: Incident) => i.state === "new" || i.state === "verifying";
/** Not over: nobody has decided, or it is confirmed and nobody has closed it. */
export const isOpen = (i: Incident) => undecided(i) || (i.state === "confirmed" && !!i.inProgress);
const RANK: Record<Incident["state"], number> = { new: 0, verifying: 1, confirmed: 2, dismissed: 3 };
/** Open incidents in the order a person should attend them: unattended, being checked, confirmed. Newest first in each. */
export const queue = (list: Incident[]): Incident[] => list.filter(isOpen).sort((a, b) => RANK[a.state] - RANK[b.state] || b.at - a.at);
/** Red while it goes on, also after confirming it. Green only when a person has closed it. */
export const statusOf = (i: Incident): { text: string; tone: Tone } => {
  const w = t.incidentState;
  return i.state === "confirmed" ? (isOpen(i) ? { text: w.inProgress, tone: "bad" } : { text: w.closed, tone: "ok" }) : { text: w[i.state], tone: i.state === "new" ? "bad" : i.state === "verifying" ? "warn" : "idle" };
};
/** Another look can be asked for: nobody has gone yet, or the drone that went is free again. */
export const canCheck = (i: Incident) => !i.directionOnly && isOpen(i) && (i.state === "new" || (!i.assigned.length && (i.state === "confirmed" || !!i.proposal)));

/** "In the air: 5 of 10 allowed", when the site has a limit. Drones without GNSS fly indoors and do not count. */
export function airLimit(s: Snapshot): string | null {
  const { maxDronesPerPilot, pilotsOnDuty = 1 } = s.site;
  if (!maxDronesPerPilot) return null;
  const outdoor = new Set(s.models.filter((m) => m.sensors.some((x) => x.startsWith("gnss"))).map((m) => m.code));
  return t.ops.inAir(s.drones.filter((d) => outdoor.has(d.model) && d.mode !== "nest" && d.mode !== "fault").length, maxDronesPerPilot * pilotsOnDuty);
}
/** Below this share, a patrol is not being kept as promised. */
const KEPT_PCT = 95;
/** Minutes. Before this, the flight of the first drone from its nest weighs too much in the share. Somebody missing is still said, and so is a warning of the server. */
const FIRST_MIN = 20;
/** How well a patrol was really kept, in words. */
export function kept(w: PatrolWatch, now: number): { text: string; more?: string; low: boolean; /** The reason, from the server. */ why?: string } {
  const said = counted(w, now);
  // The text starts with the name of the patrol, and here the name is already above it. What is over is told in grey: amber is for what is wrong now.
  return w.warning ? { text: said.text, ...(w.kind === "rounds" && said.more && { more: said.more }), low: w.warning.late, why: w.warning.text.replace(/^[^:]+: /, "") } : said;
}
function counted(w: PatrolWatch, now: number): { text: string; more?: string; low: boolean } {
  const p = t.patrol, low = w.windowMin > 0 && w.pct < KEPT_PCT, first = w.windowMin < FIRST_MIN;
  if (w.kind === "rounds") return { text: w.due ? p.rounds(w.done ?? 0, w.due) : p.notDue, ...(w.lastAt && { more: p.last(hourMinute(w.lastAt)) }), low };
  const empty = w.emptySince === undefined ? null : Math.floor((now - w.emptySince) / 60_000);
  return { text: !first ? p.share(pct(w.pct), duration(w.windowMin * 60)) : p.started, ...(empty !== null && { more: empty ? p.empty(duration(empty * 60)) : p.emptyNow }), low: low && !first };
}
/** Whether people outside can connect. Losing it does not stop anything at the site. */
export const remoteAccess = (s: Snapshot) => s.site.remoteAccess !== false && !s.events?.includes("internet_down");

/** Two kinds of sensor saw it, and it is likely: only then is a proposal to confirm shown as a clear one. */
export const agreed = (i: Incident) => i.confidence >= 80 && new Set(i.sources.map((s) => s.sensor)).size > 1;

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

export type StepPhase = "sent" | "accepted" | "moving" | "there" | "failed";
/** How far a step has got. Moving is known from the speed that the drone reports. */
export function stepPhase(o: Order | undefined, speed: number): StepPhase {
  if (!o || o.status === "queued" || o.status === "sent" || o.status === "partial") return "sent";
  return o.status === "done" ? "there" : o.status === "accepted" ? (speed > 0.3 ? "moving" : "accepted") : "failed";
}
