import type { LogEntry } from "@oroneta/contract";
import { t } from "../i18n";
import { confidence } from "./format";

export const actionText = (a: string) => a.replace(/[._-]/g, " ").replace(/^./, (c) => c.toUpperCase());
const words: Record<string, string> = { ...t.op, ...t.alert, ...t.incidentState, ...t.layer };
/** Numbers that only the program needs. The entry keeps them, and its tooltip shows them. */
const INSIDE = new Set(["order", "incident"]);
export const insideText = (d: Record<string, unknown>) => Object.entries(d).filter(([k, v]) => INSIDE.has(k) && typeof v === "string").map(([, v]) => v as string).join(" · ");
/** Details in one readable line. Positions stay out; the entry itself keeps them. */
export function detailText(d: Record<string, unknown>, name: (id: string) => string): string {
  const show = (v: unknown): string =>
    typeof v === "string" ? words[v] ?? name(v)
      : typeof v === "number" ? v.toLocaleString(t.locale, { maximumFractionDigits: 2 })
      : typeof v === "boolean" ? (v ? t.log.yes : t.log.no)
      : Array.isArray(v) ? (v.every((x) => typeof x === "number") ? "" : v.map(show).filter(Boolean).join(", "))
      : v && typeof v === "object" ? pairs(v as Record<string, unknown>, " ") : "";
  const pairs = (o: Record<string, unknown>, sep: string) => Object.entries(o).filter(([k]) => !INSIDE.has(k)).map(([k, v]) => {
    if (k === "remote" && typeof v === "boolean") return v ? t.log.outside : t.log.atSite;
    const text = show(v);
    return !text ? "" : typeof v === "number" || typeof v === "boolean" ? `${k} ${text}` : text;
  }).filter(Boolean).join(sep);
  return pairs(d, " · ");
}
/** First entry whose "prev" is not the hash of the one before it, among consecutive entries in ascending order. */
export function brokenLink(asc: Pick<LogEntry, "seq" | "prev" | "hash">[]): number | null {
  for (let i = 1; i < asc.length; i++) if (asc[i]!.seq === asc[i - 1]!.seq + 1 && asc[i]!.prev !== asc[i - 1]!.hash) return asc[i]!.seq;
  return null;
}

export type LogKind = "alerts" | "orders" | "other";
/** What an entry is about, for the filters of the event list. */
export const logKind = (action: string): LogKind => (/^(incident|alert|second look|cameras do not|the drone that went|centinela does|site network lost|internet lost|patrol not|patrol without|round flown|no drone free|fault|link lost|an area without|drone away|called home by)/i.test(action) ? "alerts" : /^(order|moves a drone|gives the drone|takes the drone|step|patrols paused)/i.test(action) ? "orders" : "other");

export interface Happening { seq: number; at: number; kind: LogKind; title: string; text: string; /** How it ended, or how far it is. */ result?: { text: string; tone: "ok" | "bad" | "info" | "" }; incident?: string; /** Everybody who had a part in it, by id and by name. */ who: Set<string> }
/** The black box keeps each message. A person reads each thing once: the order with its answers, the incident with what came after it. Newest first. */
export function happenings(entries: LogEntry[], name: (id: string) => string): Happening[] {
  const w = t.watch, out: Happening[] = [], orders = new Map<unknown, { h: Happening; to: string[]; yes: Set<string>; done: Set<string>; no: string[] }>(), cases = new Map<unknown, Happening>();
  for (const e of [...entries].sort((a, b) => a.seq - b.seq)) {
    const d = e.detail, kind = logKind(e.action), one: Happening = { seq: e.seq, at: e.at, kind, title: actionText(e.action), text: "", who: new Set([e.actor, ...(Array.isArray(d.to) ? d.to.map(String) : []), ...(typeof d.drone === "string" ? [d.drone] : [])]) };
    const o = d.order === undefined ? undefined : orders.get(d.order), c = typeof d.incident === "string" ? cases.get(d.incident) : undefined;
    (o?.h ?? c)?.who.add(e.actor);
    if (e.action === "Order given") {
      const to = (Array.isArray(d.to) ? d.to : []).map((x) => name(String(x)));
      one.title = t.op[d.op as keyof typeof t.op] ?? one.title; one.text = to.length > 3 ? w.drones(to.length) : to.join(", ");
      orders.set(d.order, { h: one, to, yes: new Set(), done: new Set(), no: [] }); out.push(one);
    } else if (o) {
      if (e.action === "Order accepted") o.yes.add(e.actor); else if (e.action === "Order done") o.done.add(e.actor); else o.no.push(typeof d.reason === "string" ? d.reason : "");
      const all = o.to.length || 1, few = (k: number, word: string) => (all > 1 && k < all ? w.some(k, all, word) : word);
      o.h.result = o.no.length ? { text: o.no.length === all ? w.refused : w.some(all - o.no.length, all, w.accepted), tone: "bad" } : o.done.size ? { text: few(o.done.size, w.done), tone: "ok" } : { text: few(o.yes.size, w.accepted), tone: "info" };
      if (o.no[0]) o.h.text = [o.h.text.split(" · ")[0], o.no[0]].join(" · ");
    } else if (e.action === "Incident opened") {
      one.title = t.alert[d.class as keyof typeof t.alert] ?? one.title; one.incident = d.incident as string;
      one.text = [typeof d.where === "string" ? name(d.where) : "", typeof d.confidence === "number" ? confidence(d.confidence) : ""].filter(Boolean).join(" · ");
      cases.set(d.incident, one); out.push(one);
    } else if (c) {
      if (e.action === "Alert added to incident") { if (typeof d.confidence === "number") c.text = c.text.replace(/\d+ ?%/, confidence(d.confidence)); }
      else c.result = { text: e.action === "Incident confirmed" ? w.confirmed : e.action === "Incident dismissed" ? w.dismissed : e.action === "Incident closed" ? w.closed : actionText(e.action), tone: e.action === "Incident confirmed" ? "bad" : e.action === "Incident closed" ? "ok" : e.action === "Second look agrees" ? "info" : "" };
    } else {
      one.text = [name(e.actor), detailText(d, name)].filter(Boolean).join(" · ");
      out.push(one);
    }
  }
  return out.reverse();
}
